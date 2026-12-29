"""
app.py — Flask web application for BookWise, a Production-Rule-Based Book
Recommendation System powered by SQLite and a forward-chaining inference engine.
"""

from __future__ import annotations

import os
import random
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from agent import BookWiseAgent
from database import (
    VTU_BRANCHES,
    VTU_RESOURCE_TYPES,
    VTU_SCHEMES,
    VTU_UPLOAD_DIR,
    delete_vtu_resource,
    get_all_books,
    get_book_by_id,
    get_featured_books,
    get_metadata,
    get_vtu_metadata,
    get_vtu_resource_by_id,
    get_vtu_resources,
    init_db,
    insert_vtu_resource,
)
from inference_engine import InferenceEngine
from recommendation import generate_recommendations, normalize_preferences
from rules import GENRE_AFFINITY_MAP, PRODUCTION_RULES, get_rule_catalog

ALLOWED_VTU_EXTENSIONS = {"pdf", "doc", "docx", "ppt", "pptx", "txt", "md"}

# Verified official Visvesvaraya Technological University portals
VTU_OFFICIAL_PORTALS: List[Dict[str, str]] = [
    {
        "name": "VTU Official Website",
        "url": "https://vtu.ac.in/",
        "icon": "⛫",
        "tag": "Main Portal",
        "desc": "University announcements, departments, academic calendar, and official updates.",
    },
    {
        "name": "B.E. Scheme & Syllabus",
        "url": "https://vtu.ac.in/en/b-e-scheme-syllabus/",
        "icon": "▤",
        "tag": "Academics",
        "desc": "Official CBCS / NEP schemes and branch-wise syllabi for all semesters.",
    },
    {
        "name": "Model Question Papers",
        "url": "https://vtu.ac.in/?s=model+question+paper",
        "icon": "✎",
        "tag": "Exams",
        "desc": "Search official UG & PG model question papers across schemes.",
    },
    {
        "name": "VTU Results Portal",
        "url": "https://results.vtu.ac.in/",
        "icon": "★",
        "tag": "Results",
        "desc": "Check semester examination and revaluation results using your USN.",
    },
    {
        "name": "Exam Circulars",
        "url": "https://vtu.ac.in/en/exam-circulars/",
        "icon": "◷",
        "tag": "Schedules",
        "desc": "Official examination time tables, fee dates, and guidelines.",
    },
    {
        "name": "Academic Circulars",
        "url": "https://vtu.ac.in/en/circulars-2/",
        "icon": "◎",
        "tag": "Notices",
        "desc": "Latest university circulars, calendar notifications, and policy updates.",
    },
    {
        "name": "VTU e-Shikshana",
        "url": "https://eshikshana.vtu.ac.in/",
        "icon": "▶",
        "tag": "e-Learning",
        "desc": "Digital learning platform with video lectures and course materials.",
    },
    {
        "name": "VTU Consortium",
        "url": "https://consortium.vtu.ac.in/",
        "icon": "◈",
        "tag": "E-Library",
        "desc": "Subscribed e-books, engineering journals, and digital library resources.",
    },
]

app = Flask(__name__)
app.secret_key = os.environ.get("BOOKWISE_SECRET_KEY", "bookwise-expert-system-local-2026")
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB max upload

# Automatically initialize and seed the SQLite database on first startup
init_db()


def _default_preferences() -> Dict[str, Any]:
    return {
        "genres": [],
        "authors": [],
        "language": "Any",
        "strict_language": True,
        "min_rating": 0.0,
        "interests": [],
        "read_books": [],
    }


def _get_session_preferences() -> Dict[str, Any]:
    stored = session.get("user_preferences")
    if not isinstance(stored, dict):
        return _default_preferences()
    return normalize_preferences(stored)


