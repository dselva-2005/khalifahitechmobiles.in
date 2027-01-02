document.addEventListener("DOMContentLoaded", () => {
    const API_URL = "/api/banners.php";

    function setStatus(element, message, type) {
        element.textContent = message;
        element.className = `banner-status ${type}`;
    }

    function updateImage(bannerId, url) {
        const image = document.getElementById(`${bannerId}-img`);

        if (!image) return;

        image.classList.remove("placeholder");

        if (url) {
            image.src = url;
            image.alt = `${bannerId} preview`;
        } else {
            image.removeAttribute("src");
            image.alt = "No banner image available";
            image.classList.add("placeholder");
        }
    }

    async function fetchBanners() {
        try {
            const response = await fetch(`${API_URL}?t=${Date.now()}`, {
                credentials: "same-origin",
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            const result = await response.json();

            if (result.status !== "success" || !result.data) {
                throw new Error(result.message || "Could not load banners.");
            }

            for (const bannerId of ["banner1", "banner2", "banner3"]) {
                updateImage(bannerId, result.data[bannerId]);
            }
        } catch (error) {
            document.querySelectorAll(".banner-status").forEach((element) => {
                setStatus(element, `Could not load banners: ${error.message}`, "error");
            });
        }
    }

    document.querySelectorAll(".upload-form").forEach((form) => {
        form.addEventListener("submit", async (event) => {
            event.preventDefault();

            const bannerId = form.dataset.bannerId;
            const fileInput = form.querySelector('input[type="file"]');
            const button = form.querySelector('button[type="submit"]');
            const status = form.querySelector(".banner-status");

            if (!fileInput.files.length) {
                setStatus(status, "Please select an image.", "error");
                return;
            }

            const formData = new FormData();
            formData.append("bannerImage", fileInput.files[0]);
            formData.append("banner_id", bannerId);

            const csrfToken = form.querySelector(
                '[name="csrfmiddlewaretoken"]'
            ).value;

            button.disabled = true;
            button.textContent = "Uploading...";
            setStatus(status, "Uploading banner...", "info");

            try {
                const response = await fetch(API_URL, {
                    method: "POST",
                    body: formData,
                    credentials: "same-origin",
                    headers: {
                        "X-CSRFToken": csrfToken,
                    },
                });

                const result = await response.json().catch(() => ({}));

                if (!response.ok || result.status !== "success") {
                    throw new Error(result.message || "Upload failed.");
                }

                updateImage(bannerId, result.new_url);
                setStatus(status, "Banner updated successfully.", "success");
                form.reset();
            } catch (error) {
                setStatus(status, `Error: ${error.message}`, "error");
            } finally {
                button.disabled = false;
                button.textContent = "Replace Image";
            }
        });
    });

    fetchBanners();
});
