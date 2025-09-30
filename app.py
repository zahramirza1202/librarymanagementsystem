from flask import (
    Flask, request, jsonify, render_template,
    redirect, url_for, flash, session,
    make_response, abort
)
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import (
    JWTManager, create_access_token,
    get_jwt, get_jwt_identity,
    jwt_required, unset_jwt_cookies
)
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_
from functools import wraps
import os
from dotenv import load_dotenv

# ---------------- LOAD ENV ---------------- #
load_dotenv()

# ---------------- APP CONFIG ---------------- #
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.getenv('DATABASE','library.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "supersecretkey")
app.secret_key = os.getenv("SECRET_KEY", "anothersecret")

# JWT for API (we still use Flask sessions for HTML pages)
app.config["JWT_TOKEN_LOCATION"] = ["headers"]
app.config["JWT_COOKIE_SECURE"] = False
app.config["JWT_COOKIE_SAMESITE"] = "Lax"

db = SQLAlchemy(app)
jwt = JWTManager(app)

# ---------------- MODELS ---------------- #
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80))
    email = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    author = db.Column(db.String(200))
    available_copies = db.Column(db.Integer)

class Borrow(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    book_id = db.Column(db.Integer, db.ForeignKey("book.id"))
    borrow_date = db.Column(db.DateTime, default=datetime.utcnow)
    return_date = db.Column(db.DateTime, nullable=True)

# ---------------- HELPERS ---------------- #
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first.", "warning")
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated

def seed_books():
    if Book.query.count() == 0:
        books = [
            Book(title="The Great Gatsby", author="F. Scott Fitzgerald", available_copies=5),
            Book(title="1984", author="George Orwell", available_copies=3),
            Book(title="To Kill a Mockingbird", author="Harper Lee", available_copies=4),
            Book(title="Moby-Dick", author="Herman Melville", available_copies=2),
        ]
        db.session.add_all(books)
        db.session.commit()
        print("✅ Seeded sample books")

# ---------------- AUTH API ---------------- #
@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    if not all(k in data for k in ("name", "email", "password")):
        return jsonify({"msg": "name, email, and password required"}), 400
    hashed_pw = generate_password_hash(data["password"])
    new_user = User(
        name=data["name"], email=data["email"],
        password=hashed_pw, is_admin=data.get("is_admin", False)
    )
    db.session.add(new_user)
    try:
        db.session.commit()
        return jsonify({"msg": "User registered"}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"msg": "Email already exists"}), 400

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email, password = data.get("email"), data.get("password")
    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password, password):
        return jsonify({"msg": "Invalid email or password"}), 401

    # Create JWT
    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"is_admin": user.is_admin},
        expires_delta=timedelta(hours=3)
    )

    # ✅ Set Flask session for web navigation
    session["user_id"] = user.id
    session["user_name"] = user.name
    session["is_admin"] = user.is_admin
    session.modified = True

    return jsonify({
        "msg": "Login successful",
        "access_token": access_token,
        "user": {"id": user.id, "name": user.name, "is_admin": user.is_admin}
    }), 200

