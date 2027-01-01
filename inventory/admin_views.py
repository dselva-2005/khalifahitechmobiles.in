from django.core.paginator import Paginator
from django.template.response import TemplateResponse
from django.utils.dateparse import parse_date, parse_datetime

from inventory.payloads import ProductPayload
from inventory.services import fetch_stock


def _as_number(value):
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _prepare_product(product):
    category = product.get("category") or ""
    is_mobile = category == "Mobile"

    photo_urls = [
        product.get(key)
        for key in ProductPayload.PHOTO_KEYS
        if isinstance(product.get(key), str) and product.get(key).strip()
    ]

    if is_mobile:
        variants = [
            {
                "name": product.get(f"ram{index}"),
                "mrp": product.get(f"ram{index}mrp"),
                "price": product.get(f"ram{index}khalifa"),
            }
            for index in range(1, 4)
            if product.get(f"ram{index}")
        ]
        mrp = product.get("ram1mrp")
        price = product.get("ram1khalifa")
    else:
        variants = []
        mrp = product.get("mrptext")
        price = product.get("pricetext")

    created_at = (
        product.get("created_at")
        or product.get("createdAt")
        or product.get("date")
    )

    return {
        "id": product.get("id"),
        "category": category,
        "brand": product.get("brand") or "",
        "model": product.get("model") or "",
        "variants": variants,
        "mrp": mrp,
        "price": price,
        "photo": photo_urls[0] if photo_urls else None,
        "photo_count": len(photo_urls),
        "created_at": created_at,
    }


def inventory_list(request):
    result = fetch_stock()

    context = {
        "title": "Product inventory",
        "opts": None,
        "products": [],
        "categories": [],
        "brands": [],
        "query": request.GET.get("q", "").strip(),
        "selected_category": request.GET.get("category", "").strip(),
        "selected_brand": request.GET.get("brand", "").strip(),
        "error": None,
    }

    if not result["success"]:
        context["error"] = result.get("error", "Unable to load product inventory.")
        return TemplateResponse(
            request,
            "admin/inventory/list.html",
            context,
        )

    rows = result.get("data") or []
    products = [
        _prepare_product(row)
        for row in rows
        if isinstance(row, dict)
    ]

    categories = sorted({
        product["category"]
        for product in products
        if product["category"]
    }, key=str.casefold)

    brands = sorted({
        product["brand"]
        for product in products
        if product["brand"]
    }, key=str.casefold)

    query = context["query"].casefold()
    category = context["selected_category"]
    brand = context["selected_brand"]

    filtered = []
    for product in products:
        if category and product["category"] != category:
            continue

        if brand and product["brand"] != brand:
            continue

        searchable = " ".join(
            str(product.get(key) or "")
            for key in ("id", "category", "brand", "model")
        ).casefold()

        if query and query not in searchable:
            continue

        filtered.append(product)

    paginator = Paginator(filtered, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    context.update({
        "products": page_obj.object_list,
        "page_obj": page_obj,
        "categories": categories,
        "brands": brands,
        "total_count": len(products),
        "filtered_count": len(filtered),
    })

    return TemplateResponse(
        request,
        "admin/inventory/list.html",
        context,
    )
