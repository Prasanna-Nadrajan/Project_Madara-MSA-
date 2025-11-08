/**
 * Music Streaming Mini - Frontend JavaScript
 * Handles file uploads, song list rendering, and audio playback.
 */

// DOM elements
const uploadForm = document.getElementById('uploadForm');
const fileInput = document.getElementById('fileInput');
const uploadBtn = document.getElementById('uploadBtn');
const uploadStatus = document.getElementById('uploadStatus');
const songList = document.getElementById('songList');
const audioPlayer = document.getElementById('audioPlayer');
const nowPlaying = document.getElementById('nowPlaying');

// State
let currentSongId = null;

/**
 * Initialize the app
 */
async function init() {
    await fetchSongs();
    setupEventListeners();
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    uploadForm.addEventListener('submit', handleUpload);
    
    // Audio player events
    audioPlayer.addEventListener('play', () => {
        nowPlaying.classList.add('active');
    });
    
    audioPlayer.addEventListener('pause', () => {
        nowPlaying.classList.remove('active');
    });
}

/**
 * Fetch all songs from the API
 */
async function fetchSongs() {
    try {
        const response = await fetch('/api/songs');
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const songs = await response.json();
        renderSongList(songs);
    } catch (error) {
        console.error('Error fetching songs:', error);
        songList.innerHTML = '<p class="empty">Failed to load songs.</p>';
    }
}

/**
 * Render the list of songs
 */
function renderSongList(songs) {
    if (!songs || songs.length === 0) {
        songList.innerHTML = '<p class="empty">No songs uploaded yet.</p>';
        return;
    }
    
    songList.innerHTML = ''; // Clear list
    
    songs.forEach(song => {
        const songItem = document.createElement('div');
        songItem.className = 'song-item';
        songItem.dataset.songId = song.song_id;
        songItem.dataset.songUrl = song.url;
        songItem.dataset.songTitle = song.title;
        
        songItem.innerHTML = `
            <div class="song-info">
                <p class="song-title">${song.title}</p>
                <p class="song-meta">
                    ${formatFileSize(song.size_bytes)} | ${formatDate(song.uploaded_at)}
                </p>
            </div>
            <button class="song-delete-btn" data-song-id="${song.song_id}">Delete</button>
        `;
        
        // Add click listener to play song (but not on the delete button)
        songItem.addEventListener('click', (e) => {
            if (e.target.classList.contains('song-delete-btn')) {
                return;
            }
            playSong(song);
        });
        
        // Add click listener for delete button
        songItem.querySelector('.song-delete-btn').addEventListener('click', (e) => {
            e.stopPropagation(); // Prevent song from playing
            handleDelete(song.song_id);
        });
        
        songList.appendChild(songItem);
    });
}

/**
 * Handle file upload
 */
async function handleUpload(e) {
    e.preventDefault();
    
    const file = fileInput.files[0];
    if (!file) {
        showUploadStatus('Please select a file to upload.', 'error');
        return;
    }
    
    // Disable button during upload
    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Uploading...';
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/api/songs', {
            method: 'POST',
            body: formData,
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Upload failed');
        }
        
        const newSong = await response.json();
        
        // Success
        showUploadStatus('Upload successful!', 'success');
        uploadForm.reset();
        await fetchSongs(); // Refresh the song list
        playSong(newSong); // Play the new song
        
    } catch (error) {
        console.error('Error uploading file:', error);
        showUploadStatus(`Error: ${error.message}`, 'error');
    } finally {
        // Re-enable button
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload';
    }
}

/**
 * Handle song deletion
 */
async function handleDelete(songId) {
    if (!confirm('Are you sure you want to delete this song?')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/songs/${songId}`, {
            method: 'DELETE',
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Delete failed');
        }
        
        // Success
        showUploadStatus('Song deleted.', 'success');
        
        // If
        if (currentSongId === songId) {
            audioPlayer.pause();
            audioPlayer.src = '';
            nowPlaying.innerHTML = '<p>No song selected</p>';
            currentSongId = null;
        }

        await fetchSongs(); // Refresh list
        
    } catch (error) {
        console.error('Error deleting song:', error);
        showUploadStatus(`Error: ${error.message}`, 'error');
    }
}

/**
 * Play a selected song
 */
function playSong(song) {
    audioPlayer.src = song.url;
    audioPlayer.play();
    
    nowPlaying.innerHTML = `<p>${song.title}</p>`;
    currentSongId = song.song_id;
    
    // Highlight the active song
    document.querySelectorAll('.song-item').forEach(item => {
        item.classList.toggle('active', item.dataset.songId == song.song_id);
    });
}

/**
 * Show a status message
 */
function showUploadStatus(message, type) {
    uploadStatus.textContent = message;
    uploadStatus.className = `status-message ${type}`;
    uploadStatus.style.display = 'block';
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        uploadStatus.style.display = 'none';
    }, 5000);
}

/**
 * Format file size for display
 */
function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

/**
 * Format date for display
 */
function formatDate(isoString) {
    const date = new Date(isoString);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);
    
    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins} min ago`;
    if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
    if (diffDays < 7) return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
    
    return date.toLocaleDateString();
}

// Start the app
init();