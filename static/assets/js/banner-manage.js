document.addEventListener('DOMContentLoaded', () => {
    const API_URL = '/api/banners.php';
    const COMPRESSION_OPTIONS = {
        maxSizeMB: 0.19,
        maxWidthOrHeight: 1920,
        useWebWorker: true,
    };

    function notifyUnauthorized() {
        if (window.parent && window.parent !== window) {
            window.parent.postMessage('khm-admin-unauthorized', window.location.origin);
        }
    }

    function setStatus(element, message, type) {
        element.textContent = message;
        element.className = `banner-status ${type}`;
    }

    function updateImage(bannerId, url) {
        const img = document.getElementById(`${bannerId}-img`);
        if (!img) return;

        if (url) {
            img.src = url;
            img.alt = `${bannerId} preview`;
            img.classList.remove('placeholder');
        } else {
            img.src = '';
            img.alt = 'No image set';
            img.classList.add('placeholder');
        }
    }

    async function fetchBanners() {
        try {
            const response = await fetch(`${API_URL}?t=${Date.now()}`, {
                credentials: 'same-origin',
            });

            if (!response.ok) {
                throw new Error(`HTTP error ${response.status}`);
            }

            const result = await response.json();
            if (result.status === 'success' && result.data) {
                updateImage('banner1', result.data.banner1);
                updateImage('banner2', result.data.banner2);
                updateImage('banner3', result.data.banner3);
            } else {
                alert(`Could not load banner data: ${result.message || 'Unknown error.'}`);
            }
        } catch {
            alert('A network error occurred while fetching banners.');
        }
    }

    document.querySelectorAll('.upload-form').forEach((form) => {
        form.addEventListener('submit', async (event) => {
            event.preventDefault();

            const bannerId = form.dataset.bannerId;
            const fileInput = form.querySelector('input[type="file"]');
            const button = form.querySelector('button');
            const statusEl = document.querySelector(`#card-${bannerId} .banner-status`);

            if (!fileInput.files || fileInput.files.length === 0) {
                setStatus(statusEl, 'Please select an image file.', 'error');
                return;
            }

            const originalFile = fileInput.files[0];
            button.disabled = true;
            button.textContent = 'Processing...';
            setStatus(statusEl, 'Optimizing image...', 'info');

            try {
                const compressedBlob = await imageCompression(originalFile, COMPRESSION_OPTIONS);
                setStatus(statusEl, 'Uploading image...', 'info');

                const formData = new FormData();
                formData.append('bannerImage', compressedBlob, originalFile.name);
                formData.append('banner_id', bannerId);

                const response = await fetch(API_URL, {
                    method: 'POST',
                    body: formData,
                    credentials: 'same-origin',
                });

                if (response.status === 401) {
                    notifyUnauthorized();
                    return;
                }

                const result = await response.json().catch(() => ({}));
                if (response.ok && result.status === 'success') {
                    setStatus(statusEl, 'Banner updated successfully.', 'success');
                    updateImage(bannerId, result.new_url);
                } else {
                    throw new Error(result.message || 'Upload failed.');
                }
            } catch (error) {
                setStatus(statusEl, `Error: ${error.message}`, 'error');
            } finally {
                button.disabled = false;
                button.textContent = 'Replace Image';
                form.reset();
            }
        });
    });

    fetchBanners();
});
