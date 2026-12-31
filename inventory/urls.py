from django.urls import path

from inventory import views

urlpatterns = [
    path("index.php", views.stock_index, name="stock-index"),
    path("create.php", views.stock_create, name="stock-create"),
    path("update.php", views.stock_update, name="stock-update"),
    path("delete-photo.php", views.stock_delete_photo, name="stock-delete-photo"),
    path("delete.php", views.stock_delete, name="stock-delete"),
]