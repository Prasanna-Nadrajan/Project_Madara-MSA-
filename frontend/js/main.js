(function () {
    // --- Auth Check ---
    // On all pages *except* login/register, check for a valid session.
    // If invalid, redirect to login.
    const onAuthPage = window.location.pathname.endsWith('/login.html') ||
                       window.location.pathname.endsWith('/register.html') ||
                       window.location.pathname === '/';

    if (!onAuthPage) {
        fetch('/api/auth/session')
            .then(response => {
                if (!response.ok) {
                    // Not logged in, redirect
                    window.location.href = '/login.html';
                    return Promise.reject('Not authenticated');
                }
                return response.json();
            })
            .then(user => {
                // User is authenticated, populate user info
                console.log('User authenticated:', user);
                const userEmailEl = document.getElementById('user-email');
                if (userEmailEl) {
                    userEmailEl.textContent = user.email;
                }
            })
            .catch(error => {
                if (error !== 'Not authenticated') {
                    console.error('Error checking auth:', error);
                }
            });
    }

    // --- Logout ---
    // Add click handler to all logout buttons
    const logoutButton = document.getElementById('logout-btn');
    if (logoutButton) {
        logoutButton.addEventListener('click', async () => {
            try {
                const response = await fetch('/api/auth/logout', { method: 'POST' });
                if (response.ok) {
                    window.location.href = '/login.html';
                } else {
                    console.error('Logout failed');
                }
            } catch (error) {
                console.error('Error during logout:', error);
            }
        });
    }

})();