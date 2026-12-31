
from unittest.mock import patch

from django.test import TestCase, override_settings


@override_settings(ALLOWED_HOSTS=["testserver"])
class StockDeletionTests(TestCase):
    def setUp(self):
        session = self.client.session
        session["admin_authenticated"] = True
        session.save()

    @patch("inventory.views.image_uploads.delete_by_url")
    @patch("inventory.views.clear_product_photo")
    @patch("inventory.views.fetch_product_photo")
    def test_delete_photo_success(
        self,
        mock_fetch,
        mock_clear,
        mock_delete_file,
    ):
        mock_fetch.return_value = {
            "success": True,
            "data": {
                "photo": "http://testserver/uploads/product.jpg",
            },
        }
        mock_clear.return_value = {"success": True}

        response = self.client.post(
            "/api/stock/delete-photo.php",
            {
                "productId": "123",
                "photoKey": "photo",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message"], "Photo deleted successfully.")

        mock_fetch.assert_called_once_with("123", "photo")
        mock_clear.assert_called_once_with("123", "photo")
        mock_delete_file.assert_called_once_with(
            "http://testserver/uploads/product.jpg",
            response.wsgi_request,
        )

    @patch("inventory.views.image_uploads.delete_by_url")
    @patch("inventory.views.clear_product_photo")
    @patch("inventory.views.fetch_product_photo")
    def test_delete_photo_not_found(
        self,
        mock_fetch,
        mock_clear,
        mock_delete_file,
    ):
        mock_fetch.return_value = {
            "success": False,
            "data": None,
        }

        response = self.client.post(
            "/api/stock/delete-photo.php",
            {
                "productId": "123",
                "photoKey": "photo",
            },
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["error"],
            "Product photo record not found.",
        )

        mock_clear.assert_not_called()
        mock_delete_file.assert_not_called()

    @patch("inventory.views.image_uploads.delete_by_url")
    @patch("inventory.views.clear_product_photo")
    @patch("inventory.views.fetch_product_photo")
    def test_delete_photo_database_failure_preserves_file(
        self,
        mock_fetch,
        mock_clear,
        mock_delete_file,
    ):
        mock_fetch.return_value = {
            "success": True,
            "data": {
                "photo": "http://testserver/uploads/product.jpg",
            },
        }
        mock_clear.return_value = {
            "success": False,
            "status": 500,
            "error": "Database update failed.",
        }

        response = self.client.post(
            "/api/stock/delete-photo.php",
            {
                "productId": "123",
                "photoKey": "photo",
            },
        )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json()["error"],
            "Database update failed.",
        )

        mock_delete_file.assert_not_called()

    @patch("inventory.views.image_uploads.delete_by_url")
    @patch("inventory.views.delete_product_record")
    @patch("inventory.views.fetch_product_photos_for_deletion")
    def test_delete_product_success(
        self,
        mock_fetch,
        mock_delete,
        mock_delete_file,
    ):
        mock_fetch.return_value = {
            "success": True,
            "data": {
                "photo": "http://testserver/uploads/one.jpg",
                "photo2": "http://testserver/uploads/two.jpg",
                "photo3": None,
                "photo4": None,
                "photo5": None,
            },
        }
        mock_delete.return_value = {"success": True}

        response = self.client.post(
            "/api/stock/delete.php",
            {"productId": "123"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["message"],
            "Product deleted successfully.",
        )

        mock_fetch.assert_called_once_with("123")
        mock_delete.assert_called_once_with("123")

        self.assertEqual(mock_delete_file.call_count, 2)
        mock_delete_file.assert_any_call(
            "http://testserver/uploads/one.jpg",
            response.wsgi_request,
        )
        mock_delete_file.assert_any_call(
            "http://testserver/uploads/two.jpg",
            response.wsgi_request,
        )

    @patch("inventory.views.image_uploads.delete_by_url")
    @patch("inventory.views.delete_product_record")
    @patch("inventory.views.fetch_product_photos_for_deletion")
    def test_delete_product_not_found(
        self,
        mock_fetch,
        mock_delete,
        mock_delete_file,
    ):
        mock_fetch.return_value = {
            "success": False,
            "status": 404,
            "error": "Product not found.",
            "data": None,
        }

        response = self.client.post(
            "/api/stock/delete.php",
            {"productId": "123"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["error"],
            "Product not found.",
        )

        mock_delete.assert_not_called()
        mock_delete_file.assert_not_called()

    @patch("inventory.views.image_uploads.delete_by_url")
    @patch("inventory.views.delete_product_record")
    @patch("inventory.views.fetch_product_photos_for_deletion")
    def test_delete_product_database_failure_preserves_files(
        self,
        mock_fetch,
        mock_delete,
        mock_delete_file,
    ):
        mock_fetch.return_value = {
            "success": True,
            "data": {
                "photo": "http://testserver/uploads/one.jpg",
                "photo2": None,
                "photo3": None,
                "photo4": None,
                "photo5": None,
            },
        }
        mock_delete.return_value = {
            "success": False,
            "status": 500,
            "error": "Database deletion failed.",
        }

        response = self.client.post(
            "/api/stock/delete.php",
            {"productId": "123"},
        )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json()["error"],
            "Database deletion failed.",
        )

        mock_delete_file.assert_not_called()

    def test_delete_photo_rejects_invalid_photo_key(self):
        response = self.client.post(
            "/api/stock/delete-photo.php",
            {
                "productId": "123",
                "photoKey": "invalid",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["error"],
            "Invalid photo slot.",
        )

    def test_delete_product_rejects_invalid_product_id(self):
        response = self.client.post(
            "/api/stock/delete.php",
            {"productId": "abc"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["error"],
            "Invalid product ID.",
        )
