import uuid
from pathlib import Path
from datetime import datetime
from typing import List
from fastapi import UploadFile

# Import from project modules
from .database import get_db_connection
from .schema import Song


def ensure_media_dir(media_dir: Path) -> None:
    """Create media directory if it doesn't exist."""
    media_dir.mkdir(exist_ok=True)


def get_all_songs() -> List[dict]:
    """
    Retrieve all songs from the database.
    
    Returns:
        List of song dictionaries
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                song_id,
                title,
                filename,
                url,
                file_path,
                language,
                size_bytes,
                uploaded_at
            FROM songs
            ORDER BY uploaded_at DESC
        """)
        songs = cursor.fetchall()
        
        # Convert uploaded_at to ISO format string
        for song in songs:
            if song.get('uploaded_at'):
                song['uploaded_at'] = song['uploaded_at'].isoformat() + 'Z'
        
        return songs


def save_uploaded_file(
    file: UploadFile,
    media_dir: Path
) -> Song:
    """
    Save uploaded file to disk and insert metadata into database.
    
    Args:
        file: UploadFile object from FastAPI
        media_dir: Path to media directory
    
    Returns:
        Song object
    """
    # Sanitize original name (remove path, use filename)
    original_name = Path(file.filename).name
    
    # Generate unique filename
    file_extension = Path(original_name).suffix
    unique_id = uuid.uuid4()
    filename = f"{unique_id}{file_extension}"
    file_path = media_dir / filename
    
    # Save file to disk
    try:
        with open(file_path, "wb") as buffer:
            buffer.write(file.file.read())
        
        # Get file size
        size_bytes = file_path.stat().st_size
        
    except Exception as e:
        raise IOError(f"Failed to write file to disk: {e}")
    
    # Insert metadata into database
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO songs 
                (title, filename, url, file_path, size_bytes) 
            VALUES 
                (%s, %s, %s, %s, %s)
        """, (original_name, filename, f"/media/{filename}", str(file_path), size_bytes))
        
        song_id = cursor.lastrowid
        conn.commit()
    
    # Return Song object
    song = Song(
        song_id=song_id,
        title=original_name,
        filename=filename,
        url=f"/media/{filename}",
        file_path=str(file_path),
        size_bytes=size_bytes,
        uploaded_at=datetime.utcnow().isoformat() + "Z"
    )
    
    return song


def delete_song(song_id: int, media_dir: Path) -> bool:
    """
    Delete a song from database and file system.
    
    Args:
        song_id: ID of the song to delete
        media_dir: Directory where media files are stored
    
    Returns:
        True if successful, False otherwise
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get file path before deleting
            cursor.execute("SELECT file_path FROM songs WHERE song_id = %s", (song_id,))
            result = cursor.fetchone()
            
            if not result:
                return False
            
            # Delete from database
            cursor.execute("DELETE FROM songs WHERE song_id = %s", (song_id,))
            conn.commit()
            
            # Delete file from disk if it exists
            if result.get('file_path'):
                file_path = Path(result['file_path'])
                if file_path.exists():
                    file_path.unlink()
            
            return True
    except Exception as e:
        print(f"Error deleting song {song_id}: {e}")
        return False