import os
import re

from django.http import JsonResponse

from core.services.auth import is_admin_authenticated
from core.services.uploads import image_uploads, UploadError

from inventory.payloads import ProductPayload, post_string
from inventory.services import (
    fetch_distinct_brands,
    fetch_stock,
    create_product,
    fetch_product_for_update,
    update_product,
    fetch_product_photo,
    clear_product_photo,
    fetch_product_photos_for_deletion,
    delete_product_record,
)
def _method_not_allowed():
    return JsonResponse(
        {
            "success": False,
            "error": "Method not allowed.",
        },
        status=405,
    )


def _unauthorized():
    return JsonResponse(
        {
            "success": False,
            "error": "Unauthorized. Please log in again.",
        },
        status=401,
    )


def _cleanup_uploaded_files(saved_paths):
    """Remove uploaded files when product creation fails."""
    for path in saved_paths:
        try:
            if os.path.isfile(path):
                os.unlink(path)
        except OSError:
            pass


def stock_index(request):
    if request.method != "GET":
        return _method_not_allowed()

    if not is_admin_authenticated(request):
        return _unauthorized()

    distinct = request.GET.get("distinct", "").strip().lower()

    if distinct == "brand":
        result = fetch_distinct_brands()

        if not result["success"]:
            return JsonResponse(
                {
                    "success": False,
                    "error": result["error"],
                },
                status=result["status"],
            )

        return JsonResponse({
            "success": True,
            "data": result["data"],
        })

    product_id = request.GET.get("id", "").strip()

    if product_id:
        if not re.fullmatch(r"[0-9]+", product_id):
            return JsonResponse(
                {
                    "success": False,
                    "error": "Invalid product ID format.",
                },
                status=400,
            )

        result = fetch_stock(product_id=product_id)
    else:
        result = fetch_stock()

    if not result["success"]:
        return JsonResponse(
            {
                "success": False,
                "error": result["error"],
            },
            status=result["status"],
        )

    return JsonResponse({
        "success": True,
        "data": result["data"],
    })


def stock_create(request):
    # Preserve PHP's method-before-authentication behavior.
    if request.method != "POST":
        return _method_not_allowed()

    if not is_admin_authenticated(request):
        return _unauthorized()

    # Ensure the upload directory exists and is writable.
    try:
        image_uploads.directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not os.access(image_uploads.directory, os.W_OK):
            raise OSError("Directory is not writable.")

    except OSError:
        return JsonResponse(
            {
                "success": False,
                "error": "Upload directory is not available or writable.",
            },
            status=500,
        )

    photo_urls = {}
    saved_paths = []
    upload_errors = []

    # Save the five possible product photos.
    for key in ProductPayload.PHOTO_KEYS:
        uploaded_file = request.FILES.get(key)

        if uploaded_file is None:
            photo_urls[key] = None
            continue

        try:
            result = image_uploads.save_image(
                uploaded_file,
                request,
                prefix=key,
            )

            photo_urls[key] = result["url"]
            saved_paths.append(result["path"])

        except UploadError as exc:
            photo_urls[key] = None
            upload_errors.append(f"{key}: {exc}")

    # The main product photo is mandatory.
    if photo_urls["photo"] is None:
        _cleanup_uploaded_files(saved_paths)

        if not upload_errors:
            message = "Main product photo is required."
        else:
            message = (
                "Main photo upload failed: "
                + " ".join(upload_errors)
            )

        return JsonResponse(
            {
                "success": False,
                "error": message,
            },
            status=400,
        )

    category = post_string(request.POST, "category")

    data = ProductPayload.build_base_fields(request.POST)
    data["category"] = category

    for key in ProductPayload.PHOTO_KEYS:
        data[key] = photo_urls[key]

    # Validate required fields.
    if not data["brand"] or not data["model"] or not category:
        _cleanup_uploaded_files(saved_paths)

        return JsonResponse(
            {
                "success": False,
                "error": "Category, brand, and model are required.",
            },
            status=400,
        )

    # Apply the same PHP category-specific field rules.
    data = ProductPayload.apply_category_rules(
        data,
        category,
        map_simple_price_from_ram1=True,
    )

    # Insert the product into Supabase.
    result = create_product(data)

    if not result["success"]:
        _cleanup_uploaded_files(saved_paths)

        return JsonResponse(
            {
                "success": False,
                "error": result["error"],
            },
            status=result["status"],
        )

    message = "Product uploaded successfully."

    if upload_errors:
        message += " Warnings: " + "; ".join(upload_errors)

    return JsonResponse({
        "success": True,
        "message": message,
    })

