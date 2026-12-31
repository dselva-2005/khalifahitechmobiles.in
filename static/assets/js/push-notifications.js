(() => {
    const CONFIG_URL = "/api/notifications/config/";
    const SUBSCRIBE_URL = "/api/notifications/subscribe/";
    const WORKER_URL = "/service-worker.js";
    const DISMISS_KEY = "pushPromptDismissed";

    const elements = {
        prompt: document.getElementById("pushPrompt"),
        enable: document.getElementById("enablePushButton"),
        later: document.getElementById("laterPushButton"),
        close: document.getElementById("pushPromptClose"),
        status: document.getElementById("pushPromptStatus"),
    };

    let registration = null;
    let publicKey = null;

    function supported() {
        return (
            "serviceWorker" in navigator &&
            "PushManager" in window &&
            "Notification" in window
        );
    }

    function showPrompt(message = "") {
        if (sessionStorage.getItem(DISMISS_KEY)) {
            return;
        }

        elements.prompt.hidden = false;
        elements.status.textContent = message;
    }

    function hidePrompt() {
        elements.prompt.hidden = true;
    }

    function dismissPrompt() {
        sessionStorage.setItem(DISMISS_KEY, "true");
        hidePrompt();
    }

    function getCookie(name) {
        const cookies = document.cookie.split(";");

        for (const cookie of cookies) {
            const [key, ...value] = cookie.trim().split("=");

            if (key === name) {
                return decodeURIComponent(value.join("="));
            }
        }

        return null;
    }

    function urlBase64ToUint8Array(base64String) {
        const padding = "=".repeat(
            (4 - base64String.length % 4) % 4
        );

        const base64 = (base64String + padding)
            .replace(/-/g, "+")
            .replace(/_/g, "/");

        const rawData = window.atob(base64);

        return Uint8Array.from(
            rawData,
            character => character.charCodeAt(0)
        );
    }

    async function parseResponse(response) {
        const contentType = response.headers.get("content-type") || "";

        if (!contentType.includes("application/json")) {
            const responseText = await response.text();

            throw new Error(
                `Server returned a non-JSON response (HTTP ${response.status}).`
            );
        }

        return response.json();
    }

    async function saveSubscription(subscription) {
        const csrfToken = getCookie("csrftoken");

        if (!csrfToken) {
            throw new Error("CSRF token not found. Refresh the page and try again.");
        }

        const response = await fetch(SUBSCRIBE_URL, {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken,
            },
            body: JSON.stringify({
                subscription: subscription.toJSON(),
            }),
        });

        const result = await parseResponse(response);

        if (!response.ok || !result.success) {
            throw new Error(
                result.error || "Unable to save notification subscription."
            );
        }

        return result;
    }

    async function loadConfiguration() {
        const response = await fetch(CONFIG_URL, {
            credentials: "same-origin",
        });

        const result = await parseResponse(response);

        if (!response.ok || !result.success || !result.public_key) {
            throw new Error(
                result.error || "Push notifications are unavailable."
            );
        }

        publicKey = result.public_key;
    }

    async function initialize() {
        if (!supported()) {
            return;
        }

        if (Notification.permission === "denied") {
            return;
        }

        try {
            registration = await navigator.serviceWorker.register(
                WORKER_URL
            );

            await loadConfiguration();

            const existingSubscription =
                await registration.pushManager.getSubscription();

            if (existingSubscription) {
                await saveSubscription(existingSubscription);

                hidePrompt();
                return;
            }

            if (Notification.permission === "granted") {
                showPrompt(
                    "Click Enable to finish setting up notifications."
                );
                return;
            }

            showPrompt();

        } catch (error) {
            console.error("Push initialization failed:", error);
            showPrompt("Notifications are temporarily unavailable.");
        }
    }

    async function enableNotifications() {
        elements.enable.disabled = true;
        elements.status.textContent = "Setting up notifications...";

        try {
            if (!registration || !publicKey) {
                throw new Error("Notification service is not ready.");
            }

            if (Notification.permission === "default") {
                const permissionPromise =
                    Notification.requestPermission();

                const permission = await permissionPromise;

                if (permission !== "granted") {
                    throw new Error(
                        "Notification permission was not granted."
                    );
                }
            }

            if (Notification.permission !== "granted") {
                throw new Error(
                    "Notifications are blocked by your browser."
                );
            }

            let subscription =
                await registration.pushManager.getSubscription();

            if (!subscription) {
                subscription =
                    await registration.pushManager.subscribe({
                        userVisibleOnly: true,
                        applicationServerKey:
                            urlBase64ToUint8Array(publicKey),
                    });
            }

            await saveSubscription(subscription);

            elements.status.textContent =
                "Notifications enabled successfully!";

            sessionStorage.setItem(DISMISS_KEY, "true");

            setTimeout(hidePrompt, 1200);

        } catch (error) {
            console.error("Push subscription failed:", error);
            elements.status.textContent = error.message;

        } finally {
            elements.enable.disabled = false;
        }
    }

    elements.enable.addEventListener(
        "click",
        enableNotifications
    );

    elements.later.addEventListener(
        "click",
        dismissPrompt
    );

    elements.close.addEventListener(
        "click",
        dismissPrompt
    );

    initialize();
})();
