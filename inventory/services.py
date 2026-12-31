import re
from urllib.parse import quote
from inventory.payloads import ProductPayload
from core.integrations.supabase import supabase


def fetch_stock(product_id=None):
    """Fetch all products or one product by its numeric ID."""
    path = f"{quote(supabase.table, safe='')}?select=*"

    if product_id is not None:
        path += f"&id=eq.{product_id}&limit=1"
    else:
        path += "&order=id.desc"

    result = supabase.request("GET", path)

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "error": supabase.extract_error(
                result,
                "Failed to fetch stock data.",
            ),
        }

    rows = result.get("data") or []

    return {
        "success": True,
        "data": (
            rows[0] if rows else None
        ) if product_id is not None else rows,
    }


def fetch_distinct_brands():
    """Fetch and naturally sort unique, non-empty brand names."""
    path = f"{quote(supabase.table, safe='')}?select=brand"
    result = supabase.request("GET", path)

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "error": supabase.extract_error(
                result,
                "Failed to fetch brands.",
            ),
        }

    brands = []
    seen = set()

    for row in result.get("data") or []:
        if not isinstance(row, dict):
            continue

        brand = row.get("brand")

        if isinstance(brand, str):
            name = brand.strip()

            if name and name not in seen:
                seen.add(name)
                brands.append(name)

    def natural_sort_key(value):
        return [
            (1, int(part)) if part.isdigit() else (0, part.casefold())
            for part in re.split(r"(\d+)", value)
        ]

    brands.sort(key=natural_sort_key)

    return {
        "success": True,
        "data": brands,
    }


def create_product(data):
    """Insert a product into the configured Supabase products table."""
    table = quote(supabase.table, safe="")

    result = supabase.request(
        "POST",
        table,
        payload=data,
        prefer="return=minimal",
    )

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "error": supabase.extract_error(
                result,
                "Failed to create product record.",
            ),
        }

    return {
        "success": True,
    }

def fetch_product_for_update(product_id):
    """Fetch the category and existing photo URLs before updating."""
    columns = ["category", "photo", "photo2", "photo3", "photo4", "photo5"]

    path = (
        f"{quote(supabase.table, safe='')}"
        f"?select={','.join(columns)}"
        f"&id=eq.{quote(str(product_id), safe='')}"
        "&limit=1"
    )

    result = supabase.request("GET", path)

    if not result["ok"]:
        return {
            "success": False,
            "data": None,
        }

    rows = result.get("data") or []

    return {
        "success": bool(rows),
        "data": rows[0] if rows else None,
    }


def update_product(product_id, data):
    """Update a product in the configured Supabase products table."""
    path = (
        f"{quote(supabase.table, safe='')}"
        f"?id=eq.{quote(str(product_id), safe='')}"
    )

    result = supabase.request(
        "PATCH",
        path,
        payload=data,
        prefer="return=representation",
    )

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "error": supabase.extract_error(
                result,
                "Failed to update product.",
            ),
        }

    return {
        "success": True,
    }

def fetch_product_photo(product_id, photo_key):
    """Fetch one photo reference from a product."""
    path = (
        f"{quote(supabase.table, safe='')}"
        f"?select={quote(photo_key, safe='')}"
        f"&id=eq.{quote(str(product_id), safe='')}"
        "&limit=1"
    )

    result = supabase.request("GET", path)

    if not result["ok"]:
        return {
            "success": False,
            "data": None,
        }

    rows = result.get("data") or []

    return {
        "success": bool(rows),
        "data": rows[0] if rows else None,
    }


def clear_product_photo(product_id, photo_key):
    """Clear a photo reference without deleting the product."""
    path = (
        f"{quote(supabase.table, safe='')}"
        f"?id=eq.{quote(str(product_id), safe='')}"
    )

    result = supabase.request(
        "PATCH",
        path,
        payload={photo_key: None},
        prefer="return=minimal",
    )

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "error": supabase.extract_error(
                result,
                "Failed to remove photo reference.",
            ),
        }

    return {"success": True}


def fetch_product_photos_for_deletion(product_id):
    """Fetch all photo references before deleting a product."""
    columns = ",".join(ProductPayload.PHOTO_KEYS)

    path = (
        f"{quote(supabase.table, safe='')}"
        f"?select={columns}"
        f"&id=eq.{quote(str(product_id), safe='')}"
        "&limit=1"
    )

    result = supabase.request("GET", path)

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "error": supabase.extract_error(
                result,
                "Failed to fetch product before deletion.",
            ),
            "data": None,
        }

    rows = result.get("data") or []

    if not rows:
        return {
            "success": False,
            "status": 404,
            "error": "Product not found.",
            "data": None,
        }

    return {
        "success": True,
        "data": rows[0],
    }


def delete_product_record(product_id):
    """Delete the product record from Supabase."""
    path = (
        f"{quote(supabase.table, safe='')}"
        f"?id=eq.{quote(str(product_id), safe='')}"
    )

    result = supabase.request(
        "DELETE",
        path,
        prefer="return=minimal",
    )

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "error": supabase.extract_error(
                result,
                "Failed to delete product.",
            ),
        }

    return {"success": True}