@app.context_processor
def inject_globals() -> Dict[str, Any]:
    """Share lightweight metadata and active preference count across templates."""
    prefs = _get_session_preferences()
    active_pref_count = (
        len(prefs["genres"])
        + len(prefs["authors"])
        + len(prefs["interests"])
        + len(prefs["read_books"])
        + (1 if prefs["language"] and prefs["language"] != "Any" else 0)
        + (1 if prefs["min_rating"] and prefs["min_rating"] > 0 else 0)
    )
    return {
        "active_pref_count": active_pref_count,
        "rule_count": len(PRODUCTION_RULES),
    }


# ---------------------------------------------------------------------------
# HTML Page Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Homepage: VTU engineering book & notes landing page with official portals."""
    meta = get_metadata()
    vtu_meta = get_vtu_metadata()
    featured = get_featured_books(limit=8)
    sample_rules = get_rule_catalog()[:6]
    return render_template(
        "index.html",
        meta=meta,
        vtu_meta=vtu_meta,
        vtu_portals=VTU_OFFICIAL_PORTALS,
        featured_books=featured,
        sample_rules=sample_rules,
    )


@app.route("/preferences")
def preferences():
    """Interactive preference selection page."""
    meta = get_metadata()
    all_books = sorted(get_all_books(), key=lambda b: b["title"].lower())
    current_prefs = _get_session_preferences()
    return render_template(
        "preferences.html",
        meta=meta,
        all_books=all_books,
        prefs=current_prefs,
    )


@app.route("/recommend", methods=["GET", "POST"])
def recommend():
    """Receive user preferences form, validate, save to session, and redirect."""
    if request.method == "GET":
        return redirect(url_for("recommendations"))

    raw_prefs = {
        "genres": request.form.getlist("genres"),
        "authors": request.form.getlist("authors"),
        "language": request.form.get("language", "Any"),
        "strict_language": request.form.get("strict_language", "true") == "true",
        "min_rating": request.form.get("min_rating", "0"),
        "interests": request.form.getlist("interests"),
        "read_books": request.form.getlist("read_books"),
    }
    normalized = normalize_preferences(raw_prefs)
    session["user_preferences"] = normalized
    return redirect(url_for("recommendations"))


@app.route("/recommendations")
def recommendations():
    """Display ranked, explainable book recommendations generated by the engine."""
    books = get_all_books()
    meta = get_metadata()
    prefs = _get_session_preferences()

    # Allow quick discovery links like /recommendations?genre=Fantasy
    quick_genre = request.args.get("genre", "").strip()
    if quick_genre and quick_genre in meta["genres"]:
        prefs = {
            **_default_preferences(),
            "genres": [quick_genre],
            "min_rating": 3.5,
            "strict_language": False,
            "read_books": prefs.get("read_books", []),
        }
        session["user_preferences"] = prefs

    quick_lang = request.args.get("language", "").strip()
    if quick_lang and quick_lang in meta["languages"]:
        prefs = {
            **prefs,
            "language": quick_lang,
            "strict_language": True,
        }
        session["user_preferences"] = prefs

    sort_by = request.args.get("sort", "score").strip().lower()
    search_query = request.args.get("q", "").strip()
    genre_filter = request.args.get("filter_genre", "All").strip()
    try:
        min_rating_filter = float(request.args.get("filter_rating", 0) or 0)
    except ValueError:
        min_rating_filter = 0.0

    output = generate_recommendations(
        books=books,
        raw_preferences=prefs,
        sort_by=sort_by,
        search_query=search_query,
        genre_filter=genre_filter,
        min_rating_filter=min_rating_filter,
    )

    # Resolve titles for read books so the active profile chips can display them
    book_lookup = {b["id"]: b["title"] for b in books}
    read_book_titles = [
        {"id": bid, "title": book_lookup[bid]}
        for bid in prefs["read_books"]
        if bid in book_lookup
    ]

    return render_template(
        "recommendations.html",
        results=output["recommendations"],
        stats=output["engine_stats"],
        prefs=output["preferences"],
        read_book_titles=read_book_titles,
        available_genres=output["available_genres"],
        all_genres=meta["genres"],
        max_possible_score=output["max_possible_score"],
        sort_by=sort_by,
        search_query=search_query,
        genre_filter=genre_filter,
        min_rating_filter=min_rating_filter,
    )


