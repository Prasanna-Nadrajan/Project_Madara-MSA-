document.addEventListener('DOMContentLoaded', () => {
    const uploadForm = document.getElementById('upload-form');
    const uploadButton = document.getElementById('upload-button');
    const errorMessage = document.getElementById('error-message');
    const successMessage = document.getElementById('success-message');

    if (!uploadForm) return;

    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        errorMessage.textContent = '';
        successMessage.textContent = '';
        uploadButton.disabled = true;
        uploadButton.textContent = 'Uploading...';

        const formData = new FormData(uploadForm);
        
        try {
            const response = await fetch('/api/songs', {
                method: 'POST',
                body: formData,
                // No 'Content-Type' header, browser sets it for multipart/form-data
            });

            if (response.ok) {
                successMessage.textContent = 'Upload successful! Redirecting to songs...';
                // Redirect to songs page so they can play it
                setTimeout(() => {
                    window.location.href = '/songs.html';
                }, 2000);
            } else {
                const errorData = await response.json();
                errorMessage.textContent = errorData.error || 'Upload failed.';
                uploadButton.disabled = false;
                uploadButton.textContent = 'Upload';
            }
        } catch (error) {
            errorMessage.textContent = 'An error occurred. Please try again.';
            uploadButton.disabled = false;
            uploadButton.textContent = 'Upload';
        }
    });
});