from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    Image,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path(__file__).with_name("Tutorial-Backend-TokoFR.pdf")

NAVY = colors.HexColor("#183153")
BLUE = colors.HexColor("#2563A6")
PALE_BLUE = colors.HexColor("#EEF4FA")
LIGHT_GREY = colors.HexColor("#F3F5F7")
MID_GREY = colors.HexColor("#596579")

styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        "CoverTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=28,
        leading=35,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=12,
    )
)
styles.add(
    ParagraphStyle(
        "CoverSubtitle",
        parent=styles["Normal"],
        fontSize=13,
        leading=20,
        textColor=MID_GREY,
        alignment=TA_CENTER,
    )
)
styles.add(
    ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=22,
        textColor=NAVY,
        spaceBefore=9,
        spaceAfter=8,
        keepWithNext=True,
    )
)
styles.add(
    ParagraphStyle(
        "SubHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=BLUE,
        spaceBefore=7,
        spaceAfter=4,
        keepWithNext=True,
    )
)
styles.add(
    ParagraphStyle(
        "BodyID",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.4,
        leading=14,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        "BulletID",
        parent=styles["BodyID"],
        leftIndent=13,
        firstLineIndent=-9,
        bulletIndent=0,
        spaceAfter=3,
    )
)
styles.add(
    ParagraphStyle(
        "SmallID",
        parent=styles["BodyID"],
        fontSize=8,
        leading=11,
        textColor=MID_GREY,
    )
)
styles.add(
    ParagraphStyle(
        "CodeID",
        fontName="Courier",
        fontSize=7.6,
        leading=10.4,
        textColor=colors.HexColor("#203047"),
    )
)
styles.add(
    ParagraphStyle(
        "TableHeaderID",
        parent=styles["BodyID"],
        fontName="Helvetica-Bold",
        textColor=colors.white,
        fontSize=8.3,
        leading=10,
        spaceAfter=0,
    )
)
styles.add(
    ParagraphStyle(
        "TableCellID",
        parent=styles["BodyID"],
        fontSize=8,
        leading=11,
        spaceAfter=0,
    )
)


def paragraph(text):
    return Paragraph(text, styles["BodyID"])


def bullet(text):
    return Paragraph(f"- {text}", styles["BulletID"])


def heading(text):
    return Paragraph(escape(text), styles["SectionHeading"])


def subheading(text):
    return Paragraph(escape(text), styles["SubHeading"])


def code(text):
    return Table(
        [[Preformatted(escape(text), styles["CodeID"])]],
        colWidths=[170 * mm],
        style=TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GREY),
                ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#D7DDE5")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        ),
    )


def screenshot(filename):
    image = Image(str(ROOT / "docs" / "screenshots" / filename))
    scale = min(170 * mm / image.imageWidth, 75 * mm / image.imageHeight)
    image.drawWidth = image.imageWidth * scale
    image.drawHeight = image.imageHeight * scale
    image.hAlign = "CENTER"
    return image


def data_table(headers, rows, widths):
    data = [
        [Paragraph(escape(value), styles["TableHeaderID"]) for value in headers]
    ]
    for row in rows:
        data.append(
            [
                Paragraph(escape(value), styles["TableCellID"])
                for value in row
            ]
        )
    return Table(
        data,
        colWidths=widths,
        repeatRows=1,
        hAlign="LEFT",
        style=TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE_BLUE]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D5DCE5")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        ),
    )


def page_chrome(canvas, document):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#D7DDE5"))
    canvas.line(20 * mm, 16 * mm, width - 20 * mm, 16 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MID_GREY)
    canvas.drawString(20 * mm, 11 * mm, "Tutorial Backend Toko FR | Django")
    canvas.drawRightString(width - 20 * mm, 11 * mm, f"Halaman {document.page}")
    canvas.restoreState()