# ---------------- FRONTEND AUTH ---------------- #
@app.route("/register", methods=["GET", "POST"])
def register_page():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        hashed_pw = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed_pw, is_admin=False)
        try:
            db.session.add(new_user)
            db.session.commit()
            flash("Account created! Please log in.", "success")
            return redirect(url_for("login_page"))
        except IntegrityError:
            db.session.rollback()
            flash("Email already registered.", "warning")
            return redirect(url_for("register_page"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            session["is_admin"] = user.is_admin

            token = create_access_token(
                identity=str(user.id),
                additional_claims={"is_admin": user.is_admin},
                expires_delta=timedelta(hours=2)
            )
            return render_template("login_success.html", token=token)
        flash("Invalid credentials", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout_page():
    session.clear()
    resp = make_response(redirect(url_for('home')))
    unset_jwt_cookies(resp)
    resp.set_cookie("access_token", "", expires=0)
    flash("Logged out", "info")
    return resp

# ---------------- BOOKS API (CRUD) ---------------- #
@app.route("/api/books", methods=["GET"])
def get_books():
    books = Book.query.all()
    return jsonify([{
        "id": b.id, "title": b.title,
        "author": b.author, "available_copies": b.available_copies
    } for b in books])

@app.route("/api/books/<int:book_id>", methods=["GET"])
def get_book(book_id):
    book = Book.query.get_or_404(book_id)
    return jsonify({
        "id": book.id, "title": book.title,
        "author": book.author, "available_copies": book.available_copies
    }), 200

@app.route("/api/books", methods=["POST"])
@jwt_required()
def add_book():
    claims = get_jwt()
    if not claims.get("is_admin"):
        return jsonify({"msg": "Admins only"}), 403

    data = request.get_json(silent=True) or {}
    if not all(k in data for k in ("title", "author", "available_copies")):
        return jsonify({"msg": "title, author, and available_copies required"}), 400
    try:
        copies = int(data["available_copies"])
    except (ValueError, TypeError):
        return jsonify({"msg": "available_copies must be an integer"}), 400

    new_book = Book(title=data["title"], author=data["author"], available_copies=copies)
    db.session.add(new_book)
    db.session.commit()
    return jsonify({"msg": "Book added", "book_id": new_book.id}), 201

@app.route("/api/books/<int:book_id>", methods=["PUT"])
@jwt_required()
def edit_book(book_id):
    claims = get_jwt()
    if not claims.get("is_admin"):
        return jsonify({"msg": "Admins only"}), 403

    data = request.get_json(silent=True) or {}
    book = Book.query.get_or_404(book_id)

    updated = False
    if "title" in data:
        book.title = data["title"]; updated = True
    if "author" in data:
        book.author = data["author"]; updated = True
    if "available_copies" in data:
        try:
            book.available_copies = int(data["available_copies"])
            updated = True
        except (ValueError, TypeError):
            return jsonify({"msg": "available_copies must be an integer"}), 400

    if not updated:
        return jsonify({"msg": "No valid fields provided to update"}), 400

    db.session.commit()
    return jsonify({"msg": "Book updated"}), 200

@app.route("/api/books/<int:book_id>", methods=["DELETE"])
@jwt_required()
def delete_book(book_id):
    claims = get_jwt()
    if not claims.get("is_admin"):
        return jsonify({"msg": "Admins only"}), 403

    book = Book.query.get_or_404(book_id)
    active_borrows = Borrow.query.filter_by(book_id=book_id, return_date=None).count()
    if active_borrows > 0:
        return jsonify({"msg": "Cannot delete: Book is currently borrowed"}), 400

    db.session.delete(book)
    db.session.commit()
    return jsonify({"msg": "Book deleted"}), 200

# ---------------- BORROW / RETURN ---------------- #
@app.route("/api/borrow/<int:book_id>", methods=["POST"])
@jwt_required()
def borrow_book_api(book_id):
    user_id = int(get_jwt_identity())
    book = Book.query.get_or_404(book_id)
    if book.available_copies < 1:
        return jsonify({"msg": "Book not available"}), 400
    borrow = Borrow(user_id=user_id, book_id=book.id)
    book.available_copies -= 1
    db.session.add(borrow)
    db.session.commit()
    return jsonify({"msg": "Book borrowed"}), 201

@app.route("/api/return/<int:borrow_id>", methods=["POST"])
@jwt_required()
def return_book_api(borrow_id):
    user_id = int(get_jwt_identity())
    borrow = Borrow.query.filter_by(id=borrow_id, user_id=user_id).first_or_404()
    if borrow.return_date:
        return jsonify({"msg": "Book already returned"}), 400
    borrow.return_date = datetime.utcnow()
    book = Book.query.get(borrow.book_id)
    book.available_copies += 1
    db.session.commit()
    return jsonify({"msg": "Book returned"}), 200

@app.route("/api/my_borrows", methods=["GET"])
@jwt_required()
def my_borrows_api():
    user_id = get_jwt_identity()
    borrows = Borrow.query.filter_by(user_id=user_id).all()
    return jsonify([{
        "id": b.id, "book_id": b.book_id,
        "borrow_date": b.borrow_date.isoformat(),
        "return_date": b.return_date.isoformat() if b.return_date else None
    } for b in borrows])

# ---------------- FRONTEND PAGES ---------------- #
@app.route("/books")
def books_page():
    books = Book.query.all()
    return render_template("books.html", books=books)

@app.route("/books/<int:book_id>")
@login_required
def book_detail_page(book_id):
    book = Book.query.get_or_404(book_id)
    return render_template("book_detail.html", book=book)

@app.route("/borrow/<int:book_id>", methods=["POST"])
@login_required
def borrow_book_page(book_id):
    book = Book.query.get_or_404(book_id)
    if book.available_copies < 1:
        flash("Book not available.", "danger")
        return redirect(url_for("book_detail_page", book_id=book_id))
    borrow = Borrow(user_id=session["user_id"], book_id=book.id)
    book.available_copies -= 1
    db.session.add(borrow)
    db.session.commit()
    flash("Book borrowed successfully!", "success")
    return redirect(url_for("my_borrow_page"))

@app.route("/my_borrow")
@login_required
def my_borrow_page():
    borrows = Borrow.query.filter_by(user_id=session["user_id"]).all()
    return render_template("my_borrow.html", borrows=borrows)

@app.route("/admin")
@login_required
def admin_page():
    if not session.get("is_admin"):
        flash("Admins only.", "danger")
        return redirect(url_for("books_page"))
    return render_template("admin.html")

# ---------------- SEARCH ---------------- #
@app.route("/api/books/search")
def search_books():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])
    qlike = f"%{q}%"
    results = Book.query.filter(
        or_(Book.title.ilike(qlike), Book.author.ilike(qlike))
    ).all()
    return jsonify([{
        "id": b.id, "title": b.title,
        "author": b.author, "available_copies": b.available_copies
    } for b in results])

@app.route("/")
def home():
    return render_template("index.html")

@app.context_processor
def inject_session():
    return dict(session=session)

# ---------------- ERRORS ---------------- #
@app.errorhandler(400)
def bad_request(e):
    return jsonify(error="Bad Request", message=str(e)), 400

@app.errorhandler(404)
def not_found(e):
    return jsonify(error="Not Found", message=str(e)), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify(error="Internal Server Error",
                   message="Something went wrong on our side"), 500

# ---------------- SEED USERS ---------------- #
def seed_users():
    if not User.query.filter_by(email="admin@example.com").first():
        admin = User(
            name="Admin User",
            email="admin@example.com",
            password=generate_password_hash("admin123"),
            is_admin=True
        )
        db.session.add(admin)
    if not User.query.filter_by(email="john@example.com").first():
        user = User(
            name="John Doe",
            email="john@example.com",
            password=generate_password_hash("john123"),
            is_admin=False
        )
        db.session.add(user)
    db.session.commit()
    print("✅ Seeded users: admin@example.com/admin123, john@example.com/john123")

# ---------------- MAIN ---------------- #
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_users()
        seed_books()
    app.run(host="0.0.0.0", port=5001, debug=True)