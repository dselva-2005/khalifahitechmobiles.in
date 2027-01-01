import os
import secrets
import time

from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from django.conf import settings
from core.integrations.supabase import supabase
from core.services.uploads import (
    UploadError,
    validate_uploaded_image,
    resolve_local_upload,
)

BANNER_KEYS = ("banner1", "banner2", "banner3")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}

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

        if banner_key not in BANNER_KEYS:
            raise UploadError("Invalid banner key.")

        extension = Path(uploaded_file.name or "").suffix.lower().lstrip(".")

        if uploaded_file.size <= 0 or uploaded_file.size > self.max_bytes:
            raise UploadError("File size exceeds the allowed limit.")

        if extension not in ALLOWED_EXTENSIONS:
            raise UploadError("Unsupported image extension.")

        validate_uploaded_image(uploaded_file, extension)
        destination = None
        file_created = False

        try:
            self.directory.mkdir(parents=True, exist_ok=True)

            if not os.access(self.directory, os.W_OK):
                raise UploadError("Upload directory is not writable.")

            filename = (
                f"{banner_key}_{int(time.time())}_"
                f"{secrets.token_hex(4)}.{extension}"
            )

            destination = self.directory / filename

            with destination.open("xb") as output:
                file_created = True

                for chunk in uploaded_file.chunks():
                    output.write(chunk)

            destination.chmod(0o644)

        except UploadError:
            raise

        except OSError as exc:
            if file_created and destination is not None:
                try:
                    destination.unlink(missing_ok=True)
                except OSError:
                    pass

            raise UploadError("Failed to save banner image.") from exc

        url = request.build_absolute_uri(
            f"/{self.relative_directory}/{filename}"
        )

        return {
            "filename": filename,
            "path": str(destination),
            "url": url,
        }

    
    def delete_by_url(self, image_url, request, banner_key):
        if banner_key not in BANNER_KEYS:
            return False

        target = resolve_local_upload(
            image_url,
            request,
            self.directory,
            self.relative_directory,
        )

        if target is None:
            return False

        if not target.name.startswith(f"{banner_key}_"):
            return False

        if target.suffix.lower().lstrip(".") not in ALLOWED_EXTENSIONS:
            return False

        try:
            target.unlink()
            return True
        except OSError:
            return False

    def delete(self, path):
        if not path:
            return False

        try:
            candidate = Path(path)

            # Reject symlinks rather than following them.
            if candidate.is_symlink():
                return False

            base_directory = self.directory.resolve()
            target = candidate.resolve(strict=True)

            # Only allow direct files inside the banner directory.
            if target.parent != base_directory:
                return False

            if not target.is_file():
                return False

            target.unlink()
            return True

        except (OSError, ValueError):
            return False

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