@app.route("/reset", methods=["POST", "GET"])
def reset_preferences():
    """Clear stored user preferences and return to the preference builder."""
    session.pop("user_preferences", None)
    next_page = request.args.get("next", "preferences")
    if next_page == "home":
        return redirect(url_for("index"))
    if next_page == "recommendations":
        return redirect(url_for("recommendations"))
    return redirect(url_for("preferences"))


@app.route("/how-it-works")
def how_it_works():
    """Visual explanation of the forward-chaining engine and IF-THEN rule catalog."""
    meta = get_metadata()
    all_books = sorted(get_all_books(), key=lambda b: b["title"].lower())
    rules_catalog = get_rule_catalog()
    return render_template(
        "how_it_works.html",
        meta=meta,
        rules=rules_catalog,
        affinity_map=GENRE_AFFINITY_MAP,
        all_books=all_books,
    )


# ---------------------------------------------------------------------------
# JSON API Endpoints (power interactive filtering, simulator & random discovery)
# ---------------------------------------------------------------------------

@app.route("/api/books")
def api_books():
    books = get_all_books()
    q = request.args.get("q", "").strip().lower()
    genre = request.args.get("genre", "").strip()
    if genre and genre != "All":
        books = [b for b in books if b["genre"].lower() == genre.lower()]
    if q:
        books = [
            b
            for b in books
            if q in b["title"].lower()
            or q in b["author"].lower()
            or q in b["genre"].lower()
            or q in b["language"].lower()
        ]
    return jsonify({"count": len(books), "books": books})


@app.route("/api/random")
def api_random_book():
    """Return a surprising random book recommendation (excluding already read)."""
    books = get_all_books()
    prefs = _get_session_preferences()
    read_ids = set(prefs.get("read_books", []))
    pool = [b for b in books if b["id"] not in read_ids] or books

    exclude_id = request.args.get("exclude_id", type=int)
    if exclude_id and len(pool) > 1:
        pool = [b for b in pool if b["id"] != exclude_id]

    choice = random.choice(pool)
    return jsonify({"book": choice})


