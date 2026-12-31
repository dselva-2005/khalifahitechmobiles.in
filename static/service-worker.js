self.addEventListener("push", event => {
    console.log("[Push SW] Push event received");

    if (!event.data) {
        console.warn("[Push SW] No payload received");
        return;
    }

    let payload;

    try {
        payload = event.data.json();
    } catch {
        payload = {
            title: "Khalifa Hi-Tech Mobiles",
            body: event.data.text(),
        };
    }

    console.log("[Push SW] Payload:", payload);

    const title = payload.title || "Khalifa Hi-Tech Mobiles";

    const options = {
        body: payload.body || "",
        icon: payload.icon || "/static/logo.png",
        badge: "/static/logo.png",
        data: {
            url: payload.url || "/",
        },
    };

    event.waitUntil(
        self.registration.showNotification(title, options)
            .then(() => console.log("[Push SW] Notification displayed"))
            .catch(error => console.error("[Push SW] Display failed:", error))
    );
});

self.addEventListener("notificationclick", event => {
    event.notification.close();

    const targetUrl = new URL(
        event.notification.data?.url || "/",
        self.location.origin
    );

    if (targetUrl.origin !== self.location.origin) return;

    event.waitUntil(
        clients.matchAll({
            type: "window",
            includeUncontrolled: true,
        }).then(windowClients => {
            for (const client of windowClients) {
                if (client.url === targetUrl.href && "focus" in client) {
                    return client.focus();
                }
            }

            return clients.openWindow(targetUrl.href);
        })
    );
});
