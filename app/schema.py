from pydantic import BaseModel
from typing import Optional

class Song(BaseModel):
    """
    Represents a song in the system.
    
    Attributes:
        song_id: Unique identifier (auto-increment from MySQL)
        title: Display name
        filename: Actual filename on disk (UUID-based)
        url: Public URL path to access the file
        file_path: Full file path (optional, for internal use)
        language: Language of the song (optional)
        size_bytes: File size in bytes
        uploaded_at: Timestamp of upload
    """
    song_id: int
    title: str
    filename: str
    url: str
    file_path: Optional[str] = None
    language: Optional[str] = None
    size_bytes: int
    uploaded_at: str