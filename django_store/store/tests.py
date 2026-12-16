from io import BytesIO
import os
from tempfile import TemporaryDirectory
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core import mail
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import AccountForm
from .models import AccountProfile, Category, Discount, Order, OrderItem, Product
from .storage import VercelBlobStorage
from .views import ShippingProviderError


@override_settings(COST_API_KEY="")
class StoreFlowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="pembeli",
            password="KataSandiAman123!",
            email="pembeli@example.com",
        )
        self.category = Category.objects.create(name="Pakaian")
        self.product = Product.objects.create(
            name="Kaos", price=Decimal("50000.00"), stock=4, category=self.category
        )

    def test_catalog_filters_by_category(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("home"), {"category": self.category.pk})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kaos")

    def test_guest_sees_landing_page_before_login(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Belanja pilihanmu dengan lebih mudah.")
        self.assertContains(response, "Masuk untuk mulai belanja")
        self.assertContains(response, "Daftar")
        self.assertContains(response, "Preview produk")
        self.assertContains(response, "Kaos")
        self.assertContains(
            response, reverse("product_detail", args=(self.product.pk,))
        )

    def test_base_template_loads_page_refresh_warning(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, "store/page_reload_warning.js")

    def test_api_documentation_page_is_public_and_docs_path_resolves(self):
        response = self.client.get("/docs")

        self.assertRedirects(response, reverse("api_docs"), status_code=301)
        docs_response = self.client.get(reverse("api_docs"))
        self.assertEqual(docs_response.status_code, 200)
        self.assertContains(docs_response, "Dokumentasi API")
        self.assertContains(docs_response, "/api/produk/")
        self.assertContains(docs_response, "X-API-Key")
        self.assertContains(docs_response, "/docs/admin/")
        self.assertContains(docs_response, "sesi admin yang sudah login")

    @patch("store.views._verify_login_recaptcha", return_value=(True, None))
    def test_docs_admin_login_redirects_staff_to_dashboard(self, verify_recaptcha):
        response = self.client.get(reverse("docs_admin"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(f"next={reverse('docs_admin')}", response["Location"])
        login_page = self.client.get(response["Location"])
        self.assertContains(
            login_page,
            f'name="next" value="{reverse("docs_admin")}"',
        )

        admin_user = User.objects.create_superuser(
            username="adminuser",
            email="admin@example.com",
            password="AdminPassword123!",
        )
        response = self.client.post(
            response["Location"],
            {
                "username": admin_user.username,
                "password": "AdminPassword123!",
                "g-recaptcha-response": "test-token",
                "next": reverse("docs_admin"),
            },
        )

        self.assertRedirects(response, reverse("docs_admin"))
        self.assertContains(self.client.get(reverse("docs_admin")), "Konfirmasi pesanan")

    @patch("store.views._verify_login_recaptcha", return_value=(True, None))
    def test_login_rejects_external_next_redirect(self, verify_recaptcha):
        response = self.client.post(
            reverse("login"),
            {
                "username": self.user.username,
                "password": "KataSandiAman123!",
                "g-recaptcha-response": "test-token",
                "next": "https://example.com/",
            },
        )

        self.assertRedirects(response, reverse("home"))

    def test_registration_creates_and_logs_in_new_user(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "userbaru",
                "email": "userbaru@example.com",
                "password1": "KataSandiAmanBaru!873",
                "password2": "KataSandiAmanBaru!873",
            },
        )

        self.assertRedirects(response, reverse("home"))
        self.assertTrue(User.objects.filter(username="userbaru").exists())
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_registration_shows_validation_errors(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "ab",
                "email": "bukan-email",
                "password1": "123",
                "password2": "456",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Username harus terdiri dari minimal 5 karakter.")
        self.assertContains(response, "Masukkan alamat email yang valid.")
        self.assertContains(response, "Kata sandi")

    def test_logged_in_user_gets_explanation_when_opening_registration(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("register"), follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Anda sudah masuk")

    @patch("store.views._verify_login_recaptcha", return_value=(True, None))
    def test_login_is_limited_after_three_failed_attempts(self, verify_recaptcha):
        login_url = reverse("login")
        for _ in range(3):
            response = self.client.post(
                login_url,
                {
                    "username": "pembeli",
                    "password": "salah",
                    "g-recaptcha-response": "test-token",
                },
            )
            self.assertContains(response, "Username atau password salah.")

        response = self.client.post(
            login_url,
            {
                "username": "pembeli",
                "password": "salah",
                "g-recaptcha-response": "test-token",
            },
        )

        self.assertContains(response, "Batas percobaan masuk tercapai.")
        self.assertContains(response, "coba lagi setelah 1 menit.")
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    @patch("store.views._verify_login_recaptcha", return_value=(True, None))
    def test_successful_login_resets_failed_attempts(self, verify_recaptcha):
        self.user.set_password("PasswordAman!123")
        self.user.save(update_fields=["password"])
        login_url = reverse("login")
        for _ in range(2):
            response = self.client.post(
                login_url,
                {
                    "username": "pembeli",
                    "password": "salah",
                    "g-recaptcha-response": "test-token",
                },
            )
            self.assertContains(response, "Username atau password salah.")

        response = self.client.post(
            login_url,
            {
                "username": "pembeli",
                "password": "PasswordAman!123",
                "g-recaptcha-response": "test-token",
            },
        )

        self.assertRedirects(response, reverse("home"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    @override_settings(
        RECAPTCHA_SITE_KEY="site-test", RECAPTCHA_SECRET_KEY="secret-test"
    )
    def test_login_rejects_unchecked_recaptcha(self):
        login_url = reverse("login")
        page = self.client.get(login_url)

        response = self.client.post(
            login_url,
            {
                "username": "pembeli",
                "password": "KataSandiAman123!",
                "g-recaptcha-response": "",
            },
        )
        self.assertContains(page, 'class="g-recaptcha"')
        self.assertContains(page, 'data-sitekey="site-test"')
        self.assertContains(response, "Centang kotak verifikasi reCAPTCHA")
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(RECAPTCHA_SITE_KEY="", RECAPTCHA_SECRET_KEY="")
    def test_login_disables_recaptcha_when_keys_are_not_configured(self):
        login_url = reverse("login")
        page = self.client.get(login_url)
        self.assertContains(page, "Google reCAPTCHA belum dikonfigurasi.")
        self.assertContains(page, '<button class="button" type="submit" disabled>')

        response = self.client.post(
            login_url,
            {
                "username": "pembeli",
                "password": "KataSandiAman123!",
                "g-recaptcha-response": "fake-token",
            },
        )

        self.assertContains(response, "reCAPTCHA belum dikonfigurasi.")
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    @override_settings(
        RECAPTCHA_SITE_KEY="site-test", RECAPTCHA_SECRET_KEY="secret-test"
    )
    @patch("store.views.urlopen")
    def test_login_verifies_recaptcha_server_side(self, urlopen_mock):
        response_body = urlopen_mock.return_value.__enter__.return_value
        response_body.read.return_value = (
            b'{"success": true, "hostname": "testserver"}'
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": "pembeli",
                "password": "KataSandiAman123!",
                "g-recaptcha-response": "valid-test-token",
            },
        )

        self.assertRedirects(response, reverse("home"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        request = urlopen_mock.call_args.args[0]
        self.assertEqual(
            request.data,
            b"secret=secret-test&response=valid-test-token",
        )

    @override_settings(
        RECAPTCHA_SITE_KEY="site-test", RECAPTCHA_SECRET_KEY="secret-test"
    )
    @patch("store.views.urlopen")
    def test_login_rejects_recaptcha_token_google_does_not_accept(self, urlopen_mock):
        response_body = urlopen_mock.return_value.__enter__.return_value
        response_body.read.return_value = (
            b'{"success": false, "error-codes": ["invalid-input-secret"]}'
        )

        with self.assertLogs("store.views", level="WARNING") as log_context:
            response = self.client.post(
                reverse("login"),
                {
                    "username": "pembeli",
                    "password": "KataSandiAman123!",
                    "g-recaptcha-response": "invalid-test-token",
                },
            )

        self.assertContains(response, "Verifikasi reCAPTCHA gagal.")
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertIn("invalid-input-secret", log_context.output[0])
        self.assertNotIn("secret-test", log_context.output[0])
        self.assertNotIn("invalid-test-token", log_context.output[0])

    @patch("store.views._verify_login_recaptcha", return_value=(True, None))
    def test_login_does_not_require_an_email(self, verify_recaptcha):
        self.user.email = ""
        self.user.save(update_fields=["email"])

        response = self.client.post(
            reverse("login"),
            {
                "username": "pembeli",
                "password": "KataSandiAman123!",
                "g-recaptcha-response": "test-token",
            },
        )

        self.assertRedirects(response, reverse("home"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertEqual(len(mail.outbox), 0)

    def test_password_reset_sends_email_and_accepts_new_password(self):
        self.user.email = "pembeli@example.com"
        self.user.save(update_fields=["email"])

        response = self.client.post(
            reverse("password_reset"), {"email": self.user.email}
        )

        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        reset_url = mail.outbox[0].body.splitlines()[5]
        reset_response = self.client.get(reset_url, follow=True)
        self.assertContains(reset_response, "Buat kata sandi baru")

        self.client.post(
            reset_response.request["PATH_INFO"],
            {
                "new_password1": "KataSandiBaru!987",
                "new_password2": "KataSandiBaru!987",
            },
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("KataSandiBaru!987"))

    def test_password_reset_response_does_not_disclose_unknown_email(self):
        response = self.client.post(
            reverse("password_reset"), {"email": "tidakada@example.com"}
        )

        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)

    def test_password_change_requires_login_and_updates_password(self):
        response = self.client.get(reverse("password_change"))
        self.assertRedirects(
            response, f"{reverse('login')}?next={reverse('password_change')}"
        )

        self.client.force_login(self.user)
        response = self.client.post(
            reverse("password_change"),
            {
                "old_password": "KataSandiAman123!",
                "new_password1": "KataSandiBaru!987",
                "new_password2": "KataSandiBaru!987",
            },
        )

        self.assertRedirects(response, reverse("password_change_done"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("KataSandiBaru!987"))

    def test_account_saves_extended_profile_fields(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("account"))
        self.assertContains(response, "Belum ada foto profil")
        self.assertContains(response, 'class="account-control"')
        self.assertContains(response, 'class="account-menu"')
        self.assertContains(response, "Keranjang (0)")
        html = response.content.decode()
        menu_panel = html.split('<div class="account-menu-panel">', 1)[1].split("</div>", 1)[0]
        self.assertIn("Keluar", menu_panel)
        self.assertEqual(html.count(">Keluar</button>"), 1)
        self.assertNotIn("Keranjang", menu_panel)

        response = self.client.post(
            reverse("account"),
            {
                "username": "pembeli",
                "email": "pembeli@example.com",
                "full_name": "Pembeli Toko",
                "phone_number": "+62 812 3456 7890",
                "address": "Jalan Melati No. 10",
                "city": "Bandung",
                "birth_date": "1998-06-15",
            },
        )

        self.assertRedirects(response, reverse("account"))
        profile = AccountProfile.objects.get(user=self.user)
        self.assertEqual(profile.full_name, "Pembeli Toko")
        self.assertEqual(profile.phone_number, "+62 812 3456 7890")
        self.assertEqual(profile.address, "Jalan Melati No. 10")
        self.assertEqual(profile.city, "Bandung")
        self.assertEqual(profile.birth_date.isoformat(), "1998-06-15")

    def test_account_displays_uploaded_profile_photo(self):
        image_buffer = BytesIO()
        Image.new("RGB", (4, 4), color="gold").save(image_buffer, format="PNG")
        upload = SimpleUploadedFile("avatar.png", image_buffer.getvalue(), "image/png")
        self.client.force_login(self.user)

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            self.client.post(
                reverse("account"),
                {
                    "username": "pembeli",
                    "email": "",
                    "avatar": upload,
                },
            )
            response = self.client.get(reverse("account"))

        self.assertContains(response, '<img src="/media/profiles/avatar.png"')

    def test_account_avatar_delete_removes_file_immediately(self):
        image_buffer = BytesIO()
        Image.new("RGB", (4, 4), color="gold").save(image_buffer, format="PNG")
        upload = SimpleUploadedFile("avatar.png", image_buffer.getvalue(), "image/png")
        self.client.force_login(self.user)

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            profile = AccountProfile.objects.create(user=self.user)
            profile.avatar.save("avatar.png", upload)
            avatar_name = profile.avatar.name

            response = self.client.post(reverse("account_avatar_delete"))

            self.assertRedirects(response, reverse("account"))
            profile.refresh_from_db()
            self.assertFalse(profile.avatar)
            self.assertFalse(profile.avatar.storage.exists(avatar_name))

    def test_account_avatar_delete_requires_post(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("account_avatar_delete"))

        self.assertEqual(response.status_code, 405)

    def test_account_page_shows_photo_position_editor(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("account"))

        self.assertContains(response, 'data-avatar-crop-input')
        self.assertContains(response, 'data-avatar-crop-dialog')
        self.assertContains(response, 'data-avatar-edit-toggle')
        self.assertContains(response, 'data-avatar-preview')
        self.assertContains(response, 'data-avatar-menu')
        self.assertContains(response, "Ambil foto")
        self.assertContains(response, "Unggah foto")
        self.assertContains(response, "Hapus foto")
        self.assertContains(response, 'data-avatar-camera-dialog')
        self.assertContains(response, 'class="profile-photo profile-photo-editable"')
        self.assertContains(response, "Atur posisi foto/video profil")

    def test_account_displays_uploaded_profile_video(self):
        upload = SimpleUploadedFile(
            "avatar.mp4",
            b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isom",
            "video/mp4",
        )
        self.client.force_login(self.user)

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse("account"),
                {
                    "username": "pembeli",
                    "email": "",
                    "avatar": upload,
                },
            )
            self.assertRedirects(response, reverse("account"))
            response = self.client.get(reverse("account"))

        self.assertContains(
            response,
            '<video src="/media/profiles/avatar.mp4" width="120" height="120" autoplay loop muted playsinline',
        )

    def test_account_saves_and_renders_video_avatar_position(self):
        upload = SimpleUploadedFile(
            "avatar.mp4",
            b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isom",
            "video/mp4",
        )
        self.client.force_login(self.user)

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse("account"),
                {
                    "username": "pembeli",
                    "email": "",
                    "avatar": upload,
                    "avatar_video_left": "-12.50",
                    "avatar_video_top": "-216.67",
                    "avatar_video_width": "200",
                    "avatar_video_height": "533.33",
                },
            )
            self.assertRedirects(response, reverse("account"))

            profile = AccountProfile.objects.get(user=self.user)
            self.assertEqual(profile.avatar_video_left, Decimal("-12.50"))
            self.assertEqual(profile.avatar_video_top, Decimal("-216.67"))
            self.assertEqual(profile.avatar_video_width, Decimal("200"))
            self.assertEqual(profile.avatar_video_height, Decimal("533.33"))

            response = self.client.get(reverse("account"))

        self.assertContains(
            response,
            'style="left:-12.50%;top:-216.67%;width:200.00%;height:533.33%;"',
        )
        self.assertContains(response, "account-avatar-frame")

    def test_account_rejects_invalid_video_and_oversized_avatar(self):
        self.client.force_login(self.user)
        invalid_video = SimpleUploadedFile("avatar.mp4", b"not a video", "video/mp4")

        response = self.client.post(
            reverse("account"),
            {
                "username": "pembeli",
                "email": "",
                "avatar": invalid_video,
            },
            follow=True,
        )
        self.assertContains(response, "File video MP4 atau WebM tidak valid.")
        self.assertEqual(response.wsgi_request.method, "GET")

    def test_invalid_account_post_redirects_and_preserves_form_data(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("account"),
            {
                "username": "abc",
                "email": "",
                "full_name": "Nama yang sedang diisi",
            },
            follow=True,
        )

        self.assertEqual(response.wsgi_request.method, "GET")
        self.assertContains(response, "Username harus terdiri dari minimal 5 karakter.")
        self.assertContains(response, 'name="full_name" value="Nama yang sedang diisi"')

        oversized_video = SimpleUploadedFile(
            "avatar.mp4",
            b"\x00\x00\x00\x18ftypisom",
            "video/mp4",
        )
        oversized_video.size = 20 * 1024 * 1024 + 1
        form = AccountForm(
            data={"username": self.user.username, "email": self.user.email},
            files={"avatar": oversized_video},
            instance=self.user,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("Ukuran foto atau video profil maksimal 20 MB.", form.errors["avatar"])

    def test_admin_order_page_is_staff_only(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("admin_orders"))
        self.assertEqual(response.status_code, 403)
        response = self.client.get(reverse("docs_admin"))
        self.assertEqual(response.status_code, 403)
        response = self.client.get(reverse("admin_order_updates"))
        self.assertEqual(response.status_code, 403)

        admin_user = User.objects.create_superuser(
            username="adminuser", email="admin@example.com", password="AdminPassword123!"
        )
        self.client.force_login(admin_user)
        response = self.client.get(reverse("admin_orders"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Konfirmasi pesanan")
        self.assertEqual(
            self.client.get(reverse("admin_order_updates")).status_code, 200
        )

    def test_admin_order_updates_only_return_orders_after_cursor(self):
        admin_user = User.objects.create_superuser(
            username="adminuser", email="admin@example.com", password="AdminPassword123!"
        )
        earlier_order = Order.objects.create(
            user=self.user, total=Decimal("50000"), address="Alamat lama"
        )
        new_order = Order.objects.create(
            user=self.user, total=Decimal("100000"), address="Alamat baru"
        )
        OrderItem.objects.create(
            order=new_order,
            product=self.product,
            product_name="Kaos",
            quantity=2,
            unit_price=Decimal("50000"),
            subtotal=Decimal("100000"),
        )
        self.client.force_login(admin_user)

        response = self.client.get(
            reverse("admin_order_updates"), {"after": earlier_order.pk}
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["latest_id"], new_order.pk)
        self.assertEqual([order["id"] for order in payload["orders"]], [new_order.pk])
        self.assertEqual(payload["orders"][0]["items"][0]["name"], "Kaos")

    def test_admin_order_dashboard_paginates_and_preserves_status_filter(self):
        admin_user = User.objects.create_superuser(
            username="adminuser", email="admin@example.com", password="AdminPassword123!"
        )
        for index in range(11):
            Order.objects.create(
                user=self.user,
                total=Decimal("50000"),
                address=f"Alamat {index}",
                status=Order.Status.WAITING,
            )
        Order.objects.create(
            user=self.user,
            total=Decimal("50000"),
            address="Alamat dibayar",
            status=Order.Status.PAID,
        )
        self.client.force_login(admin_user)

        all_orders = self.client.get(reverse("admin_orders"))
        self.assertEqual(all_orders.context["orders"].paginator.count, 12)
        self.assertEqual(all_orders.context["selected_status"], "all")
        self.assertEqual(all_orders.context["total_orders"], 12)
        self.assertContains(all_orders, "Semua pesanan")
        self.assertContains(all_orders, "Rincian barang")
        self.assertContains(all_orders, "Pelanggan &amp; alamat")
        self.assertContains(all_orders, "Halaman 1 dari 3")
        self.assertContains(all_orders, "?status=all&amp;q=&amp;page=2")

        first_page = self.client.get(
            reverse("admin_orders"), {"status": "0", "q": "pembeli"}
        )
        self.assertEqual(first_page.context["orders"].paginator.count, 11)
        self.assertEqual(len(first_page.context["orders"]), 4)
        self.assertContains(first_page, "Halaman 1 dari 3")
        self.assertContains(first_page, "?status=0&amp;q=pembeli&amp;page=2")

        second_page = self.client.get(
            reverse("admin_orders"),
            {"status": "0", "q": "pembeli", "page": "2"},
        )
        self.assertEqual(len(second_page.context["orders"]), 4)
        self.assertEqual(second_page.context["selected_status"], "0")
        self.assertContains(second_page, "Halaman 2 dari 3")

    def test_admin_order_dashboard_searches_orders_customers_and_items(self):
        admin_user = User.objects.create_superuser(
            username="adminuser", email="admin@example.com", password="AdminPassword123!"
        )
        customer = User.objects.create_user(
            username="sitirahma",
            password="KataSandiAman123!",
            email="siti@example.com",
        )
        AccountProfile.objects.create(
            user=customer,
            full_name="Siti Rahma",
            phone_number="08123456789",
        )
        order = Order.objects.create(
            user=customer,
            total=Decimal("75000"),
            address="Jalan Mawar",
            status=Order.Status.PAID,
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name="Tas Merah",
            quantity=1,
            unit_price=Decimal("75000"),
            subtotal=Decimal("75000"),
        )
        self.client.force_login(admin_user)

        for search in (
            f"#{order.pk}",
            "Siti Rahma",
            "sitirahma",
            "siti@example.com",
            "08123456789",
            "Tas Merah",
        ):
            with self.subTest(search=search):
                response = self.client.get(
                    reverse("admin_orders"),
                    {"status": "1", "q": search},
                )
                self.assertEqual(response.context["orders"].paginator.count, 1)
                self.assertEqual(response.context["orders"][0].pk, order.pk)

        mismatched_status = self.client.get(
            reverse("admin_orders"),
            {"status": "0", "q": "Tas Merah"},
        )
        self.assertEqual(mismatched_status.context["orders"].paginator.count, 0)

    def test_admin_order_dashboard_shows_customer_and_item_details(self):
        admin_user = User.objects.create_superuser(
            username="adminuser", email="admin@example.com", password="AdminPassword123!"
        )
        AccountProfile.objects.create(
            user=self.user,
            full_name="Nama Pembeli",
            phone_number="08123456789",
            address="Alamat profil",
            city="Bandung",
        )
        order = Order.objects.create(
            user=self.user,
            total=Decimal("95000"),
            shipping_fee=Decimal("5000"),
            address="Alamat pengiriman",
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name="Kaos",
            quantity=2,
            unit_price=Decimal("50000"),
            discount_per_item=Decimal("5000"),
            subtotal=Decimal("90000"),
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse("admin_orders"))

        self.assertContains(response, "Nama Pembeli")
        self.assertContains(response, "pembeli@example.com")
        self.assertContains(response, "08123456789")
        self.assertContains(response, "Bandung")
        self.assertContains(response, "Harga satuan")
        self.assertContains(response, "Diskon/item")
        self.assertContains(response, "Alamat pengiriman")
        self.assertContains(response, "Terakhir diperbarui")

    def test_admin_can_confirm_order_after_payment_proof_is_uploaded(self):
        admin_user = User.objects.create_superuser(
            username="adminuser", email="admin@example.com", password="AdminPassword123!"
        )
        order = Order.objects.create(
            user=self.user,
            total=Decimal("50000"),
            address="Alamat contoh",
            payment_method=Order.PaymentMethod.BANK,
            status=Order.Status.WAITING,
        )
        self.client.force_login(admin_user)

        response = self.client.post(
            reverse(
                "update_order_payment",
                args=[order.pk, Order.Status.PAID],
            )
        )
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.WAITING)
        self.assertRedirects(
            response, f"{reverse('admin_orders')}?status=all#order-{order.pk}"
        )

        order.payment_proof = "payments/bukti-transfer.png"
        order.save(update_fields=["payment_proof"])
        response = self.client.post(
            reverse(
                "update_order_payment",
                args=[order.pk, Order.Status.PAID],
            )
        )

        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PAID)
        self.assertRedirects(
            response, f"{reverse('admin_orders')}?status=all#order-{order.pk}"
        )

    def test_payment_proof_is_visible_only_to_owner_and_staff(self):
        order = Order.objects.create(
            user=self.user,
            total=Decimal("50000"),
            address="Alamat contoh",
        )
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            order.payment_proof.save(
                "bukti.png", ContentFile(b"proof-content"), save=True
            )
            proof_url = order.payment_proof.url
            self.assertEqual(
                proof_url,
                reverse("payment_proof_file", kwargs={"path": order.payment_proof.name}),
            )

            self.client.force_login(self.user)
            owner_response = self.client.get(proof_url)
            self.assertEqual(owner_response.status_code, 200)
            self.assertEqual(owner_response.content, b"proof-content")
            self.assertEqual(owner_response["Cache-Control"], "private, no-store")

            other_user = User.objects.create_user(username="pengguna-lain")
            self.client.force_login(other_user)
            self.assertEqual(self.client.get(proof_url).status_code, 404)

            admin_user = User.objects.create_superuser(
                username="adminuser",
                email="admin@example.com",
                password="AdminPassword123!",
            )
            self.client.force_login(admin_user)
            admin_response = self.client.get(proof_url)
            self.assertEqual(admin_response.status_code, 200)
            self.assertEqual(admin_response.content, b"proof-content")

    def test_admin_can_reject_order_once(self):
        admin_user = User.objects.create_superuser(
            username="adminuser", email="admin@example.com", password="AdminPassword123!"
        )
        order = Order.objects.create(
            user=self.user,
            total=Decimal("50000"),
            address="Alamat contoh",
            status=Order.Status.WAITING,
        )
        self.client.force_login(admin_user)

        response = self.client.post(
            reverse("update_order_payment", args=[order.pk, Order.Status.REJECTED])
        )

        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.REJECTED)
        self.assertRedirects(
            response, f"{reverse('admin_orders')}?status=all#order-{order.pk}"
        )
        response = self.client.get(reverse("admin_orders"), {"status": "all"})
        self.assertContains(response, "Pesanan sudah ditolak")
        self.assertNotContains(response, "Tolak pesanan")

    def test_cart_requires_login_and_adds_item(self):
        response = self.client.post(reverse("cart_add", args=[self.product.pk]))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('cart_add', args=[self.product.pk])}")

        self.client.login(username="pembeli", password="KataSandiAman123!")
        response = self.client.post(reverse("cart_add", args=[self.product.pk]))
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(self.client.session["cart"][str(self.product.pk)]["quantity"], 1)

    def test_checkout_creates_order_and_decrements_stock(self):
        self.client.login(username="pembeli", password="KataSandiAman123!")
        self.client.post(reverse("cart_add", args=[self.product.pk]))

        response = self.client.post(
            reverse("checkout"),
            {"address": "Jl. Contoh nomor 1", "payment_method": Order.PaymentMethod.BANK},
        )

        self.assertRedirects(response, reverse("order_history"))
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.total, Decimal("50000.00"))
        self.assertEqual(OrderItem.objects.get(order=order).quantity, 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(self.client.session["cart"], {})

    @override_settings(COST_API_KEY="provider-test-key")
    def test_checkout_shows_location_search_when_shipping_provider_is_configured(self):
        self.client.login(username="pembeli", password="KataSandiAman123!")
        self.client.post(reverse("cart_add", args=[self.product.pk]))

        response = self.client.get(reverse("checkout"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="location-search"')
        self.assertContains(response, 'id="location-results"')
        self.assertContains(response, 'id="shipping-service"')

    @override_settings(COST_API_KEY="provider-test-key")
    @patch("store.views._shipping_options", return_value=[{"service": "REG", "cost": 25000}])
    def test_checkout_verifies_and_saves_selected_shipping_cost(self, shipping_options):
        self.client.login(username="pembeli", password="KataSandiAman123!")
        self.client.post(reverse("cart_add", args=[self.product.pk]))

        response = self.client.post(
            reverse("checkout"),
            {
                "address": "Jl. Contoh nomor 1",
                "payment_method": Order.PaymentMethod.BANK,
                "destination": "12345",
                "courier": "jne",
                "shipping_cost": "25000",
            },
        )

        self.assertRedirects(response, reverse("order_history"))
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.shipping_fee, Decimal("25000"))
        self.assertEqual(order.total, Decimal("75000"))
        shipping_options.assert_called_once_with("12345", "jne", 1000)

    @override_settings(COST_API_KEY="provider-test-key")
    @patch("store.views._shipping_options", return_value=[{"service": "REG", "cost": 25000}])
    def test_checkout_rejects_shipping_cost_not_returned_by_provider(self, shipping_options):
        self.client.login(username="pembeli", password="KataSandiAman123!")
        self.client.post(reverse("cart_add", args=[self.product.pk]))

        response = self.client.post(
            reverse("checkout"),
            {
                "address": "Jl. Contoh nomor 1",
                "payment_method": Order.PaymentMethod.BANK,
                "destination": "12345",
                "courier": "jne",
                "shipping_cost": "1",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Order.objects.exists())
        self.assertContains(response, "Tarif ongkir berubah")
        shipping_options.assert_called_once_with("12345", "jne", 1000)

    def test_checkout_applies_current_discount(self):
        Discount.objects.create(date=timezone.localdate(), amount=Decimal("5000.00"))
        self.client.login(username="pembeli", password="KataSandiAman123!")
        self.client.post(reverse("cart_add", args=[self.product.pk]))

        self.client.post(
            reverse("checkout"),
            {"address": "Jl. Contoh nomor 1", "payment_method": Order.PaymentMethod.BANK},
        )

        order = Order.objects.get(user=self.user)
        self.assertEqual(order.total, Decimal("45000.00"))
        self.assertEqual(order.items.get().discount_per_item, Decimal("5000.00"))

    def test_checkout_rejects_out_of_stock_cart(self):
        self.client.login(username="pembeli", password="KataSandiAman123!")
        session = self.client.session
        session["cart"] = {
            str(self.product.pk): {
                "name": self.product.name,
                "price": str(self.product.price),
                "quantity": 5,
                "discount": "0",
                "image": "",
            }
        }
        session.save()

        response = self.client.post(
            reverse("checkout"),
            {"address": "Jl. Contoh nomor 1", "payment_method": Order.PaymentMethod.BANK},
        )

        self.assertRedirects(response, reverse("cart"))
        self.assertFalse(Order.objects.exists())

    @override_settings(API_KEY="test-secret")
    def test_transaction_api_requires_matching_api_key(self):
        response = self.client.get(reverse("api_transactions"))
        self.assertEqual(response.status_code, 401)

        response = self.client.get(
            reverse("api_transactions"), headers={"X-API-Key": "test-secret"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("results", response.json())

    def test_shipping_cost_validates_destination_before_provider_call(self):
        response = self.client.get(reverse("shipping_cost"), {"destination": "not-a-number"})
        self.assertEqual(response.status_code, 422)

    @override_settings(COST_API_KEY="provider-test-key")
    @patch(
        "store.views._shipping_request",
        return_value={
            "data": [
                {
                    "id": 12345,
                    "label": "Kelurahan Contoh, Kota Contoh",
                    "subdistrict_name": "Kelurahan Contoh",
                }
            ]
        },
    )
    def test_location_search_returns_selectable_provider_results(self, provider_request):
        response = self.client.get(reverse("shipping_locations"), {"search": "Contoh"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {
                    "id": 12345,
                    "label": "Kelurahan Contoh, Kota Contoh",
                    "subdistrict_name": "Kelurahan Contoh",
                }
            ],
        )
        provider_request.assert_called_once()

    @override_settings(COST_API_KEY="provider-test-key")
    @patch(
        "store.views._shipping_request",
        return_value={
            "data": {
                "results": [
                    {"destinationId": 12345, "label": "Kelurahan Contoh, Kota Contoh"}
                ]
            }
        },
    )
    def test_location_search_normalizes_nested_provider_response(self, provider_request):
        response = self.client.get(reverse("shipping_locations"), {"search": "Contoh"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [{"destinationId": 12345, "label": "Kelurahan Contoh, Kota Contoh"}],
        )
        provider_request.assert_called_once()

    @override_settings(COST_API_KEY="provider-test-key")
    @patch("store.views._shipping_request", side_effect=ShippingProviderError(403, 1010))
    def test_location_search_reports_provider_auth_failure(self, provider_request):
        response = self.client.get(reverse("shipping_locations"), {"search": "Contoh"})

        self.assertEqual(response.status_code, 502)
        self.assertIn("Error 1010", response.json()["message"])
        self.assertIn("bukan menolak API key", response.json()["message"])
        provider_request.assert_called_once()

    @override_settings(COST_API_KEY="provider-test-key")
    @patch("store.views._shipping_options", return_value=[{"service": "REG", "cost": 25000}])
    def test_shipping_cost_endpoint_returns_provider_options(self, shipping_options):
        response = self.client.get(
            reverse("shipping_cost"),
            {"destination": "12345", "courier": "jne", "weight": "1000"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [{"service": "REG", "cost": 25000}])
        shipping_options.assert_called_once_with("12345", "jne", 1000)


class VercelBlobStorageTests(SimpleTestCase):
    def test_save_uses_the_configured_store_and_oidc_credentials(self):
        storage = VercelBlobStorage(
            access="public",
            store_id_env="PUBLIC_BLOB_STORE_ID",
            token_env="PUBLIC_BLOB_READ_WRITE_TOKEN",
        )
        upload = SimpleUploadedFile("kaos.png", b"image-content", "image/png")
        environment = {
            "PUBLIC_BLOB_STORE_ID": "store_public123",
            "PUBLIC_BLOB_READ_WRITE_TOKEN": "",
            "VERCEL_OIDC_TOKEN": "oidc-token",
        }

        with (
            patch.dict(os.environ, environment),
            patch("vercel.api.session") as sdk_session,
            patch("vercel.blob.sync.put_blob") as put_blob,
        ):
            put_blob.return_value = SimpleNamespace(
                pathname="products/kaos-unique.png"
            )

            saved_name = storage._save("products/kaos.png", upload)

            options = sdk_session.call_args.kwargs["service_options"][0]
            credentials = options.credentials_factory()

        self.assertEqual(saved_name, "products/kaos-unique.png")
        self.assertEqual(credentials.store_id, "store_public123")
        self.assertEqual(credentials.token, "oidc-token")
        self.assertEqual(credentials.kind.value, "oidc")
        put_blob.assert_called_once_with(
            "products/kaos.png",
            upload,
            access="public",
            content_length=upload.size,
            content_type="image/png",
            add_random_suffix=True,
        )

    def test_public_url_uses_cdn_without_a_blob_metadata_request(self):
        storage = VercelBlobStorage()

        with patch.dict(os.environ, {"PUBLIC_BLOB_STORE_ID": "store_public123"}):
            url = storage.url("products/kaos blue.png")

        self.assertEqual(
            url,
            "https://public123.public.blob.vercel-storage.com/"
            "products/kaos%20blue.png",
        )

    def test_public_storage_accepts_default_vercel_store_variables(self):
        storage = VercelBlobStorage()
        upload = SimpleUploadedFile("kaos.png", b"image-content", "image/png")
        environment = {
            "BLOB_STORE_ID": "store_public123",
            "BLOB_READ_WRITE_TOKEN": "public-token",
            "PUBLIC_BLOB_STORE_ID": "",
            "PUBLIC_BLOB_READ_WRITE_TOKEN": "",
            "VERCEL_OIDC_TOKEN": "",
        }

        with (
            patch.dict(os.environ, environment),
            patch("vercel.api.session") as sdk_session,
            patch("vercel.blob.sync.put_blob") as put_blob,
        ):
            put_blob.return_value = SimpleNamespace(
                pathname="products/kaos-unique.png"
            )
            storage._save("products/kaos.png", upload)

            options = sdk_session.call_args.kwargs["service_options"][0]
            credentials = options.credentials_factory()

        self.assertEqual(credentials.store_id, "store_public123")
        self.assertEqual(credentials.token, "public-token")
        self.assertEqual(credentials.kind.value, "read_write")
