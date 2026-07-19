from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
import os
from werkzeug.utils import secure_filename
from urllib.parse import quote

app = Flask(__name__)
app.secret_key = "secret123"

# =========================
# CONFIG
# =========================
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

try:
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
except Exception:
    pass

# =========================
# DATABASE
# =========================

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(BASE_DIR, 'toko_karimah.sqlite')
db = sqlite3.connect(db_path, check_same_thread=False)
db.row_factory = dict_factory
def get_db():
    conn = sqlite3.connect(db_path)
    conn.row_factory = dict_factory
    return conn

# =========================
# HOME
# =========================

@app.route("/")
def index():

    kategori = request.args.get("kategori")
    q = request.args.get("q")

    conn = get_db()
    cursor = conn.cursor()

    sql = "SELECT * FROM produk WHERE 1=1"
    params = []

    if kategori:
        sql += " AND kategori=?"
        params.append(kategori)

    if q:
        sql += " AND nama LIKE ?"
        params.append(f"%{q}%")

    cursor.execute(sql, params)

    produk = cursor.fetchall()

    conn.close()

    return render_template(
        "index.html",
        produk=produk
    )


# =========================
# LOGIN
# =========================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM admin
            WHERE username=? AND password=?
            """,
            (username, password)
        )

        admin = cursor.fetchone()

        conn.close()

        if admin:
            session["admin"] = username
            return redirect("/admin")

        flash("Username atau password salah")

    return render_template("login.html")


# =========================
# LOGOUT
# =========================

@app.route("/logout")
def logout():

    session.pop("admin", None)

    return redirect("/")


# =========================
# DASHBOARD
# =========================

@app.route("/admin")
def admin():

    if "admin" not in session:
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM produk")

    produk = cursor.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        produk=produk
    )


# =========================
# TAMBAH PRODUK
# =========================

@app.route("/tambah", methods=["GET", "POST"])
def tambah_produk():

    if "admin" not in session:
        return redirect("/login")

    if request.method == "POST":

        nama = request.form["nama"]
        harga = request.form["harga"]
        kategori = request.form["kategori"]
        varian = request.form["varian"]

        gambar = ""

        file = request.files["gambar"]

        if file and file.filename != "":

            filename = secure_filename(file.filename)

            file.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )

            gambar = f"uploads/{filename}"

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO produk
            (nama,harga,gambar,kategori,varian)
            VALUES (?,?,?,?,?)
            """,
            (
                nama,
                harga,
                gambar,
                kategori,
                varian
            )
        )

        conn.commit()
        conn.close()

        flash("Produk berhasil ditambahkan")

        return redirect("/admin")

    return render_template("tambah_produk.html")


# =========================
# EDIT PRODUK
# =========================

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_produk(id):

    if "admin" not in session:
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM produk WHERE id=?",
        (id,)
    )

    produk = cursor.fetchone()

    if request.method == "POST":

        nama = request.form["nama"]
        harga = request.form["harga"]
        kategori = request.form["kategori"]
        varian = request.form["varian"]

        gambar = produk["gambar"]

        file = request.files["gambar"]

        if file and file.filename != "":

            filename = secure_filename(file.filename)

            file.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )

            gambar = f"uploads/{filename}"

        cursor.execute(
            """
            UPDATE produk
            SET nama=?,
                harga=?,
                kategori=?,
                varian=?,
                gambar=?
            WHERE id=?
            """,
            (
                nama,
                harga,
                kategori,
                varian,
                gambar,
                id
            )
        )

        conn.commit()
        conn.close()

        flash("Produk berhasil diupdate")

        return redirect("/admin")

    conn.close()

    return render_template(
        "edit_produk.html",
        produk=produk
    )


# =========================
# HAPUS PRODUK
# =========================

@app.route("/hapus/<int:id>")
def hapus_produk(id):

    if "admin" not in session:
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM produk WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    flash("Produk berhasil dihapus")

    return redirect("/admin")


