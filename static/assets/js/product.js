(() => {
    const WHATSAPP_NUMBER = '7094020304';
    const AUTO_SLIDE_DELAY_MS = 4000;
    const params = new URLSearchParams(window.location.search);
    const productId = params.get('id');

    const elements = {
        loader: document.getElementById('loader'),
        productWrap: document.getElementById('productWrap'),
        prodName: document.getElementById('prodName'),
        mainImg: document.getElementById('mainImg'),
        thumbs: document.getElementById('thumbs'),
        gallery: document.getElementById('gallery'),
        prevBtn: document.getElementById('prevBtn'),
        nextBtn: document.getElementById('nextBtn'),
        variantsSec: document.getElementById('variantsSec'),
        variants: document.getElementById('variants'),
        price: document.getElementById('price'),
        offerBox: document.getElementById('offerBox'),
        emiSec: document.getElementById('emiSec'),
        emiTableBody: document.querySelector('#emiTable tbody'),
        emiTerms: document.getElementById('emiTerms'),
        specsSec: document.getElementById('specsSec'),
        specs: document.getElementById('specs'),
        descSec: document.getElementById('descSec'),
        descList: document.getElementById('descList'),
        enquireBtn: document.getElementById('enquireBtn'),
        relatedSec: document.getElementById('relatedSec'),
        relatedGrid: document.getElementById('relatedGrid'),
        locBtn: document.getElementById('locBtn'),
        locMenu: document.getElementById('locMenu'),
        imgModal: document.getElementById('imgModal'),
        modalImg: document.getElementById('modalImg'),
        imgClose: document.getElementById('imgClose'),
    };

    let currentProduct = null;
    let selectedVariant = null;
    let images = [];
    let currentImageIndex = 0;
    let autoSlideTimer = null;
    let isAutoPaused = false;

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

    function showWrapMessage(message) {
        elements.productWrap.innerHTML = `<p class="status-message">${escapeHtml(message)}</p>`;
        elements.productWrap.style.display = 'block';
    }

    async function fetchProduct(id) {
        try {
            const response = await fetch(`/api/products.php?id=${encodeURIComponent(id)}&t=${Date.now()}`);
            if (!response.ok) {
                throw new Error('Request failed');
            }
            const data = await response.json();
            if (Array.isArray(data) && data.length > 0) {
                return data[0];
            }
            throw new Error('Product not found');
        } catch {
            showWrapMessage('Could not load product. Please try again.');
            return null;
        } finally {
            elements.loader.classList.add('hide');
        }
    }

    async function fetchRelated(brand, excludeId) {
        if (!brand) {
            return [];
        }
        try {
            const url = `/api/related-products.php?brand=${encodeURIComponent(brand)}&exclude_id=${encodeURIComponent(excludeId)}&t=${Date.now()}`;
            const response = await fetch(url);
            if (!response.ok) {
                return [];
            }
            const data = await response.json();
            return Array.isArray(data) ? data : [];
        } catch {
            return [];
        }
    }

    function setActiveVariant(variantId) {
        elements.variants.querySelectorAll('.variant').forEach((node) => {
            node.classList.toggle('active', node.dataset.id === variantId);
        });
    }

    function renderPrice(mrp, price) {
        const mrpNum = parseFloat(mrp);
        const priceNum = parseFloat(price);

        if (Number.isNaN(priceNum)) {
            elements.price.textContent = 'Price not available';
            return;
        }

        const currentFormatted = `₹${priceNum.toLocaleString('en-IN')}`;
        if (!Number.isNaN(mrpNum) && mrpNum > priceNum) {
            elements.price.innerHTML = `<span class="price-old">₹${mrpNum.toLocaleString('en-IN')}</span>${currentFormatted}`;
        } else {
            elements.price.textContent = currentFormatted;
        }
    }

    function createVariantButton(label, mrp, price, id) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'variant';
        button.textContent = label;
        button.dataset.id = id;
        button.dataset.mrp = mrp || '';
        button.dataset.pr = price || '';

        button.addEventListener('click', () => {
            if (selectedVariant !== id) {
                selectedVariant = id;
                setActiveVariant(id);
                renderPrice(button.dataset.mrp, button.dataset.pr);
            }
        });

        elements.variants.appendChild(button);
    }

    function stopAutoSlide() {
        if (autoSlideTimer) {
            clearInterval(autoSlideTimer);
            autoSlideTimer = null;
        }
    }

    function updateImage() {
        if (!images.length) {
            return;
        }
        elements.mainImg.style.opacity = '0';
        setTimeout(() => {
            elements.mainImg.src = images[currentImageIndex];
            elements.mainImg.style.opacity = '1';
            elements.thumbs.querySelectorAll('.thumb').forEach((thumb, idx) => {
                thumb.classList.toggle('active', idx === currentImageIndex);
            });
        }, 250);
    }

    function nextImage() {
        if (!images.length) return;
        currentImageIndex = (currentImageIndex + 1) % images.length;
        updateImage();
    }

    function prevImage() {
        if (!images.length) return;
        currentImageIndex = (currentImageIndex - 1 + images.length) % images.length;
        updateImage();
    }

    function startAutoSlide() {
        if (images.length <= 1 || isAutoPaused || autoSlideTimer) {
            return;
        }
        autoSlideTimer = setInterval(nextImage, AUTO_SLIDE_DELAY_MS);
    }

    function setupGallery(product) {
        stopAutoSlide();
        images = [product.photo, product.photo2, product.photo3, product.photo4, product.photo5]
            .filter(Boolean)
            .map((url) => safeImageUrl(url, '/static/logo.png'));
        currentImageIndex = 0;

        elements.mainImg.src = images[0] || '/static/logo.png';
        elements.mainImg.alt = `${product.brand || ''} ${product.model || ''}`.trim();
        elements.thumbs.innerHTML = '';

        if (images.length > 1) {
            images.forEach((url, idx) => {
                const thumb = document.createElement('img');
                thumb.src = url;
                thumb.alt = `Product view ${idx + 1}`;
                thumb.className = `thumb${idx === 0 ? ' active' : ''}`;
                thumb.addEventListener('click', () => {
                    stopAutoSlide();
                    isAutoPaused = true;
                    currentImageIndex = idx;
                    updateImage();
                    setTimeout(() => {
                        isAutoPaused = false;
                        startAutoSlide();
                    }, 3000);
                });
                elements.thumbs.appendChild(thumb);
            });
            startAutoSlide();
        }
    }

    function renderOffers(product) {
        let html = '';

        if (product.instant || product.instantterms) {
            html += '<div class="offer-box"><div class="offer-title">Instant Discount</div>';
            if (product.instant) {
                html += `<div class="offer-text">${escapeHtml(product.instant)}</div>`;
            }
            if (product.instantterms) {
                html += `<div class="offer-terms">* ${escapeHtml(product.instantterms)}</div>`;
            }
            html += '</div>';
        }

        if (product.cashback || product.cashbackterms) {
            html += '<div class="offer-box"><div class="offer-title">Cashback Offer</div>';
            if (product.cashback) {
                html += `<div class="offer-text">${escapeHtml(product.cashback)}</div>`;
            }
            if (product.cashbackterms) {
                html += `<div class="offer-terms">* ${escapeHtml(product.cashbackterms)}</div>`;
            }
            html += '</div>';
        }

        if (html) {
            elements.offerBox.innerHTML = html;
            elements.offerBox.hidden = false;
        } else {
            elements.offerBox.hidden = true;
        }
    }

    function renderEmi(product) {
        elements.emiTableBody.innerHTML = '';
        elements.emiTerms.innerHTML = '';
        elements.emiSec.hidden = true;

        if (product.emi !== 'yes') {
            return;
        }

        const tenures = [3, 6, 9, 12, 18, 24];
        let hasRows = false;

        tenures.forEach((months) => {
            const amount = parseFloat(product[`${months}memi`]);
            const interest = parseFloat(product[`${months}mi`]);
            if (!Number.isNaN(amount) && amount > 0) {
                const interestText = !Number.isNaN(interest) && interest > 0
                    ? `${interest}%`
                    : (product[`${months}mi`] ? String(product[`${months}mi`]) : 'No Cost');

                const row = document.createElement('tr');
                row.innerHTML = `<td>${months} Months</td><td>${escapeHtml(interestText)}</td><td>₹${amount.toLocaleString('en-IN')}/mo</td>`;
                elements.emiTableBody.appendChild(row);
                hasRows = true;
            }
        });

        if (hasRows) {
            elements.emiSec.hidden = false;
        }

        if (product.emiterms) {
            elements.emiTerms.innerHTML = `<div class="emi-terms">* ${escapeHtml(product.emiterms)}</div>`;
            elements.emiSec.hidden = false;
        }
    }

    function renderSpecs(product) {
        const fields = {
            Color: product.Color || product.color,
            Processor: product.processor,
            'Rear Camera': product.rearcamera,
            'Front Camera': product.frontcamera,
            Display: product.display,
            Battery: product.battery,
        };

        let html = '';
        Object.entries(fields).forEach(([label, value]) => {
            if (typeof value === 'string' && value.trim() !== '') {
                html += `<div class="spec"><div class="spec-label">${escapeHtml(label)}</div><div class="spec-value">${escapeHtml(value)}</div></div>`;
            }
        });

        if (html) {
            elements.specs.innerHTML = html;
            elements.specsSec.hidden = false;
        } else {
            elements.specsSec.hidden = true;
        }
    }

    function renderDescription(product) {
        if (typeof product.description === 'string' && product.description.trim() !== '') {
            const points = product.description
                .split('\n')
                .map((line) => line.trim())
                .filter(Boolean);
            elements.descList.innerHTML = points.map((line) => `<li>${escapeHtml(line)}</li>`).join('');
            elements.descSec.hidden = false;
        } else {
            elements.descSec.hidden = true;
        }
    }

    function renderRelated(items) {
        if (!Array.isArray(items) || items.length === 0) {
            elements.relatedSec.hidden = true;
            return;
        }

        elements.relatedGrid.innerHTML = items
            .map((item) => {
                const name = `${item.brand || ''} ${item.model || ''}`.trim();
                const price = parseFloat(item.ram1khalifa || item.pricetext);
                const mrp = parseFloat(item.ram1mrp || item.mrptext);
                let priceHtml = '';

                if (!Number.isNaN(price)) {
                    const current = `₹${price.toLocaleString('en-IN')}`;
                    priceHtml = !Number.isNaN(mrp) && mrp > price
                        ? `<div class="related-price"><span class="related-price-old">₹${mrp.toLocaleString('en-IN')}</span>${current}</div>`
                        : `<div class="related-price">${current}</div>`;
                }

                const photoUrl = escapeHtml(safeImageUrl(item.photo, '/static/logo.png'));
                return `
                    <a href="/product?id=${encodeURIComponent(item.id)}" class="related-card">
                        <div class="related-img-wrap">
                            <img src="${photoUrl}" alt="${escapeHtml(name)}" class="related-img" loading="lazy">
                        </div>
                        <div class="related-info">
                            <div class="related-name">${escapeHtml(name)}</div>
                            ${priceHtml}
                        </div>
                    </a>
                `;
            })
            .join('');

        elements.relatedSec.hidden = false;
    }

    function renderProduct(product) {
        currentProduct = product;
        const name = `${product.brand || ''} ${product.model || ''}`.trim();
        const isMobile = product.category === 'Mobile';

        elements.prodName.textContent = name;
        document.title = `${name} | KHALIFA HI-TECH MOBILES`;
        setupGallery(product);

        if (isMobile && (product.ram1 || product.ram2 || product.ram3)) {
            elements.variantsSec.hidden = false;
            elements.variants.innerHTML = '';
            selectedVariant = null;

            ['ram1', 'ram2', 'ram3'].forEach((slot) => {
                if (product[slot]) {
                    createVariantButton(product[slot], product[`${slot}mrp`], product[`${slot}khalifa`], slot);
                }
            });

            const firstValid = ['ram1', 'ram2', 'ram3'].find((slot) => product[slot] && product[`${slot}khalifa`]);
            if (firstValid) {
                selectedVariant = firstValid;
                setActiveVariant(firstValid);
                renderPrice(product[`${firstValid}mrp`], product[`${firstValid}khalifa`]);
            }
        } else {
            elements.variantsSec.hidden = true;
            renderPrice(product.mrptext, product.pricetext);
        }

        renderOffers(product);
        renderEmi(product);
        renderSpecs(product);
        renderDescription(product);
        elements.productWrap.style.display = 'block';

        fetchRelated(product.brand, product.id).then(renderRelated);
    }

    async function init() {
        if (productId) {
            const product = await fetchProduct(productId);
            if (product) {
                renderProduct(product);
            }
        } else {
            elements.loader.classList.add('hide');
            showWrapMessage('No product ID provided.');
        }

        elements.enquireBtn.addEventListener('click', () => {
            const name = `${currentProduct?.brand || ''} ${currentProduct?.model || 'this product'}`.trim();
            const message = encodeURIComponent(`Salaam, I'm interested in ${name}.`);
            window.open(`https://wa.me/${WHATSAPP_NUMBER}?text=${message}`, '_blank', 'noopener,noreferrer');
        });

        elements.mainImg.addEventListener('click', () => {
            elements.modalImg.src = elements.mainImg.src;
            elements.imgModal.classList.add('show');
            document.body.style.overflow = 'hidden';
            stopAutoSlide();
        });

        const closeImageModal = () => {
            elements.imgModal.classList.remove('show');
            document.body.style.overflow = '';
            startAutoSlide();
        };

        elements.imgClose.addEventListener('click', closeImageModal);
        elements.imgModal.addEventListener('click', (event) => {
            if (event.target === elements.imgModal) {
                closeImageModal();
            }
        });

        elements.prevBtn.addEventListener('click', (event) => {
            event.stopPropagation();
            stopAutoSlide();
            isAutoPaused = true;
            prevImage();
            setTimeout(() => {
                isAutoPaused = false;
                startAutoSlide();
            }, 3000);
        });

        elements.nextBtn.addEventListener('click', (event) => {
            event.stopPropagation();
            stopAutoSlide();
            isAutoPaused = true;
            nextImage();
            setTimeout(() => {
                isAutoPaused = false;
                startAutoSlide();
            }, 3000);
        });

        elements.gallery.addEventListener('mouseenter', stopAutoSlide);
        elements.gallery.addEventListener('mouseleave', () => {
            if (!isAutoPaused) {
                startAutoSlide();
            }
        });

        let touchStartX = 0;
        elements.mainImg.addEventListener('touchstart', (event) => {
            touchStartX = event.touches[0].clientX;
            stopAutoSlide();
            isAutoPaused = true;
        }, { passive: true });

        elements.mainImg.addEventListener('touchend', (event) => {
            const touchEndX = event.changedTouches[0].clientX;
            if (touchStartX - touchEndX > 50) {
                nextImage();
            } else if (touchEndX - touchStartX > 50) {
                prevImage();
            }
            setTimeout(() => {
                isAutoPaused = false;
                startAutoSlide();
            }, 3000);
        }, { passive: true });

        elements.locBtn.addEventListener('click', (event) => {
            event.stopPropagation();
            elements.locMenu.classList.toggle('show');
        });

        document.addEventListener('click', () => elements.locMenu.classList.remove('show'));
        elements.locMenu.addEventListener('click', (event) => event.stopPropagation());
    }

    document.addEventListener('DOMContentLoaded', init);
})();