@app.route("/favicon.ico")
def favicon():
    """Serve the inline BookWise SVG icon so browsers never hit a 404."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<rect width="32" height="32" rx="8" fill="#1B4D3E"/>'
        '<path d="M7 9.5C7 8.7 7.7 8 8.5 8H13.8C15 8 16 8.8 16 10V24.5C15.2 23.6 14.1 23 12.8 23H8.5C7.7 23 7 22.3 7 21.5V9.5Z" fill="none" stroke="#FAF7F2" stroke-width="1.8" stroke-linejoin="round"/>'
        '<path d="M25 9.5C25 8.7 24.3 8 23.5 8H18.2C17 8 16 8.8 16 10V24.5C16.8 23.6 17.9 23 19.2 23H23.5C24.3 23 25 22.3 25 21.5V9.5Z" fill="none" stroke="#FAF7F2" stroke-width="1.8" stroke-linejoin="round"/>'
        '<circle cx="16" cy="5.5" r="1.8" fill="#C46D3B"/>'
        '</svg>'
    )
    return app.response_class(svg, mimetype="image/svg+xml")


@app.route("/api/recommendations", methods=["POST"])
def api_recommendations():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}

    raw_prefs = payload.get("preferences")
    if not isinstance(raw_prefs, dict):
        raw_prefs = payload

    try:
        min_rating_filter = float(payload.get("min_rating_filter", 0) or 0)
    except (TypeError, ValueError):
        min_rating_filter = 0.0
    min_rating_filter = max(0.0, min(5.0, min_rating_filter))

    books = get_all_books()
    output = generate_recommendations(
        books=books,
        raw_preferences=raw_prefs,
        sort_by=str(payload.get("sort_by", "score") or "score"),
        search_query=str(payload.get("search_query", "") or ""),
        genre_filter=str(payload.get("genre_filter", "All") or "All"),
        min_rating_filter=min_rating_filter,
    )
    return jsonify(output)


@app.route("/api/simulate", methods=["POST"])
def api_simulate():
    """
    Evaluate every production rule against a single chosen book and hypothetical
    preferences, returning a step-by-step audit trace for the How It Works lab.
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON object payload."}), 400

    book_id = payload.get("book_id")
    if book_id is None or isinstance(book_id, bool) or book_id == "":
        return jsonify({"error": "Please select a book to evaluate."}), 400

    try:
        book_id_int = int(book_id)
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid book ID."}), 400

    book = get_book_by_id(book_id_int)
    if not book:
        return jsonify({"error": "Book not found."}), 404

    prefs = normalize_preferences(payload)
    all_books = get_all_books()
    engine = InferenceEngine()
    wm = engine._build_working_memory(prefs, all_books)
    wm["fired_rule_ids"] = set()

    steps: List[Dict[str, Any]] = []
    total_score = 0
    excluded = False
    exclusion_reason = None

    for rule in engine.rules:
        if excluded:
            steps.append(
                {
                    "rule_id": rule.rule_id,
                    "name": rule.name,
                    "phase": rule.phase,
                    "if_clause": rule.if_clause,
                    "status": "skipped",
                    "score_delta": 0,
                    "explanation": "Skipped because a Phase 1 exclusion rule already fired.",
                }
            )
            continue

        result = rule.evaluate(book, prefs, wm)
        if result is None:
            steps.append(
                {
                    "rule_id": rule.rule_id,
                    "name": rule.name,
                    "phase": rule.phase,
                    "if_clause": rule.if_clause,
                    "status": "not_matched",
                    "score_delta": 0,
                    "explanation": "Condition evaluated to FALSE for this book.",
                }
            )
        else:
            wm["fired_rule_ids"].add(rule.rule_id)
            total_score += result.score_delta
            if result.excluded:
                excluded = True
                exclusion_reason = result.exclusion_reason or result.rule_name
            steps.append(
                {
                    "rule_id": rule.rule_id,
                    "name": rule.name,
                    "phase": rule.phase,
                    "if_clause": rule.if_clause,
                    "status": "excluded" if result.excluded else "fired",
                    "score_delta": result.score_delta,
                    "explanation": result.explanation,
                }
            )

    return jsonify(
        {
            "book": book,
            "excluded": excluded,
            "exclusion_reason": exclusion_reason,
            "total_score": total_score,
            "steps": steps,
        }
    )


# ---------------------------------------------------------------------------
# VTU Books & Notes Hub (Browse, Upload, Preview, Download, Delete)
# ---------------------------------------------------------------------------

def _allowed_vtu_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_VTU_EXTENSIONS


@app.route("/vtu")
def vtu_hub():
    """VTU Engineering Books, Lecture Notes, Lab Manuals & Question Papers hub."""
    q = request.args.get("q", "").strip()
    branch = request.args.get("branch", "All").strip()
    scheme = request.args.get("scheme", "All").strip()
    resource_type = request.args.get("type", "All").strip()
    raw_sem = request.args.get("semester", "").strip()
    try:
        semester = int(raw_sem) if raw_sem and raw_sem != "All" else None
    except ValueError:
        semester = None

    resources = get_vtu_resources(
        q=q,
        branch=branch,
        semester=semester,
        scheme=scheme,
        resource_type=resource_type,
    )
    vtu_meta = get_vtu_metadata()

    return render_template(
        "vtu.html",
        resources=resources,
        vtu_meta=vtu_meta,
        vtu_portals=VTU_OFFICIAL_PORTALS,
        allowed_exts=sorted(ALLOWED_VTU_EXTENSIONS),
        filters={
            "q": q,
            "branch": branch,
            "semester": semester,
            "scheme": scheme,
            "type": resource_type,
        },
    )


