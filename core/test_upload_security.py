import os
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from django.test import RequestFactory

from core.services.uploads import (
    ImageUploadService,
    resolve_local_upload,
)
from legacy_api.banner_services import (
    BannerUploadService,
)


class UploadSecurityTests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.directory = Path(self.temp_dir.name) / "uploads"
        self.directory.mkdir()

        self.outside_directory = Path(self.temp_dir.name) / "outside"
        self.outside_directory.mkdir()

        self.factory = RequestFactory()
        self.request = self.factory.get(
            "/",
            HTTP_HOST="testserver",
        )

        self.service = ImageUploadService.__new__(
            ImageUploadService
        )
        self.service.directory = self.directory
        self.service.relative_directory = "uploads"

        self.banner_service = BannerUploadService.__new__(
            BannerUploadService
        )
        self.banner_service.directory = self.directory
        self.banner_service.relative_directory = "uploads"

    def make_file(self, name, content=b"test"):
        path = self.directory / name
        path.write_bytes(content)
        return path

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_delete_valid_product_image(self):
        image = self.make_file("photo3_123456_test.webp")

        url = f"http://testserver/uploads/{image.name}"

        result = self.service.delete_by_url(url, self.request)

        self.assertTrue(result)
        self.assertFalse(image.exists())

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_reject_external_host(self):
        image = self.make_file("photo_test.webp")

        url = f"http://attacker.example/uploads/{image.name}"

        result = self.service.delete_by_url(url, self.request)

        self.assertFalse(result)
        self.assertTrue(image.exists())

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_reject_parent_directory_traversal(self):
        outside_file = self.outside_directory / "secret.webp"
        outside_file.write_bytes(b"important")

        urls = [
            "http://testserver/uploads/../outside/secret.webp",
            "http://testserver/uploads/%2e%2e%2foutside%2fsecret.webp",
        ]

        for url in urls:
            with self.subTest(url=url):
                result = self.service.delete_by_url(
                    url,
                    self.request,
                )

                self.assertFalse(result)
                self.assertTrue(outside_file.exists())

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_reject_nested_path(self):
        image = self.make_file("photo.webp")

        url = "http://testserver/uploads/nested/photo.webp"

        result = self.service.delete_by_url(url, self.request)

        self.assertFalse(result)
        self.assertTrue(image.exists())

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_reject_symlink_to_external_file(self):
        outside_file = self.outside_directory / "secret.webp"
        outside_file.write_bytes(b"important")

        link = self.directory / "photo.webp"

        try:
            link.symlink_to(outside_file)
        except OSError:
            self.skipTest("Symlinks are unavailable.")

        url = "http://testserver/uploads/photo.webp"

        result = self.service.delete_by_url(url, self.request)

        self.assertFalse(result)
        self.assertTrue(outside_file.exists())
        self.assertTrue(link.is_symlink())

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_reject_symlink_to_internal_file(self):
        original = self.make_file("original.webp")

        link = self.directory / "photo.webp"

        try:
            link.symlink_to(original)
        except OSError:
            self.skipTest("Symlinks are unavailable.")

        url = "http://testserver/uploads/photo.webp"

        result = self.service.delete_by_url(url, self.request)

        self.assertFalse(result)
        self.assertTrue(original.exists())
        self.assertTrue(link.is_symlink())

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_reject_invalid_banner_key(self):
        image = self.make_file("banner1_123456.png")

        url = f"http://testserver/uploads/{image.name}"

        result = self.banner_service.delete_by_url(
            url,
            self.request,
            "banner4",
        )

        self.assertFalse(result)
        self.assertTrue(image.exists())

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_reject_mismatched_banner_prefix(self):
        image = self.make_file("banner2_123456.png")

        url = f"http://testserver/uploads/{image.name}"

        result = self.banner_service.delete_by_url(
            url,
            self.request,
            "banner1",
        )

        self.assertFalse(result)
        self.assertTrue(image.exists())

    @patch.dict(os.environ, {"APP_URL": ""})
    def test_delete_valid_banner(self):
        image = self.make_file("banner1_1760188274.png")

        url = f"http://testserver/uploads/{image.name}"

        result = self.banner_service.delete_by_url(
            url,
            self.request,
            "banner1",
        )

        self.assertTrue(result)
        self.assertFalse(image.exists())

    def test_delete_banner_rollback_file_inside_directory(self):
        image = self.make_file("banner1_123456.png")

        result = self.banner_service.delete(str(image))

        self.assertTrue(result)
        self.assertFalse(image.exists())


    def test_reject_banner_rollback_file_outside_directory(self):
        outside_file = self.outside_directory / "important.png"
        outside_file.write_bytes(b"important")

        result = self.banner_service.delete(str(outside_file))

        self.assertFalse(result)
        self.assertTrue(outside_file.exists())


    def test_reject_banner_rollback_symlink(self):
        original = self.make_file("original.png")
        link = self.directory / "banner1_123456.png"

        try:
            link.symlink_to(original)
        except OSError:
            self.skipTest("Symlinks are unavailable.")

        result = self.banner_service.delete(str(link))

        self.assertFalse(result)
        self.assertTrue(original.exists())
        self.assertTrue(link.is_symlink())
