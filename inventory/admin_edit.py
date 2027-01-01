import re
from pathlib import Path

from django.contrib import messages
from django.http import HttpResponse, HttpResponseNotAllowed, HttpResponseRedirect
from django.template.response import TemplateResponse

from core.services.uploads import UploadError, image_uploads
from inventory.admin_create import CATEGORIES
from inventory.forms import ProductEditForm
from inventory.payloads import EMI_MONTHS, ProductPayload
from inventory.services import (
    fetch_distinct_brands,
    fetch_stock,
    update_product,
)


FIELD_MAPPING = {
    "color": "Color",
    "processor": "processor",
    "rearcamera": "rearcamera",
    "frontcamera": "frontcamera",
    "display": "display",
    "battery": "battery",
    "ram1": "ram1",
    "ram1mrp": "ram1mrp",
    "ram1khalifa": "ram1khalifa",
    "ram2": "ram2",
    "ram2mrp": "ram2mrp",
    "ram2khalifa": "ram2khalifa",
    "ram3": "ram3",
    "ram3mrp": "ram3mrp",
    "ram3khalifa": "ram3khalifa",
    "simple_mrp": "mrptext",
    "simple_price": "pricetext",
    "instantterms": "instantterms",
    "cashbackterms": "cashbackterms",
}


def _build_payload(cleaned_data):
    data = {
        "brand": cleaned_data["brand"],
        "model": cleaned_data["model"],
        "description": cleaned_data.get("description") or None,
        "category": cleaned_data["category"],
        "emi": cleaned_data["emi"],
    }

    for form_key, database_key in FIELD_MAPPING.items():
        value = cleaned_data.get(form_key)
        data[database_key] = (
            float(value) if value is not None and form_key in {
                "ram1mrp", "ram1khalifa",
                "ram2mrp", "ram2khalifa",
                "ram3mrp", "ram3khalifa",
                "simple_mrp", "simple_price",
            }
            else value or None
        )

    for months in EMI_MONTHS:
        interest = cleaned_data.get(f"{months}mi")
        amount = cleaned_data.get(f"{months}memi")

        data[f"{months}mi"] = interest or None
        data[f"{months}memi"] = float(amount) if amount is not None else None

    return ProductPayload.apply_category_rules(
        data,
        cleaned_data["category"],
        map_simple_price_from_ram1=False,
    )


def _display_product(product, post_data):
    """Keep submitted values visible when the form has validation errors."""
    display = dict(product)

    for form_key, database_key in FIELD_MAPPING.items():
        if form_key in post_data:
            display[database_key] = post_data.get(form_key)

    for key in ("category", "brand", "model", "description", "emi"):
        if key in post_data:
            display[key] = post_data.get(key)

    for months in EMI_MONTHS:
        for suffix in ("mi", "memi"):
            key = f"{months}{suffix}"
            if key in post_data:
                display[key] = post_data.get(key)

    return display


def product_edit(request, product_id):
    from core.admin_site import admin_site

    if request.method not in ("GET", "POST"):
        return HttpResponseNotAllowed(["GET", "POST"])

    if not re.fullmatch(r"[0-9]+", str(product_id)):
        return HttpResponse("Invalid product ID.", status=400)

    result = fetch_stock(product_id)

    if not result.get("success"):
        return HttpResponse(
            result.get("error", "Unable to retrieve product."),
            status=502,
        )

    product = result.get("data")

    if not product:
        return HttpResponse("Product not found.", status=404)

    photo_slots = [
        {"key": key, "url": product.get(key)}
        for key in ProductPayload.PHOTO_KEYS
        if product.get(key)
    ]

    existing_photo_keys = [slot["key"] for slot in photo_slots]

    form = ProductEditForm(
        data=request.POST if request.method == "POST" else None,
        files=request.FILES if request.method == "POST" else None,
        existing_photo_keys=existing_photo_keys,
    )

    removed_photo_keys = []

    if request.method == "POST" and form.is_valid():
        cleaned = form.cleaned_data

        removed_photo_keys = [
            key for key in existing_photo_keys
            if cleaned.get(f"remove_{key}")
        ]

        new_photos = cleaned.get("photo") or []
        remaining_count = len(existing_photo_keys) - len(removed_photo_keys)

        if remaining_count + len(new_photos) > len(ProductPayload.PHOTO_KEYS):
            form.add_error(
                "photo",
                "A product can have a maximum of five photos.",
            )
        else:
            payload = _build_payload(cleaned)

            for key in ProductPayload.PHOTO_KEYS:
                payload[key] = product.get(key)

            for key in removed_photo_keys:
                payload[key] = None

            available_keys = [
                key for key in ProductPayload.PHOTO_KEYS
                if payload[key] is None
            ]

            uploaded_paths = []
            old_photo_urls = [
                product[key]
                for key in removed_photo_keys
                if product.get(key)
            ]

            try:
                for uploaded_file, photo_key in zip(new_photos, available_keys):
                    saved = image_uploads.save_image(
                        uploaded_file,
                        request,
                        prefix=photo_key,
                    )
                    uploaded_paths.append(saved["path"])
                    payload[photo_key] = saved["url"]

            except UploadError as exc:
                for path in uploaded_paths:
                    Path(path).unlink(missing_ok=True)

                form.add_error("photo", str(exc))

            else:
                update_result = update_product(product_id, payload)

                if not update_result.get("success"):
                    for path in uploaded_paths:
                        Path(path).unlink(missing_ok=True)

                    return HttpResponse(
                        update_result.get("error", "Unable to update product."),
                        status=502,
                    )

                for old_url in old_photo_urls:
                    image_uploads.delete_by_url(old_url, request)

                messages.success(request, "Product updated successfully.")
                return HttpResponseRedirect(
                    f"/admin/edit-product/{product_id}/"
                )

    if request.method == "POST":
        product = _display_product(product, request.POST)

        removed_photo_keys = [
            key for key in existing_photo_keys
            if request.POST.get(f"remove_{key}")
        ]

    brand_result = fetch_distinct_brands()
    brands = (
        brand_result.get("data") or []
        if brand_result.get("success")
        else []
    )

    current_brand = product.get("brand")
    if current_brand and current_brand not in brands:
        brands.append(current_brand)

    context = {
        **admin_site.each_context(request),
        "title": f"Edit product #{product_id}",
        "categories": CATEGORIES,
        "brands": brands,
        "product": product,
        "product_id": product_id,
        "photo_slots": photo_slots,
        "removed_photo_keys": removed_photo_keys,
        "form": form,
        "is_edit": True,
    }

    return TemplateResponse(
        request,
        "admin/inventory/create.html",
        context,
    )
