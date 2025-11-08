import pymysql
from pymysql.cursors import DictCursor
from contextlib import contextmanager

# Database configuration
# This is already set to your 'beattuhanaboss_db' database
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Nijanthan31@', # Assuming this is your local password
    'database': 'beattuhanaboss_db',
    'charset': 'utf8mb4',
    'cursorclass': DictCursor
}


@contextmanager
def get_db_connection():
    """
    Context manager for database connections.
    Automatically closes connection after use.
    """
    connection = pymysql.connect(**DB_CONFIG)
    try:
        yield connection
        connection.commit()
    except Exception as e:
        connection.rollback()
        raise e
    finally:
        connection.close()


def init_database():
    """
    Initialize database and create tables if they don't exist.
    This ensures the songs table has all required columns.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Create the songs table if it doesn't exist (basic structure)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS songs (
                song_id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                language VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Check if we need to add any missing columns
        cursor.execute("""
            SELECT COLUMN_NAME 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = 'beattuhanaboss_db' 
            AND TABLE_NAME = 'songs'
        """)
        
        existing_columns = [row['COLUMN_NAME'] for row in cursor.fetchall()]
        
        # Add missing columns if needed
        if 'filename' not in existing_columns:
            cursor.execute("""
                ALTER TABLE songs 
                ADD COLUMN filename VARCHAR(255) NOT NULL AFTER title
            """)
        
        if 'url' not in existing_columns:
            cursor.execute("""
                ALTER TABLE songs 
                ADD COLUMN url VARCHAR(500) NOT NULL AFTER filename
            """)
        
        if 'file_path' not in existing_columns:
             cursor.execute("""
                ALTER TABLE songs 
                ADD COLUMN file_path VARCHAR(1024) AFTER url
            """)

        if 'size_bytes' not in existing_columns:
            cursor.execute("""
                ALTER TABLE songs 
                ADD COLUMN size_bytes BIGINT NOT NULL DEFAULT 0
            """)
        
        if 'uploaded_at' not in existing_columns:
            cursor.execute("""
                ALTER TABLE songs 
                ADD COLUMN uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            """)
        
        conn.commit()
        print("✅ Database initialized successfully!")