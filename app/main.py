from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from typing import List

# Import project modules using relative imports
# This tells Python to look for these files in the current directory (the 'app' folder)
from . import database
from . import storage  # <-- Fixed typo here
from . import schema


# Configuration
# Paths are relative to where you run uvicorn (the project root)
MEDIA_DIR = Path("./media")
MAX_FILE_SIZE_MB = 20
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# Initialize FastAPI app
app = FastAPI(
    title="Music Streaming Mini",
    description="A simple music streaming service with MySQL",
    version="2.0.0"
)

# Mount static files (for CSS, JS)
# This path is correct because it's relative to the project root
app.mount("/static", StaticFiles(directory="static"), name="static")

# Mount media directory (for uploaded songs)
app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")

# Templates
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
async def startup_event():
    """Initialize database and ensure required directories exist on startup."""
    storage.ensure_media_dir(MEDIA_DIR)
    database.init_database()
    print("🚀 Server started successfully!")


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Serve the main HTML page from the 'templates' directory."""
    return templates.TemplateResponse(request=request, name="index.html")


@app.post("/api/songs", response_model=schema.Song, status_code=201)
async def upload_song(file: UploadFile = File(...)):
    """
    Upload a new song.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    if not file.filename.endswith(".mp3"):
         raise HTTPException(status_code=400, detail="Invalid file type. Only .mp3 allowed.")

    # Check file size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE_MB}MB."
        )
    
    # Reset file pointer for storage
    await file.seek(0)
    
    try:
        # Save file and insert into database
        song = storage.save_uploaded_file(file, MEDIA_DIR)
        return song
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save file: {str(e)}"
        )


@app.get("/api/songs", response_model=List[schema.Song])
async def list_songs():
    """
    Get all songs from MySQL database, sorted by upload date (newest first).
    
    Returns:
        List of song metadata
    """
    try:
        songs = storage.get_all_songs()
        return songs
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to load songs: {str(e)}"
        )


@app.delete("/api/songs/{song_id}", status_code=204)
async def delete_song_endpoint(song_id: int):
    """
    Delete a song by ID.
    
    Args:
        song_id: ID of the song to delete
    """
    try:
        success = storage.delete_song(song_id, MEDIA_DIR)
        if not success:
            raise HTTPException(
                status_code=404,
                detail="Song not found or already deleted"
            )
        # No content returned on successful delete (status 204)
        return
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete song: {str(e)}"
        )