# =========================
# ADD TO CART
# =========================

@app.route("/add-to-cart/<int:id>", methods=["POST"])
def add_to_cart(id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM produk WHERE id=?",
        (id,)
    )

    produk = dict(cursor.fetchone())

    conn.close()

    varian = request.form.get("varian", "")

    if "cart" not in session:
        session["cart"] = []

    found = False

    for item in session["cart"]:

        if item["id"] == produk["id"] and item.get("selected_varian") == varian:

            item["qty"] += 1
            found = True
            break

    if not found:

        produk["qty"] = 1
        produk["selected_varian"] = varian

        session["cart"].append(produk)

    session.modified = True

    flash("Produk masuk keranjang")

    return redirect("/")


# =========================
# CART
# =========================

@app.route("/cart")
def cart():

    cart = session.get("cart", [])

    total = 0

    for item in cart:

        total += int(item["harga"]) * int(item["qty"])

    return render_template(
        "cart.html",
        cart=cart,
        total=total
    )


# =========================
# TAMBAH QTY
# =========================

@app.route("/cart/increase/<int:id>")
def increase_cart(id):

    for item in session.get("cart", []):

        if item["id"] == id:
            item["qty"] += 1
            break

    session.modified = True

    return redirect("/cart")


# =========================
# KURANG QTY
# =========================

@app.route("/cart/decrease/<int:id>")
def decrease_cart(id):

    for item in session.get("cart", []):

        if item["id"] == id:

            item["qty"] -= 1

            if item["qty"] <= 0:
                session["cart"].remove(item)

            break

    session.modified = True

    return redirect("/cart")


# =========================
# HAPUS ITEM CART
# =========================

@app.route("/cart/delete/<int:id>")
def delete_cart(id):

    for item in session.get("cart", []):

        if item["id"] == id:
            session["cart"].remove(item)
            break

    session.modified = True

    return redirect("/cart")


# =========================
# KOSONGKAN CART
# =========================

@app.route("/clear-cart")
def clear_cart():

    session.pop("cart", None)

    return redirect("/cart")


# =========================
# CHECKOUT WA
# =========================

@app.route("/checkout-cart", methods=["POST"])
def checkout_cart():

    cart = session.get("cart", [])

    pesan = "Halo Admin Toko Karimah\n\n"
    pesan += "Saya ingin membeli:\n\n"

    total = 0

    for item in cart:

        subtotal = int(item["harga"]) * int(item["qty"])

        total += subtotal

        pesan += f"""
- {item['nama']}
  Varian : {item['selected_varian']}
  Qty : {item['qty']}
  Harga : Rp {item['harga']}
  Subtotal : Rp {subtotal}

"""

    pesan += f"\nTotal Belanja : Rp {total}"

    nomor = "6283190789267"

    url = f"https://wa.me/{nomor}?text={quote(pesan)}"

    return redirect(url)


# =========================
# PROFIL
# =========================
@app.route("/profil")
def profil():
    return render_template("profil.html")

# =========================
# SETUP DATABASE
# =========================
@app.route("/setup_db")
def setup_db():

    conn = sqlite3.connect("toko_karimah.sqlite")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        password TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS produk (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        harga INTEGER NOT NULL,
        gambar TEXT,
        kategori TEXT,
        varian TEXT
    )
    """)

    cursor.execute(
        "SELECT * FROM admin WHERE username=?",
        ("admin",)
    )

    admin = cursor.fetchone()

    if not admin:
        cursor.execute(
            """
            INSERT INTO admin
            (username,password)
            VALUES (?,?)
            """,
            ("admin", "admin123")
        )

    conn.commit()
    conn.close()

    return """
    <h3>Database setup successful!</h3>
    <p>Username : admin</p>
    <p>Password : admin123</p>
    <a href='/'>Kembali ke Home</a>
    """
# =========================
# RUN
# =========================

if __name__ == "__main__":
    app.run(debug=True)