def stock_update(request):
    # Match PHP: validate method before authentication.
    if request.method != "POST":
        return _method_not_allowed()

    if not is_admin_authenticated(request):
        return _unauthorized()

    product_id = post_string(request.POST, "productId", "")

    if not re.fullmatch(r"[0-9]+", product_id):
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid product ID.",
            },
            status=400,
        )

    # Fetch the existing product and its photo slots.
    fetch_result = fetch_product_for_update(product_id)

    if not fetch_result["success"]:
        return JsonResponse(
            {
                "success": False,
                "error": "Product not found.",
            },
            status=404,
        )

    existing = fetch_result["data"]

    new_photo_urls = []
    upload_errors = []

    # The original HTML input is named new_photos[].
    new_photos = request.FILES.getlist("new_photos[]")

    for uploaded_file in new_photos:
        try:
            saved = image_uploads.save_image(
                uploaded_file,
                request,
                prefix="photo",
            )

            new_photo_urls.append(saved["url"])

        except UploadError as exc:
            upload_errors.append(str(exc))

    # Build the product fields from the submitted form.
    update_data = ProductPayload.build_base_fields(request.POST)

    if not update_data["brand"] or not update_data["model"]:
        return JsonResponse(
            {
                "success": False,
                "error": "Brand and model are required.",
            },
            status=400,
        )

    # Reconstruct photo_order[index] submitted by the frontend.
    photo_order_items = []

    for key in request.POST.keys():
        match = re.fullmatch(r"photo_order\[(\d+)\]", key)

        if match:
            photo_order_items.append(
                (int(match.group(1)), request.POST.get(key))
            )

    photo_order_items.sort(key=lambda item: item[0])

    if photo_order_items:
        reordered = []

        for _, old_key in photo_order_items:
            if (
                old_key in ProductPayload.PHOTO_KEYS
                and existing.get(old_key)
            ):
                reordered.append(existing[old_key])

        for index, key in enumerate(ProductPayload.PHOTO_KEYS):
            update_data[key] = (
                reordered[index] if index < len(reordered) else None
            )

    else:
        # No ordering submitted: preserve the existing photo slots.
        for key in ProductPayload.PHOTO_KEYS:
            update_data[key] = existing.get(key)

    # Fill empty photo slots with newly uploaded photos.
    for key in ProductPayload.PHOTO_KEYS:
        if not update_data[key] and new_photo_urls:
            update_data[key] = new_photo_urls.pop(0)

    if new_photo_urls:
        upload_errors.append(
            "Maximum of 5 photos allowed per product."
        )

    # Use the submitted category, or preserve the existing category.
    category = (
        post_string(request.POST, "category")
        or existing.get("category")
    )

    update_data = ProductPayload.apply_category_rules(
        update_data,
        category,
        map_simple_price_from_ram1=False,
    )

    # Update Supabase.
    result = update_product(product_id, update_data)

    if not result["success"]:
        return JsonResponse(
            {
                "success": False,
                "error": result["error"],
            },
            status=result["status"],
        )

    message = "Product updated successfully."

    if upload_errors:
        message += " Warnings: " + "; ".join(upload_errors)

    return JsonResponse({
        "success": True,
        "message": message,
    })


def stock_delete_photo(request):
    if request.method != "POST":
        return _method_not_allowed()

    if not is_admin_authenticated(request):
        return _unauthorized()

    product_id = post_string(request.POST, "productId", "")
    photo_key = post_string(request.POST, "photoKey", "")

    if not re.fullmatch(r"[0-9]+", product_id):
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid product ID.",
            },
            status=400,
        )

    if photo_key not in ProductPayload.PHOTO_KEYS:
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid photo slot.",
            },
            status=400,
        )

    # Fetch the existing photo URL.
    fetch_result = fetch_product_photo(product_id, photo_key)

    if not fetch_result["success"]:
        return JsonResponse(
            {
                "success": False,
                "error": "Product photo record not found.",
            },
            status=404,
        )

    photo_url = fetch_result["data"].get(photo_key)

    # Clear the database reference first.
    update_result = clear_product_photo(product_id, photo_key)

    if not update_result["success"]:
        return JsonResponse(
            {
                "success": False,
                "error": update_result["error"],
            },
            status=update_result["status"],
        )

    # Delete the physical file only after the reference is cleared.
    if isinstance(photo_url, str) and photo_url:
        image_uploads.delete_by_url(photo_url, request)

    return JsonResponse({
        "success": True,
        "message": "Photo deleted successfully.",
    })


def stock_delete(request):
    if request.method != "POST":
        return _method_not_allowed()

    if not is_admin_authenticated(request):
        return _unauthorized()

    product_id = post_string(request.POST, "productId", "")

    if not re.fullmatch(r"[0-9]+", product_id):
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid product ID.",
            },
            status=400,
        )

    # Fetch all existing photo URLs.
    fetch_result = fetch_product_photos_for_deletion(product_id)

    if not fetch_result["success"]:
        return JsonResponse(
            {
                "success": False,
                "error": fetch_result["error"],
            },
            status=fetch_result["status"],
        )

    existing = fetch_result["data"]

    photo_urls = []

    for key in ProductPayload.PHOTO_KEYS:
        url = existing.get(key)

        if isinstance(url, str) and url:
            photo_urls.append(url)

    # Delete the product record first.
    delete_result = delete_product_record(product_id)

    if not delete_result["success"]:
        return JsonResponse(
            {
                "success": False,
                "error": delete_result["error"],
            },
            status=delete_result["status"],
        )

    # Remove physical image files after successful database deletion.
    for url in photo_urls:
        image_uploads.delete_by_url(url, request)

    return JsonResponse({
        "success": True,
        "message": "Product deleted successfully.",
    })