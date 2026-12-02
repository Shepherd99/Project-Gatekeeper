import os
import time
from flask import Flask, request, render_template_string, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect
from markupsafe import Markup, escape

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-before-real-use")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///gatekeeper.db"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False

csrf = CSRFProtect(app)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

# Lockout settings: after MAX_FAILURES failed logins, block the username for LOCKOUT_SECONDS.
MAX_FAILURES = 5
LOCKOUT_SECONDS = 300
failed_attempts = {}


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


PAGE = """
<h1>{{ title }}</h1>
{% for msg in get_flashed_messages() %}<p>{{ msg }}</p>{% endfor %}
{{ body }}
"""


@app.route("/")
def index():
    return "Project Gatekeeper secure skeleton is running."


@app.route("/register", methods=["GET", "POST"])
@csrf.exempt
def register():
    session["csrf_init"] = True
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or len(password) < 12 or password.isalpha() or password.isdigit():
            flash("Username is required and password must be at least 12 characters, and not only letters or only digits.")
        elif User.query.filter_by(username=username).first():
            flash("That username is already taken.")
        else:
            user = User(username=username,
                        password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            flash("Account created. Please log in.")
            return redirect(url_for("login"))
    body = ('<form method="post"><input type="hidden" name="csrf_token" value="{{ csrf_token() }}">Username: <input name="username"> '
            'Password: <input type="password" name="password"> '
            '<button type="submit">Register</button></form>')
    return render_template_string(PAGE, title="Register", body=Markup(body))


@app.route("/login", methods=["GET", "POST"])
@csrf.exempt
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        record = failed_attempts.get(username, {"count": 0, "locked_until": 0})
        if record["locked_until"] > time.time():
            flash("Too many failed attempts. Try again later.")
        else:
            user = User.query.filter_by(username=username).first()
            if user and check_password_hash(user.password_hash, password):
                failed_attempts.pop(username, None)
                login_user(user)
                return redirect(url_for("dashboard"))
            record["count"] += 1
            if record["count"] >= MAX_FAILURES:
                record = {"count": 0, "locked_until": time.time() + LOCKOUT_SECONDS}
            failed_attempts[username] = record
            flash("Invalid username or password.")
    body = ('<form method="post"><input type="hidden" name="csrf_token" value="{{ csrf_token() }}">Username: <input name="username"> '
            'Password: <input type="password" name="password"> '
            '<button type="submit">Log in</button></form>')
    return render_template_string(PAGE, title="Log in", body=Markup(body))


@app.route("/dashboard")
@login_required
def dashboard():
    body = f"<p>Logged in as {escape(current_user.username)}.</p><p><a href='/logout'>Log out</a></p>"
    return render_template_string(PAGE, title="Dashboard", body=Markup(body))


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="192.168.56.103", port=5000)