@app.route("/vtu/upload", methods=["POST"])
def vtu_upload():
    """Validate and save an uploaded VTU textbook, note, lab manual, or paper."""
    file = request.files.get("file")
    if not file or not file.filename or not file.filename.strip():
        flash("Please choose a PDF, DOCX, PPTX, or TXT file to upload.", "error")
        return redirect(url_for("vtu_hub"))

    if not _allowed_vtu_file(file.filename):
        flash(
            f"Unsupported file type. Allowed formats: {', '.join(sorted(ALLOWED_VTU_EXTENSIONS)).upper()}.",
            "error",
        )
        return redirect(url_for("vtu_hub"))

    title = request.form.get("title", "").strip()
    subject_code = request.form.get("subject_code", "").strip().upper()
    subject_name = request.form.get("subject_name", "").strip()
    branch = request.form.get("branch", "CSE").strip()
    scheme = request.form.get("scheme", "2022 Scheme").strip()
    resource_type = request.form.get("resource_type", "Notes").strip()
    module_info = request.form.get("module_info", "Full Syllabus").strip() or "Full Syllabus"
    author = request.form.get("author", "Student Upload").strip() or "Student Upload"
    description = request.form.get("description", "").strip()

    try:
        semester = int(request.form.get("semester", "1"))
    except ValueError:
        semester = 1
    semester = max(1, min(8, semester))

    if not title or not subject_code or not subject_name:
        flash("Title, Subject Code, and Subject Name are required.", "error")
        return redirect(url_for("vtu_hub"))

    if branch not in VTU_BRANCHES:
        branch = "CSE"
    if scheme not in VTU_SCHEMES:
        scheme = "2022 Scheme"
    if resource_type not in VTU_RESOURCE_TYPES:
        resource_type = "Notes"

    VTU_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    original_safe = secure_filename(file.filename) or "vtu_document.pdf"
    ext = original_safe.rsplit(".", 1)[-1].lower()
    disk_name = f"{uuid.uuid4().hex[:12]}_{original_safe}"
    dest_path = VTU_UPLOAD_DIR / disk_name
    file.save(dest_path)

    size_kb = round(dest_path.stat().st_size / 1024.0, 1)
    insert_vtu_resource(
        {
            "title": title[:160],
            "subject_code": subject_code[:24],
            "subject_name": subject_name[:140],
            "branch": branch,
            "semester": semester,
            "scheme": scheme,
            "resource_type": resource_type,
            "module_info": module_info[:80],
            "author": author[:100],
            "description": description[:600]
            or f"{resource_type} uploaded for {subject_code} — {subject_name} ({branch}, Sem {semester}).",
            "file_name": disk_name,
            "original_filename": original_safe,
            "file_size_kb": size_kb,
            "file_ext": ext,
            "uploaded_at": date.today().isoformat(),
            "is_sample": 0,
        }
    )

    flash(f"Uploaded '{title}' ({subject_code}) successfully!", "success")
    return redirect(url_for("vtu_hub"))


@app.route("/vtu/download/<int:res_id>")
def vtu_download(res_id: int):
    """Serve a VTU book or note file safely for preview or download."""
    resource = get_vtu_resource_by_id(res_id)
    if not resource:
        flash("That VTU resource was not found.", "error")
        return redirect(url_for("vtu_hub"))

    # Extra path traversal safety check
    safe_name = os.path.basename(resource["file_name"])
    target = VTU_UPLOAD_DIR / safe_name
    if not target.exists():
        flash("File is missing from storage.", "error")
        return redirect(url_for("vtu_hub"))

    as_download = request.args.get("download", "0") == "1" or resource["file_ext"] not in {
        "pdf",
        "txt",
        "md",
    }
    return send_from_directory(
        VTU_UPLOAD_DIR,
        safe_name,
        as_attachment=as_download,
        download_name=resource["original_filename"],
    )


