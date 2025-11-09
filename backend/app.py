import os
import sqlite3
import bcrypt
import click
import mysql.connector
from flask import (
    Flask,
    request,
    session,
    g,
    redirect,
    url_for,
    jsonify,
    send_from_directory,
    Response,
    render_template,
    current_app, # Import current_app
)
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge

# --- Configuration ---

# Paths
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
# Create uploads folder if it doesn't exist
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# App settings
SECRET_KEY = "dev-secret-key-change-in-prod"  # MUST be changed for production
MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB
ALLOWED_EXTENSIONS = {"mp3"}


# --- Application Factory ---


def create_app():
    app = Flask(
        __name__,
        static_folder="../frontend",  # Serve frontend files
        static_url_path="/",  # Serve them from the root
    )
    
    # --- MySQL Configuration ---
    # Get password from environment variable for security
    mysql_password = os.environ.get('MYSQL_PASSWORD')
    if not mysql_password:
        click.echo(click.style("Warning: MYSQL_PASSWORD environment variable not set.", fg="yellow"))
        # You might want to raise an error or use a default, but for this prototype we'll warn
    
    app.config["MYSQL_HOST"] = "localhost"
    app.config["MYSQL_USER"] = "root" # Per user request
    app.config["MYSQL_PASSWORD"] = mysql_password
    app.config["MYSQL_DB"] = "music_db"
    app.config["MYSQL_PORT"] = 3306 # Default
    # --- End MySQL Configuration ---

    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

    # Register database functions
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_db_command)

    register_routes(app)
    register_error_handlers(app)

    return app


# --- Database ---


def get_db():
    if "db" not in g:
        try:
            g.db = mysql.connector.connect(
                host=current_app.config["MYSQL_HOST"],
                user=current_app.config["MYSQL_USER"],
                password=current_app.config["MYSQL_PASSWORD"],
                database=current_app.config["MYSQL_DB"],
                port=current_app.config["MYSQL_PORT"]
            )
        except mysql.connector.Error as err:
            click.echo(click.style(f"MySQL Connection Error: {err}", fg="red"))
            # If connection fails, we can't proceed
            raise
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    cursor = db.cursor()
    with current_app.open_resource("schema.sql", mode="r") as f:
        script = f.read()
    
    # Split script into individual statements and execute
    for statement in script.split(';'):
        if statement.strip():
            try:
                cursor.execute(statement)
            except mysql.connector.Error as err:
                click.echo(click.style(f"Error executing statement: {err}", fg="red"))
                click.echo(f"Statement: {statement}")
    
    db.commit()
    cursor.close()


@click.command("init-db")
def init_db_command():
    """Clear existing data and create new tables."""
    init_db()
    click.echo("Initialized the database.")


def seed_db():
    db = get_db()
    cursor = db.cursor()
    with current_app.open_resource("seed.sql", mode="r") as f:
        script = f.read()

    # Split script into individual statements and execute
    for statement in script.split(';'):
        if statement.strip():
            try:
                cursor.execute(statement)
            except mysql.connector.Error as err:
                click.echo(click.style(f"Error executing statement: {err}", fg="red"))
                click.echo(f"Statement: {statement}")

    db.commit()
    cursor.close()


@click.command("seed-db")
def seed_db_command():
    """Seed the. database with test users."""
    seed_db()
    click.echo("Seeded the database.")


# --- Auth Decorator ---

from functools import wraps


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        # Load user into g for this request
        db = get_db()
        with db.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT * FROM users WHERE id = %s", (session["user_id"],))
            g.user = cursor.fetchone()
        
        if g.user is None:
            session.clear()
            return jsonify({"error": "Unauthorized"}), 401
            
        return f(*args, **kwargs)
    return decorated_function

# --- Routes ---


