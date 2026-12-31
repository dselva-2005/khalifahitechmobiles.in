document.addEventListener('DOMContentLoaded', () => {
    const loginContainer = document.getElementById('login-container');
    const dashboardContainer = document.getElementById('dashboard-container');
    const loginForm = document.getElementById('login-form');
    const loginSubmit = document.getElementById('login-submit');
    const loginError = document.getElementById('login-error');
    const adminEmail = document.getElementById('admin-email');
    const sidebar = document.getElementById('sidebar');
    const sidebarNav = sidebar.querySelector('nav ul');
    const navLinks = sidebar.querySelectorAll('nav ul li a');
    const contentIframe = document.getElementById('content-iframe');
    const menuToggle = document.getElementById('menu-toggle');
    const overlay = document.getElementById('overlay');
    const logoutButton = document.getElementById('logout-button');
    const installButton = document.getElementById('install-button');

    let deferredPrompt = null;

    function getCacheBustedUrl(baseUrl) {
        if (!baseUrl || baseUrl === 'about:blank') {
            return 'about:blank';
        }
        return `${baseUrl}?v=${Date.now()}`;
    }

    function closeMobileMenu() {
        sidebar.classList.remove('active');
        menuToggle.setAttribute('aria-expanded', 'false');
        overlay.style.display = 'none';
    }

    function setActiveLink(clickedLink) {
        navLinks.forEach((link) => link.classList.remove('active'));
        if (clickedLink) {
            clickedLink.classList.add('active');
        }
        if (window.innerWidth <= 768 && sidebar.classList.contains('active')) {
            closeMobileMenu();
        }
    }

    function showLogin(message = '') {
        loginContainer.hidden = false;
        dashboardContainer.hidden = true;
        closeMobileMenu();
        contentIframe.src = 'about:blank';
        adminEmail.textContent = '';

        if (message) {
            loginError.textContent = message;
            loginError.hidden = false;
        } else {
            loginError.textContent = '';
            loginError.hidden = true;
        }
    }

    function showDashboard(user) {
        loginContainer.hidden = true;
        dashboardContainer.hidden = false;
        adminEmail.textContent = user && user.email ? user.email : '';

        const firstLink = navLinks[0];
        if (firstLink && firstLink.dataset.target) {
            contentIframe.src = getCacheBustedUrl(firstLink.dataset.target);
            setActiveLink(firstLink);
        } else {
            contentIframe.src = 'about:blank';
        }
    }

    async function checkSession() {
        try {
            const response = await fetch(`/api/auth/session.php?t=${Date.now()}`, {
                credentials: 'same-origin',
            });
            if (!response.ok) {
                showLogin();
                return;
            }
            const data = await response.json();
            if (data.authenticated) {
                showDashboard(data.user);
            } else {
                showLogin();
            }
        } catch {
            showLogin();
        }
    }

    loginForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        loginError.hidden = true;
        loginSubmit.disabled = true;

        try {
            const response = await fetch('/api/auth/login.php', {
                method: 'POST',
                body: new FormData(loginForm),
                credentials: 'same-origin',
            });

            const data = await response.json().catch(() => ({}));
            if (response.ok && data.success) {
                loginForm.reset();
                showDashboard(data.user);
            } else {
                loginError.textContent = data.message || 'Invalid email or password.';
                loginError.hidden = false;
            }
        } catch {
            loginError.textContent = 'Unable to reach login service. Please try again.';
            loginError.hidden = false;
        } finally {
            loginSubmit.disabled = false;
        }
    });

    logoutButton.addEventListener('click', async () => {
        if (!confirm('Are you sure you want to logout?')) {
            return;
        }
        try {
            await fetch('/api/auth/logout.php', {
                method: 'POST',
                credentials: 'same-origin',
            });
        } finally {
            showLogin();
        }
    });

    sidebarNav.addEventListener('click', (event) => {
        const link = event.target.closest('a');
        if (!link || !link.dataset.target || !sidebarNav.contains(link)) {
            return;
        }

        event.preventDefault();
        const targetBaseUrl = link.dataset.target;
        const currentSrc = contentIframe.getAttribute('src') || '';
        const currentBaseUrl = currentSrc.split('?')[0];

        if (currentBaseUrl !== targetBaseUrl) {
            contentIframe.src = getCacheBustedUrl(targetBaseUrl);
        }
        setActiveLink(link);
    });

    menuToggle.addEventListener('click', () => {
        const isActive = sidebar.classList.toggle('active');
        menuToggle.setAttribute('aria-expanded', String(isActive));
        overlay.style.display = isActive ? 'block' : 'none';
    });

    overlay.addEventListener('click', closeMobileMenu);

    window.addEventListener('resize', () => {
        if (window.innerWidth > 768 && sidebar.classList.contains('active')) {
            closeMobileMenu();
        }
    });

    window.addEventListener('message', (event) => {
        if (event.origin === window.location.origin && event.data === 'khm-admin-unauthorized') {
            showLogin('Your session has expired. Please log in again.');
        }
    });

    window.addEventListener('beforeinstallprompt', (event) => {
        event.preventDefault();
        deferredPrompt = event;
        const isStandalone =
            window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone;
        if (!isStandalone) {
            installButton.style.display = 'block';
        }
    });

    installButton.addEventListener('click', async () => {
        if (!deferredPrompt) {
            return;
        }
        installButton.style.display = 'none';
        deferredPrompt.prompt();
        await deferredPrompt.userChoice;
        deferredPrompt = null;
    });

    window.addEventListener('appinstalled', () => {
        installButton.style.display = 'none';
        deferredPrompt = null;
    });

    checkSession();
});
