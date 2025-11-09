document.addEventListener('DOMContentLoaded', () => {
    const songListEl = document.getElementById('song-list');
    const audioPlayer = document.getElementById('audio-player');
    const nowPlayingTitle = document.getElementById('now-playing-title');
    const searchInput = document.getElementById('search');
    const sortSelect = document.getElementById('sort');

    let allSongs = []; // Cache for filtering

    // --- Utility Functions ---

    const formatDate = (dateString) => {
        return new Date(dateString).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    };

    // --- Player Logic ---

    function playSong(id, title, artist) {
        const streamUrl = `/stream/${id}`;
        audioPlayer.src = streamUrl;
        audioPlayer.load();
        audioPlayer.play();
        nowPlayingTitle.textContent = `${title} - ${artist || 'Unknown Artist'}`;
    }

    // --- Rendering ---

    function renderSongList(songs) {
        if (songs.length === 0) {
            songListEl.innerHTML = '<p>No songs found.</p>';
            return;
        }

        songListEl.innerHTML = songs.map(song => `
            <div class="song-item">
                <button class="song-item-play-btn" data-song-id="${song.id}" data-title="${song.title}" data-artist="${song.artist || ''}" aria-label="Play ${song.title}">
                    &#9658;
                </button>
                <div class="song-item-details">
                    <div class="title">${song.title}</div>
                    <div class="artist">${song.artist || 'Unknown Artist'}</div>
                </div>
                <div class="song-item-meta">
                    <span class="uploader">by ${song.uploaderEmail}</span>
                    <span class="date">${formatDate(song.created_at)}</span>
                </div>
            </div>
        `).join('');
    }

    // --- Data Fetching ---

    async function fetchAndRenderSongs() {
        try {
            const params = new URLSearchParams({
                search: searchInput.value,
                sort: sortSelect.value
            });
            
            const response = await fetch(`/api/songs?${params}`);
            if (!response.ok) {
                throw new Error('Failed to fetch songs');
            }
            const songs = await response.json();
            allSongs = songs; // Cache the full list
            renderSongList(songs);
        } catch (error) {
            console.error('Error fetching songs:', error);
            songListEl.innerHTML = '<p class="error-message">Could not load songs.</p>';
        }
    }

    // --- Event Listeners ---

    // Event delegation for play buttons
    songListEl.addEventListener('click', (e) => {
        const playButton = e.target.closest('.song-item-play-btn');
        if (playButton) {
            const { songId, title, artist } = playButton.dataset;
            playSong(songId, title, artist);
        }
    });

    // Controls
    searchInput.addEventListener('input', () => {
        // Simple debounce
        setTimeout(fetchAndRenderSongs, 300);
    });
    
    sortSelect.addEventListener('change', fetchAndRenderSongs);

    // Initial load
    fetchAndRenderSongs();
});