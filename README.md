# Toko Online Django

Aplikasi toko online ini sekarang menggunakan Python dan Django. Source CodeIgniter/PHP telah dipensiunkan; backend aktif berada di [`django_store`](./django_store).

## Fitur

- Katalog dengan filter kategori, pencarian, paginasi, dan detail produk
- Registrasi, autentikasi, profil, serta foto atau video profil yang diputar berulang
- Keranjang dengan validasi stok
- Checkout transaksional, diskon harian, dan riwayat pesanan
- Unggah bukti pembayaran dan pengelolaan melalui Django Admin
- Halaman admin khusus untuk meninjau bukti dan mengonfirmasi/menolak pesanan
- API transaksi dan integrasi endpoint lokasi/ongkir Komerce
- Pencarian lokasi dan pilihan tarif pengiriman langsung di checkout

## Menjalankan secara lokal

Persyaratan: Python 3.10 atau lebih baru dan PowerShell. Jalankan perintah berikut dari folder utama proyek (`toko-fr`):

```powershell
if (-not (Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements-python.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe .\django_store\manage.py migrate
```

Untuk menjalankan aplikasi, gunakan perintah ini dari folder utama proyek:

```powershell
.\.venv\Scripts\python.exe .\django_store\manage.py runserver
```

Buka `http://127.0.0.1:8000`. Biarkan terminal server tetap terbuka selama aplikasi digunakan; tekan `Ctrl+C` untuk menghentikannya. Perintah setup dan migrasi cukup dijalankan saat pertama kali atau setelah ada perubahan dependensi/migrasi.

Login membatasi hingga 3 percobaan gagal dari alamat IP yang sama dalam 1 menit. Setelah batas tercapai, tunggu 1 menit sebelum mencoba lagi. Login yang berhasil menghapus hitungan percobaan dari alamat tersebut.

Jika perlu membuat akun admin untuk `/admin/`, jalankan perintah ini dari folder utama proyek dan ikuti prompt-nya:

```powershell
.\.venv\Scripts\python.exe .\django_store\manage.py createsuperuser
```

Panel admin tersedia di `http://127.0.0.1:8000/admin/`.

Atur `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `API_KEY`, `COST_API_KEY`, dan `SHIPPING_FEE` di `.env`. Jangan menimpa `.env` yang sudah berisi konfigurasi pribadi atau meng-commit file tersebut. SQLite digunakan secara default.

Login menggunakan Google reCAPTCHA v2 checkbox dan pembatasan percobaan masuk. Daftarkan domain aplikasi di Google reCAPTCHA Admin Console, lalu isi `RECAPTCHA_SITE_KEY` dan `RECAPTCHA_SECRET_KEY` di `.env` lokal; Secret Key hanya digunakan server dan jangan dibagikan atau di-commit. Tanpa kedua key tersebut, login dinonaktifkan sampai admin mengonfigurasi CAPTCHA. Email menggunakan backend console secara default, jadi tautan reset kata sandi hanya tampil di terminal server. Untuk mengirim email reset sungguhan, salin nilai SMTP Gmail yang diperlukan dari `.env.example` ke `.env` yang sudah ada (jangan menimpa isinya), gunakan Google App Password alih-alih password Gmail, lalu restart server.

## Pengujian

```powershell
.\.venv\Scripts\python.exe .\django_store\manage.py check
.\.venv\Scripts\python.exe .\django_store\manage.py test store
```

Dokumentasi API ringkas dapat dibuka di `http://127.0.0.1:8000/docs/`. Dashboard pesanan admin tersedia di `http://127.0.0.1:8000/docs/admin/`; login akan kembali ke dashboard, dan hanya akun admin/staff yang dapat mengaksesnya. Dokumentasi/tutorial PDF: [`docs/Tutorial-Backend-TokoFR.pdf`](docs/Tutorial-Backend-TokoFR.pdf). Untuk membuat ulang PDF, jalankan `python -m pip install -r docs/requirements-docs.txt`, lalu `python docs/generate_tutorial.py`. Dokumentasi API lengkap dan cara mengimpor koleksi Postman: [`docs/API.md`](docs/API.md). File koleksinya ada di [`docs/postman/TokoFR.postman_collection.json`](docs/postman/TokoFR.postman_collection.json). Panduan deployment, termasuk langkah khusus Alwaysdata: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). Skema data Django: [`docs/SCHEMA.md`](docs/SCHEMA.md).

## Data aplikasi lama

Database dan file media lama tidak dihapus, tetapi belum diimpor ke skema Django. Buat backup dan rencanakan proses migrasi data sebelum menggunakan aplikasi baru pada data produksi. Hash password CodeIgniter juga tidak dapat digunakan langsung sebagai hash password Django.
