"""
rules.py — Formal IF-THEN production rules for the BookWise Expert System.

Each ProductionRule encapsulates:
- metadata (id, name, category, phase, priority, weight_label)
- human-readable IF / THEN clauses (rendered on the How It Works page)
- a pure Python `condition_action` function evaluated by the InferenceEngine
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Set

# Domain knowledge: semantic adjacency between literary genres for Rule R03
GENRE_AFFINITY_MAP: Dict[str, List[str]] = {
    "Fantasy": ["Adventure", "Science Fiction", "Fiction"],
    "Science Fiction": ["Fantasy", "Thriller", "Adventure"],
    "Fiction": ["Romance", "History", "Biography"],
    "Romance": ["Fiction", "History"],
    "Mystery": ["Thriller", "Horror", "Fiction"],
    "Thriller": ["Mystery", "Horror", "Science Fiction"],
    "Horror": ["Thriller", "Mystery", "Fantasy"],
    "Biography": ["History", "Self-Help", "Fiction"],
    "History": ["Biography", "Fiction", "Adventure"],
    "Self-Help": ["Biography", "History", "Fiction"],
    "Adventure": ["Fantasy", "Science Fiction", "History"],
}

# Keyword expansion dictionary so Rule R08 matches both explicit tags and book descriptions
INTEREST_KEYWORDS: Dict[str, List[str]] = {
    "Magic & Mythology": ["magic", "myth", "wizard", "prophecy", "dragon", "epic", "ring", "mahabharata", "labyrinth", "fable"],
    "Space Exploration": ["space", "planet", "mars", "starship", "galactic", "astronaut", "alien", "orbital", "science"],
    "Personal Growth": ["habit", "purpose", "growth", "focus", "money", "resilience", "mindful", "self", "meaning", "education"],
    "Historical Drama": ["history", "century", "war", "empire", "kingdom", "victorian", "india", "democracy", "ancient", "postwar"],
    "Psychological Suspense": ["psychological", "mind", "silence", "secret", "suspense", "menace", "unravel", "isolation", "obsession"],
    "Classic Literature": ["classic", "timeless", "masterpiece", "canonical", "landmark", "regency", "fable", "satire"],
    "Indian Culture & Heritage": ["india", "indian", "malgudi", "kerala", "bengali", "hindi", "kannada", "mahabharata", "himalayan", "gandhi"],
    "Epic Journeys": ["journey", "quest", "voyage", "expedition", "escape", "adventure", "wilderness", "desert", "pacific", "shipwreck"],
    "True Stories": ["autobiography", "memoir", "diary", "nonfiction", "true", "biography", "chronicle", "portrait", "survival"],
    "Human Relationships": ["friendship", "love", "family", "father", "mother", "bride", "community", "redemption", "belonging"],
    "Crime & Detective": ["murder", "detective", "holmes", "poirot", "clue", "heist", "crime", "underworld", "disappearance", "missing"],
    "Philosophy & Mind": ["philosophy", "moral", "conscience", "truth", "ethics", "existence", "meaning", "thought", "virtue", "impermanence"],
}


@dataclass
class RuleEvaluation:
    """Structured trace emitted when a production rule fires on a candidate book."""

    rule_id: str
    rule_name: str
    category: str  # exclusion | preference | inference | quality | interest | synergy | fallback
    score_delta: int
    explanation: str
    excluded: bool = False
    exclusion_reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class ProductionRule:
    """Declarative representation of a single IF-THEN production rule."""

    rule_id: str
    name: str
    category: str
    phase: int  # 1 = Exclusion/Gate, 2 = Primary Matching, 3 = Chained Synergy
    priority: int
    weight_label: str
    if_clause: str
    then_clause: str
    example: str
    evaluate: Callable[[Dict[str, Any], Dict[str, Any], Dict[str, Any]], Optional[RuleEvaluation]]


# ---------------------------------------------------------------------------
# Rule Evaluation Functions
# ---------------------------------------------------------------------------

def _eval_r01_read_exclusion(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    read_ids: Set[int] = wm["read_ids"]
    if book["id"] in read_ids:
        return RuleEvaluation(
            rule_id="R01",
            rule_name="Reading History Exclusion",
            category="exclusion",
            score_delta=0,
            explanation=f"Excluded '{book['title']}' because it is already marked as read.",
            excluded=True,
            exclusion_reason="Already read",
        )
    return None


def _eval_r05b_language_gate(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    lang = prefs.get("language", "Any")
    strict_lang = prefs.get("strict_language", True)
    if lang and lang != "Any" and strict_lang:
        if lang == "Other":
            if book["language"] in {"English", "Hindi", "Kannada"}:
                return RuleEvaluation(
                    rule_id="R05b",
                    rule_name="Language Filter Gate",
                    category="exclusion",
                    score_delta=0,
                    explanation=f"Excluded because language '{book['language']}' is outside selected 'Other' languages.",
                    excluded=True,
                    exclusion_reason="Language mismatch",
                )
        elif book["language"].lower() != lang.lower():
            return RuleEvaluation(
                rule_id="R05b",
                rule_name="Language Filter Gate",
                category="exclusion",
                score_delta=0,
                explanation=f"Excluded because book language is {book['language']} (requested {lang}).",
                excluded=True,
                exclusion_reason="Language mismatch",
            )
    return None


def _eval_r06_rating_threshold(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    min_rating = float(prefs.get("min_rating", 0.0) or 0.0)
    if min_rating <= 0:
        return None
    if float(book["rating"]) >= min_rating:
        return RuleEvaluation(
            rule_id="R06",
            rule_name="Minimum Rating Match",
            category="quality",
            score_delta=15,
            explanation=f"Meets your minimum rating threshold ({book['rating']:.1f} ★ ≥ {min_rating:.1f} ★).",
        )
    return RuleEvaluation(
        rule_id="R06",
        rule_name="Minimum Rating Threshold",
        category="exclusion",
        score_delta=0,
        explanation=f"Excluded because rating {book['rating']:.1f} ★ is below your minimum of {min_rating:.1f} ★.",
        excluded=True,
        exclusion_reason=f"Below minimum rating ({min_rating:.1f} ★)",
    )


def _eval_r02_genre_match(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    selected_genres: Set[str] = wm["selected_genres"]
    if selected_genres and book["genre"] in selected_genres:
        return RuleEvaluation(
            rule_id="R02",
            rule_name="Preferred Genre Match",
            category="preference",
            score_delta=30,
            explanation=f"Matches your preferred genre: {book['genre']}.",
        )
    return None


def _eval_r03_related_genre(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    selected_genres: Set[str] = wm["selected_genres"]
    if not selected_genres or book["genre"] in selected_genres:
        return None
    related_from = [
        g for g in sorted(selected_genres) if book["genre"] in GENRE_AFFINITY_MAP.get(g, [])
    ]
    if related_from:
        sources = ", ".join(related_from[:2])
        return RuleEvaluation(
            rule_id="R03",
            rule_name="Related Genre Affinity",
            category="inference",
            score_delta=12,
            explanation=f"Genre '{book['genre']}' is closely related to your interest in {sources}.",
            metadata={"related_to": related_from},
        )
    return None


def _eval_r04_author_match(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    selected_authors: Set[str] = wm["selected_authors"]
    if selected_authors and book["author"] in selected_authors:
        return RuleEvaluation(
            rule_id="R04",
            rule_name="Preferred Author Match",
            category="preference",
            score_delta=25,
            explanation=f"Written by your preferred author: {book['author']}.",
        )
    return None


def _eval_r05_language_match(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    lang = prefs.get("language", "Any")
    if not lang or lang == "Any":
        return None
    if lang == "Other" and book["language"] not in {"English", "Hindi", "Kannada"}:
        return RuleEvaluation(
            rule_id="R05",
            rule_name="Language Preference Match",
            category="preference",
            score_delta=20,
            explanation=f"Matches your world-language preference ({book['language']}).",
        )
    if book["language"].lower() == lang.lower():
        return RuleEvaluation(
            rule_id="R05",
            rule_name="Language Preference Match",
            category="preference",
            score_delta=20,
            explanation=f"Matches your preferred language: {book['language']}.",
        )
    return None


def _eval_r07_high_rating_bonus(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    rating = float(book["rating"])
    if rating >= 4.5:
        return RuleEvaluation(
            rule_id="R07",
            rule_name="Acclaimed Rating Bonus",
            category="quality",
            score_delta=10,
            explanation=f"Critically acclaimed book with an exceptional rating of {rating:.1f} ★ (≥ 4.5).",
        )
    return None


def _eval_r08_interest_match(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    selected_interests: List[str] = wm["selected_interests"]
    if not selected_interests:
        return None
    book_tags = {t.strip().lower() for t in (book.get("tags") or "").split(",") if t.strip()}
    haystack = f"{book['title']} {book['description']} {book['genre']}".lower()

    matched: List[str] = []
    for interest in selected_interests:
        if interest.lower() in book_tags:
            matched.append(interest)
            continue
        keywords = INTEREST_KEYWORDS.get(interest, [interest.lower()])
        if any(kw in haystack for kw in keywords):
            matched.append(interest)

    if not matched:
        return None

    capped = matched[:3]
    points = 8 * len(capped)
    joined = ", ".join(capped)
    return RuleEvaluation(
        rule_id="R08",
        rule_name="Reading Interest Alignment",
        category="interest",
        score_delta=points,
        explanation=f"Aligns with your reading interest{'s' if len(capped) > 1 else ''}: {joined}.",
        metadata={"matched_interests": matched},
    )


def _eval_r13_history_similarity(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    read_books: List[Dict[str, Any]] = wm["read_books_data"]
    if not read_books:
        return None
    same_author = [rb for rb in read_books if rb["author"] == book["author"]]
    if same_author:
        return RuleEvaluation(
            rule_id="R13",
            rule_name="Reading History Affinity",
            category="inference",
            score_delta=10,
            explanation=f"Same author ({book['author']}) as '{same_author[0]['title']}' in your reading history.",
        )
    same_genre = [rb for rb in read_books if rb["genre"] == book["genre"]]
    if same_genre:
        return RuleEvaluation(
            rule_id="R13",
            rule_name="Reading History Affinity",
            category="inference",
            score_delta=5,
            explanation=f"Shares genre '{book['genre']}' with '{same_genre[0]['title']}' from your reading history.",
        )
    return None


def _eval_r09_triple_synergy(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    fired: Set[str] = wm["fired_rule_ids"]
    if {"R02", "R04", "R06"}.issubset(fired):
        return RuleEvaluation(
            rule_id="R09",
            rule_name="Multi-Preference Synergy",
            category="synergy",
            score_delta=15,
            explanation="Perfect triple match: satisfies your preferred genre, author, and rating together.",
        )
    return None


def _eval_r10_profile_synergy(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    fired: Set[str] = wm["fired_rule_ids"]
    if {"R02", "R05", "R08"}.issubset(fired):
        return RuleEvaluation(
            rule_id="R10",
            rule_name="Complete Profile Match",
            category="synergy",
            score_delta=10,
            explanation="Cohesive match across your genre, language, and thematic reading interests.",
        )
    return None


def _eval_r11_fresh_discovery(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    fired: Set[str] = wm["fired_rule_ids"]
    read_authors: Set[str] = wm["read_authors"]
    selected_authors: Set[str] = wm["selected_authors"]
    rating = float(book["rating"])
    genre_relevant = "R02" in fired or "R03" in fired
    if (
        rating >= 4.3
        and genre_relevant
        and book["author"] not in read_authors
        and book["author"] not in selected_authors
    ):
        return RuleEvaluation(
            rule_id="R11",
            rule_name="Fresh Author Discovery",
            category="quality",
            score_delta=6,
            explanation=f"Highly rated discovery ({rating:.1f} ★) by an author new to your history.",
        )
    return None


def _eval_r12_explorer_fallback(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    no_filters = (
        not wm["selected_genres"]
        and not wm["selected_authors"]
        and not wm["selected_interests"]
    )
    if no_filters and float(book["rating"]) >= 4.2:
        return RuleEvaluation(
            rule_id="R12",
            rule_name="Editor's Explorer Pick",
            category="fallback",
            score_delta=5,
            explanation="Recommended as a standout editor's pick while browsing openly.",
        )
    return None


# ---------------------------------------------------------------------------
# Formal Knowledge Base (Ordered by phase, then descending priority)
# ---------------------------------------------------------------------------

PRODUCTION_RULES: List[ProductionRule] = [
    ProductionRule(
        rule_id="R01",
        name="Reading History Exclusion",
        category="exclusion",
        phase=1,
        priority=1000,
        weight_label="EXCLUDE",
        if_clause="book.id ∈ user.read_books",
        then_clause="EXCLUDE book from recommendations",
        example="IF 'The Hobbit' is marked as read THEN remove it from the result list.",
        evaluate=_eval_r01_read_exclusion,
    ),
    ProductionRule(
        rule_id="R05b",
        name="Language Filter Gate",
        category="exclusion",
        phase=1,
        priority=950,
        weight_label="FILTER",
        if_clause="user.language ≠ 'Any' AND user.strict_language = TRUE AND book.language ≠ user.language",
        then_clause="EXCLUDE book from strict language results",
        example="IF language is 'English' (strict mode) THEN keep only English books.",
        evaluate=_eval_r05b_language_gate,
    ),
    ProductionRule(
        rule_id="R06",
        name="Minimum Rating Match",
        category="quality",
        phase=1,
        priority=900,
        weight_label="+15 / FILTER",
        if_clause="book.rating ≥ user.min_rating",
        then_clause="ACCEPT book AND score += 15 (ELSE exclude)",
        example="IF minimum rating is 4.0 THEN recommend books rated 4.0 or higher.",
        evaluate=_eval_r06_rating_threshold,
    ),
    ProductionRule(
        rule_id="R02",
        name="Preferred Genre Match",
        category="preference",
        phase=2,
        priority=800,
        weight_label="+30 pts",
        if_clause="book.genre ∈ user.preferred_genres",
        then_clause="score += 30 AND log exact genre match",
        example="IF user selects 'Fantasy' THEN recommend Fantasy books with +30 points.",
        evaluate=_eval_r02_genre_match,
    ),
    ProductionRule(
        rule_id="R04",
        name="Preferred Author Match",
        category="preference",
        phase=2,
        priority=780,
        weight_label="+25 pts",
        if_clause="book.author ∈ user.preferred_authors",
        then_clause="score += 25 AND prioritize author",
        example="IF user selects 'Agatha Christie' THEN boost her titles by +25 points.",
        evaluate=_eval_r04_author_match,
    ),
    ProductionRule(
        rule_id="R05",
        name="Language Preference Match",
        category="preference",
        phase=2,
        priority=760,
        weight_label="+20 pts",
        if_clause="user.language ≠ 'Any' AND book.language = user.language",
        then_clause="score += 20 AND log language match",
        example="IF user selects 'Kannada' THEN award +20 points to Kannada books.",
        evaluate=_eval_r05_language_match,
    ),
    ProductionRule(
        rule_id="R08",
        name="Reading Interest Alignment",
        category="interest",
        phase=2,
        priority=720,
        weight_label="+8 pts / match",
        if_clause="book.tags ∪ book.description matches user.reading_interests",
        then_clause="score += 8 × matched_interests (capped at +24)",
        example="IF interest is 'Space Exploration' THEN boost matching sci-fi books.",
        evaluate=_eval_r08_interest_match,
    ),
    ProductionRule(
        rule_id="R03",
        name="Related Genre Affinity",
        category="inference",
        phase=2,
        priority=700,
        weight_label="+12 pts",
        if_clause="book.genre ∉ user.preferred_genres AND book.genre ∈ AFFINITY(user.preferred_genres)",
        then_clause="score += 12 AND infer adjacent taste",
        example="IF user likes 'Fantasy' THEN infer affinity for 'Adventure' & 'Sci-Fi'.",
        evaluate=_eval_r03_related_genre,
    ),
    ProductionRule(
        rule_id="R07",
        name="Acclaimed Rating Bonus",
        category="quality",
        phase=2,
        priority=680,
        weight_label="+10 pts",
        if_clause="book.rating ≥ 4.5",
        then_clause="score += 10 AND tag as critically acclaimed",
        example="IF a book has rating ≥ 4.5 ★ THEN add an excellence bonus of +10.",
        evaluate=_eval_r07_high_rating_bonus,
    ),
    ProductionRule(
        rule_id="R13",
        name="Reading History Affinity",
        category="inference",
        phase=2,
        priority=650,
        weight_label="+5 to +10 pts",
        if_clause="book shares author (+10) or genre (+5) with a previously read book",
        then_clause="score += affinity_points AND explain link to read book",
        example="IF user read 'Dune' THEN boost other Sci-Fi titles by +5 points.",
        evaluate=_eval_r13_history_similarity,
    ),
    ProductionRule(
        rule_id="R09",
        name="Multi-Preference Synergy",
        category="synergy",
        phase=3,
        priority=500,
        weight_label="+15 pts",
        if_clause="FIRED(R02) AND FIRED(R04) AND FIRED(R06)",
        then_clause="score += 15 (chained triple-match bonus)",
        example="IF genre, author, AND min-rating rules all fire THEN award +15 synergy.",
        evaluate=_eval_r09_triple_synergy,
    ),
    ProductionRule(
        rule_id="R10",
        name="Complete Profile Match",
        category="synergy",
        phase=3,
        priority=480,
        weight_label="+10 pts",
        if_clause="FIRED(R02) AND FIRED(R05) AND FIRED(R08)",
        then_clause="score += 10 (chained profile-cohesion bonus)",
        example="IF genre, language, AND interest rules all fire THEN award +10 bonus.",
        evaluate=_eval_r10_profile_synergy,
    ),
    ProductionRule(
        rule_id="R11",
        name="Fresh Author Discovery",
        category="quality",
        phase=3,
        priority=440,
        weight_label="+6 pts",
        if_clause="book.rating ≥ 4.3 AND (FIRED(R02) OR FIRED(R03)) AND book.author ∉ read_authors",
        then_clause="score += 6 AND encourage discovering a new author",
        example="IF book is ≥ 4.3 ★ in a relevant genre by a new author THEN add +6.",
        evaluate=_eval_r11_fresh_discovery,
    ),
    ProductionRule(
        rule_id="R12",
        name="Editor's Explorer Pick",
        category="fallback",
        phase=3,
        priority=400,
        weight_label="+5 pts",
        if_clause="no genre, author, or interest selected AND book.rating ≥ 4.2",
        then_clause="score += 5 (broad discovery highlight)",
        example="IF user submits empty preferences THEN highlight acclaimed books.",
        evaluate=_eval_r12_explorer_fallback,
    ),
]


def get_rule_catalog() -> List[Dict[str, Any]]:
    """Return JSON-serializable metadata for displaying the rule base in the UI."""
    return [
        {
            "rule_id": r.rule_id,
            "name": r.name,
            "category": r.category,
            "phase": r.phase,
            "priority": r.priority,
            "weight_label": r.weight_label,
            "if_clause": r.if_clause,
            "then_clause": r.then_clause,
            "example": r.example,
        }
        for r in PRODUCTION_RULES
    ]
