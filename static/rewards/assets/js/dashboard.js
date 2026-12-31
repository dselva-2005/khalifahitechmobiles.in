document.addEventListener('DOMContentLoaded', () => {
    const qrContainer = document.getElementById('qr-code-container');
    if (qrContainer && qrContainer.dataset.mobile && typeof QRCode !== 'undefined') {
        new QRCode(qrContainer, {
            text: qrContainer.dataset.mobile,
            width: 140,
            height: 140,
            colorDark: '#000000',
            colorLight: '#ffffff',
            correctLevel: QRCode.CorrectLevel.H,
        });
    }

    const pointsEl = document.getElementById('points-value');
    if (pointsEl) {
        const total = parseInt(pointsEl.dataset.target || '0', 10);
        pointsEl.textContent = Number.isNaN(total) ? '0' : total.toLocaleString('en-IN');
    }

    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add('in');
            }
        });
    }, { threshold: 0.2 });

    document.querySelectorAll('.branch-item').forEach((item) => observer.observe(item));

    const modal = document.getElementById('coupon-modal');
    const modalTitle = document.getElementById('modal-coupon-title');
    const modalDate = document.getElementById('modal-coupon-date');
    const modalQr = document.getElementById('modal-coupon-qr');
    const closeBtn = document.getElementById('modal-close-btn');

    document.querySelectorAll('.coupon-card').forEach((card) => {
        card.addEventListener('click', () => {
            modalTitle.textContent = card.dataset.title || '';
            const rawDate = card.dataset.expiry || '';
            if (rawDate) {
                modalDate.textContent = new Date(rawDate).toLocaleDateString('en-GB', {
                    day: 'numeric',
                    month: 'short',
                    year: 'numeric',
                });
            }
            modalQr.innerHTML = '';
            if (typeof QRCode !== 'undefined') {
                new QRCode(modalQr, {
                    text: card.dataset.qr || '',
                    width: 200,
                    height: 200,
                });
            }
            modal.hidden = false;
        });
    });

    const closeModal = () => {
        modal.hidden = true;
    };

    closeBtn.addEventListener('click', closeModal);
    modal.addEventListener('click', (event) => {
        if (event.target === modal) {
            closeModal();
        }
    });

    const logoutLink = document.getElementById('logout-link');
    if (logoutLink) {
        logoutLink.addEventListener('click', (event) => {
            if (!confirm('Log out?')) {
                event.preventDefault();
            }
        });
    }
});
