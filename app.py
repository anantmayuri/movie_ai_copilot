"""
Movie AI Copilot: welcome → signup/login → recommendations.
Cold start = popular movies until user has enough ratings; then SVD.

Collaborative filtering is kept for study only in collaborative_filtering_STUDY.py (not wired here).
"""
import os
from functools import wraps

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

import auth_store
import recommender as rec
from config import COLD_START_MIN_RATINGS
from svd_service import invalidate_svd, load_svd, recommend_svd_cards

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-change-me-in-production")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.get("/")
def welcome():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template("welcome.html")


@app.get("/login")
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.post("/login")
def login_post():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    uid = auth_store.verify_login(username, password)
    if uid is None:
        return render_template("login.html", error="Invalid username or password.")
    session["user_id"] = uid
    session["username"] = username.strip()
    return redirect(url_for("dashboard"))


@app.get("/signup")
def signup():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template("signup.html")


@app.post("/signup")
def signup_post():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    if len(username) < 2 or len(password) < 4:
        return render_template(
            "signup.html",
            error="Username (2+ chars) and password (4+ chars) required.",
        )
    try:
        uid = auth_store.register_user(username, password)
    except ValueError as e:
        return render_template("signup.html", error=str(e))
    session["user_id"] = uid
    session["username"] = username
    return redirect(url_for("dashboard"))


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("welcome"))


@app.get("/dashboard")
@login_required
def dashboard():
    return render_template(
        "dashboard.html",
        username=session.get("username", "User"),
        cold_start_min=COLD_START_MIN_RATINGS,
    )


@app.get("/api/me/recommendations")
@login_required
def api_me_recommendations():
    uid = int(session["user_id"])
    n = rec.count_user_ratings(uid)
    if n < COLD_START_MIN_RATINGS:
        cards = rec.cold_start_cards(top_n=12)
        return jsonify(
            {
                "mode": "cold_start",
                "message": f"Rate at least {COLD_START_MIN_RATINGS} movies to unlock personalized (SVD) picks.",
                "rating_count": n,
                "threshold": COLD_START_MIN_RATINGS,
                "movies": cards,
            }
        )
    cards = recommend_svd_cards(uid, top_n=12)
    return jsonify(
        {
            "mode": "svd",
            "message": "Personalized recommendations (SVD).",
            "rating_count": n,
            "threshold": COLD_START_MIN_RATINGS,
            "movies": cards,
        }
    )


@app.get("/api/me/browse")
@login_required
def api_me_browse():
    uid = int(session["user_id"])
    rows = rec.browse_to_rate(uid, top_n=24)
    return jsonify({"movies": rows})


@app.post("/api/me/ratings")
@login_required
def api_me_ratings():
    uid = int(session["user_id"])
    payload = request.get_json(silent=True) or {}
    try:
        movie_id = int(payload.get("movie_id"))
        rating_value = float(payload.get("rating"))
    except (TypeError, ValueError):
        return jsonify({"error": "movie_id (int) and rating (float) required"}), 400
    try:
        rec.append_rating(uid, movie_id, rating_value)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    invalidate_svd(clear_disk=True)
    n = rec.count_user_ratings(uid)
    return jsonify({"ok": True, "rating_count": n})


@app.get("/api/me/profile")
@login_required
def api_me_profile():
    uid = int(session["user_id"])
    n = rec.count_user_ratings(uid)
    return jsonify(
        {
            "user_id": uid,
            "username": session.get("username"),
            "rating_count": n,
            "cold_start": n < COLD_START_MIN_RATINGS,
            "threshold": COLD_START_MIN_RATINGS,
        }
    )


# ----- Legacy / optional JSON API (CF disabled in product; see collaborative_filtering_STUDY.py) -----
@app.get("/api/info")
def api_info():
    return jsonify(
        {
            "service": "movie_ai_copilot",
            "primary_path": "SVD after signup + cold-start popularity",
            "study": "collaborative_filtering_STUDY.py",
            "automation": {
                "scheduler": "APScheduler interval (hours from RETRAIN_INTERVAL_HOURS)",
                "artifacts": "models/svd_surprise.pkl + models/svd_meta.json",
                "logs": "logs/retrain.log",
                "cli": "python retrain_pipeline.py",
            },
            "endpoints": [
                "GET /api/health",
                "GET /api/me/recommendations (session)",
                "GET /api/me/browse (session)",
                "POST /api/me/ratings (session)",
            ],
        }
    )


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


def _start_retrain_scheduler():
    """Periodic full retrains: trains → saves models/svd_surprise.pkl → refreshes RAM cache."""
    from config import ENABLE_RETRAIN_SCHEDULER, RETRAIN_INTERVAL_HOURS

    if not ENABLE_RETRAIN_SCHEDULER:
        return None
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
    except ImportError:
        app.logger.warning("APScheduler not installed; periodic retrain disabled.")
        return None

    from retrain_pipeline import run_retrain_job

    def job():
        try:
            run_retrain_job(reason=f"interval_{RETRAIN_INTERVAL_HOURS}h")
            invalidate_svd(clear_disk=False)
            load_svd()
        except Exception:
            app.logger.exception("Scheduled SVD retrain failed")

    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(
        job,
        "interval",
        hours=RETRAIN_INTERVAL_HOURS,
        id="svd_periodic_retrain",
        replace_existing=True,
    )
    scheduler.start()
    app.logger.info(
        "APScheduler: SVD retrain every %s hour(s)", RETRAIN_INTERVAL_HOURS
    )
    return scheduler


_RETRAIN_SCHEDULER = _start_retrain_scheduler()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
