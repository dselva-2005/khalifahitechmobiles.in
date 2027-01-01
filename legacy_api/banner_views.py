
from django.http import JsonResponse

from core.services.auth import is_admin_authenticated
from core.services.uploads import UploadError

from legacy_api.banner_services import (
    BANNER_KEYS,
    banner_uploads,
    fetch_banners,
    update_banner,
)


def banners_api(request):
    if request.method not in ("GET", "POST"):
        return JsonResponse(
            {
                "status": "error",
                "message": "Method not allowed.",
            },
            status=405,
        )

    if request.method == "GET":
        result = fetch_banners()

        if not result["success"]:
            return JsonResponse(
                {
                    "status": "error",
                    "message": result["message"],
                },
                status=result["status"],
            )

        return JsonResponse(
            {
                "status": "success",
                "data": result["data"],
            }
        )

    if not is_admin_authenticated(request):
        return JsonResponse(
            {
                "status": "error",
                "message": "Unauthorized. Please log in again.",
            },
            status=401,
        )

    uploaded_file = request.FILES.get("bannerImage")

    if uploaded_file is None:
        return JsonResponse(
            {
                "status": "error",
                "message": "No banner image file uploaded.",
            },
            status=400,
        )

    banner_id = request.POST.get("banner_id", "").strip()

    if banner_id not in BANNER_KEYS:
        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid banner slot specified.",
            },
            status=400,
        )

    # Retrieve the previous banner URL before replacing it.
    previous = fetch_banners()

    previous_url = (
        previous["data"].get(banner_id)
        if previous["success"]
        else None
    )

    try:
        saved = banner_uploads.save(
            uploaded_file,
            request,
            banner_id,
        )
    except UploadError as exc:
        return JsonResponse(
            {
                "status": "error",
                "message": str(exc),
            },
            status=400,
        )

    # Update the banner URL in Supabase.
    result = update_banner(banner_id, saved["url"])

    if not result["success"]:
        # Roll back the newly uploaded image.
        banner_uploads.delete(saved["path"])

        return JsonResponse(
            {
                "status": "error",
                "message": result["message"],
            },
            status=result["status"],
        )

    # Database update succeeded. Remove the previous local image.
    if previous_url and previous_url != saved["url"]:
        banner_uploads.delete_by_url(
            previous_url,
            request,
            banner_id,
        )

    return JsonResponse(
        {
            "status": "success",
            "message": "Banner updated successfully.",
            "new_url": saved["url"],
        }
    )
