import json
import os
from datetime import datetime, timezone

from flask import (
    abort,
    Flask, render_template, request, redirect, url_for, session, flash, jsonify,
    current_app,
)
from werkzeug.security import check_password_hash

from db import get_repo
from skills import load_skills, get_skill
from i18n import t as _t, resolve_lang, dir_for
from utils.card_generator import batch_generate_cards
from utils.money import format_price
from utils.qr import qr_svg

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


def _load_quizzes():
    with open(os.path.join(DATA_DIR, "questions.json"), "r", encoding="utf-8") as f:
        return json.load(f)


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

    app.jinja_env.globals["format_price"] = format_price

    @app.context_processor
    def inject_i18n():
        lang = _lang()
        return {"lang": lang, "dir": dir_for(lang), "t": lambda key: _t(key, lang)}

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
        if session.get("role") != "admin":
            return redirect(url_for("index"))
        repo = _repo()
        cards = repo.list_cards()
        users = repo.list_users()
        users_by_id = {u["id"]: u for u in users}
        for c in cards:
            holder = users_by_id.get(c.get("holder_id"))
            c["holder_name"] = holder["username"] if holder else None
        revenue = sum(float(c["price"] or 0) for c in cards if c["status"] in ("sold", "owned"))
        revenue_str = format_price(revenue, "OMR")
        return render_template(
            "admin_dashboard.html",
            cards=cards, users=users, skills=load_skills(),
            revenue=revenue_str,
            lang=_lang(),
        )

    @app.route("/admin/generate", methods=["POST"])
    def admin_generate():
        if session.get("role") != "admin":
            return redirect(url_for("index"))
        skill = request.form.get("skill")
        count = int(request.form.get("count", 5))
        price = float(request.form.get("price", 0) or 0)
        new_cards = batch_generate_cards(skill, count=count, price=price, currency="OMR")
        _repo().insert_cards(new_cards)
        flash(f"Generated {len(new_cards)} cards.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/transfer", methods=["POST"])
    def admin_transfer():
        if session.get("role") != "admin":
            return redirect(url_for("index"))
        repo = _repo()
        serial = request.form.get("serial")
        target = (request.form.get("target") or "").strip()
        card = repo.get_card(serial)
        if not card:
            flash(_t("card_invalid", _lang()), "error")
            return redirect(url_for("admin_dashboard"))
        prev_holder_id = card.get("holder_id")

        def _remove_serial(user_id):
            if user_id is None:
                return
            u = repo.get_user_by_id(user_id)
            if u and serial in (u.get("owned_cards") or []):
                repo.update_user(u["username"],
                                 {"owned_cards": [s for s in u["owned_cards"] if s != serial]})

        if not target:
            repo.update_card(serial, {"holder_id": None, "status": "available", "acquired_at": None})
            _remove_serial(prev_holder_id)
            flash("Owner cleared.", "success")
            return redirect(url_for("admin_dashboard"))

        target_user = repo.get_user(target)
        if not target_user:
            flash("Target user not found.", "error")
            return redirect(url_for("admin_dashboard"))
        repo.update_card(serial, {
            "holder_id": target_user["id"], "status": "owned",
            "acquired_at": datetime.now(timezone.utc).isoformat(),
        })
        owned = list(target_user.get("owned_cards") or [])
        if serial not in owned:
            owned.append(serial)
        repo.update_user(target_user["username"], {"owned_cards": owned})
        if prev_holder_id is not None and prev_holder_id != target_user["id"]:
            _remove_serial(prev_holder_id)
        flash("Card transferred.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/print")
    def admin_print():
        if session.get("role") != "admin":
            return redirect(url_for("index"))
        code = request.args.get("skill")
        skill = get_skill(code)
        if not skill:
            abort(404)
        cards = [c for c in _repo().list_cards() if c["skill_name"] == code]
        for c in cards:
            scan_url = url_for("student_skill", skill_name=code, serial=c["id"], _external=True)
            c["qr"] = qr_svg(scan_url, scale=4)
        return render_template("print_cards.html", skill=skill, cards=cards, lang=_lang())

    @app.route("/lang/<code>")
    def set_lang(code):
        code = resolve_lang(code)
        resp = redirect(request.referrer or url_for("index"))
        resp.set_cookie("lang", code, max_age=60 * 60 * 24 * 365)
        return resp

    @app.route("/student")
    def student_dashboard():
        user = _current_user()
        if not user or user["role"] != "student":
            return redirect(url_for("index"))
        repo = _repo()

        # Streak + badges (persisted — previously only computed).
        today = datetime.now().date()
        streak = user.get("streak") or 0
        last = user.get("last_activity")
        if last:
            try:
                last_d = datetime.strptime(last, "%Y-%m-%d").date()
                delta = (today - last_d).days
                streak = streak or 1 if delta == 0 else streak + 1 if delta == 1 else 1
            except ValueError:
                streak = streak or 1
        else:
            streak = 1
        points = user.get("points") or 0
        badges_earned = points // 50
        badges = [f"Badge {i + 1}" for i in range(badges_earned)]
        repo.update_user(user["username"], {
            "last_activity": today.strftime("%Y-%m-%d"),
            "streak": streak, "badges_earned": badges_earned, "badges": badges,
        })

        # Collection: one entry per owned card.
        collection = []
        for serial in user.get("owned_cards") or []:
            card = repo.get_card(serial)
            if not card:
                continue
            skill = get_skill(card["skill_name"])
            collection.append({"serial": serial, "card": card, "skill": skill})

        return render_template(
            "student_dashboard.html",
            username=user["username"], points=points, streak=streak,
            badges=badges_earned, collection=collection, lang=_lang(),
        )

    @app.route("/skills/<skill_name>")
    @app.route("/skills/<skill_name>/<serial>")
    def student_skill(skill_name, serial=None):
        user = _current_user()
        if not user or user["role"] != "student":
            return redirect(url_for("index"))
        if serial:
            status, key = claim_card(user, serial)
            flash(_t(key, _lang()), "success" if status in ("ok", "already_yours") else "error")
            return redirect(url_for("student_skill", skill_name=skill_name))
        skill = get_skill(skill_name)
        if not skill:
            abort(404)
        user = _repo().get_user(user["username"])  # refresh ownership
        if skill_name not in _owned_skill_codes(user):
            return render_template("access_denied.html", skill_title=skill["title"][_lang()]), 403
        return render_template("skill.html", skill=skill)

    @app.route("/quiz/<skill_name>")
    def quiz(skill_name):
        user = _current_user()
        if not user or user["role"] != "student":
            return redirect(url_for("index"))
        quizzes = _load_quizzes()
        if skill_name not in quizzes:
            abort(404)
        if skill_name not in _owned_skill_codes(user):
            title = get_skill(skill_name)["title"][_lang()] if get_skill(skill_name) else skill_name
            return render_template("access_denied.html", skill_title=title), 403
        return render_template("quiz.html", skill_name=skill_name, quiz=quizzes[skill_name])

    @app.route("/submit_quiz/<skill_name>", methods=["POST"])
    def submit_quiz(skill_name):
        user = _current_user()
        if not user or user["role"] != "student":
            return jsonify({"error": "Authentication required"}), 403
        quizzes = _load_quizzes()
        if skill_name not in quizzes:
            return jsonify({"error": "Quiz not found"}), 404
        if skill_name not in _owned_skill_codes(user):
            return jsonify({"error": "You do not own this skill."}), 403
        questions = quizzes[skill_name]["questions"]
        answers = (request.get_json(silent=True) or {}).get("answers", {})
        score = sum(
            1 for i, q in enumerate(questions)
            if str(i) in answers and answers[str(i)] == q["correct"]
        )
        total = len(questions)
        percentage = (score / total) * 100 if total else 0
        passed = percentage >= QUIZ_PASS_PCT

        progress = dict(user.get("skill_progress") or {})
        entry = dict(progress.get(skill_name) or {})
        first_pass = passed and not entry.get("quiz_taken")
        points_earned = POINTS_PER_QUIZ if first_pass else 0
        if passed:
            entry["quiz_taken"] = True
        progress[skill_name] = entry
        fields = {"skill_progress": progress}
        if points_earned:
            fields["points"] = (user.get("points") or 0) + points_earned
        _repo().update_user(user["username"], fields)

        return jsonify({
            "score": score, "total": total, "percentage": percentage,
            "passed": passed, "points_earned": points_earned,
        })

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
