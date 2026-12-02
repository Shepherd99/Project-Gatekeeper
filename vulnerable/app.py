import os
from flask import Flask, request, render_template_string, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-before-real-use")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///gatekeeper.db"

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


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
{{ body|safe }}
"""


@app.route("/")
def index():
    return "Project Gatekeeper secure skeleton is running."


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or len(password) < 8:
            flash("Username is required and password must be at least 8 characters.")
        elif User.query.filter_by(username=username).first():
            flash("That username is already taken.")
        else:
            user = User(username=username,
                        password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            flash("Account created. Please log in.")
            return redirect(url_for("login"))
    body = ('<form method="post">Username: <input name="username"> '
            'Password: <input type="password" name="password"> '
            '<button type="submit">Register</button></form>')
    return render_template_string(PAGE, title="Register", body=body)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        # VULN: SQL injection. User input is concatenated into the SQL string.
        query = f"SELECT id, username, password_hash FROM user WHERE username = '{username}'"
        row = db.session.execute(db.text(query)).first()
        user = db.session.get(User, row[0]) if row else None
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.")
    body = ('<form method="post">Username: <input name="username"> '
            'Password: <input type="password" name="password"> '
            '<button type="submit">Log in</button></form>')
    return render_template_string(PAGE, title="Log in", body=body)


@app.route("/dashboard")
@login_required
def dashboard():
    body = f"<p>Logged in as {current_user.username}.</p><p><a href='/logout'>Log out</a></p>"
    return render_template_string(PAGE, title="Dashboard", body=body)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


with app.app_context():
    db.create_all()

@app.route("/profile")
@login_required
def profile():
    # VULN: broken access control. The id is taken from the URL with no check that it belongs to the logged-in user.
    user_id = request.args.get("id", type=int)
    user = db.session.get(User, user_id)
    if not user:
        return "No such user.", 404
    body = f"<p>User ID {user.id}: {user.username}</p>"
    return render_template_string(PAGE, title="Profile", body=body)

if __name__ == "__main__":
    app.run(host="192.168.56.103", port=5001)

