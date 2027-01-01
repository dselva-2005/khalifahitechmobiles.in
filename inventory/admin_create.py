from pathlib import Path

from django.http import JsonResponse
from django.template.response import TemplateResponse

from core.services.uploads import UploadError, image_uploads
from inventory.payloads import ProductPayload, post_string
from inventory.services import create_product, fetch_distinct_brands


CATEGORIES = (
    "Mobile",
    "Tablet",
    "TV",
    "Smartwatch",
    "AC",
    "Washing Machine",
    "Fridge",
    "Home Theater",
    "Water Heater",
    "Water Purifier",
)


def product_create(request):
    from core.admin_site import admin_site

    brand_result = fetch_distinct_brands()
    brands = (
        brand_result.get("data") or []
        if brand_result.get("success")
        else []
    )

    context = {
        **admin_site.each_context(request),
        "title": "Add product",
        "categories": CATEGORIES,
        "brands": brands,
    }

    if request.method == "GET":
        return TemplateResponse(
            request,
            "admin/inventory/create.html",
            context,
        )

    category = post_string(request.POST, "category")
    brand = post_string(request.POST, "brand")
    model = post_string(request.POST, "model")

    if category not in CATEGORIES or not brand or not model:
        return JsonResponse(
            {
                "success": False,
                "error": "A valid category, brand and model are required.",
            },
            status=400,
        )

    saved_paths = []
    photo_urls = {}
    upload_errors = []

    try:
        image_uploads.directory.mkdir(parents=True, exist_ok=True)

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

        if not photo_urls.get("photo"):
            raise ValueError(
                "The main product photo is required. "
                + " ".join(upload_errors)
            )

        data = ProductPayload.build_base_fields(request.POST)
        data["category"] = category

        for key, url in photo_urls.items():
            data[key] = url

        data = ProductPayload.apply_category_rules(
            data,
            category,
            map_simple_price_from_ram1=True,
        )

        result = create_product(data)

        if not result.get("success"):
            raise RuntimeError(
                result.get("error", "Failed to create product record.")
            )

    except (ValueError, RuntimeError, OSError) as exc:
        for path in saved_paths:
            try:
                Path(path).unlink(missing_ok=True)
            except OSError:
                pass

        return JsonResponse(
            {"success": False, "error": str(exc)},
            status=400,
        )

    message = "Product uploaded successfully."
    if upload_errors:
        message += " Warnings: " + "; ".join(upload_errors)

    return JsonResponse({"success": True, "message": message})
