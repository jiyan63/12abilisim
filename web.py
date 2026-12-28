# -*- coding: utf-8 -*-
"""
ATATÜRK MTAL – Hakkâri
Tek dosyalık okul web sitesi (Flask + SQLite)

Kurulum:
    py -m pip install flask
Çalıştırma:
    py app.py
Tarayıcı:
    http://127.0.0.1:5000

İlk yönetici girişi:
    Kullanıcı adı: admin
    Şifre: AtaturkMTAL2026!
Güvenlik için uygulamayı internete açmadan önce ADMIN_PASSWORD değerini değiştirin.
"""

import os
import sqlite3
from datetime import datetime
from functools import wraps
from pathlib import Path

from flask import (
    Flask, request, redirect, url_for, session, flash,
    render_template_string, abort
)
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "okul.db"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "degistirilmesi-gereken-gizli-anahtar")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "AtaturkMTAL2026!")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

AREAS = [
    ("Bilişim Teknolojileri", "Yazılım, programlama, ağ sistemleri ve dijital üretim."),
    ("Elektrik-Elektronik Teknolojisi", "Elektrik sistemleri, elektronik devreler ve uygulamalı teknik eğitim."),
    ("Makine ve Tasarım Teknolojisi", "Üretim, tasarım, teknik çizim ve atölye uygulamaları."),
    ("Diğer Mesleki Alanlar", "Okulumuzdaki güncel alan ve dallar hakkında bilgi almak için okul idaresine başvurabilirsiniz.")
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Duyuru',
    body TEXT NOT NULL,
    image TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS gallery (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    caption TEXT NOT NULL,
    image TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.executescript(SCHEMA)
        count = con.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
        if count == 0:
            now = datetime.now().strftime("%d.%m.%Y")
            con.execute(
                "INSERT INTO posts(title, category, body, image, created_at) VALUES(?,?,?,?,?)",
                ("ATATÜRK MTAL web sitesine hoş geldiniz", "Duyuru",
                 "Okulumuzdan haberleri, duyuruları ve etkinlikleri bu sayfadan takip edebilirsiniz.",
                 None, now)
            )

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(file):
    if not file or not file.filename:
        return None
    if not allowed_file(file.filename):
        raise ValueError("Yalnızca PNG, JPG, JPEG, WEBP veya GIF dosyaları yükleyebilirsiniz.")
    safe = secure_filename(file.filename)
    ext = safe.rsplit(".", 1)[1].lower()
    filename = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}.{ext}"
    file.save(UPLOAD_DIR / filename)
    return filename

def remove_image(filename):
    if filename:
        path = UPLOAD_DIR / filename
        if path.exists() and path.is_file():
            path.unlink()

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            flash("Bu sayfayı görüntülemek için yönetici girişi yapmalısınız.", "warning")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

BASE_TEMPLATE = r"""
<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#102b52">
<title>{{ page_title }} | ATATÜRK MTAL – Hakkâri</title>
<meta name="description" content="ATATÜRK MTAL – Hakkâri okul tanıtımı, duyurular, etkinlikler ve mesleki eğitim.">
<style>
:root{--navy:#102b52;--blue:#1769aa;--cyan:#25a9c8;--ink:#182536;--muted:#65758b;--bg:#f4f7fb;--white:#fff;--line:#e4eaf1;--shadow:0 14px 38px rgba(16,43,82,.10)}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;color:var(--ink);background:var(--bg);line-height:1.65}
a{color:inherit;text-decoration:none}.container{width:min(1160px,92%);margin:auto}
.topbar{background:#0a1d38;color:#dbe8f7;font-size:13px;padding:8px 0}.topbar .container{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{background:#fff;position:sticky;top:0;z-index:20;box-shadow:0 4px 20px rgba(10,29,56,.07)}
.navwrap{min-height:82px;display:flex;align-items:center;justify-content:space-between;gap:22px}
.brand{display:flex;align-items:center;gap:13px;min-width:230px}.crest{width:52px;height:52px;border-radius:16px;background:linear-gradient(145deg,var(--navy),var(--blue));display:grid;place-items:center;color:white;font-weight:900;font-size:17px;box-shadow:0 8px 18px #1769aa35}
.brand strong{display:block;color:var(--navy);font-size:17px;line-height:1.2}.brand small{color:var(--muted);font-size:12px}
nav{display:flex;align-items:center;gap:22px}nav a{font-size:14px;font-weight:650;color:#35465c}nav a:hover{color:var(--blue)}
.adminlink{background:#edf5fc;color:var(--blue);padding:9px 14px;border-radius:10px}
.menu-btn{display:none;border:0;background:#edf5fc;color:var(--navy);font-size:24px;border-radius:10px;padding:5px 12px}
.hero{position:relative;overflow:hidden;background:linear-gradient(115deg,rgba(8,29,58,.96),rgba(18,83,139,.88)),radial-gradient(circle at 85% 20%,#2ebbd0,transparent 34%);color:#fff;padding:86px 0 78px}
.hero:after{content:"";position:absolute;width:440px;height:440px;border:1px solid #ffffff22;border-radius:50%;right:-100px;top:-190px;box-shadow:0 0 0 45px #ffffff08,0 0 0 90px #ffffff06}
.hero-content{position:relative;z-index:1;max-width:760px}.eyebrow{display:inline-flex;gap:9px;align-items:center;border:1px solid #ffffff44;background:#ffffff12;border-radius:99px;padding:7px 13px;font-size:12px;letter-spacing:1.3px;text-transform:uppercase}
.hero h1{font-size:clamp(34px,5vw,58px);line-height:1.12;margin:22px 0 16px;letter-spacing:-1.5px}.hero p{font-size:18px;color:#dceafa;max-width:650px;margin:0 0 28px}
.btn{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:11px;padding:12px 19px;font-weight:750;cursor:pointer;background:var(--blue);color:white;transition:.2s}.btn:hover{transform:translateY(-2px);filter:brightness(1.07)}.btn-light{background:#fff;color:var(--navy);margin-right:8px}.btn-outline{background:transparent;border:1px solid #ffffff80;color:white}
.quick{margin-top:-28px;position:relative;z-index:2}.quickgrid{display:grid;grid-template-columns:repeat(3,1fr);background:white;border-radius:18px;box-shadow:var(--shadow);overflow:hidden}.quickitem{padding:22px 25px;border-right:1px solid var(--line)}.quickitem:last-child{border:0}.quickitem b{display:block;color:var(--navy);font-size:16px}.quickitem span{font-size:13px;color:var(--muted)}
section{padding:66px 0}.section-head{display:flex;justify-content:space-between;align-items:end;gap:20px;margin-bottom:27px}.kicker{color:var(--blue);font-size:12px;text-transform:uppercase;letter-spacing:1.5px;font-weight:800}.section-head h2{margin:5px 0 0;color:var(--navy);font-size:clamp(26px,3vw,36px);line-height:1.2}.section-head p{color:var(--muted);max-width:500px;margin:0}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.card{background:#fff;border:1px solid var(--line);border-radius:17px;overflow:hidden;box-shadow:0 5px 20px rgba(16,43,82,.04)}.card-body{padding:21px}.card h3{margin:7px 0 8px;color:var(--navy);font-size:19px;line-height:1.35}.card p{margin:0;color:var(--muted);font-size:14px}.tag{display:inline-block;background:#eaf5fc;color:#1769aa;border-radius:7px;padding:4px 9px;font-size:11px;font-weight:800}
.card-img{width:100%;height:190px;object-fit:cover;display:block;background:#e9eff6}.date{color:#8a98a9;font-size:12px}
.about{background:white}.aboutgrid{display:grid;grid-template-columns:1fr 1fr;gap:42px;align-items:center}.about-panel{background:linear-gradient(145deg,#102b52,#1769aa);border-radius:22px;padding:35px;color:#fff;min-height:270px;display:flex;flex-direction:column;justify-content:end;position:relative;overflow:hidden}.about-panel:before{content:"";position:absolute;width:250px;height:250px;border:35px solid #ffffff12;border-radius:50%;right:-65px;top:-85px}.about-panel h3{font-size:26px;margin:0 0 8px;position:relative}.about-panel p{color:#dceafa;margin:0;position:relative}.about-copy h2{font-size:34px;line-height:1.2;color:var(--navy);margin:8px 0 15px}.about-copy p{color:var(--muted)}
.area-card{padding:24px}.area-icon{width:46px;height:46px;border-radius:13px;background:#eaf5fc;display:grid;place-items:center;color:var(--blue);font-size:22px}
.cta{background:linear-gradient(110deg,#102b52,#1769aa);color:#fff;border-radius:22px;padding:35px 40px;display:flex;align-items:center;justify-content:space-between;gap:25px}.cta h2{margin:0 0 5px;font-size:27px}.cta p{margin:0;color:#dceafa}
footer{background:#091a32;color:#c4d1e1;padding:42px 0 20px}.footergrid{display:grid;grid-template-columns:2fr 1fr 1fr;gap:35px}.footergrid h3,.footergrid h4{color:#fff;margin-top:0}.footergrid p,.footergrid a{font-size:13px;color:#c4d1e1}.footergrid a{display:block;margin:7px 0}.copyright{border-top:1px solid #ffffff20;margin-top:28px;padding-top:16px;font-size:12px;color:#9eafc4}
.flash{padding:12px 16px;border-radius:10px;margin:15px 0;background:#eaf5fc;color:#174d7b}.flash.warning{background:#fff4df;color:#805400}.flash.error{background:#ffeded;color:#9c2424}
.pagehead{background:linear-gradient(110deg,#102b52,#1769aa);color:white;padding:45px 0}.pagehead h1{margin:0;font-size:36px}.pagehead p{margin:5px 0 0;color:#dceafa}
.content{padding:38px 0 70px}.prose{background:white;border:1px solid var(--line);border-radius:17px;padding:28px}.prose p{color:#52647a;white-space:pre-wrap}
.formbox{max-width:560px;margin:30px auto;background:white;padding:28px;border-radius:18px;box-shadow:var(--shadow)}
label{display:block;font-weight:700;font-size:13px;margin:13px 0 6px}input,textarea,select{width:100%;padding:12px 13px;border:1px solid #d9e2ec;border-radius:9px;font:inherit;background:#fff}textarea{min-height:140px;resize:vertical}
.actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}.btn-danger{background:#bd3540}.btn-secondary{background:#eaf0f6;color:#263d59}
.adminbar{background:#eaf2fa;padding:12px 0}.adminbar .container{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}
.tablewrap{overflow-x:auto;background:white;border-radius:14px;border:1px solid var(--line)}table{border-collapse:collapse;width:100%;min-width:650px}th,td{text-align:left;padding:13px;border-bottom:1px solid var(--line);font-size:13px}th{background:#f2f6fa;color:var(--navy)}td form{display:inline}
.empty{padding:35px;text-align:center;background:white;border-radius:15px;color:var(--muted)}
@media(max-width:850px){nav{display:none;position:absolute;top:82px;left:0;right:0;background:white;padding:18px 4%;box-shadow:0 12px 20px #102b5215;flex-direction:column;align-items:stretch;gap:13px}nav.open{display:flex}.menu-btn{display:block}.grid{grid-template-columns:repeat(2,1fr)}.aboutgrid{grid-template-columns:1fr}.footergrid{grid-template-columns:1fr 1fr}.footergrid>div:first-child{grid-column:1/-1}}
@media(max-width:560px){.topbar .container{justify-content:center;text-align:center}.navwrap{min-height:72px}.brand{min-width:0}.brand strong{font-size:14px}.brand small{font-size:11px}.crest{width:44px;height:44px}.hero{padding:65px 0 60px}.hero p{font-size:16px}.quickgrid{grid-template-columns:1fr}.quickitem{border-right:0;border-bottom:1px solid var(--line);padding:15px 20px}.quickitem:last-child{border-bottom:0}section{padding:48px 0}.grid{grid-template-columns:1fr}.section-head{display:block}.section-head p{margin-top:10px}.cta{padding:26px;display:block}.cta .btn{margin-top:18px}.footergrid{grid-template-columns:1fr}.footergrid>div:first-child{grid-column:auto}.pagehead h1{font-size:29px}.prose{padding:20px}}
</style>
</head>
<body>
<div class="topbar"><div class="container"><span>📍 Hakkâri, Türkiye</span><span>Bilgi • Eğitim • Mesleki Gelişim</span></div></div>
<header><div class="container navwrap">
<a class="brand" href="{{ url_for('home') }}"><span class="crest">AM</span><span><strong>ATATÜRK MTAL</strong><small>HAKKÂRİ • MESLEKİ VE TEKNİK EĞİTİM</small></span></a>
<button class="menu-btn" onclick="document.getElementById('nav').classList.toggle('open')" aria-label="Menüyü aç">☰</button>
<nav id="nav">
<a href="{{ url_for('home') }}">Ana Sayfa</a><a href="{{ url_for('about') }}">Okulumuz</a><a href="{{ url_for('areas') }}">Alanlarımız</a><a href="{{ url_for('announcements') }}">Duyurular</a><a href="{{ url_for('gallery_page') }}">Galeri</a><a href="{{ url_for('contact') }}">İletişim</a><a class="adminlink" href="{{ url_for('login') }}">Yönetici</a>
</nav></div></header>
{% with messages = get_flashed_messages(with_categories=true) %}{% if messages %}<div class="container">{% for category,message in messages %}<div class="flash {{ category }}">{{ message }}</div>{% endfor %}</div>{% endif %}{% endwith %}
{{ content|safe }}
<footer><div class="container"><div class="footergrid">
<div><h3>ATATÜRK MTAL – Hakkâri</h3><p>Bilgi, beceri ve üretim odaklı mesleki eğitim anlayışıyla geleceğe hazırlanan öğrencilerimizin okul web sitesi.</p></div>
<div><h4>Hızlı Bağlantılar</h4><a href="{{ url_for('about') }}">Okulumuz</a><a href="{{ url_for('areas') }}">Alanlarımız</a><a href="{{ url_for('announcements') }}">Duyurular</a></div>
<div><h4>İletişim</h4><p>Hakkâri, Türkiye</p><a href="{{ url_for('contact') }}">İletişim sayfası</a><a href="{{ url_for('login') }}">Yönetici girişi</a></div>
</div><div class="copyright">© {{ year }} ATATÜRK MTAL – Hakkâri. Tüm hakları saklıdır. <span style="float:right">Eğitimle geleceğe.</span></div></div></footer>
</body></html>
"""

def page(content, title="Ana Sayfa"):
    return render_template_string(BASE_TEMPLATE, content=content, page_title=title, year=datetime.now().year)

@app.route("/")
def home():
    with db() as con:
        posts = con.execute("SELECT * FROM posts ORDER BY id DESC LIMIT 3").fetchall()
        photos = con.execute("SELECT * FROM gallery ORDER BY id DESC LIMIT 3").fetchall()
    content = render_template_string(r"""
<section class="hero"><div class="container hero-content">
<span class="eyebrow">✦ HAKKÂRİ • MESLEKİ VE TEKNİK EĞİTİM</span>
<h1>Geleceğini bilgiyle,<br>beceriyle ve üretimle kur.</h1>
<p>ATATÜRK MTAL ailesi olarak öğrencilerimizi çağın gerektirdiği bilgi, beceri ve değerlerle geleceğe hazırlıyoruz.</p>
<a class="btn btn-light" href="{{ url_for('about') }}">Okulumuzu Tanıyın →</a><a class="btn btn-outline" href="{{ url_for('announcements') }}">Duyurular</a>
</div></section>
<div class="container quick"><div class="quickgrid">
<div class="quickitem"><b>🎓 Nitelikli Eğitim</b><span>Bilgi ve beceriyi birlikte geliştiren eğitim</span></div>
<div class="quickitem"><b>🛠️ Uygulamalı Öğrenme</b><span>Mesleki gelişim ve üretim odaklı yaklaşım</span></div>
<div class="quickitem"><b>🚀 Geleceğe Hazırlık</b><span>Hayata ve çalışma yaşamına güçlü başlangıç</span></div>
</div></div>
<section class="about"><div class="container aboutgrid">
<div class="about-panel"><h3>Bir okuldan daha fazlası.</h3><p>Merak eden, araştıran, üreten ve kendini sürekli geliştiren bireyler için.</p></div>
<div class="about-copy"><span class="kicker">OKULUMUZ</span><h2>Her öğrenci, geleceğe açılan yeni bir kapıdır.</h2><p>ATATÜRK MTAL – Hakkâri; akademik gelişimi, mesleki becerileri, sosyal sorumluluğu ve teknolojik yenilikleri önemseyen bir eğitim ortamı sunmayı hedefler.</p><a class="btn" href="{{ url_for('about') }}">Okulumuz hakkında</a></div>
</div></section>
<section><div class="container"><div class="section-head"><div><span class="kicker">MESLEKİ EĞİTİM</span><h2>Alanlarımız</h2></div><p>İlgi ve yeteneklerinizi mesleki bilgiyle buluşturun.</p></div><div class="grid">
{% for area,desc in areas %}<article class="card area-card"><div class="area-icon">✦</div><h3>{{ area }}</h3><p>{{ desc }}</p></article>{% endfor %}
</div></div></section>
<section style="background:#eef3f8"><div class="container"><div class="section-head"><div><span class="kicker">GÜNCEL</span><h2>Son Duyurular</h2></div><a class="btn btn-secondary" href="{{ url_for('announcements') }}">Tüm duyurular →</a></div>
{% if posts %}<div class="grid">{% for p in posts %}<article class="card">{% if p.image %}<img class="card-img" src="{{ url_for('uploaded_file', filename=p.image) }}" alt="{{ p.title }}">{% endif %}<div class="card-body"><span class="tag">{{ p.category }}</span><h3>{{ p.title }}</h3><p>{{ p.body[:145] }}{% if p.body|length > 145 %}…{% endif %}</p><div class="date" style="margin-top:12px">{{ p.created_at }}</div></div></article>{% endfor %}</div>{% else %}<div class="empty">Henüz duyuru eklenmedi.</div>{% endif %}
</div></section>
<section><div class="container"><div class="cta"><div><h2>Okulumuzdan haberdar olun.</h2><p>Duyuruları, etkinlikleri ve okul çalışmalarını takip edin.</p></div><a class="btn btn-light" href="{{ url_for('announcements') }}">Duyuruları görüntüle →</a></div></div></section>
{% if photos %}<section style="padding-top:0"><div class="container"><div class="section-head"><div><span class="kicker">OKULUMUZDAN KARELER</span><h2>Fotoğraf Galerisi</h2></div><a href="{{ url_for('gallery_page') }}" style="color:#1769aa;font-weight:700">Galerinin tamamı →</a></div><div class="grid">{% for ph in photos %}<article class="card"><img class="card-img" src="{{ url_for('uploaded_file', filename=ph.image) }}" alt="{{ ph.caption }}"><div class="card-body"><h3>{{ ph.caption }}</h3></div></article>{% endfor %}</div></div></section>{% endif %}
""", posts=posts, photos=photos, areas=AREAS)
    return page(content, "Ana Sayfa")

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    from flask import send_from_directory
    return send_from_directory(UPLOAD_DIR, filename)

@app.route("/okulumuz")
def about():
    content = render_template_string(r"""
<div class="pagehead"><div class="container"><h1>Okulumuz</h1><p>ATATÜRK MTAL – Hakkâri</p></div></div>
<div class="container content"><div class="prose"><span class="kicker">BİZ KİMİZ?</span><h2 style="color:#102b52">Eğitim, emek ve gelecek.</h2>
<p>ATATÜRK MTAL – Hakkâri olarak öğrencilerimizin akademik, sosyal ve mesleki yönden gelişimini destekleyen; güvenli, kapsayıcı ve üretken bir eğitim ortamı oluşturmayı amaçlıyoruz.</p>
<h2 style="color:#102b52">Misyonumuz</h2><p>Atatürk ilke ve inkılapları doğrultusunda; bilimsel düşünen, etik değerlere bağlı, mesleki yeterlilik sahibi, sorumluluk alan ve yaşam boyu öğrenmeyi benimseyen bireyler yetiştirmek.</p>
<h2 style="color:#102b52">Vizyonumuz</h2><p>Mesleki ve teknik eğitimde niteliği, yenilikçiliği ve toplumsal katkıyı önceleyen; öğrencileri geleceğin dünyasına hazırlayan örnek bir eğitim kurumu olmak.</p>
<h2 style="color:#102b52">Eğitim anlayışımız</h2><p>Öğrencilerimizin yalnızca bilgi edinmelerini değil, öğrendiklerini uygulamalarını, takım çalışması yapmalarını, problem çözmelerini ve üretmelerini destekliyoruz.</p>
<p><strong>Not:</strong> Bu metinler başlangıç tanıtım metinleridir. Okulun resmî tarihçesi, başarıları ve kurumsal bilgileri idare tarafından doğrulanarak güncellenmelidir.</p></div></div>
""")
    return page(content, "Okulumuz")

@app.route("/alanlarimiz")
def areas():
    content = render_template_string(r"""
<div class="pagehead"><div class="container"><h1>Alanlarımız</h1><p>Mesleki bilgi, uygulama ve üretim.</p></div></div>
<section><div class="container"><div class="grid">{% for area,desc in areas %}<article class="card area-card"><div class="area-icon">✦</div><h3>{{ area }}</h3><p>{{ desc }}</p></article>{% endfor %}</div><p style="color:#65758b;margin-top:22px">Alan ve dal bilgileri okulunuzun güncel resmî programına göre yönetici tarafından düzenlenmelidir.</p></div></section>
""", areas=AREAS)
    return page(content, "Alanlarımız")

@app.route("/duyurular")
def announcements():
    with db() as con:
        posts = con.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
    content = render_template_string(r"""
<div class="pagehead"><div class="container"><h1>Duyurular ve Haberler</h1><p>Okulumuzdan güncel gelişmeler.</p></div></div>
<section><div class="container">{% if posts %}<div class="grid">{% for p in posts %}<article class="card">{% if p.image %}<img class="card-img" src="{{ url_for('uploaded_file', filename=p.image) }}" alt="{{ p.title }}">{% endif %}<div class="card-body"><span class="tag">{{ p.category }}</span><h3>{{ p.title }}</h3><p>{{ p.body }}</p><div class="date" style="margin-top:13px">{{ p.created_at }}</div></div></article>{% endfor %}</div>{% else %}<div class="empty">Henüz duyuru bulunmuyor.</div>{% endif %}</div></section>
""", posts=posts)
    return page(content, "Duyurular")

@app.route("/galeri")
def gallery_page():
    with db() as con:
        photos = con.execute("SELECT * FROM gallery ORDER BY id DESC").fetchall()
    content = render_template_string(r"""
<div class="pagehead"><div class="container"><h1>Fotoğraf Galerisi</h1><p>Okul yaşamından kareler.</p></div></div>
<section><div class="container">{% if photos %}<div class="grid">{% for ph in photos %}<article class="card"><img class="card-img" style="height:240px" src="{{ url_for('uploaded_file', filename=ph.image) }}" alt="{{ ph.caption }}"><div class="card-body"><h3>{{ ph.caption }}</h3></div></article>{% endfor %}</div>{% else %}<div class="empty">Galeride henüz fotoğraf yok.</div>{% endif %}</div></section>
""", photos=photos)
    return page(content, "Galeri")

@app.route("/iletisim")
def contact():
    content = render_template_string(r"""
<div class="pagehead"><div class="container"><h1>İletişim</h1><p>ATATÜRK MTAL – Hakkâri</p></div></div>
<div class="container content"><div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(240px,1fr))">
<div class="card card-body"><div class="area-icon">📍</div><h3>Adres</h3><p>Hakkâri, Türkiye</p><p>Kesin adres okul yönetimi tarafından eklenmelidir.</p></div>
<div class="card card-body"><div class="area-icon">☎</div><h3>Telefon</h3><p>Okulun güncel telefon numarası</p><p>Resmî iletişim bilgisi okul idaresinden doğrulanmalıdır.</p></div>
<div class="card card-body"><div class="area-icon">✉</div><h3>E-posta</h3><p>Okulun resmî e-posta adresi</p><p>Doğru iletişim bilgileri eklendiğinde bu alan güncellenebilir.</p></div>
</div><p style="color:#65758b;margin-top:20px">Yanlış bilgi yayımlanmaması için doğrulanmamış adres, telefon veya e-posta bilgisi kullanılmamıştır.</p></div>
""")
    return page(content, "İletişim")

@app.route("/yonetici/giris", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin"] = True
            flash("Yönetici girişi başarılı.", "success")
            return redirect(url_for("dashboard"))
        flash("Kullanıcı adı veya şifre hatalı.", "error")
    content = render_template_string(r"""
<div class="pagehead"><div class="container"><h1>Yönetici Girişi</h1><p>Okul web sitesi içerik yönetimi.</p></div></div>
<div class="container"><form class="formbox" method="post"><h2 style="margin-top:0;color:#102b52">Yönetim Paneli</h2>
<label>Kullanıcı adı</label><input name="username" autocomplete="username" required>
<label>Şifre</label><input type="password" name="password" autocomplete="current-password" required>
<div class="actions"><button class="btn" type="submit">Giriş yap</button><a class="btn btn-secondary" href="{{ url_for('home') }}">Ana sayfa</a></div>
</form></div>
""")
    return page(content, "Yönetici Girişi")

@app.route("/yonetici/cikis")
def logout():
    session.clear()
    flash("Oturum kapatıldı.")
    return redirect(url_for("home"))

@app.route("/yonetici")
@admin_required
def dashboard():
    with db() as con:
        posts = con.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
        photos = con.execute("SELECT * FROM gallery ORDER BY id DESC").fetchall()
    content = render_template_string(r"""
<div class="adminbar"><div class="container"><strong>Yönetim Paneli</strong><div><a href="{{ url_for('home') }}">Siteyi görüntüle</a> &nbsp; | &nbsp; <a href="{{ url_for('logout') }}">Çıkış yap</a></div></div></div>
<div class="container content"><div class="section-head"><div><span class="kicker">İÇERİK YÖNETİMİ</span><h2>Kontrol Paneli</h2></div></div>
<div class="grid" style="margin-bottom:28px">
<a class="card card-body" href="{{ url_for('new_post') }}"><div class="area-icon">＋</div><h3>Yeni duyuru ekle</h3><p>Haber, duyuru veya etkinlik yayımla.</p></a>
<a class="card card-body" href="{{ url_for('new_photo') }}"><div class="area-icon">▧</div><h3>Galeriye fotoğraf ekle</h3><p>Okul etkinliklerinden fotoğraf yükle.</p></a>
<div class="card card-body"><div class="area-icon">▤</div><h3>{{ posts|length }} duyuru</h3><p>{{ photos|length }} galeri fotoğrafı</p></div>
</div>
<h2 style="color:#102b52">Duyurular</h2><div class="tablewrap"><table><thead><tr><th>Başlık</th><th>Kategori</th><th>Tarih</th><th>İşlemler</th></tr></thead><tbody>
{% for p in posts %}<tr><td>{{ p.title }}</td><td>{{ p.category }}</td><td>{{ p.created_at }}</td><td><a class="btn btn-secondary" href="{{ url_for('edit_post', post_id=p.id) }}">Düzenle</a> <form method="post" action="{{ url_for('delete_post', post_id=p.id) }}" onsubmit="return confirm('Bu duyuru silinsin mi?')"><button class="btn btn-danger" type="submit">Sil</button></form></td></tr>{% endfor %}
{% if not posts %}<tr><td colspan="4">Henüz duyuru yok.</td></tr>{% endif %}
</tbody></table></div>
<h2 style="color:#102b52;margin-top:35px">Galeri Fotoğrafları</h2><div class="tablewrap"><table><thead><tr><th>Açıklama</th><th>Tarih</th><th>İşlem</th></tr></thead><tbody>
{% for ph in photos %}<tr><td>{{ ph.caption }}</td><td>{{ ph.created_at }}</td><td><form method="post" action="{{ url_for('delete_photo', photo_id=ph.id) }}" onsubmit="return confirm('Fotoğraf silinsin mi?')"><button class="btn btn-danger" type="submit">Sil</button></form></td></tr>{% endfor %}
{% if not photos %}<tr><td colspan="3">Henüz fotoğraf yok.</td></tr>{% endif %}
</tbody></table></div></div>
""", posts=posts, photos=photos)
    return page(content, "Yönetim Paneli")

@app.route("/yonetici/duyuru/yeni", methods=["GET", "POST"])
@admin_required
def new_post():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "Duyuru").strip()
        body = request.form.get("body", "").strip()
        if not title or not body:
            flash("Başlık ve açıklama zorunludur.", "error")
        else:
            try:
                image = save_image(request.files.get("image"))
                with db() as con:
                    con.execute("INSERT INTO posts(title,category,body,image,created_at) VALUES(?,?,?,?,?)",
                                (title, category, body, image, datetime.now().strftime("%d.%m.%Y")))
                flash("Duyuru yayımlandı.")
                return redirect(url_for("dashboard"))
            except ValueError as e:
                flash(str(e), "error")
    return page(post_form(None), "Yeni Duyuru")

def post_form(post):
    return render_template_string(r"""
<div class="pagehead"><div class="container"><h1>{{ 'Duyuruyu Düzenle' if post else 'Yeni Duyuru' }}</h1><p>Başlık, kategori, açıklama ve isteğe bağlı fotoğraf.</p></div></div>
<div class="container"><form class="formbox" method="post" enctype="multipart/form-data">
<label>Başlık</label><input name="title" value="{{ post.title if post else '' }}" required>
<label>Kategori</label><select name="category">{% for c in ['Duyuru','Haber','Etkinlik','Başarı'] %}<option value="{{ c }}" {% if post and post.category==c %}selected{% endif %}>{{ c }}</option>{% endfor %}</select>
<label>Açıklama</label><textarea name="body" required>{{ post.body if post else '' }}</textarea>
<label>Fotoğraf (isteğe bağlı, en fazla 8 MB)</label><input type="file" name="image" accept="image/*">
{% if post and post.image %}<p class="date">Mevcut fotoğraf: {{ post.image }}</p>{% endif %}
<div class="actions"><button class="btn" type="submit">Kaydet ve yayımla</button><a class="btn btn-secondary" href="{{ url_for('dashboard') }}">Vazgeç</a></div>
</form></div>
""", post=post)

@app.route("/yonetici/duyuru/<int:post_id>/duzenle", methods=["GET", "POST"])
@admin_required
def edit_post(post_id):
    with db() as con:
        post = con.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
    if not post:
        abort(404)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "Duyuru").strip()
        body = request.form.get("body", "").strip()
        if not title or not body:
            flash("Başlık ve açıklama zorunludur.", "error")
        else:
            image = post.image
            try:
                new_image = save_image(request.files.get("image"))
                if new_image:
                    remove_image(image)
                    image = new_image
                with db() as con:
                    con.execute("UPDATE posts SET title=?,category=?,body=?,image=? WHERE id=?",
                                (title, category, body, image, post_id))
                flash("Duyuru güncellendi.")
                return redirect(url_for("dashboard"))
            except ValueError as e:
                flash(str(e), "error")
    return page(post_form(post), "Duyuru Düzenle")