@app.route("/vtu/delete/<int:res_id>", methods=["POST"])
def vtu_delete(res_id: int):
    """Delete a VTU resource record and its stored file."""
    removed = delete_vtu_resource(res_id)
    if not removed:
        flash("Resource not found.", "error")
        return redirect(url_for("vtu_hub"))

    safe_name = os.path.basename(removed["file_name"])
    file_path = VTU_UPLOAD_DIR / safe_name
    if file_path.exists():
        try:
            file_path.unlink()
        except OSError:
            pass

    flash(f"Deleted '{removed['title']}'.", "success")
    return redirect(url_for("vtu_hub"))


@app.route("/api/vtu")
def api_vtu():
    q = request.args.get("q", "").strip()
    branch = request.args.get("branch", "All").strip()
    scheme = request.args.get("scheme", "All").strip()
    resource_type = request.args.get("type", "All").strip()
    raw_sem = request.args.get("semester", "").strip()
    try:
        semester = int(raw_sem) if raw_sem and raw_sem != "All" else None
    except ValueError:
        semester = None

    items = get_vtu_resources(
        q=q,
        branch=branch,
        semester=semester,
        scheme=scheme,
        resource_type=resource_type,
    )
    return jsonify({"count": len(items), "resources": items, "metadata": get_vtu_metadata()})


# ---------------------------------------------------------------------------
# Rule-Based AI Book Advisor Agent API Endpoints
# ---------------------------------------------------------------------------

@app.route("/api/agent", methods=["POST"])
def api_agent():
    """Run one turn of the local BookWise AI Advisor agent."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON object payload."}), 400

    message = str(payload.get("message", "") or "").strip()
    if len(message) > 500:
        return jsonify({"error": "Message is too long (max 500 characters)."}), 400

    current_prefs = _get_session_preferences()
    last_book_ids = session.get("agent_last_book_ids", [])

    agent = BookWiseAgent()
    result = agent.handle_message(
        message=message,
        current_prefs=current_prefs,
        last_book_ids=last_book_ids,
    )

    # Persist updated preferences & last recommended book IDs into session
    if result["agent_trace"]["memory_updated"]:
        session["user_preferences"] = result["preferences"]
    session["agent_last_book_ids"] = result["last_book_ids"]

    # Append lightweight conversation history (last 16 messages)
    history = session.get("agent_history", [])
    if message:
        history.append({"role": "user", "text": message})
    history.append(
        {
            "role": "agent",
            "text": result["reply"],
            "intent": result["agent_trace"]["intent"],
            "tools_called": result["agent_trace"]["tools_called"],
        }
    )
    session["agent_history"] = history[-16:]

    return jsonify(result)


@app.route("/api/agent/clear", methods=["POST"])
def api_agent_clear():
    """Clear the agent conversation transcript (keeps saved book prefs unless asked)."""
    session.pop("agent_history", None)
    session.pop("agent_last_book_ids", None)
    return jsonify({"status": "cleared"})


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------

@app.errorhandler(413)
def file_too_large(_err):
    flash("File exceeds the 25 MB upload limit. Please upload a smaller PDF or document.", "error")
    return redirect(url_for("vtu_hub"))


@app.errorhandler(404)
def page_not_found(_err):
    return (
        render_template(
            "error.html",
            code=404,
            title="Page Not Found",
            message="The shelf you're looking for isn't in our catalog. Let's get you back to discovering books.",
        ),
        404,
    )


@app.errorhandler(500)
def server_error(_err):
    return (
        render_template(
            "error.html",
            code=500,
            title="Unexpected Error",
            message="Something went wrong while running the inference engine. Please try again.",
        ),
        500,
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=5000)
