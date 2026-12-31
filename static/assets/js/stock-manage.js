(() => {
    const PHOTO_SLOTS = ['photo', 'photo2', 'photo3', 'photo4', 'photo5'];
    const EMI_MONTHS = [3, 6, 9, 12, 18, 24];

    const tableBody = document.getElementById('stock-table-body');
    const stockCardContainer = document.getElementById('stock-card-container');
    const loadingIndicator = document.getElementById('loading-indicator');
    const statusMessageTable = document.getElementById('status-message-table');
    const statusMessageModal = document.getElementById('status-message-modal');
    const editModalElement = document.getElementById('editProductModal');
    const editModal = new bootstrap.Modal(editModalElement);
    const editForm = document.getElementById('edit-form');
    const saveChangesButton = document.getElementById('save-changes-button');
    const searchModelInput = document.getElementById('search-model');
    const categoryFilter = document.getElementById('filter-category');
    const brandFilter = document.getElementById('filter-brand');
    const sortOptions = document.getElementById('sort-options');
    const editSpecSection = document.getElementById('edit-specifications-section');
    const editRamSection = document.getElementById('edit-ram-variants-section');
    const editSimplePriceSection = document.getElementById('edit-simple-pricing-section');
    const editEmiDetailsSection = document.getElementById('edit-emi-details-section');
    const editPhotoPreviews = document.getElementById('edit-photo-previews');
    const recordCountDisplay = document.getElementById('record-count-display');
    const photoModal = new bootstrap.Modal(document.getElementById('photoModal'));
    const fullSizeImage = document.getElementById('fullSizeImage');

    let allStockData = [];
    let editPhotosData = [];
    let draggedEditElement = null;

    function notifyUnauthorized() {
        if (window.parent && window.parent !== window) {
            window.parent.postMessage('khm-admin-unauthorized', window.location.origin);
        }
    }

    function escapeHtml(value) {
        return String(value ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function safeImageUrl(url) {
        if (typeof url !== 'string') {
            return '';
        }
        const trimmed = url.trim();
        return /^(https?:\/\/|\/)/i.test(trimmed) ? trimmed : '';
    }

    function showStatus(message, type = 'info', target = 'table') {
        const element = target === 'modal' ? statusMessageModal : statusMessageTable;
        element.textContent = message;
        element.className = `mt-3 alert alert-${type}`;
        if (type === 'success') {
            setTimeout(() => clearStatus(target), 5000);
        }
    }

    function clearStatus(target = 'table') {
        const element = target === 'modal' ? statusMessageModal : statusMessageTable;
        element.textContent = '';
        element.className = 'mt-3';
    }

    function formatDate(value) {
        if (!value) return '';
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return '';
        return date.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
    }

    function formatCurrency(value) {
        const num = parseFloat(value);
        return Number.isNaN(num) ? '' : `₹${num.toFixed(2)}`;
    }

    function setFiltersDisabled(disabled) {
        searchModelInput.disabled = disabled;
        categoryFilter.disabled = disabled;
        brandFilter.disabled = disabled;
        sortOptions.disabled = disabled;
    }

    function populateFilters(items) {
        const categories = new Set();
        const brands = new Set();

        items.forEach((item) => {
            if (item.category) categories.add(item.category);
            if (item.brand) brands.add(item.brand);
        });

        categoryFilter.innerHTML = '<option value="all" selected>All</option>';
        [...categories].sort().forEach((cat) => categoryFilter.add(new Option(cat, cat)));

        brandFilter.innerHTML = '<option value="all" selected>All</option>';
        [...brands].sort().forEach((brand) => brandFilter.add(new Option(brand, brand)));
    }

    function getSortAmount(item, isMrp, isAsc) {
        const isMobile = String(item.category || '').toLowerCase() === 'mobile';
        const raw = isMobile
            ? (isMrp ? item.ram1mrp : item.ram1khalifa)
            : (isMrp ? item.mrptext : item.pricetext);
        const numeric = parseFloat(raw);
        if (Number.isNaN(numeric)) {
            return isAsc ? Infinity : -Infinity;
        }
        return numeric;
    }

    function getTimestamp(item) {
        const date = new Date(item.created_at || 0);
        return Number.isNaN(date.getTime()) ? 0 : date.getTime();
    }

    function applyFiltersAndSort() {
        const searchTerm = searchModelInput.value.trim().toLowerCase();
        const selectedCategory = categoryFilter.value;
        const selectedBrand = brandFilter.value;
        const sortBy = sortOptions.value;

        let filtered = [...allStockData];

        if (searchTerm) {
            filtered = filtered.filter((item) =>
                String(item.model || '').toLowerCase().includes(searchTerm) ||
                String(item.brand || '').toLowerCase().includes(searchTerm)
            );
        }

        if (selectedCategory !== 'all') {
            filtered = filtered.filter((item) => item.category === selectedCategory);
        }

        if (selectedBrand !== 'all') {
            filtered = filtered.filter((item) => item.brand === selectedBrand);
        }

        const compareText = (a, b) =>
            String(a || '').toLowerCase().localeCompare(String(b || '').toLowerCase());

        filtered.sort((a, b) => {
            switch (sortBy) {
                case 'brand_asc':
                    return compareText(a.brand, b.brand);
                case 'brand_desc':
                    return compareText(b.brand, a.brand);
                case 'model_asc':
                    return compareText(a.model, b.model);
                case 'model_desc':
                    return compareText(b.model, a.model);
                case 'mrp_asc':
                    return getSortAmount(a, true, true) - getSortAmount(b, true, true);
                case 'mrp_desc':
                    return getSortAmount(b, true, false) - getSortAmount(a, true, false);
                case 'price_asc':
                    return getSortAmount(a, false, true) - getSortAmount(b, false, true);
                case 'price_desc':
                    return getSortAmount(b, false, false) - getSortAmount(a, false, false);
                case 'id_asc':
                    return getTimestamp(a) - getTimestamp(b);
                case 'id_desc':
                default:
                    return getTimestamp(b) - getTimestamp(a);
            }
        });

        recordCountDisplay.textContent = `Showing ${filtered.length} of ${allStockData.length} record(s).`;
        renderItems(filtered);
    }

    function renderItems(items) {
        tableBody.innerHTML = '';
        stockCardContainer.innerHTML = '';

        if (items.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="10" class="text-center">No matching stock found.</td></tr>';
            stockCardContainer.innerHTML = '<div class="alert alert-info text-center">No matching stock found.</div>';
            return;
        }

        items.forEach((item) => {
            const id = escapeHtml(item.id);
            const category = escapeHtml(item.category);
            const brand = escapeHtml(item.brand);
            const model = escapeHtml(item.model);
            const variant = escapeHtml(item.ram1);
            const created = escapeHtml(formatDate(item.created_at));
            const isMobile = String(item.category || '').toLowerCase() === 'mobile';
            const mrp = escapeHtml(formatCurrency(isMobile ? item.ram1mrp : item.mrptext));
            const price = escapeHtml(formatCurrency(isMobile ? item.ram1khalifa : item.pricetext));

            let thumbsHtml = '<div class="photo-thumbnails">';
            PHOTO_SLOTS.forEach((slot) => {
                const safeUrl = safeImageUrl(item[slot]);
                if (safeUrl) {
                    const escapedUrl = escapeHtml(safeUrl);
                    const slotLabel = slot.replace('photo', '') || '1';
                    thumbsHtml += `<img src="${escapedUrl}" class="thumbnail-img" alt="Photo ${slotLabel}" title="Click to enlarge" data-full-src="${escapedUrl}">`;
                }
            });
            thumbsHtml += '</div>';

            const row = tableBody.insertRow();
            row.innerHTML = `
                <td>${id}</td>
                <td>${category}</td>
                <td>${brand}</td>
                <td>${model}</td>
                <td>${variant}</td>
                <td>${mrp}</td>
                <td>${price}</td>
                <td>${created}</td>
                <td>${thumbsHtml}</td>
                <td class="action-buttons">
                    <button type="button" class="btn btn-sm btn-edit" data-product-id="${id}">Edit</button>
                    <button type="button" class="btn btn-sm btn-delete" data-product-id="${id}">Delete</button>
                </td>
            `;

            const card = document.createElement('div');
            card.className = 'stock-card';
            card.innerHTML = `
                <div class="card-item"><strong>ID:</strong><span>${id}</span></div>
                <div class="card-item"><strong>Model:</strong><span>${brand} ${model}</span></div>
                <div class="card-item"><strong>Category:</strong><span>${category}</span></div>
                ${variant ? `<div class="card-item"><strong>Variant:</strong><span>${variant}</span></div>` : ''}
                ${mrp ? `<div class="card-item"><strong>MRP:</strong><span>${mrp}</span></div>` : ''}
                ${price ? `<div class="card-item"><strong>Price:</strong><span class="price-highlight">${price}</span></div>` : ''}
                <div class="card-item"><strong>Date:</strong><span>${created}</span></div>
                <div class="card-item"><strong>Photos:</strong></div>
                ${thumbsHtml}
                <div class="action-buttons">
                    <button type="button" class="btn btn-sm btn-edit" data-product-id="${id}">Edit</button>
                    <button type="button" class="btn btn-sm btn-delete" data-product-id="${id}">Delete</button>
                </div>
            `;
            stockCardContainer.appendChild(card);
        });
    }

    async function fetchStockData() {
        loadingIndicator.style.display = 'block';
        tableBody.innerHTML = '';
        stockCardContainer.innerHTML = '';
        clearStatus('table');
        recordCountDisplay.textContent = '';

        try {
            const response = await fetch(`/api/stock/index.php?t=${Date.now()}`, {
                credentials: 'same-origin',
            });

            if (response.status === 401) {
                notifyUnauthorized();
                return;
            }

            if (!response.ok) {
                throw new Error(`HTTP error ${response.status}`);
            }

            const payload = await response.json();
            if (!payload.success || !Array.isArray(payload.data)) {
                throw new Error(payload.error || 'Failed to load stock data.');
            }

            allStockData = payload.data;
            if (allStockData.length === 0) {
                tableBody.innerHTML = '<tr><td colspan="10" class="text-center">No stock data found.</td></tr>';
                stockCardContainer.innerHTML = '<div class="alert alert-info text-center">No stock data found.</div>';
                recordCountDisplay.textContent = 'Showing 0 records.';
                setFiltersDisabled(true);
            } else {
                populateFilters(allStockData);
                setFiltersDisabled(false);
                applyFiltersAndSort();
            }
        } catch (error) {
            showStatus(`Error loading stock: ${error.message}`, 'danger', 'table');
            setFiltersDisabled(true);
        } finally {
            loadingIndicator.style.display = 'none';
        }
    }

    function renderEditPhotoPreviews() {
        editPhotoPreviews.innerHTML = '';

        editPhotosData.forEach((photo, index) => {
            const safeUrl = safeImageUrl(photo.url);
            if (!safeUrl) return;

            const container = document.createElement('div');
            container.className = 'photo-preview-container';
            container.draggable = true;
            container.dataset.index = String(index);
            container.dataset.photoKey = photo.key;

            const img = document.createElement('img');
            img.src = safeUrl;
            img.alt = 'Product photo';

            const number = document.createElement('div');
            number.className = 'photo-number';
            number.textContent = String(index + 1);

            const delBtn = document.createElement('button');
            delBtn.type = 'button';
            delBtn.className = 'btn btn-danger btn-sm btn-delete-photo';
            delBtn.dataset.productId = String(photo.productId);
            delBtn.dataset.photoKey = photo.key;
            delBtn.title = 'Delete this photo';
            delBtn.textContent = '×';

            container.appendChild(img);
            container.appendChild(number);
            container.appendChild(delBtn);
            editPhotoPreviews.appendChild(container);

            container.addEventListener('dragstart', function dragStart(event) {
                draggedEditElement = this;
                this.classList.add('dragging');
                event.dataTransfer.effectAllowed = 'move';
                event.dataTransfer.setData('text/plain', this.dataset.index);
            });

            container.addEventListener('dragover', (event) => {
                event.preventDefault();
                event.dataTransfer.dropEffect = 'move';
            });

            container.addEventListener('dragenter', function dragEnter() {
                if (this !== draggedEditElement) {
                    this.classList.add('drag-over');
                }
            });

            container.addEventListener('dragleave', function dragLeave() {
                this.classList.remove('drag-over');
            });

            container.addEventListener('drop', function drop(event) {
                event.stopPropagation();
                event.preventDefault();
                if (draggedEditElement && draggedEditElement !== this) {
                    const fromIdx = parseInt(draggedEditElement.dataset.index, 10);
                    const toIdx = parseInt(this.dataset.index, 10);
                    const [moved] = editPhotosData.splice(fromIdx, 1);
                    editPhotosData.splice(toIdx, 0, moved);
                    renderEditPhotoPreviews();
                }
            });

            container.addEventListener('dragend', function dragEnd() {
                this.classList.remove('dragging');
                editPhotoPreviews.querySelectorAll('.photo-preview-container').forEach((node) => {
                    node.classList.remove('drag-over');
                });
            });
        });
    }

    function toggleEditEmiDetails(visible) {
        editEmiDetailsSection.hidden = !visible;
    }

    function setFieldValue(id, value) {
        const el = document.getElementById(id);
        if (el) {
            el.value = value ?? '';
        }
    }

    function populateEditForm(item) {
        setFieldValue('edit-category', item.category);
        setFieldValue('edit-brand', item.brand);
        setFieldValue('edit-model', item.model);
        setFieldValue('edit-description', item.description);

        editPhotosData = [];
        PHOTO_SLOTS.forEach((key) => {
            if (item[key]) {
                editPhotosData.push({ key, url: item[key], productId: item.id });
            }
        });
        renderEditPhotoPreviews();

        const isMobile = String(item.category || '').toLowerCase() === 'mobile';
        editSpecSection.hidden = !isMobile;
        editRamSection.hidden = !isMobile;
        editSimplePriceSection.hidden = isMobile;

        if (isMobile) {
            setFieldValue('edit-color', item.Color || item.color);
            setFieldValue('edit-processor', item.processor);
            setFieldValue('edit-rearcamera', item.rearcamera);
            setFieldValue('edit-frontcamera', item.frontcamera);
            setFieldValue('edit-display', item.display);
            setFieldValue('edit-battery', item.battery);
            ['ram1', 'ram2', 'ram3'].forEach((slot) => {
                setFieldValue(`edit-${slot}`, item[slot]);
                setFieldValue(`edit-${slot}mrp`, item[`${slot}mrp`]);
                setFieldValue(`edit-${slot}khalifa`, item[`${slot}khalifa`]);
            });
        } else {
            setFieldValue('edit-mrptext', item.mrptext);
            setFieldValue('edit-pricetext', item.pricetext);
        }

        setFieldValue('edit-instantterms', item.instantterms);
        setFieldValue('edit-cashbackterms', item.cashbackterms);

        const emiEnabled = item.emi === 'yes';
        document.getElementById('edit_emi_yes').checked = emiEnabled;
        document.getElementById('edit_emi_no').checked = !emiEnabled;
        toggleEditEmiDetails(emiEnabled);

        EMI_MONTHS.forEach((months) => {
            setFieldValue(`edit-${months}mi`, item[`${months}mi`]);
            setFieldValue(`edit-${months}memi`, item[`${months}memi`]);
        });
    }

    async function openEditModal(productId) {
        clearStatus('modal');
        editForm.reset();
        setFieldValue('edit-product-id', productId);
        showStatus('Loading product details...', 'info', 'modal');
        editModal.show();

        try {
            const response = await fetch(`/api/stock/index.php?id=${encodeURIComponent(productId)}`, {
                credentials: 'same-origin',
            });

            if (response.status === 401) {
                notifyUnauthorized();
                return;
            }

            if (!response.ok) {
                throw new Error(`HTTP error ${response.status}`);
            }

            const payload = await response.json();
            if (!payload.success || !payload.data) {
                throw new Error(payload.error || 'Product not found.');
            }

            populateEditForm(payload.data);
            clearStatus('modal');
        } catch (error) {
            showStatus(`Error loading details: ${error.message}`, 'danger', 'modal');
        }
    }

    async function deletePhoto(productId, photoKey) {
        if (!confirm('Are you sure you want to delete this photo?')) {
            return;
        }

        showStatus('Deleting photo...', 'info', 'modal');
        const formData = new FormData();
        formData.append('productId', productId);
        formData.append('photoKey', photoKey);

        try {
            const response = await fetch('/api/stock/delete-photo.php', {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
            });

            if (response.status === 401) {
                notifyUnauthorized();
                return;
            }

            const payload = await response.json().catch(() => ({}));
            if (response.ok && payload.success) {
                editPhotosData = editPhotosData.filter((photo) => photo.key !== photoKey);
                renderEditPhotoPreviews();
                showStatus(payload.message || 'Photo deleted successfully.', 'success', 'modal');
            } else {
                throw new Error(payload.error || 'Failed to delete photo.');
            }
        } catch (error) {
            showStatus(`Error: ${error.message}`, 'danger', 'modal');
        }
    }

    async function deleteProduct(productId) {
        if (!confirm(`Delete product ID ${productId}? Associated photos will also be removed.`)) {
            return;
        }

        clearStatus('table');
        showStatus(`Deleting product ID ${productId}...`, 'info', 'table');
        const formData = new FormData();
        formData.append('productId', productId);

        try {
            const response = await fetch('/api/stock/delete.php', {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
            });

            if (response.status === 401) {
                notifyUnauthorized();
                return;
            }

            const payload = await response.json().catch(() => ({}));
            if (response.ok && payload.success) {
                showStatus(payload.message || 'Product deleted successfully.', 'success', 'table');
                await fetchStockData();
            } else {
                throw new Error(payload.error || 'Failed to delete product.');
            }
        } catch (error) {
            showStatus(`Delete error: ${error.message}`, 'danger', 'table');
        }
    }

    editForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        showStatus('Saving changes...', 'info', 'modal');
        saveChangesButton.disabled = true;

        const formData = new FormData(editForm);
        editPhotosData.forEach((photo, index) => {
            if (photo.key && index < PHOTO_SLOTS.length) {
                formData.append(`photo_order[${index}]`, photo.key);
            }
        });

        try {
            const response = await fetch('/api/stock/update.php', {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
            });

            if (response.status === 401) {
                notifyUnauthorized();
                return;
            }

            const payload = await response.json().catch(() => ({}));
            if (response.ok && payload.success) {
                editModal.hide();
                showStatus(payload.message || 'Product updated successfully.', 'success', 'table');
                await fetchStockData();
            } else {
                throw new Error(payload.error || 'Failed to update product.');
            }
        } catch (error) {
            showStatus(`Error: ${error.message}`, 'danger', 'modal');
        } finally {
            saveChangesButton.disabled = false;
        }
    });

    function handleCollectionClick(event) {
        const thumb = event.target.closest('img.thumbnail-img');
        if (thumb) {
            fullSizeImage.src = thumb.dataset.fullSrc || thumb.src;
            photoModal.show();
            return;
        }

        const button = event.target.closest('button');
        if (!button || !button.dataset.productId) {
            return;
        }

        const productId = button.dataset.productId;
        if (button.classList.contains('btn-edit')) {
            openEditModal(productId);
        } else if (button.classList.contains('btn-delete')) {
            deleteProduct(productId);
        }
    }

    document.getElementById('edit_emi_yes').addEventListener('change', () => toggleEditEmiDetails(true));
    document.getElementById('edit_emi_no').addEventListener('change', () => toggleEditEmiDetails(false));

    searchModelInput.addEventListener('input', applyFiltersAndSort);
    categoryFilter.addEventListener('change', applyFiltersAndSort);
    brandFilter.addEventListener('change', applyFiltersAndSort);
    sortOptions.addEventListener('change', applyFiltersAndSort);

    tableBody.addEventListener('click', handleCollectionClick);
    stockCardContainer.addEventListener('click', handleCollectionClick);
    editModalElement.addEventListener('click', (event) => {
        const button = event.target.closest('.btn-delete-photo');
        if (button && button.dataset.productId && button.dataset.photoKey) {
            deletePhoto(button.dataset.productId, button.dataset.photoKey);
        }
    });

    document.addEventListener('DOMContentLoaded', fetchStockData);
})();
