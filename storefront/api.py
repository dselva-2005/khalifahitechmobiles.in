from django.http import JsonResponse
from django.views.decorators.http import require_GET

from core.integrations.supabase import supabase


@require_GET
def products_api(request):
    product_id = request.GET.get("id", "").strip()

    if product_id and not product_id.isdigit():
        return JsonResponse(
            {"error": "Invalid product ID."},
            status=400,
        )

    try:
        products = supabase.get_products(
            product_id=int(product_id) if product_id else None
        )
        return JsonResponse(products, safe=False)

    except Exception:
        return JsonResponse(
            {"error": "Failed to fetch products."},
            status=500,
        )


@require_GET
def related_products_api(request):
    brand = request.GET.get("brand", "").strip()
    exclude_id = request.GET.get("exclude_id", "").strip()

    if not brand:
        return JsonResponse(
            {"error": "Brand is required."},
            status=400,
        )

    if exclude_id and not exclude_id.isdigit():
        return JsonResponse(
            {"error": "Invalid exclude_id."},
            status=400,
        )

    try:
        products = supabase.get_related_products(
            brand=brand,
            exclude_id=int(exclude_id) if exclude_id else None,
        )
        return JsonResponse(products, safe=False)

    except Exception:
        return JsonResponse(
            {"error": "Failed to fetch related products."},
            status=500,
        )