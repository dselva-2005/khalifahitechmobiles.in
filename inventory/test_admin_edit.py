from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings


@override_settings(
    ALLOWED_HOSTS=["testserver"],
    DJANGO_ADMIN_EMAILS=frozenset({"admin@example.com"}),
)
class ProductEditViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="unused-password",
            is_staff=True,
            is_active=True,
        )
        self.client.force_login(self.user)

    @patch("inventory.admin_edit.fetch_distinct_brands")
    @patch("inventory.admin_edit.fetch_stock")
    def test_edit_page_loads_product(self, mock_fetch_stock, mock_brands):
        product = {
            "id": 42,
            "category": "Mobile",
            "brand": "Samsung",
            "model": "Galaxy S25",
            "description": "Test description",
            "Color": "Black",
            "ram1": "8GB/256GB",
            "ram1mrp": 80000,
            "ram1khalifa": 75000,
            "emi": "yes",
            "3mi": "No Cost",
            "photo": "https://example.com/photo.jpg",
            "photo2": None,
            "photo3": None,
            "photo4": None,
            "photo5": None,
        }
        mock_fetch_stock.return_value = {
            "success": True,
            "data": product,
        }
        mock_brands.return_value = {
            "success": True,
            "data": ["Apple", "Samsung"],
        }

        response = self.client.get("/admin/edit-product/42/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["product"], product)
        self.assertContains(response, 'value="Galaxy S25"')
        self.assertContains(response, 'value="Black"')
        self.assertContains(response, 'value="8GB/256GB"')
        self.assertContains(response, 'value="80000"')
        self.assertContains(response, 'Test description')
        self.assertContains(response, 'https://example.com/photo.jpg')
        self.assertContains(response, 'value="yes" checked')
        self.assertEqual(response.context["product_id"], "42")
        self.assertTrue(response.context["is_edit"])
        self.assertEqual(len(response.context["photo_slots"]), 1)
        mock_fetch_stock.assert_called_once_with("42")

    @patch("inventory.admin_edit.fetch_stock")
    def test_missing_product_returns_404(self, mock_fetch_stock):
        mock_fetch_stock.return_value = {
            "success": True,
            "data": None,
        }

        response = self.client.get("/admin/edit-product/42/")

        self.assertEqual(response.status_code, 404)

    @patch("inventory.admin_edit.fetch_stock")
    def test_supabase_failure_returns_502(self, mock_fetch_stock):
        mock_fetch_stock.return_value = {
            "success": False,
            "error": "Database unavailable.",
        }

        response = self.client.get("/admin/edit-product/42/")

        self.assertEqual(response.status_code, 502)
        self.assertContains(response, "Database unavailable.", status_code=502)

    def test_invalid_product_id_returns_400(self):
        response = self.client.get("/admin/edit-product/abc/")

        self.assertEqual(response.status_code, 400)

    @patch("inventory.admin_edit.update_product")
    @patch("inventory.admin_edit.fetch_distinct_brands")
    @patch("inventory.admin_edit.fetch_stock")
    def test_invalid_post_renders_form_without_updating(
        self, mock_fetch_stock, mock_brands, mock_update
    ):
        mock_fetch_stock.return_value = {
            "success": True,
            "data": {
                "id": 42,
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25",
                "photo": None,
                "photo2": None,
                "photo3": None,
                "photo4": None,
                "photo5": None,
            },
        }
        mock_brands.return_value = {
            "success": True,
            "data": ["Samsung"],
        }

        response = self.client.post("/admin/edit-product/42/", {})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        mock_update.assert_not_called()

    @patch("inventory.admin_edit.update_product")
    @patch("inventory.admin_edit.fetch_distinct_brands")
    @patch("inventory.admin_edit.fetch_stock")
    def test_valid_post_updates_product_and_redirects(
        self, mock_fetch_stock, mock_brands, mock_update
    ):
        mock_fetch_stock.return_value = {
            "success": True,
            "data": {
                "id": 42,
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25",
                "photo": "https://example.com/photo.jpg",
                "photo2": None,
                "photo3": None,
                "photo4": None,
                "photo5": None,
            },
        }
        mock_brands.return_value = {
            "success": True,
            "data": ["Samsung"],
        }
        mock_update.return_value = {"success": True}

        response = self.client.post(
            "/admin/edit-product/42/",
            {
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25 Updated",
                "description": "Updated description",
                "emi": "yes",
            },
        )

        self.assertRedirects(
            response,
            "/admin/edit-product/42/",
            fetch_redirect_response=False,
        )
        mock_update.assert_called_once()

        payload = mock_update.call_args.args[1]
        self.assertEqual(payload["model"], "Galaxy S25 Updated")
        self.assertEqual(payload["description"], "Updated description")
        self.assertEqual(payload["photo"], "https://example.com/photo.jpg")

    @patch("inventory.admin_edit.image_uploads.delete_by_url")
    @patch("inventory.admin_edit.update_product")
    @patch("inventory.admin_edit.fetch_distinct_brands")
    @patch("inventory.admin_edit.fetch_stock")
    def test_removing_photo_preserves_other_photos(
        self, mock_fetch_stock, mock_brands, mock_update, mock_delete
    ):
        first_photo = "https://example.com/photo1.jpg"
        second_photo = "https://example.com/photo2.jpg"

        mock_fetch_stock.return_value = {
            "success": True,
            "data": {
                "id": 42,
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25",
                "photo": first_photo,
                "photo2": second_photo,
                "photo3": None,
                "photo4": None,
                "photo5": None,
            },
        }
        mock_brands.return_value = {
            "success": True,
            "data": ["Samsung"],
        }
        mock_update.return_value = {"success": True}

        response = self.client.post(
            "/admin/edit-product/42/",
            {
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25",
                "emi": "no",
                "remove_photo": "on",
            },
        )

        self.assertRedirects(
            response,
            "/admin/edit-product/42/",
            fetch_redirect_response=False,
        )

        payload = mock_update.call_args.args[1]

        self.assertIsNone(payload["photo"])
        self.assertEqual(payload["photo2"], second_photo)

        mock_delete.assert_called_once_with(first_photo, mock_delete.call_args.args[1])

    @patch("inventory.admin_edit.image_uploads.delete_by_url")
    @patch("inventory.admin_edit.image_uploads.save_image")
    @patch("inventory.admin_edit.update_product")
    @patch("inventory.admin_edit.fetch_distinct_brands")
    @patch("inventory.admin_edit.fetch_stock")
    def test_uploading_photo_preserves_existing_photos(
        self, mock_fetch_stock, mock_brands, mock_update,
        mock_save, mock_delete
    ):
        from django.core.files.uploadedfile import SimpleUploadedFile

        first_photo = "https://example.com/photo1.jpg"
        second_photo = "https://example.com/photo2.jpg"
        new_photo = "https://example.com/photo3.jpg"

        mock_fetch_stock.return_value = {
            "success": True,
            "data": {
                "id": 42,
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25",
                "photo": first_photo,
                "photo2": second_photo,
                "photo3": None,
                "photo4": None,
                "photo5": None,
            },
        }
        mock_brands.return_value = {
            "success": True,
            "data": ["Samsung"],
        }
        mock_save.return_value = {
            "path": "/tmp/test-photo.jpg",
            "url": new_photo,
        }
        mock_update.return_value = {"success": True}

        uploaded_file = SimpleUploadedFile(
            "new-photo.jpg",
            b"fake-image-content",
            content_type="image/jpeg",
        )

        response = self.client.post(
            "/admin/edit-product/42/",
            {
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25",
                "emi": "no",
                "photo": uploaded_file,
            },
        )

        self.assertRedirects(
            response,
            "/admin/edit-product/42/",
            fetch_redirect_response=False,
        )

        payload = mock_update.call_args.args[1]

        self.assertEqual(payload["photo"], first_photo)
        self.assertEqual(payload["photo2"], second_photo)
        self.assertEqual(payload["photo3"], new_photo)

        mock_save.assert_called_once()
        mock_delete.assert_not_called()
        
    def test_unauthenticated_user_is_redirected(self):
        self.client.logout()

        response = self.client.get("/admin/edit-product/42/")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("/admin/login/"))

    @patch("inventory.admin_edit.image_uploads.delete_by_url")
    @patch("inventory.admin_edit.update_product")
    @patch("inventory.admin_edit.fetch_distinct_brands")
    @patch("inventory.admin_edit.fetch_stock")
    def test_photo_is_not_deleted_when_update_fails(
        self, mock_fetch_stock, mock_brands, mock_update, mock_delete
    ):
        photo = "https://example.com/photo1.jpg"

        mock_fetch_stock.return_value = {
            "success": True,
            "data": {
                "id": 42,
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25",
                "photo": photo,
                "photo2": None,
                "photo3": None,
                "photo4": None,
                "photo5": None,
            },
        }
        mock_brands.return_value = {
            "success": True,
            "data": ["Samsung"],
        }
        mock_update.return_value = {
            "success": False,
            "error": "Database unavailable.",
        }

        response = self.client.post(
            "/admin/edit-product/42/",
            {
                "category": "Mobile",
                "brand": "Samsung",
                "model": "Galaxy S25",
                "emi": "no",
                "remove_photo": "on",
            },
        )

        self.assertEqual(response.status_code, 502)
        mock_delete.assert_not_called()