def register_routes(app):
    
    # --- Frontend Serving ---
    # Serve the main pages. JS will handle auth redirects.
    @app.route("/")
    def serve_login():
        return send_from_directory(app.static_folder, "login.html")

    @app.route("/register.html")
    def serve_register():
        return send_from_directory(app.static_folder, "register.html")

    @app.route("/dashboard.html")
    def serve_dashboard():
        return send_from_directory(app.static_folder, "dashboard.html")

    @app.route("/upload.html")
    def serve_upload():
        return send_from_directory(app.static_folder, "upload.html")

    @app.route("/songs.html")
    def serve_songs():
        return send_from_directory(app.static_folder, "songs.html")

    # --- API: Auth ---

    @app.route("/api/auth/register", methods=["POST"])
    def register():
        data = request.get_json()
        if not data or "email" not in data or "password" not in data:
            return jsonify({"error": "Missing email or password"}), 400

        email = data["email"]
        password = data["password"]
        db = get_db()
        user_id = None

        try:
            # Check if user already exists
            with db.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
                if cursor.fetchone() is not None:
                    return jsonify({"error": "Email already registered"}), 400

            # Hash password and insert user
            hashed_pw = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
            
            with db.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
                    (email, hashed_pw.decode("utf-8")),
                )
                user_id = cursor.lastrowid
            
            db.commit()

        except mysql.connector.Error as err:
            db.rollback()
            return jsonify({"error": f"Database error: {err}"}), 500

        # Log them in immediately
        session.clear()
        session["user_id"] = user_id
        
        return jsonify({"id": user_id, "email": email}), 201

    @app.route("/api/auth/login", methods=["POST"])
    def login():
        data = request.get_json()
        if not data or "email" not in data or "password" not in data:
            return jsonify({"error": "Missing email or password"}), 400

        email = data["email"]
        password = data["password"]
        db = get_db()
        
        print("\n--- DEBUG: LOGIN ATTEMPT ---")
        print(f"Attempting login for email: {email}")

        with db.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()

        if user is None:
            print("DEBUG: User not found in database.")
            print("--------------------------------\n")
            return jsonify({"error": "Invalid credentials"}), 401

        print(f"DEBUG: User found. ID: {user['id']}")
        
        # --- DEBUGGING BCRYPT ---
        password_bytes = password.encode("utf-8")
        hash_bytes = user["password_hash"].encode("utf-8")
        
        print(f"DEBUG: Password from user (bytes): {password_bytes}")
        print(f"DEBUG: Hash from DB (bytes): {hash_bytes}")
        
        try:
            is_correct = bcrypt.checkpw(password_bytes, hash_bytes)
            print(f"DEBUG: bcrypt.checkpw result: {is_correct}")
        except Exception as e:
            print(f"DEBUG: bcrypt.checkpw FAILED with error: {e}")
            is_correct = False
        # --- END DEBUGGING ---

        if not is_correct:
            print("DEBUG: Password check failed.")
            print("--------------------------------\n")
            return jsonify({"error": "Invalid credentials"}), 401

        print("DEBUG: Login successful. Setting session.")
        print("--------------------------------\n")
        session.clear()
        session["user_id"] = user["id"]
        return jsonify({"id": user["id"], "email": user["email"]}), 200

    @app.route("/api/auth/logout", methods=["POST"])
    @login_required
    def logout():
        session.clear()
        return "", 204

    @app.route("/api/auth/session", methods=["GET"])
    def check_session():
        if "user_id" not in session:
            return jsonify({"error": "No active session"}), 401
            
        db = get_db()
        with db.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, email FROM users WHERE id = %s", (session["user_id"],)
            )
            user = cursor.fetchone()
        
        if user is None:
            session.clear()
            return jsonify({"error": "User not found"}), 401
                
        return jsonify({"id": user["id"], "email": user["email"]}), 200

    # --- API: Dashboard ---
    @app.route("/api/dashboard", methods=["GET"])
    @login_required
    def dashboard_stats():
        db = get_db()
        user_id = session["user_id"]
        
        with db.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT COUNT(id) AS count FROM songs")
            total_songs = cursor.fetchone()['count']
            
            cursor.execute(
                "SELECT COUNT(id) AS count FROM songs WHERE uploader_id = %s", (user_id,)
            )
            my_uploads = cursor.fetchone()['count']

            cursor.execute(
                """
                SELECT s.id, s.title, s.artist, u.email as uploaderEmail, s.created_at
                FROM songs s
                JOIN users u ON s.uploader_id = u.id
                ORDER BY s.created_at DESC
                LIMIT 5
                """
            )
            recent = cursor.fetchall()
        
        # Convert datetime objects to string if they are not JSON serializable
        # (although connector-python usually handles this)
        recent_uploads = [dict(row) for row in recent]

        return jsonify({
            "totalSongs": total_songs,
            "myUploads": my_uploads,
            "recentUploads": recent_uploads
        })

    # --- API: Songs ---

    def allowed_file(filename):
        return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

    @app.route("/api/songs", methods=["POST"])
    @login_required
    def upload_song():
        if "file" not in request.files:
            return jsonify({"error": "No file part"}), 400
        
        file = request.files["file"]
        
        if file.filename == "":
            return jsonify({"error": "No selected file"}), 400

        if not file or not allowed_file(file.filename):
            return jsonify({"error": "File type not allowed (only .mp3)"}), 400

        title = request.form.get("title")
        artist = request.form.get("artist")

        if not title:
            return jsonify({"error": "Title is required"}), 400

        # Secure filename and save file
        filename = secure_filename(file.filename)
        # In a real app, you'd use a UUID to prevent collisions
        # unique_filename = str(uuid.uuid4()) + ".mp3"
        # For this prototype, we'll just use the secure name.
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        
        try:
            file.save(file_path)
        except Exception as e:
            return jsonify({"error": f"Failed to save file: {e}"}), 500

        # Save metadata to DB
        db = get_db()
        try:
            with db.cursor(dictionary=True) as cursor:
                cursor.execute(
                    """
                    INSERT INTO songs (title, artist, file_path, mime_type, uploader_id)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (title, artist, filename, file.mimetype, session["user_id"]),
                )
                new_song_id = cursor.lastrowid
            db.commit()
            
            with db.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT * FROM songs WHERE id = %s", (new_song_id,))
                new_song = cursor.fetchone()

            return jsonify(dict(new_song)), 201
        
        except mysql.connector.Error as err:
            db.rollback()
            # Clean up the saved file if DB insert fails
            if os.path.exists(file_path):
                os.remove(file_path)
            return jsonify({"error": f"Database error: {err}"}), 500

    @app.route("/api/songs", methods=["GET"])
    @login_required
    def list_songs():
        db = get_db()
        search_term = request.args.get("search", "")
        sort_by = request.args.get("sort", "newest")

        query = """
        SELECT s.id, s.title, s.artist, s.created_at, u.email as uploaderEmail
            FROM songs s
            JOIN users u ON s.uploader_id = u.id
        """
        params = []

        if search_term:
            query += " WHERE s.title LIKE %s OR s.artist LIKE %s"
            params.extend([f"%{search_term}%", f"%{search_term}%"])

        if sort_by == "oldest":
            query += " ORDER BY s.created_at ASC"
        else:
            query += " ORDER BY s.created_at DESC"
            
        with db.cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            songs = cursor.fetchall()
        
        return jsonify([dict(row) for row in songs])

    # --- API: Stream ---
    @app.route("/stream/<int:id>")
    @login_required
    def stream_song(id):
        db = get_db()
        with db.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT * FROM songs WHERE id = %s", (id,))
            song = cursor.fetchone()

        if song is None:
            return jsonify({"error": "Song not found"}), 404

        # Use send_from_directory - it handles Range requests (seeking) automatically!
        return send_from_directory(
            app.config["UPLOAD_FOLDER"], song["file_path"], mimetype=song["mime_type"]
        )

# --- Error Handlers ---
def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(e):
        # For API requests, return JSON. For page loads, redirect to login
        if request.path.startswith("/api/"):
            return jsonify({"error": "Not found"}), 404
        # This will serve the login page, which will redirect if logged in
        return send_from_directory(app.static_folder, "login.html")

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"error": "Unauthorized"}), 401

    @app.errorhandler(413)
    def request_too_large(e):
        return jsonify({"error": "File is too large (max 25MB)"}), 413
        
    @app.errorhandler(RequestEntityTooLarge)
    def handle_request_too_large(e):
        return jsonify({"error": "File is too large (max 25MB)"}), 413

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"error": "Internal server error"}), 500


# --- Main ---
# This allows running with `python app.py`
if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
else:
    # This is for when Gunicorn or another WSGI server runs the app
    current_app = create_app()