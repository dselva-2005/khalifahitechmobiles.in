
import os
import re
import secrets
from pathlib import Path
from urllib.parse import unquote, urlsplit

from django.conf import settings
from PIL import Image, UnidentifiedImageError


ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}

ALLOWED_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "GIF": "image/gif",
    "WEBP": "image/webp",
}


class UploadError(ValueError):
    """Raised when an uploaded image is invalid or cannot be saved."""


class ImageUploadService:
    def __init__(self):
        self.relative_directory = os.getenv(
            "UPLOAD_DIR_PRODUCTS", "uploads"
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
            raise RuntimeError("Invalid product upload directory.")

        self.directory = (settings.BASE_DIR / relative_path).resolve()

        if not self.directory.is_relative_to(settings.BASE_DIR.resolve()):
            raise RuntimeError("Product upload directory is outside BASE_DIR.")

    @staticmethod
    def _safe_name(filename):
        original_name = Path(filename or "image").stem
        safe_name = re.sub(r"[^A-Za-z0-9_-]", "", original_name)[:48]
        return safe_name or "image"

    @staticmethod
    def _safe_prefix(prefix):
        return re.sub(r"[^A-Za-z0-9_-]", "", prefix or "")[:32]


    def _validate_image(self, uploaded_file, extension):
        try:
            uploaded_file.seek(0)

            with Image.open(uploaded_file) as image:
                image_format = image.format
                image.verify()

            uploaded_file.seek(0)

        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise UploadError(
                "Uploaded file is not a valid image."
            ) from exc

        expected_extensions = {
            "JPEG": {"jpg", "jpeg"},
            "PNG": {"png"},
            "GIF": {"gif"},
            "WEBP": {"webp"},
        }

        if extension not in expected_extensions.get(image_format, set()):
            raise UploadError(
                "Uploaded file is not a valid image."
            )

    def save_image(self, uploaded_file, request, prefix="img"):
        if uploaded_file is None:
            raise UploadError("Invalid uploaded file.")

        extension = Path(
            uploaded_file.name or ""
        ).suffix.lower().lstrip(".")

        if uploaded_file.size <= 0 or uploaded_file.size > self.max_bytes:
            raise UploadError(
                "File size exceeds the allowed limit."
            )

        if extension not in ALLOWED_EXTENSIONS:
            raise UploadError("Unsupported image extension.")

        self._validate_image(uploaded_file, extension)

        try:
            self.directory.mkdir(parents=True, exist_ok=True)

            if not os.access(self.directory, os.W_OK):
                raise UploadError(
                    "Upload directory is not writable."
                )

            image_id = secrets.token_hex(8)
            safe_prefix = self._safe_prefix(prefix)
            safe_name = self._safe_name(uploaded_file.name)

            if safe_prefix:
                filename = (
                    f"{safe_prefix}_{image_id}_{safe_name}.{extension}"
                )
            else:
                filename = f"{image_id}.{extension}"

            destination = self.directory / filename

            with destination.open("xb") as destination_file:
                for chunk in uploaded_file.chunks():
                    destination_file.write(chunk)

            destination.chmod(0o644)

        except UploadError:
            raise
        except OSError as exc:
            if "destination" in locals():
                destination.unlink(missing_ok=True)

            raise UploadError(
                "Failed to save uploaded image."
            ) from exc

        public_url = request.build_absolute_uri(
            f"/{self.relative_directory}/{filename}"
        )

        return {
            "id": image_id,
            "filename": filename,
            "path": str(destination),
            "url": public_url,
        }


    def delete_by_url(self, image_url, request):
        if not image_url:
            return False

        parsed = urlsplit(image_url)

        allowed_hosts = {
            request.get_host().lower(),
        }

        app_url = os.getenv("APP_URL", "").strip()

        if app_url:
            configured_host = urlsplit(app_url).netloc.lower()
            if configured_host:
                allowed_hosts.add(configured_host)

        if parsed.netloc.lower() not in allowed_hosts:
            return False

        expected_prefix = f"/{self.relative_directory}/"

        if not parsed.path.startswith(expected_prefix):
            return False

        filename = Path(unquote(parsed.path)).name

        if not filename or filename in {".", ".."}:
            return False

        target = (self.directory / filename).resolve()

        if target.parent != self.directory:
            return False

        if not target.is_file():
            return False

        try:
            target.unlink()
            return True
        except OSError:
            return False


image_uploads = ImageUploadService()
