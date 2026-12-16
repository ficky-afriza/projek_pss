from django.contrib.auth import views as auth_views
from django.urls import path
from django.urls import reverse_lazy
from django.views.generic import TemplateView

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path(
        "docs/",
        TemplateView.as_view(template_name="store/api_docs.html"),
        name="api_docs",
    ),
    path("docs/admin/", views.admin_orders, name="docs_admin"),
    path("produk/<int:product_id>/", views.product_detail, name="product_detail"),
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="store/password_reset_form.html",
            email_template_name="store/password_reset_email.txt",
            subject_template_name="store/password_reset_subject.txt",
            success_url=reverse_lazy("password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="store/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="store/password_reset_confirm.html",
            success_url=reverse_lazy("password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="store/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),
    path(
        "password-change/",
        auth_views.PasswordChangeView.as_view(
            template_name="store/password_change_form.html",
            success_url=reverse_lazy("password_change_done"),
        ),
        name="password_change",
    ),
    path(
        "password-change/done/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="store/password_change_done.html",
        ),
        name="password_change_done",
    ),
    path("profile/", views.order_history, name="profile"),
    path("keranjang/", views.cart_view, name="cart"),
    path("keranjang/tambah/<int:product_id>/", views.cart_add, name="cart_add"),
    path("keranjang/perbarui/", views.cart_update, name="cart_update"),
    path("keranjang/hapus/<int:product_id>/", views.cart_remove, name="cart_remove"),
    path("keranjang/kosongkan/", views.cart_clear, name="cart_clear"),
    path("checkout/", views.checkout, name="checkout"),
    path("account/", views.account, name="account"),
    path("account/avatar/delete/", views.delete_account_avatar, name="account_avatar_delete"),
    path("kelola-pesanan/", views.admin_orders, name="admin_orders"),
    path(
        "kelola-pesanan/pembaruan/",
        views.admin_order_updates,
        name="admin_order_updates",
    ),
    path(
        "kelola-pesanan/<int:order_id>/<int:status>/",
        views.update_order_payment,
        name="update_order_payment",
    ),
    path("pesanan/", views.order_history, name="order_history"),
    path(
        "media/private/<path:path>",
        views.private_payment_proof,
        name="payment_proof_file",
    ),
    path("pesanan/<int:order_id>/bukti/", views.upload_payment_proof, name="upload_payment_proof"),
    path("kontak/", views.contact, name="contact"),
    path("get-location", views.shipping_locations, name="shipping_locations"),
    path("get-cost", views.shipping_cost, name="shipping_cost"),
    path("api", views.api_transactions, name="api_transactions"),
    path("api/transaksi", views.orders_api, name="orders_api"),
    path("api/produk/", views.products_api, name="products_api"),
]
