document.addEventListener('DOMContentLoaded', () => {
    const totalSongsEl = document.getElementById('total-songs');
    const myUploadsEl = document.getElementById('my-uploads');
    const recentListEl = document.getElementById('recent-uploads-list');

    // Utility to format date
    const formatDate = (dateString) => {
        return new Date(dateString).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    };

    // Utility to render song items
    const renderSongItem = (song) => {
        return `
            <div class="song-item">
                <div class="song-item-play-btn" role="button" aria-label="Play ${song.title}" disabled>
                    &#9658;
                </div>
                <div class="song-item-details">
                    <div class="title">${song.title}</div>
                    <div class="artist">${song.artist || 'Unknown Artist'}</div>
                </div>
                <div class="song-item-meta">
                    <span class="uploader">by ${song.uploaderEmail}</span>
                    <span class="date">${formatDate(song.created_at)}</span>
                </div>
            </div>
        `;
    };

    // Fetch dashboard data
    async function loadDashboard() {
        try {
            const response = await fetch('/api/dashboard');
            if (!response.ok) {
                throw new Error('Failed to load dashboard data');
            }
            const data = await response.json();

            // Populate stats
            totalSongsEl.textContent = data.totalSongs;
            myUploadsEl.textContent = data.myUploads;

            // Populate recent uploads
            if (data.recentUploads.length > 0) {
                recentListEl.innerHTML = data.recentUploads.map(renderSongItem).join('');
            } else {
                recentListEl.innerHTML = '<p>No recent uploads.</p>';
            }

        } catch (error) {
            console.error('Error loading dashboard:', error);
            recentListEl.innerHTML = '<p class="error-message">Could not load recent uploads.</p>';
        }
    }

    loadDashboard();
});