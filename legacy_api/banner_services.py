import os
import time
from pathlib import Path
from urllib.parse import quote

from django.conf import settings
from core.integrations.supabase import supabase
from core.services.uploads import UploadError
from PIL import Image, UnidentifiedImageError


BANNER_KEYS = ("banner1", "banner2", "banner3")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}

ALLOWED_FORMATS = {
    "JPEG": {"jpg", "jpeg"},
    "PNG": {"png"},
    "GIF": {"gif"},
    "WEBP": {"webp"},
}


class BannerUploadService:
    def __init__(self):
        self.relative_directory = os.getenv(
            "UPLOAD_DIR_WEB_BANNERS", "webbanner"
        ).strip("/")

        self.max_bytes = int(
            os.getenv("UPLOAD_MAX_BYTES", "5242880")
        )

        relative_path = Path(self.relative_directory)

        if (
            not self.relative_directory
            or relative_path.is_absolute()
            or ".." in relative_path.parts
        ):
            raise RuntimeError("Invalid banner upload directory.")

        self.directory = (settings.BASE_DIR / relative_path).resolve()

        if not self.directory.is_relative_to(settings.BASE_DIR.resolve()):
            raise RuntimeError("Banner upload directory is outside BASE_DIR.")

    def save(self, uploaded_file, request, banner_key):
        if uploaded_file is None:
            raise UploadError("No banner image file uploaded.")

        extension = Path(uploaded_file.name or "").suffix.lower().lstrip(".")

        if uploaded_file.size <= 0 or uploaded_file.size > self.max_bytes:
            raise UploadError("File size exceeds the allowed limit.")

        if extension not in ALLOWED_EXTENSIONS:
            raise UploadError("Unsupported image extension.")

        try:
            uploaded_file.seek(0)

            with Image.open(uploaded_file) as image:
                image_format = image.format
                image.verify()

            uploaded_file.seek(0)

        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise UploadError("Uploaded file is not a valid image.") from exc

        if extension not in ALLOWED_FORMATS.get(image_format, set()):
            raise UploadError("Uploaded file is not a valid image.")

        self.directory.mkdir(parents=True, exist_ok=True)

        if not os.access(self.directory, os.W_OK):
            raise UploadError("Upload directory is not writable.")

        filename = f"{banner_key}_{int(time.time())}.{extension}"
        destination = self.directory / filename

        try:
            with destination.open("wb") as output:
                for chunk in uploaded_file.chunks():
                    output.write(chunk)

            destination.chmod(0o644)

        except OSError as exc:
            destination.unlink(missing_ok=True)
            raise UploadError("Failed to save banner image.") from exc

        url = request.build_absolute_uri(
            f"/{self.relative_directory}/{filename}"
        )

        return {
            "filename": filename,
            "path": str(destination),
            "url": url,
        }

    @staticmethod
    def delete(path):
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            pass


banner_uploads = BannerUploadService()


def _banner_table():
    return os.getenv("SUPABASE_TABLE_BANNERS", "banners")


def fetch_banners():
    table = quote(_banner_table(), safe="")

    result = supabase.request(
        "GET",
        f"{table}?id=eq.1&select=*&limit=1",
        prefer="return=minimal",
    )

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "message": supabase.extract_error(
                result, "Failed to fetch banners."
            ),
        }

    rows = result.get("data") or []

    if not rows:
        return {
            "success": False,
            "status": 404,
            "message": "No banner configuration found.",
        }

    return {
        "success": True,
        "data": rows[0],
    }


def update_banner(banner_key, image_url):
    table = quote(_banner_table(), safe="")

    result = supabase.request(
        "PATCH",
        f"{table}?id=eq.1",
        {banner_key: image_url},
        prefer="return=minimal",
    )

    if not result["ok"]:
        return {
            "success": False,
            "status": result["status"] or 500,
            "message": supabase.extract_error(
                result, "Image uploaded but database update failed."
            ),
        }

    return {"success": True}