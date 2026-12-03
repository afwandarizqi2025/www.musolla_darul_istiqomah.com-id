import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (
    Flask, request, redirect, url_for, render_template_string,
    make_response, flash
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.urandom(24)
DB_NAME = "musholla_darul_istiqomah.db"


# ==========================================
# INISIALISASI & SEEDING DATABASE SQLITE
# ==========================================
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    # Tabel Pengguna (DKM & Jamaah)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            no_hp TEXT,
            alamat_rt TEXT,
            role TEXT NOT NULL DEFAULT 'jamaah',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Tabel Uang Kas Musholla
    cur.execute("""
        CREATE TABLE IF NOT EXISTS kas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT NOT NULL,
            jenis TEXT NOT NULL,
            kategori TEXT NOT NULL,
            keterangan TEXT NOT NULL,
            nominal INTEGER NOT NULL,
            pencatat TEXT NOT NULL
        )
    """)

    # Tabel Kegiatan Keislaman
    cur.execute("""
        CREATE TABLE IF NOT EXISTS kegiatan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            judul TEXT NOT NULL,
            kategori TEXT NOT NULL,
            tanggal TEXT NOT NULL,
            waktu TEXT NOT NULL,
            penceramah_pj TEXT NOT NULL,
            deskripsi TEXT NOT NULL
        )
    """)

    # Tabel Kehadiran Jamaah pada Kegiatan
    cur.execute("""
        CREATE TABLE IF NOT EXISTS kehadiran (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kegiatan_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            UNIQUE(kegiatan_id, user_id),
            FOREIGN KEY(kegiatan_id) REFERENCES kegiatan(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Seed Data Awal jika masih kosong
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO users (nama, username, password_hash, no_hp, alamat_rt, role) VALUES (?, ?, ?, ?, ?, ?)",
            ("Ust. Ahmad Fauzi (Ketua DKM)", "admin", generate_password_hash("admin123"), "0812-8899-1122", "RT 02 / RW 04 Desa Situsari", "admin")
        )
        cur.execute(
            "INSERT INTO users (nama, username, password_hash, no_hp, alamat_rt, role) VALUES (?, ?, ?, ?, ?, ?)",
            ("Bapak Hendra Saputra", "hendra", generate_password_hash("jamaah123"), "0857-1122-3344", "RT 01 / RW 04 Desa Situsari", "jamaah")
        )

    cur.execute("SELECT COUNT(*) FROM kas")
    if cur.fetchone()[0] == 0:
        sample_kas = [
            ("2026-11-06", "Pemasukan", "Infaq Jumat", "Kotak Amal Sholat Jumat Pekan 1", 1450000, "Admin DKM"),
            ("2026-11-10", "Pemasukan", "Donasi Pembangunan", "Infaq Hamba Allah untuk Perbaikan Tempat Wudhu", 3500000, "Admin DKM"),
            ("2026-11-12", "Pengeluaran", "Operasional Listrik & Air", "Pembayaran Token Listrik & Perawatan Pompa Air", 485000, "Admin DKM"),
            ("2026-11-15", "Pengeluaran", "Konsumsi Pengajian", "Snack & Air Mineral Pengajian Rutin Malam Jumat", 320000, "Admin DKM"),
            ("2026-11-20", "Pemasukan", "Infaq Jumat", "Kotak Amal Sholat Jumat Pekan 3", 1620000, "Admin DKM"),
            ("2026-11-28", "Pengeluaran", "Santunan Yatim", "Santunan Anak Yatim & Dhuafa Wilayah Situsari", 1200000, "Admin DKM"),
        ]
        cur.executemany(
            "INSERT INTO kas (tanggal, jenis, kategori, keterangan, nominal, pencatat) VALUES (?, ?, ?, ?, ?, ?)",
            sample_kas
        )

    cur.execute("SELECT COUNT(*) FROM kegiatan")
    if cur.fetchone()[0] == 0:
        sample_kegiatan = [
            ("Pengajian Rutin Malam Jumat & Yasinan", "Pengajian", "2026-12-04", "19:30 WIB - Selesai", "Ust. H. Mulyadi, S.Ag", "Pembacaan Surah Yasin, Tahlil, dan kajian kitab Riyadhus Shalihin bersama jamaah Desa Situsari."),
            ("Rapat Koordinasi Pengurus DKM & Warga", "Rapat", "2026-12-07", "20:00 WIB - 21:30 WIB", "Ketua DKM & Ketua RT 01-04", "Pembahasan jadwal piket kebersihan musholla, laporan keuangan kas akhir tahun, dan persiapan panitia Ramadan."),
            ("Kajian Subuh Akhir Pekan", "Pengajian", "2026-12-12", "05:00 WIB - 06:15 WIB", "Ust. Abdul Rahman", "Kajian tafsir tematik dilanjutkan sarapan pagi bersama di serambi musholla."),
            ("Sholat Tarawih, Tadarus & Buka Bersama", "Kegiatan Bulan Ramadan", "2027-02-18", "17:45 WIB - 21:30 WIB", "Panitia Amaliyah Ramadan", "Penyediaan takjil buka puasa bersama warga, sholat Tarawih berjamaah 20 rakaat, dan tadarus Al-Qur'an."),
            ("Peringatan Isra Mi'raj Nabi Muhammad SAW", "Memperingati Hari Besar Islam", "2027-01-05", "19:30 WIB - 22:00 WIB", "KH. Zainuddin (Penceramah Tamu)", "Tabligh Akbar PHBI Desa Situsari Kecamatan Cileungsi-Jonggol, santunan yatim, dan penampilan hadroh remaja."),
            ("Kerja Bakti Bersih-Bersih & Pengecatan Musholla", "Kegiatan Lainnya", "2026-12-13", "07:00 WIB - 11:00 WIB", "Seksi Sarana & Remaja Musholla", "Gotong royong membersihkan karpet, kipas angin, tempat wudhu, dan pengecatan pagar halaman musholla."),
        ]
        cur.executemany(
            "INSERT INTO kegiatan (judul, kategori, tanggal, waktu, penceramah_pj, deskripsi) VALUES (?, ?, ?, ?, ?, ?)",
            sample_kegiatan
        )

    conn.commit()
    conn.close()


# ==========================================
# HELPER COOKIES & AUTENTIKASI
# ==========================================
def get_current_user():
    username = request.cookies.get("musholla_user")
    if not username:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not get_current_user():
            flash("Silakan login terlebih dahulu untuk mengakses fitur tersebut.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user or user["role"] != "admin":
            flash("Akses ditolak. Fitur ini khusus Pengurus/Admin DKM.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated


def format_rupiah(angka):
    return f"Rp {angka:,.0f}".replace(",", ".")


app.jinja_env.filters["rupiah"] = format_rupiah


# ==========================================
# TEMPLATE HTML TERPADU (JINJA2 + BOOTSTRAP 5)
# ==========================================
BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }} - Musholla Darul Istiqomah</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">
    <style>
        :root {
            --emerald-dark: #064e3b;
            --emerald-main: #047857;
            --emerald-light: #ecfdf5;
            --gold-accent: #d97706;
        }
        body { background-color: #f4f7f6; font-family: 'Segoe UI', system-ui, sans-serif; }
        .navbar-custom { background: linear-gradient(135deg, var(--emerald-dark), var(--emerald-main)); }
        .card-stat { border: none; border-radius: 14px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); transition: transform 0.2s; }
        .card-stat:hover { transform: translateY(-3px); }
        .badge-kategori { background-color: var(--emerald-light); color: var(--emerald-dark); border: 1px solid #a7f3d0; }
        .cookie-banner { position: fixed; bottom: 0; left: 0; right: 0; z-index: 1050; background: #1f2937; color: #f9fafb; }
    </style>
</head>
<body>

<nav class="navbar navbar-expand-lg navbar-dark navbar-custom shadow-sm sticky-top">
    <div class="container">
        <a class="navbar-brand fw-bold" href="{{ url_for('dashboard') }}">
            <i class="bi bi-moon-stars-fill text-warning me-2"></i>Musholla Darul Istiqomah
        </a>
        <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navMenu">
            <span class="navbar-toggler-icon"></span>
        </button>
        <div class="collapse navbar-collapse" id="navMenu">
            <ul class="navbar-nav me-auto mb-2 mb-lg-0">
                <li class="nav-item">
                    <a class="nav-link {% if active=='dashboard' %}active fw-semibold{% endif %}" href="{{ url_for('dashboard') }}">
                        <i class="bi bi-speedometer2 me-1"></i>Dashboard
                    </a>
                </li>
                <li class="nav-item">
                    <a class="nav-link {% if active=='kas' %}active fw-semibold{% endif %}" href="{{ url_for('uang_kas') }}">
                        <i class="bi bi-wallet2 me-1"></i>Uang Kas
                    </a>
                </li>
                <li class="nav-item">
                    <a class="nav-link {% if active=='kegiatan' %}active fw-semibold{% endif %}" href="{{ url_for('daftar_kegiatan') }}">
                        <i class="bi bi-calendar-event me-1"></i>Kegiatan & Jadwal
                    </a>
                </li>
                <li class="nav-item">
                    <a class="nav-link {% if active=='cookies' %}active fw-semibold{% endif %}" href="{{ url_for('cookie_info') }}">
                        <i class="bi bi-cookie me-1"></i>Cookies
                    </a>
                </li>
            </ul>
            <div class="d-flex align-items-center gap-2">
                {% if user %}
                    <span class="text-white small me-2">
                        <i class="bi bi-person-circle me-1"></i>{{ user['nama'] }}
                        <span class="badge bg-warning text-dark ms-1">{{ user['role']|upper }}</span>
                    </span>
                    <a href="{{ url_for('logout') }}" class="btn btn-outline-light btn-sm">Logout</a>
                {% else %}
                    <a href="{{ url_for('login') }}" class="btn btn-light btn-sm text-success fw-semibold">Login</a>
                    <a href="{{ url_for('register') }}" class="btn btn-warning btn-sm fw-semibold">Pendaftaran</a>
                {% endif %}
            </div>
        </div>
    </div>
</nav>

<div class="bg-white border-bottom py-2">
    <div class="container d-flex flex-wrap justify-content-between align-items-center small text-muted">
        <span><i class="bi bi-geo-alt-fill text-danger me-1"></i>Desa Situsari, Kec. Cileungsi-Jonggol, Kabupaten Bogor, Jawa Barat</span>
        <span>Status Cookie Sesi:
            {% if request.cookies.get('musholla_user') %}
                <span class="badge bg-success">Aktif ({{ request.cookies.get('musholla_user') }})</span>
            {% else %}
                <span class="badge bg-secondary">Tamu (Belum Login)</span>
            {% endif %}
        </span>
    </div>
</div>

<main class="container my-4 pb-5">
    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for cat, msg in messages %}
                <div class="alert alert-{{ cat }} alert-dismissible fade show" role="alert">
                    {{ msg }}
                    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                </div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    {{ content|safe }}
</main>

{% if not request.cookies.get('cookie_consent') %}
<div class="cookie-banner py-3 px-4 shadow-lg">
    <div class="container d-flex flex-column flex-md-row justify-content-between align-items-center gap-3">
        <div class="small">
            <i class="bi bi-shield-lock-fill text-warning me-2"></i>
            <strong>Pemberitahuan Cookies:</strong> Website Musholla Darul Istiqomah menggunakan HTTP Cookies untuk menyimpan sesi login jamaah/DKM serta preferensi tampilan.
        </div>
        <div class="d-flex gap-2">
            <a href="{{ url_for('set_consent', status='accepted') }}" class="btn btn-success btn-sm">Terima Cookies</a>
            <a href="{{ url_for('set_consent', status='essential') }}" class="btn btn-outline-light btn-sm">Hanya Esensial</a>
        </div>
    </div>
</div>
{% endif %}

<footer class="bg-dark text-light py-3 mt-5">
    <div class="container text-center small">
        &copy; 2026 DKM Musholla Darul Istiqomah — Desa Situsari, Kec. Cileungsi-Jonggol, Kab. Bogor.
    </div>
</footer>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""


# ==========================================
# ROUTES: DASHBOARD, AUTH, COOKIES, KAS, KEGIATAN
# ==========================================
@app.route("/")
def dashboard():
    conn = get_db()
    pemasukan = conn.execute("SELECT COALESCE(SUM(nominal), 0) FROM kas WHERE jenis='Pemasukan'").fetchone()[0]
    pengeluaran = conn.execute("SELECT COALESCE(SUM(nominal), 0) FROM kas WHERE jenis='Pengeluaran'").fetchone()[0]
    saldo = pemasukan - pengeluaran
    total_kegiatan = conn.execute("SELECT COUNT(*) FROM kegiatan").fetchone()[0]
    total_jamaah = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    kegiatan_terdekat = conn.execute("SELECT * FROM kegiatan ORDER BY tanggal ASC LIMIT 4").fetchall()
    kas_terakhir = conn.execute("SELECT * FROM kas ORDER BY tanggal DESC, id DESC LIMIT 5").fetchall()
    conn.close()

    inner = render_template_string("""
    <div class="p-4 mb-4 rounded-4 text-white shadow-sm" style="background: linear-gradient(120deg, #064e3b, #059669);">
        <div class="row align-items-center">
            <div class="col-md-8">
                <span class="badge bg-warning text-dark mb-2">Sistem Informasi DKM & Jamaah</span>
                <h2 class="fw-bold mb-1">Musholla Darul Istiqomah</h2>
                <p class="mb-0 opacity-75">Desa Situsari, Kecamatan Cileungsi-Jonggol, Kabupaten Bogor</p>
            </div>
            <div class="col-md-4 text-md-end mt-3 mt-md-0">
                <a href="{{ url_for('daftar_kegiatan') }}" class="btn btn-light text-success fw-semibold me-1">Lihat Jadwal</a>
                <a href="{{ url_for('uang_kas') }}" class="btn btn-outline-light fw-semibold">Laporan Kas</a>
            </div>
        </div>
    </div>

    <div class="row g-3 mb-4">
        <div class="col-md-3 col-sm-6">
            <div class="card card-stat p-3 border-start border-4 border-success">
                <div class="text-muted small">Saldo Uang Kas</div>
                <h4 class="fw-bold text-success mt-1 mb-0">{{ saldo|rupiah }}</h4>
            </div>
        </div>
        <div class="col-md-3 col-sm-6">
            <div class="card card-stat p-3 border-start border-4 border-primary">
                <div class="text-muted small">Total Pemasukan</div>
                <h5 class="fw-bold text-primary mt-1 mb-0">{{ pemasukan|rupiah }}</h5>
            </div>
        </div>
        <div class="col-md-3 col-sm-6">
            <div class="card card-stat p-3 border-start border-4 border-danger">
                <div class="text-muted small">Total Pengeluaran</div>
                <h5 class="fw-bold text-danger mt-1 mb-0">{{ pengeluaran|rupiah }}</h5>
            </div>
        </div>
        <div class="col-md-3 col-sm-6">
            <div class="card card-stat p-3 border-start border-4 border-warning">
                <div class="text-muted small">Agenda & Jamaah</div>
                <h5 class="fw-bold text-dark mt-1 mb-0">{{ total_kegiatan }} Agenda / {{ total_jamaah }} Akun</h5>
            </div>
        </div>
    </div>

    <div class="row g-4">
        <div class="col-lg-6">
            <div class="card border-0 shadow-sm rounded-4 h-100">
                <div class="card-header bg-white fw-bold py-3 d-flex justify-content-between align-items-center">
                    <span><i class="bi bi-calendar-check text-success me-2"></i>Agenda Keislaman Terdekat</span>
                    <a href="{{ url_for('daftar_kegiatan') }}" class="btn btn-sm btn-outline-success">Semua</a>
                </div>
                <div class="list-group list-group-flush">
                    {% for k in kegiatan_terdekat %}
                    <div class="list-group-item py-3">
                        <div class="d-flex justify-content-between">
                            <span class="badge badge-kategori mb-1">{{ k['kategori'] }}</span>
                            <small class="text-muted">{{ k['tanggal'] }}</small>
                        </div>
                        <h6 class="fw-bold mb-1">{{ k['judul'] }}</h6>
                        <small class="text-muted"><i class="bi bi-clock me-1"></i>{{ k['waktu'] }} &bull; {{ k['penceramah_pj'] }}</small>
                    </div>
                    {% endfor %}
                </div>
            </div>
        </div>

        <div class="col-lg-6">
            <div class="card border-0 shadow-sm rounded-4 h-100">
                <div class="card-header bg-white fw-bold py-3 d-flex justify-content-between align-items-center">
                    <span><i class="bi bi-cash-coin text-success me-2"></i>Mutasi Uang Kas Terbaru</span>
                    <a href="{{ url_for('uang_kas') }}" class="btn btn-sm btn-outline-success">Detail Kas</a>
                </div>
                <div class="table-responsive">
                    <table class="table table-hover align-middle mb-0 small">
                        <thead class="table-light">
                            <tr><th>Tanggal</th><th>Keterangan</th><th class="text-end">Nominal</th></tr>
                        </thead>
                        <tbody>
                            {% for item in kas_terakhir %}
                            <tr>
                                <td>{{ item['tanggal'] }}</td>
                                <td>
                                    <div class="fw-semibold">{{ item['keterangan'] }}</div>
                                    <span class="text-muted">{{ item['kategori'] }}</span>
                                </td>
                                <td class="text-end fw-bold {{ 'text-success' if item['jenis']=='Pemasukan' else 'text-danger' }}">
                                    {{ '+' if item['jenis']=='Pemasukan' else '-' }} {{ item['nominal']|rupiah }}
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    """, saldo=saldo, pemasukan=pemasukan, pengeluaran=pengeluaran, total_kegiatan=total_kegiatan,
         total_jamaah=total_jamaah, kegiatan_terdekat=kegiatan_terdekat, kas_terakhir=kas_terakhir)

    return render_template_string(BASE_TEMPLATE, title="Dashboard", active="dashboard", user=get_current_user(), content=inner)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            resp = make_response(redirect(url_for("dashboard")))
            max_age = 7 * 24 * 3600 if remember else None
            resp.set_cookie("musholla_user", user["username"], max_age=max_age, httponly=True, samesite="Lax")
            resp.set_cookie("musholla_role", user["role"], max_age=max_age, samesite="Lax")
            resp.set_cookie("last_login", datetime.now().strftime("%Y-%m-%d %H:%M:%S"), max_age=max_age)
            flash(f"Assalamu'alaikum, {user['nama']}! Berhasil login.", "success")
            return resp
        else:
            flash("Username atau password salah.", "danger")

    inner = render_template_string("""
    <div class="row justify-content-center">
        <div class="col-md-5">
            <div class="card border-0 shadow-sm rounded-4 p-4">
                <h4 class="fw-bold text-center text-success mb-1">Login Jamaah & DKM</h4>
                <p class="text-muted text-center small mb-4">Musholla Darul Istiqomah Situsari</p>
                <form method="POST">
                    <div class="mb-3">
                        <label class="form-label">Username</label>
                        <input type="text" name="username" class="form-control" placeholder="Masukkan username" required>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Password</label>
                        <input type="password" name="password" class="form-control" placeholder="Masukkan password" required>
                    </div>
                    <div class="form-check mb-3">
                        <input class="form-check-input" type="checkbox" name="remember" id="remember" checked>
                        <label class="form-check-label small" for="remember">Simpan sesi di Cookies selama 7 hari</label>
                    </div>
                    <button type="submit" class="btn btn-success w-100 fw-semibold">Masuk</button>
                </form>
                <div class="alert alert-light border mt-3 mb-2 small">
                    <strong>Akun Demo Admin DKM:</strong><br>
                    Username: <code>admin</code> | Password: <code>admin123</code><br>
                    <strong>Akun Demo Jamaah:</strong><br>
                    Username: <code>hendra</code> | Password: <code>jamaah123</code>
                </div>
                <div class="text-center small mt-2">
                    Belum punya akun? <a href="{{ url_for('register') }}">Daftar Jamaah Baru</a>
                </div>
            </div>
        </div>
    </div>
    """)
    return render_template_string(BASE_TEMPLATE, title="Login", active="login", user=get_current_user(), content=inner)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        no_hp = request.form.get("no_hp", "").strip()
        alamat_rt = request.form.get("alamat_rt", "").strip()

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (nama, username, password_hash, no_hp, alamat_rt, role) VALUES (?, ?, ?, ?, ?, 'jamaah')",
                (nama, username, generate_password_hash(password), no_hp, alamat_rt)
            )
            conn.commit()
            flash("Pendaftaran jamaah berhasil! Silakan login.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username sudah digunakan, silakan pilih username lain.", "danger")
        finally:
            conn.close()

    inner = render_template_string("""
    <div class="row justify-content-center">
        <div class="col-md-6">
            <div class="card border-0 shadow-sm rounded-4 p-4">
                <h4 class="fw-bold text-center text-success mb-1">Pendaftaran Jamaah Baru</h4>
                <p class="text-muted text-center small mb-4">Desa Situsari, Kec. Cileungsi-Jonggol, Kab. Bogor</p>
                <form method="POST">
                    <div class="mb-3">
                        <label class="form-label">Nama Lengkap</label>
                        <input type="text" name="nama" class="form-control" required>
                    </div>
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label class="form-label">Username</label>
                            <input type="text" name="username" class="form-control" required>
                        </div>
                        <div class="col-md-6 mb-3">
                            <label class="form-label">Password</label>
                            <input type="password" name="password" class="form-control" required>
                        </div>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Nomor WhatsApp / HP</label>
                        <input type="text" name="no_hp" class="form-control" placeholder="0812xxxxxxxx" required>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Alamat Domisili (RT/RW Desa Situsari)</label>
                        <input type="text" name="alamat_rt" class="form-control" placeholder="Contoh: RT 03 / RW 04 Desa Situsari" required>
                    </div>
                    <button type="submit" class="btn btn-success w-100 fw-semibold">Daftar Sekarang</button>
                </form>
            </div>
        </div>
    </div>
    """)
    return render_template_string(BASE_TEMPLATE, title="Pendaftaran", active="register", user=get_current_user(), content=inner)


@app.route("/logout")
def logout():
    resp = make_response(redirect(url_for("login")))
    resp.delete_cookie("musholla_user")
    resp.delete_cookie("musholla_role")
    flash("Anda telah keluar dan cookie sesi telah dihapus.", "info")
    return resp


@app.route("/cookies/consent/<status>")
def set_consent(status):
    resp = make_response(redirect(request.referrer or url_for("dashboard")))
    resp.set_cookie("cookie_consent", status, max_age=30 * 24 * 3600)
    return resp


@app.route("/cookies")
def cookie_info():
    inner = render_template_string("""
    <div class="card border-0 shadow-sm rounded-4 p-4">
        <h4 class="fw-bold text-success mb-2"><i class="bi bi-cookie me-2"></i>Manajemen & Inspeksi HTTP Cookies</h4>
        <p class="text-muted small">Berikut adalah data cookie yang tersimpan pada browser Anda untuk sistem Musholla Darul Istiqomah:</p>
        <div class="table-responsive">
            <table class="table table-bordered align-middle">
                <thead class="table-light">
                    <tr><th>Nama Cookie</th><th>Nilai Saat Ini</th><th>Fungsi</th></tr>
                </thead>
                <tbody>
                    <tr>
                        <td><code>musholla_user</code></td>
                        <td>{{ request.cookies.get('musholla_user', '(Tidak ada)') }}</td>
                        <td>Menyimpan identitas username jamaah/admin yang sedang login (HttpOnly).</td>
                    </tr>
                    <tr>
                        <td><code>musholla_role</code></td>
                        <td>{{ request.cookies.get('musholla_role', '(Tidak ada)') }}</td>
                        <td>Menyimpan hak akses pengguna (admin DKM atau jamaah).</td>
                    </tr>
                    <tr>
                        <td><code>last_login</code></td>
                        <td>{{ request.cookies.get('last_login', '(Tidak ada)') }}</td>
                        <td>Mencatat waktu terakhir kali pengguna masuk ke sistem.</td>
                    </tr>
                    <tr>
                        <td><code>cookie_consent</code></td>
                        <td>{{ request.cookies.get('cookie_consent', 'Belum dipilih') }}</td>
                        <td>Menyimpan preferensi persetujuan penggunaan cookies.</td>
                    </tr>
                </tbody>
            </table>
        </div>
        <div class="d-flex gap-2 mt-2">
            <a href="{{ url_for('set_consent', status='accepted') }}" class="btn btn-success btn-sm">Setujui Semua Cookies</a>
            <a href="{{ url_for('logout') }}" class="btn btn-outline-danger btn-sm">Hapus Cookie Sesi</a>
        </div>
    </div>
    """)
    return render_template_string(BASE_TEMPLATE, title="Cookies", active="cookies", user=get_current_user(), content=inner)


@app.route("/kas", methods=["GET", "POST"])
def uang_kas():
    user = get_current_user()
    conn = get_db()

    if request.method == "POST":
        if not user or user["role"] != "admin":
            conn.close()
            flash("Hanya Admin DKM yang dapat menambah catatan kas.", "danger")
            return redirect(url_for("uang_kas"))

        tanggal = request.form.get("tanggal")
        jenis = request.form.get("jenis")
        kategori = request.form.get("kategori")
        keterangan = request.form.get("keterangan")
        nominal = int(request.form.get("nominal", 0))

        conn.execute(
            "INSERT INTO kas (tanggal, jenis, kategori, keterangan, nominal, pencatat) VALUES (?, ?, ?, ?, ?, ?)",
            (tanggal, jenis, kategori, keterangan, nominal, user["nama"])
        )
        conn.commit()
        flash("Transaksi uang kas berhasil ditambahkan.", "success")
        return redirect(url_for("uang_kas"))

    filter_jenis = request.args.get("jenis", "")
    query = "SELECT * FROM kas"
    params = []
    if filter_jenis in ("Pemasukan", "Pengeluaran"):
        query += " WHERE jenis = ?"
        params.append(filter_jenis)
    query += " ORDER BY tanggal DESC, id DESC"

    transaksi = conn.execute(query, params).fetchall()
    pemasukan = conn.execute("SELECT COALESCE(SUM(nominal), 0) FROM kas WHERE jenis='Pemasukan'").fetchone()[0]
    pengeluaran = conn.execute("SELECT COALESCE(SUM(nominal), 0) FROM kas WHERE jenis='Pengeluaran'").fetchone()[0]
    saldo = pemasukan - pengeluaran
    conn.close()

    inner = render_template_string("""
    <div class="d-flex flex-wrap justify-content-between align-items-center mb-3 gap-2">
        <div>
            <h4 class="fw-bold text-success mb-0">Transparansi Uang Kas Musholla</h4>
            <small class="text-muted">Saldo Aktif: <strong class="text-success">{{ saldo|rupiah }}</strong></small>
        </div>
        <div class="btn-group">
            <a href="{{ url_for('uang_kas') }}" class="btn btn-sm btn-outline-success {{ 'active' if not filter_jenis }}">Semua</a>
            <a href="{{ url_for('uang_kas', jenis='Pemasukan') }}" class="btn btn-sm btn-outline-success {{ 'active' if filter_jenis=='Pemasukan' }}">Pemasukan</a>
            <a href="{{ url_for('uang_kas', jenis='Pengeluaran') }}" class="btn btn-sm btn-outline-danger {{ 'active' if filter_jenis=='Pengeluaran' }}">Pengeluaran</a>
        </div>
    </div>

    {% if user and user['role'] == 'admin' %}
    <div class="card border-0 shadow-sm rounded-4 p-4 mb-4">
        <h6 class="fw-bold mb-3"><i class="bi bi-plus-circle text-success me-1"></i>Catat Transaksi Kas Baru (Admin DKM)</h6>
        <form method="POST" class="row g-3">
            <div class="col-md-2">
                <label class="form-label small">Tanggal</label>
                <input type="date" name="tanggal" class="form-control form-control-sm" value="{{ today }}" required>
            </div>
            <div class="col-md-2">
                <label class="form-label small">Jenis</label>
                <select name="jenis" class="form-select form-select-sm" required>
                    <option value="Pemasukan">Pemasukan</option>
                    <option value="Pengeluaran">Pengeluaran</option>
                </select>
            </div>
            <div class="col-md-3">
                <label class="form-label small">Kategori</label>
                <select name="kategori" class="form-select form-select-sm" required>
                    <option value="Infaq Jumat">Infaq Jumat</option>
                    <option value="Donasi Pembangunan">Donasi Pembangunan</option>
                    <option value="Operasional Listrik & Air">Operasional Listrik & Air</option>
                    <option value="Konsumsi Pengajian">Konsumsi Pengajian</option>
                    <option value="Ramadan & PHBI">Ramadan & PHBI</option>
                    <option value="Santunan Yatim">Santunan Yatim</option>
                </select>
            </div>
            <div class="col-md-3">
                <label class="form-label small">Keterangan</label>
                <input type="text" name="keterangan" class="form-control form-control-sm" placeholder="Uraian transaksi" required>
            </div>
            <div class="col-md-2">
                <label class="form-label small">Nominal (Rp)</label>
                <input type="number" name="nominal" class="form-control form-control-sm" min="1000" required>
            </div>
            <div class="col-12 text-end">
                <button type="submit" class="btn btn-success btn-sm px-4">Simpan Kas</button>
            </div>
        </form>
    </div>
    {% endif %}

    <div class="card border-0 shadow-sm rounded-4 overflow-hidden">
        <div class="table-responsive">
            <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                    <tr>
                        <th>Tanggal</th>
                        <th>Jenis</th>
                        <th>Kategori</th>
                        <th>Keterangan</th>
                        <th>Pencatat</th>
                        <th class="text-end">Nominal</th>
                        {% if user and user['role'] == 'admin' %}<th class="text-center">Aksi</th>{% endif %}
                    </tr>
                </thead>
                <tbody>
                    {% for t in transaksi %}
                    <tr>
                        <td>{{ t['tanggal'] }}</td>
                        <td>
                            <span class="badge {{ 'bg-success' if t['jenis']=='Pemasukan' else 'bg-danger' }}">{{ t['jenis'] }}</span>
                        </td>
                        <td>{{ t['kategori'] }}</td>
                        <td>{{ t['keterangan'] }}</td>
                        <td class="small text-muted">{{ t['pencatat'] }}</td>
                        <td class="text-end fw-bold {{ 'text-success' if t['jenis']=='Pemasukan' else 'text-danger' }}">
                            {{ t['nominal']|rupiah }}
                        </td>
                        {% if user and user['role'] == 'admin' %}
                        <td class="text-center">
                            <a href="{{ url_for('hapus_kas', id=t['id']) }}" class="btn btn-sm btn-outline-danger" onclick="return confirm('Hapus catatan kas ini?')">
                                <i class="bi bi-trash"></i>
                            </a>
                        </td>
                        {% endif %}
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    """, transaksi=transaksi, saldo=saldo, filter_jenis=filter_jenis, user=user, today=datetime.now().strftime("%Y-%m-%d"))

    return render_template_string(BASE_TEMPLATE, title="Uang Kas", active="kas", user=user, content=inner)


@app.route("/kas/hapus/<int:id>")
@admin_required
def hapus_kas(id):
    conn = get_db()
    conn.execute("DELETE FROM kas WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Catatan kas berhasil dihapus.", "info")
    return redirect(url_for("uang_kas"))


@app.route("/kegiatan", methods=["GET", "POST"])
def daftar_kegiatan():
    user = get_current_user()
    conn = get_db()

    if request.method == "POST":
        if not user or user["role"] != "admin":
            conn.close()
            flash("Hanya Admin DKM yang dapat menambahkan jadwal kegiatan.", "danger")
            return redirect(url_for("daftar_kegiatan"))

        conn.execute(
            "INSERT INTO kegiatan (judul, kategori, tanggal, waktu, penceramah_pj, deskripsi) VALUES (?, ?, ?, ?, ?, ?)",
            (
                request.form.get("judul"),
                request.form.get("kategori"),
                request.form.get("tanggal"),
                request.form.get("waktu"),
                request.form.get("penceramah_pj"),
                request.form.get("deskripsi"),
            )
        )
        conn.commit()
        flash("Agenda kegiatan keislaman berhasil ditambahkan.", "success")
        return redirect(url_for("daftar_kegiatan"))

    kategori_filter = request.args.get("kategori", "")
    semua_kategori = [
        "Pengajian",
        "Rapat",
        "Kegiatan Bulan Ramadan",
        "Memperingati Hari Besar Islam",
        "Kegiatan Lainnya"
    ]

    if kategori_filter in semua_kategori:
        kegiatan_list = conn.execute("SELECT * FROM kegiatan WHERE kategori = ? ORDER BY tanggal ASC", (kategori_filter,)).fetchall()
    else:
        kegiatan_list = conn.execute("SELECT * FROM kegiatan ORDER BY tanggal ASC").fetchall()

    # Hitung jumlah peserta & status kehadiran user saat ini
    data_kegiatan = []
    for k in kegiatan_list:
        jml_hadir = conn.execute("SELECT COUNT(*) FROM kehadiran WHERE kegiatan_id = ?", (k["id"],)).fetchone()[0]
        sudah_daftar = False
        if user:
            cek = conn.execute("SELECT 1 FROM kehadiran WHERE kegiatan_id = ? AND user_id = ?", (k["id"], user["id"])).fetchone()
            sudah_daftar = bool(cek)
        data_kegiatan.append({**dict(k), "jml_hadir": jml_hadir, "sudah_daftar": sudah_daftar})

    conn.close()

    inner = render_template_string("""
    <div class="mb-3">
        <h4 class="fw-bold text-success mb-1">Kegiatan Keislaman, Pengajian, Rapat, Ramadan & PHBI</h4>
        <p class="text-muted small mb-3">Jadwal resmi Musholla Darul Istiqomah Desa Situsari, Kecamatan Cileungsi-Jonggol, Kab. Bogor</p>
        <div class="d-flex flex-wrap gap-2">
            <a href="{{ url_for('daftar_kegiatan') }}" class="btn btn-sm {{ 'btn-success' if not kategori_filter else 'btn-outline-success' }}">Semua Kategori</a>
            {% for kat in semua_kategori %}
                <a href="{{ url_for('daftar_kegiatan', kategori=kat) }}" class="btn btn-sm {{ 'btn-success' if kategori_filter==kat else 'btn-outline-success' }}">{{ kat }}</a>
            {% endfor %}
        </div>
    </div>

    {% if user and user['role'] == 'admin' %}
    <div class="card border-0 shadow-sm rounded-4 p-4 mb-4">
        <h6 class="fw-bold mb-3"><i class="bi bi-calendar-plus text-success me-1"></i>Tambah Agenda Kegiatan Baru (Admin DKM)</h6>
        <form method="POST" class="row g-3">
            <div class="col-md-5">
                <label class="form-label small">Judul Kegiatan</label>
                <input type="text" name="judul" class="form-control form-control-sm" required>
            </div>
            <div class="col-md-4">
                <label class="form-label small">Kategori Kegiatan</label>
                <select name="kategori" class="form-select form-select-sm" required>
                    {% for kat in semua_kategori %}
                        <option value="{{ kat }}">{{ kat }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="col-md-3">
                <label class="form-label small">Tanggal</label>
                <input type="date" name="tanggal" class="form-control form-control-sm" required>
            </div>
            <div class="col-md-4">
                <label class="form-label small">Waktu Pelaksanaan</label>
                <input type="text" name="waktu" class="form-control form-control-sm" placeholder="19:30 WIB - Selesai" required>
            </div>
            <div class="col-md-4">
                <label class="form-label small">Penceramah / Penanggung Jawab</label>
                <input type="text" name="penceramah_pj" class="form-control form-control-sm" required>
            </div>
            <div class="col-md-4">
                <label class="form-label small">Deskripsi Singkat</label>
                <input type="text" name="deskripsi" class="form-control form-control-sm" required>
            </div>
            <div class="col-12 text-end">
                <button type="submit" class="btn btn-success btn-sm px-4">Publikasikan Jadwal</button>
            </div>
        </form>
    </div>
    {% endif %}

    <div class="row g-3">
        {% for k in data_kegiatan %}
        <div class="col-md-6">
            <div class="card border-0 shadow-sm rounded-4 h-100 p-4">
                <div class="d-flex justify-content-between align-items-start mb-2">
                    <span class="badge badge-kategori">{{ k['kategori'] }}</span>
                    <span class="badge bg-light text-dark border"><i class="bi bi-calendar3 me-1"></i>{{ k['tanggal'] }}</span>
                </div>
                <h5 class="fw-bold mb-1">{{ k['judul'] }}</h5>
                <div class="small text-muted mb-2">
                    <i class="bi bi-clock me-1"></i>{{ k['waktu'] }} &bull;
                    <i class="bi bi-person-badge me-1"></i>{{ k['penceramah_pj'] }}
                </div>
                <p class="small text-secondary mb-3">{{ k['deskripsi'] }}</p>
                <div class="mt-auto pt-3 border-top d-flex justify-content-between align-items-center">
                    <span class="small text-muted"><i class="bi bi-people-fill text-success me-1"></i>{{ k['jml_hadir'] }} Jamaah Konfirmasi Hadir</span>
                    <div class="d-flex gap-2">
                        {% if user %}
                            <a href="{{ url_for('toggle_hadir', id=k['id']) }}" class="btn btn-sm {{ 'btn-success' if k['sudah_daftar'] else 'btn-outline-success' }}">
                                {{ 'Terdaftar Hadir ✓' if k['sudah_daftar'] else 'Ikut Hadir' }}
                            </a>
                            {% if user['role'] == 'admin' %}
                                <a href="{{ url_for('hapus_kegiatan', id=k['id']) }}" class="btn btn-sm btn-outline-danger" onclick="return confirm('Hapus agenda ini?')">
                                    <i class="bi bi-trash"></i>
                                </a>
                            {% endif %}
                        {% else %}
                            <a href="{{ url_for('login') }}" class="btn btn-sm btn-outline-secondary">Login untuk Konfirmasi</a>
                        {% endif %}
                    </div>
                </div>
            </div>
        </div>
        {% endfor %}
    </div>
    """, data_kegiatan=data_kegiatan, semua_kategori=semua_kategori, kategori_filter=kategori_filter, user=user)

    return render_template_string(BASE_TEMPLATE, title="Kegiatan & Jadwal", active="kegiatan", user=user, content=inner)


@app.route("/kegiatan/hadir/<int:id>")
@login_required
def toggle_hadir(id):
    user = get_current_user()
    conn = get_db()
    cek = conn.execute("SELECT id FROM kehadiran WHERE kegiatan_id = ? AND user_id = ?", (id, user["id"])).fetchone()
    if cek:
        conn.execute("DELETE FROM kehadiran WHERE id = ?", (cek["id"],))
        flash("Konfirmasi kehadiran dibatalkan.", "info")
    else:
        conn.execute("INSERT INTO kehadiran (kegiatan_id, user_id) VALUES (?, ?)", (id, user["id"]))
        flash("Jazakallah khairan! Anda terdaftar hadir pada kegiatan ini.", "success")
    conn.commit()
    conn.close()
    return redirect(request.referrer or url_for("daftar_kegiatan"))


@app.route("/kegiatan/hapus/<int:id>")
@admin_required
def hapus_kegiatan(id):
    conn = get_db()
    conn.execute("DELETE FROM kegiatan WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Agenda kegiatan berhasil dihapus.", "info")
    return redirect(url_for("daftar_kegiatan"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
