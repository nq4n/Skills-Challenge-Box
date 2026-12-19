import os
from datetime import datetime, timezone

from flask import (
    Flask, render_template, request, redirect, url_for, session, flash, jsonify,
    current_app,
)
from werkzeug.security import check_password_hash

from db import get_repo
from skills import load_skills, get_skill
from i18n import t as _t, resolve_lang, dir_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

POINTS_PER_CARD = 10
POINTS_PER_QUIZ = 20
QUIZ_PASS_PCT = 70


# --- helpers -------------------------------------------------------------
def _repo():
    return current_app.config["REPO"]


def _lang():
    return resolve_lang(request.cookies.get("lang"))


def _current_user():
    username = session.get("user")
    if not username:
        return None
    return _repo().get_user(username)


def _check_password(stored, given):
    """Verify a password, supporting hashed and legacy plaintext values."""
    if not stored:
        return False
    if stored.startswith(("pbkdf2:", "scrypt:", "argon2")):
        return check_password_hash(stored, given)
    return stored == given


def _owned_skill_codes(user):
    """The set of skill codes the user owns a card for."""
    repo = _repo()
    codes = set()
    for serial in user.get("owned_cards") or []:
        card = repo.get_card(serial)
        if card:
            codes.add(card["skill_name"])
    return codes


def claim_card(user, serial):
    """Claim an available card for `user`.

    Returns (status, message_key) where status is one of:
    ok, already_yours, taken, invalid.
    """
    repo = _repo()
    card = repo.get_card(serial)
    if not card:
        return "invalid", "card_invalid"
    holder = card.get("holder_id")
    if holder is not None:
        if holder == user["id"]:
            return "already_yours", "card_already_yours"
        return "taken", "card_taken"
    # Available -> claim for this user (one-time, awards points once).
    repo.update_card(serial, {
        "holder_id": user["id"],
        "status": "owned",
        "acquired_at": datetime.now(timezone.utc).isoformat(),
    })
    owned = list(user.get("owned_cards") or [])
    if serial not in owned:
        owned.append(serial)
    repo.update_user(user["username"], {
        "owned_cards": owned,
        "points": (user.get("points") or 0) + POINTS_PER_CARD,
    })
    return "ok", "card_claimed"


# --- app factory ---------------------------------------------------------
def create_app(repo=None):
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    app.config["REPO"] = repo if repo is not None else get_repo()

    @app.route("/")
    def index():
        return render_template("login.html")

    @app.route("/login", methods=["POST"])
    def login():
        username = request.form.get("username")
        password = request.form.get("password")
        user = _repo().get_user(username)
        if user and _check_password(user.get("password"), password):
            session["user"] = username
            session["role"] = user["role"]
            flash(_t("login_success", _lang()), "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("student_dashboard"))
        flash(_t("invalid_credentials", _lang()), "error")
        return redirect(url_for("index"))

    @app.route("/logout")
    def logout():
        session.clear()
        flash(_t("logged_out", _lang()), "info")
        return redirect(url_for("index"))

    @app.route("/admin")
    def admin_dashboard():
        # Fully implemented in Task 9; placeholder keeps the endpoint stable.
        if session.get("role") != "admin":
            return redirect(url_for("index"))
        return "admin"

    @app.route("/student")
    def student_dashboard():
        # View wiring completed in Task 10; minimal here.
        user = _current_user()
        if not user or user["role"] != "student":
            return redirect(url_for("index"))
        return "student"

    @app.route("/skills/<skill_name>")
    @app.route("/skills/<skill_name>/<serial>")
    def student_skill(skill_name, serial=None):
        # Rendering + access control completed in Task 8; claiming here.
        user = _current_user()
        if not user or user["role"] != "student":
            return redirect(url_for("index"))
        if serial:
            status, key = claim_card(user, serial)
            flash(_t(key, _lang()), "success" if status in ("ok", "already_yours") else "error")
            return redirect(url_for("student_dashboard"))
        return redirect(url_for("student_dashboard"))

    @app.route("/quiz/<skill_name>")
    def quiz(skill_name):
        # Rendering completed in Task 8.
        if not session.get("user"):
            return redirect(url_for("index"))
        return redirect(url_for("student_dashboard"))

    @app.route("/submit_quiz/<skill_name>", methods=["POST"])
    def submit_quiz(skill_name):
        # Scoring completed in Task 8.
        return jsonify({"error": "not implemented"}), 501

    @app.route("/api/validate_card")
    def api_validate_card():
        if session.get("role") != "student":
            return jsonify({"status": "error", "message": "Authentication required"}), 403
        serial = request.args.get("serial")
        if not serial:
            return jsonify({"status": "invalid", "message": _t("card_invalid", _lang())}), 400
        user = _current_user()
        status, key = claim_card(user, serial)
        resp = {"status": status, "message": _t(key, _lang())}
        card = _repo().get_card(serial)
        if card:
            resp["skill"] = card["skill_name"]
            if status in ("ok", "already_yours"):
                resp["redirect"] = url_for("student_skill", skill_name=card["skill_name"])
        return jsonify(resp)

    return app


# Module-level app for gunicorn / `python app.py` (SQLite unless SUPABASE_* set).
app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
