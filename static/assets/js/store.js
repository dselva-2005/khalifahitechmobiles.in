(() => {
    const WHATSAPP_NUMBER = '7094020304';
    const BANNER_INTERVAL_MS = 5000;

    const state = {
        products: [],
        banners: [],
        category: localStorage.getItem('category') || 'Mobile',
        brand: localStorage.getItem('brand') || '',
        sort: localStorage.getItem('sort') || 'new',
        search: '',
        installPrompt: null,
        slideIndex: 0,
        slideTimer: null,
    };

    const elements = {
        splash: document.getElementById('splash'),
        searchField: document.getElementById('searchField'),
        searchClear: document.getElementById('searchClear'),
        searchDropdown: document.getElementById('searchDropdown'),
        locBtn: document.getElementById('locBtn'),
        locMenu: document.getElementById('locMenu'),
        bannerTrack: document.getElementById('bannerTrack'),
        bannerDots: document.getElementById('bannerDots'),
        catMobile: document.getElementById('catMobile'),
        brandMobile: document.getElementById('brandMobile'),
        catDesktop: document.getElementById('catDesktop'),
        brandDesktop: document.getElementById('brandDesktop'),
        catModalBody: document.getElementById('catModalBody'),
        brandModalBody: document.getElementById('brandModalBody'),
        products: document.getElementById('products'),
        installBar: document.getElementById('installBar'),
    };

    function escapeHtml(value) {
        return String(value ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function safeImageUrl(url, fallback) {
        if (!url || typeof url !== 'string') {
            return fallback;
        }
        const trimmed = url.trim();
        if (/^(https?:\/\/|\/)/i.test(trimmed)) {
            return trimmed;
        }
        return fallback;
    }

    async function fetchBanners() {
        try {
            const response = await fetch(`/api/banners.php?t=${Date.now()}`);
            if (!response.ok) {
                return [];
            }
            const payload = await response.json();
            if (payload.status === 'success' && payload.data) {
                return [payload.data.banner1, payload.data.banner2, payload.data.banner3]
                    .filter((url) => typeof url === 'string' && url.trim() !== '');
            }
            return [];
        } catch {
            return [];
        }
    }

    async function fetchProducts() {
        try {
            const response = await fetch(`/api/products.php?t=${Date.now()}`);
            if (!response.ok) {
                return [];
            }
            const data = await response.json();
            return Array.isArray(data) ? data : [];
        } catch {
            return [];
        }
    }

    function updateBannerPosition() {
        const firstSlide = elements.bannerTrack.querySelector('.banner-item');
        const width = firstSlide ? firstSlide.clientWidth : 0;
        elements.bannerTrack.style.transform = `translateX(-${state.slideIndex * width}px)`;
        elements.bannerDots.querySelectorAll('.banner-dot').forEach((dot, idx) => {
            dot.classList.toggle('active', idx === state.slideIndex);
        });
    }

    function startBannerTimer() {
        clearInterval(state.slideTimer);
        if (state.banners.length <= 1) {
            return;
        }
        state.slideTimer = setInterval(() => {
            state.slideIndex = (state.slideIndex + 1) % state.banners.length;
            updateBannerPosition();
        }, BANNER_INTERVAL_MS);
    }

    function renderBanners() {
        if (!state.banners.length) {
            return;
        }

        elements.bannerTrack.innerHTML = state.banners
            .map((url, idx) => {
                const safeSrc = escapeHtml(safeImageUrl(url, '/static/logo.png'));
                const loading = idx === 0 ? 'eager' : 'lazy';
                return `<div class="banner-item"><img src="${safeSrc}" alt="Banner ${idx + 1}" loading="${loading}"></div>`;
            })
            .join('');

        elements.bannerDots.innerHTML = state.banners
            .map((_, idx) => `<div class="banner-dot${idx === 0 ? ' active' : ''}" data-i="${idx}"></div>`)
            .join('');

        elements.bannerDots.querySelectorAll('.banner-dot').forEach((dot) => {
            dot.addEventListener('click', () => {
                state.slideIndex = Number(dot.dataset.i) || 0;
                updateBannerPosition();
                startBannerTimer();
            });
        });

        startBannerTimer();
    }

    function getCategories() {
        return [...new Set(state.products.map((p) => p.category).filter(Boolean))]
            .sort((a, b) => {
                if (a === 'Mobile') return -1;
                if (b === 'Mobile') return 1;
                return a.localeCompare(b);
            });
    }

    function getBrands() {
        const subset = state.category
            ? state.products.filter((p) => p.category === state.category)
            : state.products;
        return [...new Set(subset.map((p) => p.brand).filter(Boolean))].sort();
    }

    function renderCategories() {
        const categories = getCategories();
        elements.catMobile.innerHTML = categories
            .map((cat) => `<div class="filter-chip${cat === state.category ? ' active' : ''}" data-cat="${escapeHtml(cat)}">${escapeHtml(cat)}</div>`)
            .join('');
        elements.catDesktop.innerHTML = categories
            .map((cat) => `<div class="sidebar-option${cat === state.category ? ' active' : ''}" data-cat="${escapeHtml(cat)}">${escapeHtml(cat)}</div>`)
            .join('');
        elements.catModalBody.innerHTML = categories
            .map((cat) => `<div class="modal-item${cat === state.category ? ' active' : ''}" data-cat="${escapeHtml(cat)}">${escapeHtml(cat)}</div>`)
            .join('');
    }

    function renderBrands() {
        const brands = getBrands();
        const mobileAll = `<div class="filter-chip${!state.brand ? ' active' : ''}" data-brd="">All</div>`;
        const desktopAll = `<div class="sidebar-option${!state.brand ? ' active' : ''}" data-brd="">All</div>`;
        const modalAll = `<div class="modal-item${!state.brand ? ' active' : ''}" data-brd="">All</div>`;

        elements.brandMobile.innerHTML = mobileAll + brands
            .map((brd) => `<div class="filter-chip${brd === state.brand ? ' active' : ''}" data-brd="${escapeHtml(brd)}">${escapeHtml(brd)}</div>`)
            .join('');
        elements.brandDesktop.innerHTML = desktopAll + brands
            .map((brd) => `<div class="sidebar-option${brd === state.brand ? ' active' : ''}" data-brd="${escapeHtml(brd)}">${escapeHtml(brd)}</div>`)
            .join('');
        elements.brandModalBody.innerHTML = modalAll + brands
            .map((brd) => `<div class="modal-item${brd === state.brand ? ' active' : ''}" data-brd="${escapeHtml(brd)}">${escapeHtml(brd)}</div>`)
            .join('');
    }

    function getNumericPrice(product) {
        return parseFloat(product.ram1khalifa || product.pricetext || Infinity);
    }

    function getDiscountPercent(product) {
        const isMobile = product.category === 'Mobile' || Boolean(product.ram1);
        const mrp = parseFloat(isMobile ? product.ram1mrp : product.mrptext);
        const price = parseFloat(isMobile ? product.ram1khalifa : product.pricetext);
        if (!Number.isNaN(mrp) && !Number.isNaN(price) && mrp > price && mrp > 0) {
            return Math.round(((mrp - price) / mrp) * 100);
        }
        return 0;
    }

    function filterProducts() {
        let list = state.products;
        if (state.category) {
            list = list.filter((p) => p.category === state.category);
        }
        if (state.brand) {
            list = list.filter((p) => p.brand === state.brand);
        }
        if (state.search) {
            const term = state.search.toLowerCase();
            list = list.filter(
                (p) =>
                    (p.model && p.model.toLowerCase().includes(term)) ||
                    (p.brand && p.brand.toLowerCase().includes(term))
            );
        }
        return list;
    }

    function sortProducts(list) {
        const sorted = [...list];
        switch (state.sort) {
            case 'priceLow':
                sorted.sort((a, b) => getNumericPrice(a) - getNumericPrice(b));
                break;
            case 'priceHigh':
                sorted.sort((a, b) => getNumericPrice(b) - getNumericPrice(a));
                break;
            case 'discount':
                sorted.sort((a, b) => getDiscountPercent(b) - getDiscountPercent(a));
                break;
            case 'new':
                sorted.sort((a, b) => new Date(b.created_at || 0) - new Date(a.created_at || 0));
                break;
            default:
                sorted.sort(
                    (a, b) =>
                        (a.brand || '').localeCompare(b.brand || '') ||
                        (a.model || '').localeCompare(b.model || '')
                );
        }
        return sorted;
    }

    function buildProductCard(product) {
        const isMobile = product.category === 'Mobile' || Boolean(product.ram1);
        const price = parseFloat(isMobile ? product.ram1khalifa : product.pricetext);
        const mrp = parseFloat(isMobile ? product.ram1mrp : product.mrptext);
        const discount = getDiscountPercent(product);
        const productName = `${product.brand || ''} ${product.model || ''}`.trim();
        const color = product.Color || product.color || '';

        let priceHtml = '';
        if (!Number.isNaN(price)) {
            const current = `<span class="price-current">₹${price.toLocaleString('en-IN')}</span>`;
            if (!Number.isNaN(mrp) && mrp > price && mrp > 0) {
                const badge = discount > 0 ? `<span class="price-off">${discount}% off</span>` : '';
                priceHtml = `<div class="card-price"><span class="price-original">₹${mrp.toLocaleString('en-IN')}</span>${current}${badge}</div>`;
            } else {
                priceHtml = `<div class="card-price">${current}</div>`;
            }
        }

        const specText = isMobile && product.ram1
            ? `${product.ram1}${color ? ` • ${color}` : ''}`
            : '';
        const specHtml = specText ? `<div class="card-spec">${escapeHtml(specText)}</div>` : '';
        const photoUrl = escapeHtml(safeImageUrl(product.photo, '/static/logo.png'));

        return `
            <div class="card" data-id="${escapeHtml(product.id)}" data-name="${escapeHtml(productName)}">
                <div class="card-img">
                    ${discount > 0 ? `<div class="card-badge">${discount}% OFF</div>` : ''}
                    <img src="${photoUrl}" alt="${escapeHtml(productName)}" class="card-photo" loading="lazy">
                </div>
                <div class="card-body">
                    <div class="card-name">${escapeHtml(productName)}</div>
                    ${specHtml}
                    ${priceHtml}
                    <button type="button" class="card-btn" data-pid="${escapeHtml(product.id)}">
                        <i class="fab fa-whatsapp"></i>Enquire
                    </button>
                </div>
            </div>
        `;
    }

    function renderProducts() {
        const items = sortProducts(filterProducts());
        elements.products.innerHTML = items.length
            ? items.map(buildProductCard).join('')
            : '<div class="empty"><i class="fas fa-box-open"></i><div class="empty-text">No products found</div></div>';
    }

    function syncSortIndicators() {
        document.querySelectorAll('[data-sort]').forEach((node) => {
            node.classList.toggle('active', node.dataset.sort === state.sort);
        });
    }

    function openModal(name) {
        const modal = document.getElementById(`${name}Modal`);
        if (modal) {
            modal.classList.add('open');
            document.body.style.overflow = 'hidden';
        }
    }

    function closeModal(name) {
        const modal = document.getElementById(`${name}Modal`);
        if (modal) {
            modal.classList.remove('open');
            document.body.style.overflow = '';
        }
    }

    function selectCategory(category) {
        state.category = category;
        state.brand = '';
        localStorage.setItem('category', category);
        localStorage.setItem('brand', '');
        renderCategories();
        renderBrands();
        renderProducts();
        closeModal('category');
    }

    function selectBrand(brand) {
        state.brand = brand;
        localStorage.setItem('brand', brand);
        renderBrands();
        renderProducts();
        closeModal('brand');
    }

    function selectSort(sort) {
        state.sort = sort;
        localStorage.setItem('sort', sort);
        syncSortIndicators();
        renderProducts();
        closeModal('sort');
    }

    function handleSearch() {
        const value = elements.searchField.value.trim();
        state.search = value;
        elements.searchClear.classList.toggle('show', Boolean(value));

        if (value) {
            const matches = filterProducts();
            if (matches.length) {
                elements.searchDropdown.innerHTML = matches
                    .slice(0, 8)
                    .map((p) => {
                        const label = `${p.brand || ''} ${p.model || ''}`.trim();
                        return `<div class="search-option" data-id="${escapeHtml(p.id)}">${escapeHtml(label)}</div>`;
                    })
                    .join('');
            } else {
                elements.searchDropdown.innerHTML = '<div class="search-option">No results</div>';
            }
            elements.searchDropdown.classList.add('show');
        } else {
            elements.searchDropdown.classList.remove('show');
        }

        renderProducts();
    }

    function debounce(fn, delay) {
        let timer;
        return (...args) => {
            clearTimeout(timer);
            timer = setTimeout(() => fn(...args), delay);
        };
    }

    function handleDocumentClick(event) {
        const target = event.target;

        if (!target.closest('.search-box')) {
            elements.searchDropdown.classList.remove('show');
        }

        if (!target.closest('.header-actions')) {
            elements.locMenu.classList.remove('show');
        }

        if (target.classList.contains('modal')) {
            closeModal(target.id.replace('Modal', ''));
        }

        const catNode = target.closest('[data-cat]');
        if (catNode) {
            selectCategory(catNode.dataset.cat);
            return;
        }

        const brandNode = target.closest('[data-brd]');
        if (brandNode) {
            selectBrand(brandNode.dataset.brd);
            return;
        }

        const sortNode = target.closest('[data-sort]');
        if (sortNode) {
            selectSort(sortNode.dataset.sort);
            return;
        }

        const closeNode = target.closest('[data-close]');
        if (closeNode) {
            closeModal(closeNode.dataset.close);
            return;
        }

        const modalNode = target.closest('[data-modal]');
        if (modalNode) {
            openModal(modalNode.dataset.modal);
            return;
        }

        const searchOption = target.closest('.search-option');
        if (searchOption && searchOption.dataset.id) {
            window.location.href = `/product?id=${encodeURIComponent(searchOption.dataset.id)}`;
            return;
        }

        const enquireBtn = target.closest('.card-btn');
        if (enquireBtn) {
            event.stopPropagation();
            const card = enquireBtn.closest('.card');
            const name = card ? card.dataset.name : 'this product';
            const message = encodeURIComponent(`Salaam, I'm interested in ${name}. Is it available?`);
            window.open(`https://wa.me/${WHATSAPP_NUMBER}?text=${message}`, '_blank', 'noopener,noreferrer');
            return;
        }

        const card = target.closest('.card');
        if (card && card.dataset.id) {
            window.location.href = `/product?id=${encodeURIComponent(card.dataset.id)}`;
        }
    }

    async function init() {
        setTimeout(() => elements.splash.classList.add('hide'), 2000);

        const [banners, products] = await Promise.all([fetchBanners(), fetchProducts()]);
        state.banners = banners;
        state.products = products;

        renderBanners();
        renderCategories();
        renderBrands();
        syncSortIndicators();
        renderProducts();

        elements.searchField.addEventListener('input', debounce(handleSearch, 300));
        elements.searchClear.addEventListener('click', () => {
            elements.searchField.value = '';
            state.search = '';
            elements.searchClear.classList.remove('show');
            elements.searchDropdown.classList.remove('show');
            renderProducts();
        });

        elements.locBtn.addEventListener('click', (event) => {
            event.stopPropagation();
            elements.locMenu.classList.toggle('show');
        });

        window.addEventListener('resize', updateBannerPosition);
        document.addEventListener('click', handleDocumentClick);

        window.addEventListener('beforeinstallprompt', (event) => {
            event.preventDefault();
            state.installPrompt = event;
            if (!window.matchMedia('(display-mode: standalone)').matches && elements.installBar) {
                elements.installBar.classList.add('show');
            }
        });

        elements.installBar.addEventListener('click', async () => {
            if (!state.installPrompt) {
                return;
            }
            elements.installBar.classList.remove('show');
            state.installPrompt.prompt();
            await state.installPrompt.userChoice;
            state.installPrompt = null;
        });

    }

    document.addEventListener('DOMContentLoaded', init);
})();