@app.route("/yonetici/duyuru/<int:post_id>/sil", methods=["POST"])
@admin_required
def delete_post(post_id):
    with db() as con:
        post = con.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
        if post:
            con.execute("DELETE FROM posts WHERE id=?", (post_id,))
            remove_image(post.image)
    flash("Duyuru silindi.")
    return redirect(url_for("dashboard"))

@app.route("/yonetici/galeri/yeni", methods=["GET", "POST"])
@admin_required
def new_photo():
    if request.method == "POST":
        caption = request.form.get("caption", "").strip()
        try:
            image = save_image(request.files.get("image"))
            if not caption or not image:
                flash("Açıklama ve fotoğraf zorunludur.", "error")
                if image:
                    remove_image(image)
            else:
                with db() as con:
                    con.execute("INSERT INTO gallery(caption,image,created_at) VALUES(?,?,?)",
                                (caption, image, datetime.now().strftime("%d.%m.%Y")))
                flash("Fotoğraf galeriye eklendi.")
                return redirect(url_for("dashboard"))
        except ValueError as e:
            flash(str(e), "error")
    content = render_template_string(r"""
<div class="pagehead"><div class="container"><h1>Galeriye Fotoğraf Ekle</h1><p>Okul etkinliklerinden bir fotoğraf yükleyin.</p></div></div>
<div class="container"><form class="formbox" method="post" enctype="multipart/form-data"><label>Fotoğraf açıklaması</label><input name="caption" required><label>Fotoğraf (en fazla 8 MB)</label><input type="file" name="image" accept="image/*" required><div class="actions"><button class="btn">Fotoğrafı ekle</button><a class="btn btn-secondary" href="{{ url_for('dashboard') }}">Vazgeç</a></div></form></div>
""")
    return page(content, "Fotoğraf Ekle")