story = [
    Spacer(1, 38 * mm),
    Paragraph("TUTORIAL BACKEND", styles["CoverTitle"]),
    Paragraph("Toko Online Toko FR", styles["CoverTitle"]),
    Spacer(1, 5 * mm),
    Paragraph(
        "Membangun, menjalankan, menguji, dan memahami backend toko online "
        "menggunakan Python dan Django",
        styles["CoverSubtitle"],
    ),
    Spacer(1, 20 * mm),
    Table(
        [[Paragraph(
            "<b>Proyek</b><br/>Backend toko online dengan katalog, akun, "
            "keranjang, checkout, pesanan, dan API",
            styles["BodyID"],
        )]],
        colWidths=[130 * mm],
        hAlign="CENTER",
        style=TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.8, BLUE),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ]
        ),
    ),
    Spacer(1, 45 * mm),
    Paragraph("Panduan praktikum dan bahan presentasi", styles["CoverSubtitle"]),
    PageBreak(),
    heading("1. Gambaran Proyek"),
    paragraph(
        "Toko FR adalah aplikasi toko online yang backend-nya dibangun dengan "
        "Python 3 dan Django. Backend mengelola akun pengguna, katalog produk, "
        "stok, keranjang belanja, checkout, pembayaran, dan pesanan. Antarmuka "
        "web Django digunakan untuk pembeli dan pengelola toko."
    ),
    PageBreak(),
    subheading("Tampilan aplikasi web"),
    paragraph(
        "Berikut tampilan antarmuka aplikasi Toko FR untuk halaman masuk dan "
        "katalog produk setelah pengguna berhasil masuk."
    ),
    subheading("Halaman masuk"),
    screenshot("login-page.png"),
    paragraph("Gambar 1. Halaman masuk pengguna Toko FR.",),
    Spacer(1, 3 * mm),
    subheading("Katalog produk"),
    screenshot("product-catalog.png"),
    paragraph("Gambar 2. Halaman katalog produk setelah pengguna masuk.",),
    PageBreak(),
    subheading("Tujuan pembelajaran"),
    bullet("Memahami pola request dan response pada aplikasi web Django."),
    bullet("Mengelola data relasional menggunakan Django ORM dan migrasi."),
    bullet("Menerapkan autentikasi, validasi input, dan pembatasan akses."),
    bullet("Membuat transaksi checkout yang konsisten dengan stok produk."),
    bullet("Menguji alur aplikasi dan endpoint API secara terukur."),
    subheading("Teknologi"),
    data_table(
        ["Bagian", "Teknologi / fungsi"],
        [
            ("Bahasa dan framework", "Python 3, Django 5"),
            ("Penyimpanan lokal", "SQLite melalui Django ORM"),
            ("Data utama", "Kategori, produk, akun, pesanan, dan item pesanan"),
            ("Integrasi ongkir", "Komerce/RajaOngkir; kunci disimpan di server"),
            ("Pengujian", "Django TestCase dan Django test runner"),
        ],
        [43 * mm, 127 * mm],
    ),
    Spacer(1, 5),
    subheading("Struktur folder"),
    code(
        "django_store/              Konfigurasi Django dan aplikasi store\n"
        "  config/                 Settings, URL utama, WSGI/ASGI\n"
        "  store/                  Model, view, form, admin, dan test\n"
        "    migrations/           Riwayat perubahan skema database\n"
        "  templates/              Template halaman web\n"
        "  static/                 Aset statis Django\n"
        "docs/                     Dokumentasi API, skema, dan deployment"
    ),
    heading("2. Menyiapkan Aplikasi"),
    paragraph(
        "Jalankan perintah berikut di PowerShell dari folder utama repositori. "
        "Python 3.10 atau yang lebih baru diperlukan."
    ),
    code(
        "if (-not (Test-Path .venv\\Scripts\\python.exe)) {\n"
        "    python -m venv .venv\n"
        "}\n"
        ".\\.venv\\Scripts\\python.exe -m pip install -r requirements-python.txt\n"
        "if (-not (Test-Path .env)) {\n"
        "    Copy-Item .env.example .env\n"
        "}\n"
        ".\\.venv\\Scripts\\python.exe .\\django_store\\manage.py migrate\n"
        ".\\.venv\\Scripts\\python.exe .\\django_store\\manage.py runserver"
    ),
    paragraph(
        "Buka http://127.0.0.1:8000 di browser. Jangan mengganti atau mengunggah "
        "file .env yang sudah berisi konfigurasi pribadi. Untuk menjalankan "
        "proyek, terminal server harus tetap terbuka."
    ),
    subheading("Konfigurasi lokal"),
    data_table(
        ["Nama variabel", "Kegunaan"],
        [
            ("DJANGO_SECRET_KEY", "Kunci rahasia Django; wajib diganti sebelum deployment."),
            ("DJANGO_DEBUG", "Mode debug lokal; gunakan false di produksi."),
            ("DJANGO_ALLOWED_HOSTS", "Daftar hostname yang diizinkan saat deployment."),
            ("API_KEY", "Kunci header untuk API transaksi dan produk."),
            ("COST_API_KEY", "Kredensial server untuk layanan lokasi dan ongkir."),
            ("SHIPPING_FEE", "Ongkir tetap jika integrasi provider tidak diaktifkan."),
        ],
        [53 * mm, 117 * mm],
    ),
    Spacer(1, 5),
    paragraph(
        "Gunakan .env.example sebagai referensi nama variabel. Jangan menaruh "
        "kunci asli di dokumentasi, Postman, Git, atau tangkapan layar presentasi."
    ),
    heading("3. Model Data dan Alur Bisnis"),
    data_table(
        ["Model", "Peran"],
        [
            ("Category", "Mengelompokkan produk."),
            ("Product", "Nama, harga, stok, deskripsi, kategori, dan gambar."),
            ("Discount", "Nilai potongan harga berdasarkan tanggal."),
            ("Order", "Pemilik pesanan, alamat, ongkir, total, dan status."),
            ("OrderItem", "Salinan nama, harga, diskon, dan kuantitas saat dibeli."),
            ("AccountProfile", "Foto profil tambahan untuk akun pengguna."),
        ],
        [42 * mm, 128 * mm],
    ),
    Spacer(1, 5),
    subheading("Proses checkout"),
    bullet("Pembeli memasukkan produk ke keranjang; jumlah diperiksa terhadap stok."),
    bullet("Saat checkout, backend menghitung ulang harga dan diskon dari database."),
    bullet("Jika ongkir aktif, server meminta tarif baru dan memverifikasi pilihan pembeli."),
    bullet("Dalam transaksi database, produk dikunci, stok divalidasi ulang, pesanan dibuat, dan stok dikurangi."),
    bullet("Data OrderItem menyimpan snapshot harga agar riwayat tidak berubah ketika harga katalog berubah."),
    paragraph(
        "Transaksi database membuat pembuatan pesanan dan pengurangan stok berhasil "
        "bersama-sama atau dibatalkan bersama-sama jika validasi gagal."
    ),
    heading("4. API dan Pengujian dengan Postman"),
    paragraph(
        "API memakai JSON. Endpoint yang memerlukan API key membaca header "
        "X-API-Key; gunakan nilai contoh pada Postman dan simpan kredensial asli "
        "hanya di konfigurasi lokal server."
    ),
    data_table(
        ["Method dan endpoint", "Akses", "Kegunaan"],
        [
            ("GET /api", "X-API-Key", "Daftar transaksi dengan filter dan pagination."),
            ("GET /api/produk/", "X-API-Key", "Daftar produk dan kategori."),
            ("GET /api/transaksi", "Admin login", "Data transaksi untuk dashboard admin."),
            ("GET /get-location?search=Jakarta", "Publik", "Cari tujuan pengiriman."),
            ("GET /get-cost?destination=12345", "Publik", "Minta estimasi ongkir; perlu provider key di server."),
        ],
        [54 * mm, 39 * mm, 77 * mm],
    ),
    Spacer(1, 5),
    subheading("Contoh permintaan API transaksi"),
    code(
        "GET http://127.0.0.1:8000/api?page=1&perPage=10\n"
        "X-API-Key: <API_KEY_LOKAL>"
    ),
    paragraph(
        "Respons sukses memuat results dan pagination (page, perPage, total, "
        "totalPages). Endpoint API key membatasi permintaan per alamat IP. "
        "Gunakan koleksi Postman docs/postman/TokoFR.postman_collection.json "
        "untuk mencoba endpoint."
    ),
    subheading("Status respons umum"),
    data_table(
        ["HTTP", "Arti"],
        [
            ("200", "Permintaan berhasil."),
            ("401 / 403", "Kredensial tidak valid / akses tidak diizinkan."),
            ("422", "Parameter permintaan tidak valid."),
            ("429", "Batas permintaan tercapai; tunggu sebelum mencoba lagi."),
            ("502 / 503", "Provider gagal merespons / konfigurasi server belum tersedia."),
        ],
        [32 * mm, 138 * mm],
    ),
    heading("5. Pengujian dan Panel Pengelola"),
    paragraph("Jalankan pengecekan konfigurasi dan seluruh test aplikasi store:"),
    code(
        ".\\.venv\\Scripts\\python.exe .\\django_store\\manage.py check\n"
        ".\\.venv\\Scripts\\python.exe .\\django_store\\manage.py test store"
    ),
    paragraph(
        "Suite mencakup katalog, pendaftaran, pembatasan login, hak akses admin, "
        "keranjang, checkout, pengurangan stok, API key, dan integrasi ongkir "
        "yang di-mock agar pengujian tidak memerlukan panggilan jaringan."
    ),
    subheading("Membuat akun pengelola"),
    code(
        ".\\.venv\\Scripts\\python.exe .\\django_store\\manage.py createsuperuser"
    ),
    paragraph(
        "Ikuti prompt di terminal. Panel Django Admin tersedia di "
        "http://127.0.0.1:8000/admin/. Gunakan akun pengelola hanya untuk "
        "aktivitas administrasi."
    ),
    heading("6. Keamanan dan Deployment"),
    bullet("Gunakan HTTPS, DJANGO_DEBUG=false, secret key acak, dan hostname yang dibatasi."),
    bullet("Jangan commit .env, database lokal, kredensial administrator, atau bukti pembayaran."),
    bullet("Simpan unggahan media di penyimpanan persisten yang aksesnya dikendalikan."),
    bullet("Gunakan WSGI/ASGI server produksi; jangan memakai runserver untuk produksi."),
    bullet("Atur backup database, log, dan proses rotasi API key/provider key."),
    bullet("Skema Django terpisah dari database aplikasi lama; migrasi Django tidak mengimpor data lama."),
    paragraph(
        "Sebelum rilis, ikuti checklist di docs/DEPLOYMENT.md. Untuk memahami "
        "endpoint secara rinci, rujuk docs/API.md; skema tabel dijelaskan di "
        "docs/SCHEMA.md."
    ),
    heading("7. Alur Demo Presentasi"),
    bullet("Tampilkan halaman katalog dan pencarian/filter produk."),
    bullet("Daftar atau masuk sebagai pembeli, lalu tambahkan produk ke keranjang."),
    bullet("Lakukan checkout dan tunjukkan Order serta OrderItem yang terbentuk."),
    bullet("Masuk sebagai admin, tunjukkan pengelolaan produk dan status pembayaran."),
    bullet("Coba endpoint API di Postman dengan placeholder key, lalu tunjukkan JSON."),
    bullet("Tunjukkan test runner dan jelaskan validasi stok serta transaksi checkout."),
    Spacer(1, 7),
    Table(
        [[Paragraph(
            "<b>Pengumpulan tugas</b><br/>"
            "Unggah file PDF ini ke KULINO dan simpan salinannya di Google Drive "
            "masing-masing. Pastikan tautan Drive dapat dibuka oleh dosen sesuai "
            "instruksi kelas. Pengunggahan memerlukan akun Anda dan tidak "
            "dilakukan otomatis oleh proyek ini.",
            styles["BodyID"],
        )]],
        colWidths=[170 * mm],
        style=TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.8, BLUE),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]
        ),
    ),
]

document = SimpleDocTemplate(
    str(OUTPUT),
    pagesize=A4,
    rightMargin=20 * mm,
    leftMargin=20 * mm,
    topMargin=18 * mm,
    bottomMargin=23 * mm,
    title="Tutorial Backend Toko FR",
    author="Proyek Toko FR",
    subject="Tutorial aplikasi backend toko online dengan Django",
)
document.build(story, onFirstPage=page_chrome, onLaterPages=page_chrome)
print(f"PDF dibuat: {OUTPUT}")
