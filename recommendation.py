"""
recommendation.py — Scoring normalization, ranking, filtering, and explainable
recommendation assembly built on top of `InferenceEngine`.
"""

from __future__ import annotations

from typing import Any, Dict, List

from inference_engine import InferenceEngine
from rules import RuleEvaluation


def normalize_preferences(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and sanitize incoming preference payloads from forms or JSON API."""
    if not isinstance(raw, dict):
        raw = {}

    def _to_list(value: Any) -> List[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [v.strip() for v in value.split(",") if v.strip()]
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        return []

    read_books: List[int] = []
    for item in _to_list(raw.get("read_books")):
        try:
            read_books.append(int(item))
        except ValueError:
            continue

    try:
        min_rating = float(raw.get("min_rating", 0.0) or 0.0)
    except (TypeError, ValueError):
        min_rating = 0.0
    if not (min_rating == min_rating):  # NaN guard
        min_rating = 0.0
    min_rating = max(0.0, min(5.0, min_rating))

    language = str(raw.get("language", "Any") or "Any").strip()
    strict_raw = raw.get("strict_language", True)
    if isinstance(strict_raw, str):
        strict_language = strict_raw.lower() not in {"false", "0", "no", "off"}
    else:
        strict_language = bool(strict_raw)

    return {
        "genres": _to_list(raw.get("genres")),
        "authors": _to_list(raw.get("authors")),
        "language": language,
        "strict_language": strict_language,
        "min_rating": min_rating,
        "interests": _to_list(raw.get("interests")),
        "read_books": sorted(set(read_books)),
    }


def _compute_max_possible_score(prefs: Dict[str, Any]) -> int:
    """Compute realistic ceiling score for the user's active preference constraints."""
    max_score = 10  # R07 acclaimed rating bonus
    if prefs.get("min_rating", 0.0) > 0:
        max_score += 15  # R06
    if prefs.get("genres"):
        max_score += 30  # R02
    if prefs.get("authors"):
        max_score += 25  # R04
    if prefs.get("language") and prefs["language"] != "Any":
        max_score += 20  # R05
    if prefs.get("interests"):
        max_score += 8 * min(3, len(prefs["interests"]))  # R08
    if prefs.get("read_books"):
        max_score += 10  # R13 max
    if prefs.get("genres") and prefs.get("authors") and prefs.get("min_rating", 0) > 0:
        max_score += 15  # R09
    if prefs.get("genres") and prefs.get("language") != "Any" and prefs.get("interests"):
        max_score += 10  # R10
    if prefs.get("genres"):
        max_score += 6  # R11
    if not (prefs.get("genres") or prefs.get("authors") or prefs.get("interests")):
        max_score += 5  # R12
    return max(max_score, 15)


def _match_tier(match_pct: int, raw_score: int) -> str:
    """Map normalized match score to a clear editorial label."""
    if raw_score >= 60 or match_pct >= 80:
        return "Top Match"
    if raw_score >= 38 or match_pct >= 60:
        return "Strong Match"
    if raw_score >= 18 or match_pct >= 38:
        return "Good Match"
    return "Explorer Pick"


def _serialize_trace(ev: RuleEvaluation) -> Dict[str, Any]:
    return {
        "rule_id": ev.rule_id,
        "rule_name": ev.rule_name,
        "category": ev.category,
        "score_delta": ev.score_delta,
        "explanation": ev.explanation,
    }


def generate_recommendations(
    books: List[Dict[str, Any]],
    raw_preferences: Dict[str, Any],
    sort_by: str = "score",
    search_query: str = "",
    genre_filter: str = "",
    min_rating_filter: float = 0.0,
    limit: int | None = None,
) -> Dict[str, Any]:
    """
    Run the production-rule inference engine, compute normalized scores,
    assemble explanations, and return ranked recommendations + diagnostics.
    """
    prefs = normalize_preferences(raw_preferences)
    engine = InferenceEngine()
    engine_output = engine.run(books, prefs)

    max_possible = _compute_max_possible_score(prefs)
    recommendations: List[Dict[str, Any]] = []

    has_active_taste = bool(prefs["genres"] or prefs["authors"] or prefs["interests"])

    for entry in engine_output["evaluated_books"]:
        book = entry["book"]
        raw_score = entry["raw_score"]
        traces: List[RuleEvaluation] = entry["triggered_rules"]

        # Blend rule percentage with a gentle rating floor only when browsing with no filters
        match_pct = int(round(min(100.0, (raw_score / max_possible) * 100.0)))
        if not has_active_taste and raw_score > 0:
            match_pct = min(99, max(match_pct, int(round((book["rating"] / 5.0) * 96))))

        # Collect crisp "Why Recommended?" bullets ordered by contribution
        explanations = [
            _serialize_trace(t)
            for t in sorted(traces, key=lambda x: (-x.score_delta, x.rule_id))
        ]
        summary_lines = [t["explanation"] for t in explanations if t["score_delta"] > 0]
        if not summary_lines:
            summary_lines = [
                f"Matches your active browsing filters with a {book['rating']:.1f} ★ rating."
            ]

        recommendations.append(
            {
                **book,
                "score": raw_score,
                "max_possible_score": max_possible,
                "match_pct": match_pct,
                "match_tier": _match_tier(match_pct, raw_score),
                "fired_rule_ids": entry["fired_rule_ids"],
                "triggered_rules": explanations,
                "reasons": summary_lines,
                "why_summary": summary_lines[0],
            }
        )

    # Apply post-inference view filters (search, genre pill, rating chip)
    query = (search_query or "").strip().lower()
    if query:
        recommendations = [
            r
            for r in recommendations
            if query in r["title"].lower()
            or query in r["author"].lower()
            or query in r["genre"].lower()
            or query in r["language"].lower()
            or query in r["description"].lower()
            or query in (r.get("subject_code") or "").lower()
            or query in (r.get("branch") or "").lower()
            or query in (r.get("tags") or "").lower()
        ]

    if genre_filter and genre_filter != "All":
        recommendations = [
            r for r in recommendations if r["genre"].lower() == genre_filter.lower()
        ]

    if min_rating_filter and min_rating_filter > 0:
        recommendations = [
            r for r in recommendations if float(r["rating"]) >= float(min_rating_filter)
        ]

    # Deterministic ranking
    if sort_by == "rating":
        recommendations.sort(key=lambda r: (-r["rating"], -r["score"], r["title"]))
    elif sort_by == "title":
        recommendations.sort(key=lambda r: (r["title"].lower(), -r["score"]))
    elif sort_by == "year":
        recommendations.sort(key=lambda r: (-(r.get("year") or 0), -r["score"]))
    else:  # Default: recommendation score
        recommendations.sort(key=lambda r: (-r["score"], -r["rating"], r["title"]))

    # Compute available facets inside accepted books for dynamic UI filtering
    available_genres = sorted({r["genre"] for r in recommendations})
    if limit is not None and limit > 0:
        recommendations = recommendations[:limit]

    return {
        "preferences": prefs,
        "recommendations": recommendations,
        "result_count": len(recommendations),
        "available_genres": available_genres,
        "max_possible_score": max_possible,
        "engine_stats": engine_output["stats"],
    }
