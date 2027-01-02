
(() => {
    const originalFetch = window.fetch.bind(window);

    function getCookie(name) {
        const prefix = `${name}=`;

        return document.cookie
            .split(";")
            .map(cookie => cookie.trim())
            .find(cookie => cookie.startsWith(prefix))
            ?.slice(prefix.length) || "";
    }

    window.fetch = (resource, options = {}) => {
        const requestUrl = new URL(
            typeof resource === "string" ? resource : resource.url,
            window.location.href
        );

        const method = (
            options.method ||
            (resource instanceof Request ? resource.method : "GET")
        ).toUpperCase();

        const unsafeMethods = ["POST", "PUT", "PATCH", "DELETE"];

        if (
            requestUrl.origin === window.location.origin &&
            unsafeMethods.includes(method)
        ) {
            const headers = new Headers(
                options.headers ||
                (resource instanceof Request ? resource.headers : undefined)
            );

            const csrfToken =
                document.querySelector(
                    '#csrf-token-form [name="csrfmiddlewaretoken"]'
                )?.value || getCookie("csrftoken");

            if (csrfToken) {
                headers.set("X-CSRFToken", csrfToken);
            }

            options = {
                ...options,
                headers,
            };
        }

        return originalFetch(resource, options);
    };
})();
