(() => {
    const MAX_PHOTOS = 5;
    const COMPRESSION_OPTIONS = {
        maxSizeMB: 0.3,
        maxWidthOrHeight: 1024,
        useWebWorker: true,
    };

    const uploadForm = document.getElementById('upload-form');
    const statusMessage = document.getElementById('status-message');
    const submitButton = document.getElementById('submit-button');
    const emiRadioYes = document.getElementById('emi_yes');
    const emiRadioNo = document.getElementById('emi_no');
    const emiDetailsSection = document.getElementById('emi-details-section');
    const categorySelect = document.getElementById('category');
    const brandSelect = document.getElementById('brand-select');
    const specificationsSection = document.getElementById('specifications-section');
    const ramVariantsSection = document.getElementById('ram-variants-section');
    const simplePricingSection = document.getElementById('simple-pricing-section');
    const simpleMrpInput = document.getElementById('simple_mrp');
    const simplePriceInput = document.getElementById('simple_price');
    const photoInput = document.getElementById('photo');
    const photoPreview = document.getElementById('photo-preview');
    const photoInfo = document.getElementById('photo-info');

    let filesArray = [];
    let draggedElement = null;

    function notifyUnauthorized() {
        if (window.parent && window.parent !== window) {
            window.parent.postMessage('khm-admin-unauthorized', window.location.origin);
        }
    }

    function setStatus(text, type) {
        statusMessage.textContent = text;
        statusMessage.className = `mt-3 text-${type}`;
    }

    function initializeBrandSelect2() {
        $(brandSelect).select2({
            theme: 'bootstrap-5',
            placeholder: '-- Select or Type Brand --',
            width: '100%',
            tags: true,
            createTag(params) {
                const term = $.trim(params.term);
                if (!term) {
                    return null;
                }
                return { id: term, text: term, newTag: true };
            },
        });
    }

    async function fetchDistinctBrands() {
        try {
            const response = await fetch('/api/stock/index.php?distinct=brand', {
                credentials: 'same-origin',
            });

            if (response.status === 401) {
                notifyUnauthorized();
                return;
            }

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            const payload = await response.json();
            const brandList = Array.isArray(payload.data) ? payload.data : [];

            brandSelect.innerHTML = '<option value="" selected disabled>-- Select or Type Brand --</option>';
            [...new Set(brandList)].sort().forEach((brandName) => {
                if (brandName) {
                    brandSelect.appendChild(new Option(brandName, brandName, false, false));
                }
            });

            $(brandSelect).trigger('change');
        } catch {
            brandSelect.innerHTML = '<option value="" selected disabled>Type a brand name</option>';
        } finally {
            initializeBrandSelect2();
        }
    }

    function handleCategoryChange() {
        const selectedCategory = categorySelect.value;
        specificationsSection.hidden = true;
        ramVariantsSection.hidden = true;
        simplePricingSection.hidden = true;

        if (selectedCategory === 'Mobile') {
            specificationsSection.hidden = false;
            ramVariantsSection.hidden = false;
        } else if (selectedCategory) {
            simplePricingSection.hidden = false;
        }
    }

    function toggleEmiDetails() {
        emiDetailsSection.hidden = !emiRadioYes.checked;
    }

    function renderPhotoPreview() {
        photoPreview.innerHTML = '';

        filesArray.forEach((file, index) => {
            const item = document.createElement('div');
            item.className = 'photo-item';
            item.draggable = true;
            item.dataset.index = String(index);

            const img = document.createElement('img');
            img.alt = `Preview ${index + 1}`;
            img.title = file.name;

            const reader = new FileReader();
            reader.onload = (event) => {
                img.src = event.target.result;
            };
            reader.readAsDataURL(file);

            const badge = document.createElement('div');
            badge.className = 'photo-number';
            badge.textContent = String(index + 1);

            item.appendChild(img);
            item.appendChild(badge);
            photoPreview.appendChild(item);

            item.addEventListener('dragstart', function dragStart(event) {
                draggedElement = this;
                this.classList.add('dragging');
                event.dataTransfer.effectAllowed = 'move';
                event.dataTransfer.setData('text/plain', this.dataset.index);
            });

            item.addEventListener('dragover', (event) => {
                event.preventDefault();
                event.dataTransfer.dropEffect = 'move';
            });

            item.addEventListener('dragenter', function dragEnter() {
                if (this !== draggedElement) {
                    this.classList.add('drag-over');
                }
            });

            item.addEventListener('dragleave', function dragLeave() {
                this.classList.remove('drag-over');
            });

            item.addEventListener('drop', function drop(event) {
                event.stopPropagation();
                event.preventDefault();
                if (draggedElement && draggedElement !== this) {
                    const fromIdx = parseInt(draggedElement.dataset.index, 10);
                    const toIdx = parseInt(this.dataset.index, 10);
                    const [moved] = filesArray.splice(fromIdx, 1);
                    filesArray.splice(toIdx, 0, moved);
                    renderPhotoPreview();
                }
            });

            item.addEventListener('dragend', function dragEnd() {
                this.classList.remove('dragging');
                document.querySelectorAll('.photo-item').forEach((node) => node.classList.remove('drag-over'));
            });
        });
    }

    photoInput.addEventListener('change', (event) => {
        photoPreview.innerHTML = '';
        photoInfo.textContent = '';
        photoInfo.className = 'file-info';

        const files = event.target.files;
        if (files.length > MAX_PHOTOS) {
            photoInfo.textContent = `Maximum ${MAX_PHOTOS} photos allowed.`;
            photoInfo.classList.add('text-danger');
            event.target.value = '';
            filesArray = [];
            return;
        }

        if (files.length > 0) {
            photoInfo.textContent = `${files.length} photo(s) selected.`;
            filesArray = Array.from(files);
            renderPhotoPreview();
        } else {
            filesArray = [];
        }
    });

    uploadForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        setStatus('Preparing upload...', 'info');
        submitButton.disabled = true;
        submitButton.classList.add('submitting');
        photoInfo.textContent = '';
        photoInfo.className = 'file-info';

        if (filesArray.length === 0) {
            photoInfo.textContent = 'At least one photo is required.';
            photoInfo.classList.add('text-danger');
            setStatus('Upload aborted. Main photo is required.', 'danger');
            submitButton.disabled = false;
            submitButton.classList.remove('submitting');
            return;
        }

        if (filesArray.length > MAX_PHOTOS) {
            photoInfo.textContent = `Maximum ${MAX_PHOTOS} photos allowed.`;
            photoInfo.classList.add('text-danger');
            setStatus('Upload aborted due to photo limit.', 'danger');
            submitButton.disabled = false;
            submitButton.classList.remove('submitting');
            return;
        }

        const originalFormData = new FormData(uploadForm);
        const finalFormData = new FormData();
        const selectedCategory = categorySelect.value;

        try {
            photoInfo.textContent = `Compressing ${filesArray.length} photo(s)...`;

            const compressionResults = await Promise.all(
                filesArray.map((originalFile, index) =>
                    imageCompression(originalFile, COMPRESSION_OPTIONS).then((blob) => ({
                        index,
                        file: new File([blob], originalFile.name, {
                            type: blob.type || originalFile.type,
                            lastModified: Date.now(),
                        }),
                    }))
                )
            );

            photoInfo.textContent = `Compression complete for ${compressionResults.length} photo(s).`;
            photoInfo.classList.add('text-success');

            const mobileOnlyFields = new Set([
                'color', 'processor', 'rearcamera', 'frontcamera', 'display', 'battery',
                'ram1', 'ram1mrp', 'ram1khalifa',
                'ram2', 'ram2mrp', 'ram2khalifa',
                'ram3', 'ram3mrp', 'ram3khalifa',
            ]);
            const simplePriceFields = new Set(['simple_mrp', 'simple_price']);

            for (const [key, value] of originalFormData.entries()) {
                if (simplePriceFields.has(key)) {
                    continue;
                }
                if (selectedCategory !== 'Mobile' && mobileOnlyFields.has(key)) {
                    continue;
                }
                finalFormData.append(key, value);
            }

            if (selectedCategory !== 'Mobile') {
                if (simpleMrpInput.value.trim() !== '') {
                    finalFormData.append('ram1mrp', simpleMrpInput.value.trim());
                }
                if (simplePriceInput.value.trim() !== '') {
                    finalFormData.append('ram1khalifa', simplePriceInput.value.trim());
                }
            }

            const slotNames = ['photo', 'photo2', 'photo3', 'photo4', 'photo5'];
            compressionResults.forEach((result) => {
                if (result.index < slotNames.length) {
                    finalFormData.append(slotNames[result.index], result.file, result.file.name);
                }
            });

            setStatus('Uploading images and product data...', 'info');

            const response = await fetch('/api/stock/create.php', {
                method: 'POST',
                body: finalFormData,
                credentials: 'same-origin',
            });

            if (response.status === 401) {
                notifyUnauthorized();
                return;
            }

            const result = await response.json().catch(() => ({}));
            if (response.ok && result.success) {
                setStatus(result.message || 'Product uploaded successfully.', 'success');
                uploadForm.reset();
                $(brandSelect).val(null).trigger('change');
                photoPreview.innerHTML = '';
                photoInfo.textContent = '';
                photoInfo.className = 'file-info';
                filesArray = [];
                toggleEmiDetails();
                handleCategoryChange();
            } else {
                setStatus(`Error: ${result.error || 'Upload failed.'}`, 'danger');
            }
        } catch (error) {
            setStatus(`Error: ${error.message || 'Upload failed.'}`, 'danger');
        } finally {
            submitButton.disabled = false;
            submitButton.classList.remove('submitting');
        }
    });

    categorySelect.addEventListener('change', handleCategoryChange);
    emiRadioYes.addEventListener('change', toggleEmiDetails);
    emiRadioNo.addEventListener('change', toggleEmiDetails);

    document.addEventListener('DOMContentLoaded', () => {
        fetchDistinctBrands();
        toggleEmiDetails();
        handleCategoryChange();
    });
})();
