
document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("login-form");
    const submitButton = document.getElementById("login-submit");
    const errorElement = document.getElementById("login-error");

    const params = new URLSearchParams(window.location.search);
    const requestedNext = params.get("next");

    // Only allow redirects within the Django Admin namespace.
    const redirectUrl =
        requestedNext &&
        requestedNext.startsWith("/admin/") &&
        !requestedNext.startsWith("//")
            ? requestedNext
            : "/admin/";

    function showError(message) {
        errorElement.textContent = message;
        errorElement.hidden = false;
    }

    function redirectToAdmin() {
        window.location.replace(redirectUrl);
    }

    async function checkSession() {
        try {
            const response = await fetch("/api/auth/session.php", {
                credentials: "same-origin",
                cache: "no-store",
            });

            if (!response.ok) {
                return;
            }

            const data = await response.json();

            if (data.authenticated && data.admin_access) {
                redirectToAdmin();
            } else if (data.authenticated) {
                showError(
                    "Your account is authenticated but is not authorized for Django Admin."
                );
            }
        } catch {
            showError("Unable to verify your session. Please try again.");
        }
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        errorElement.hidden = true;
        submitButton.disabled = true;

        try {
            const response = await fetch("/api/auth/login.php", {
                method: "POST",
                body: new FormData(form),
                credentials: "same-origin",
            });

            const data = await response.json().catch(() => ({}));

            if (response.ok && data.success && data.admin_access) {
                form.reset();
                redirectToAdmin();
                return;
            }

            showError(
                data.message ||
                "Your account does not have permission to access Django Admin."
            );
        } catch {
            showError("Unable to reach the login service. Please try again.");
        } finally {
            submitButton.disabled = false;
        }
    });

    checkSession();
});