@app.route("/yonetici/galeri/<int:photo_id>/sil", methods=["POST"])
@admin_required
def delete_photo(photo_id):
    with db() as con:
        photo = con.execute("SELECT * FROM gallery WHERE id=?", (photo_id,)).fetchone()
        if photo:
            con.execute("DELETE FROM gallery WHERE id=?", (photo_id,))
            remove_image(photo.image)
    flash("Fotoğraf silindi.")
    return redirect(url_for("dashboard"))

@app.errorhandler(404)
def not_found(_):
    return page('<div class="container content"><div class="empty"><h2>Sayfa bulunamadı</h2><a class="btn" href="/">Ana sayfaya dön</a></div></div>', "Sayfa Bulunamadı"), 404

@app.errorhandler(413)
def too_large(_):
    return page('<div class="container content"><div class="empty"><h2>Dosya çok büyük</h2><p>En fazla 8 MB boyutunda dosya yükleyebilirsiniz.</p><a class="btn" href="/">Ana sayfa</a></div></div>', "Dosya Çok Büyük"), 413

init_db()

if __name__ == "__main__":
    print("\\nATATÜRK MTAL – Hakkâri web sitesi başlatılıyor...")
    print("Adres: http://127.0.0.1:5000")
    print("Yönetici: http://127.0.0.1:5000/yonetici/giris")
    app.run(host="127.0.0.1", port=5000, debug=True)
