"""
rules.py — Formal IF-THEN production rules for the BookWise VTU Expert System.

Evaluates VTU engineering textbooks and reference books across subject
categories, branches (CSE, ISE, AI & ML, ECE, EEE, ME, CIVIL, Basic Science),
authors, ratings, study focus topics, and previously studied history.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Set

# Domain knowledge: semantic adjacency between VTU subject categories (Rule R03)
GENRE_AFFINITY_MAP: Dict[str, List[str]] = {
    "Core CS & Algorithms": ["Databases & OS", "AI & Machine Learning", "Engineering Mathematics"],
    "Databases & OS": ["Core CS & Algorithms", "Computer Networks", "Software Engineering"],
    "AI & Machine Learning": ["Core CS & Algorithms", "Engineering Mathematics", "Programming & Web"],
    "Computer Networks": ["Databases & OS", "Programming & Web", "Electronics & ECE"],
    "Software Engineering": ["Databases & OS", "Programming & Web", "Core CS & Algorithms"],
    "Programming & Web": ["Software Engineering", "Databases & OS", "AI & Machine Learning"],
    "Electronics & ECE": ["Electrical & EEE", "Computer Networks", "Applied Science"],
    "Electrical & EEE": ["Electronics & ECE", "Engineering Mathematics", "Applied Science"],
    "Mechanical & Civil": ["Engineering Mathematics", "Applied Science"],
    "Engineering Mathematics": ["Core CS & Algorithms", "AI & Machine Learning", "Applied Science"],
    "Applied Science": ["Engineering Mathematics", "Electronics & ECE", "Mechanical & Civil"],
}

# Keyword expansion for Rule R08 (VTU study focus & exam topic alignment)
INTEREST_KEYWORDS: Dict[str, List[str]] = {
    "Algorithms & Complexity": ["algorithm", "asymptotic", "dynamic programming", "graph", "tree", "greedy", "data structure", "sorting"],
    "SQL & Normalization": ["sql", "database", "dbms", "normalization", "er model", "transaction", "relational"],
    "Operating Systems": ["operating system", "process", "thread", "deadlock", "scheduling", "memory", "kernel", "linux"],
    "Neural Networks & AI": ["ai", "artificial intelligence", "machine learning", "neural", "deep learning", "expert system", "search"],
    "Networking Protocols": ["tcp", "udp", "ip", "routing", "osi", "http", "dns", "security", "cryptography", "network"],
    "System Design": ["architecture", "uml", "design", "sdlc", "agile", "cloud", "compiler", "software"],
    "C / Python / Java": ["c ", "python", "java", "oop", "pandas", "numpy", "pointer", "programming"],
    "Cloud & Web Tech": ["web", "html", "css", "javascript", "flask", "rest", "cloud", "container", "virtualization"],
    "Circuits & Signals": ["circuit", "signal", "dsp", "fft", "mosfet", "bjt", "arm", "modulation", "motor", "transformer"],
    "Formulas & Derivations": ["transform", "calculus", "differential", "matrix", "probability", "entropy", "theorem", "formula"],
    "Lab Programs & Viva": ["lab", "program", "practical", "viva", "implementation", "experiment", "hands-on"],
    "Exam Prep & VTU PYQs": ["vtu", "exam", "numerical", "solved", "prescribed", "syllabus", "question"],
    "Core Theory": ["theory", "automata", "turing", "proof", "logic", "principle", "foundation"],
}


@dataclass
class RuleEvaluation:
    rule_id: str
    rule_name: str
    category: str
    score_delta: int
    explanation: str
    excluded: bool = False
    exclusion_reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class ProductionRule:
    rule_id: str
    name: str
    category: str
    phase: int
    priority: int
    weight_label: str
    if_clause: str
    then_clause: str
    example: str
    evaluate: Callable[[Dict[str, Any], Dict[str, Any], Dict[str, Any]], Optional[RuleEvaluation]]


def _eval_r01_studied_exclusion(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    if book["id"] in wm["read_ids"]:
        return RuleEvaluation(
            rule_id="R01",
            rule_name="Already Studied Exclusion",
            category="exclusion",
            score_delta=0,
            explanation=f"Excluded '{book['title']}' because you already marked it as studied.",
            excluded=True,
            exclusion_reason="Already studied",
        )
    return None


def _eval_r05b_branch_gate(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    branch = prefs.get("language", "Any")
    strict = prefs.get("strict_language", True)
    book_branch = book.get("branch") or book["language"]
    if branch and branch != "Any" and strict:
        if book_branch.lower() != branch.lower():
            return RuleEvaluation(
                rule_id="R05b",
                rule_name="Branch Filter Gate",
                category="exclusion",
                score_delta=0,
                explanation=f"Excluded because book branch is {book_branch} (requested {branch}).",
                excluded=True,
                exclusion_reason="Branch mismatch",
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
            explanation=f"Meets your minimum VTU rating ({book['rating']:.1f} ★ ≥ {min_rating:.1f} ★).",
        )
    return RuleEvaluation(
        rule_id="R06",
        rule_name="Minimum Rating Threshold",
        category="exclusion",
        score_delta=0,
        explanation=f"Excluded because rating {book['rating']:.1f} ★ is below {min_rating:.1f} ★.",
        excluded=True,
        exclusion_reason=f"Below minimum rating ({min_rating:.1f} ★)",
    )


def _eval_r02_category_match(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    selected: Set[str] = wm["selected_genres"]
    if selected and book["genre"] in selected:
        return RuleEvaluation(
            rule_id="R02",
            rule_name="Subject Category Match",
            category="preference",
            score_delta=30,
            explanation=f"Matches your VTU subject category: {book['genre']}.",
        )
    return None


def _eval_r03_related_category(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    selected: Set[str] = wm["selected_genres"]
    if not selected or book["genre"] in selected:
        return None
    related_from = [
        g for g in sorted(selected) if book["genre"] in GENRE_AFFINITY_MAP.get(g, [])
    ]
    if related_from:
        sources = ", ".join(related_from[:2])
        return RuleEvaluation(
            rule_id="R03",
            rule_name="Related Subject Affinity",
            category="inference",
            score_delta=12,
            explanation=f"'{book['genre']}' closely supports your focus on {sources}.",
            metadata={"related_to": related_from},
        )
    return None


def _eval_r04_author_match(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    if wm["selected_authors"] and book["author"] in wm["selected_authors"]:
        return RuleEvaluation(
            rule_id="R04",
            rule_name="Preferred Author Match",
            category="preference",
            score_delta=25,
            explanation=f"Written by your preferred VTU reference author: {book['author']}.",
        )
    return None


def _eval_r05_branch_match(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    branch = prefs.get("language", "Any")
    book_branch = book.get("branch") or book["language"]
    if branch and branch != "Any" and book_branch.lower() == branch.lower():
        return RuleEvaluation(
            rule_id="R05",
            rule_name="Branch Match",
            category="preference",
            score_delta=20,
            explanation=f"Directly aligned to your VTU branch: {book_branch} (Sem {book.get('semester', '-')}).",
        )
    return None


def _eval_r07_high_rating_bonus(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    rating = float(book["rating"])
    if rating >= 4.5:
        return RuleEvaluation(
            rule_id="R07",
            rule_name="Top-Rated VTU Standard",
            category="quality",
            score_delta=10,
            explanation=f"Top-rated VTU syllabus standard ({rating:.1f} ★ ≥ 4.5).",
        )
    return None


def _eval_r08_topic_match(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    selected_interests: List[str] = wm["selected_interests"]
    if not selected_interests:
        return None
    book_tags = {t.strip().lower() for t in (book.get("tags") or "").split(",") if t.strip()}
    haystack = f"{book['title']} {book['description']} {book['genre']} {book.get('subject_code','')}".lower()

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
    return RuleEvaluation(
        rule_id="R08",
        rule_name="Study Topic Alignment",
        category="interest",
        score_delta=8 * len(capped),
        explanation=f"Covers your study focus: {', '.join(capped)}.",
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
            rule_name="Study History Affinity",
            category="inference",
            score_delta=10,
            explanation=f"Same author ({book['author']}) as '{same_author[0]['title']}' you studied.",
        )
    same_genre = [rb for rb in read_books if rb["genre"] == book["genre"]]
    if same_genre:
        return RuleEvaluation(
            rule_id="R13",
            rule_name="Study History Affinity",
            category="inference",
            score_delta=5,
            explanation=f"Continues '{book['genre']}' after '{same_genre[0]['title']}'.",
        )
    return None


def _eval_r09_triple_synergy(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    if {"R02", "R04", "R06"}.issubset(wm["fired_rule_ids"]):
        return RuleEvaluation(
            rule_id="R09",
            rule_name="Multi-Preference Synergy",
            category="synergy",
            score_delta=15,
            explanation="Perfect triple match: category, author, and minimum rating all satisfied.",
        )
    return None


def _eval_r10_syllabus_synergy(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    if {"R02", "R05", "R08"}.issubset(wm["fired_rule_ids"]):
        return RuleEvaluation(
            rule_id="R10",
            rule_name="Complete Syllabus Match",
            category="synergy",
            score_delta=10,
            explanation="Cohesive VTU match across subject category, branch, and study topic.",
        )
    return None


def _eval_r11_fresh_reference(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    fired: Set[str] = wm["fired_rule_ids"]
    if (
        float(book["rating"]) >= 4.3
        and ("R02" in fired or "R03" in fired)
        and book["author"] not in wm["read_authors"]
        and book["author"] not in wm["selected_authors"]
    ):
        return RuleEvaluation(
            rule_id="R11",
            rule_name="Recommended New Author",
            category="quality",
            score_delta=6,
            explanation=f"High-rated VTU reference ({book['rating']:.1f} ★) by an unread author.",
        )
    return None


def _eval_r12_essential_pick(
    book: Dict[str, Any], prefs: Dict[str, Any], wm: Dict[str, Any]
) -> Optional[RuleEvaluation]:
    no_filters = (
        not wm["selected_genres"]
        and not wm["selected_authors"]
        and not wm["selected_interests"]
    )
    if no_filters and float(book["rating"]) >= 4.5:
        return RuleEvaluation(
            rule_id="R12",
            rule_name="VTU Essential Pick",
            category="fallback",
            score_delta=5,
            explanation="Essential top-rated VTU textbook highlighted for open browsing.",
        )
    return None


PRODUCTION_RULES: List[ProductionRule] = [
    ProductionRule(
        rule_id="R01",
        name="Already Studied Exclusion",
        category="exclusion",
        phase=1,
        priority=1000,
        weight_label="EXCLUDE",
        if_clause="book.id ∈ student.studied_books",
        then_clause="EXCLUDE book from recommendations",
        example="IF 'CLRS' is marked as studied THEN hide it from new picks.",
        evaluate=_eval_r01_studied_exclusion,
    ),
    ProductionRule(
        rule_id="R05b",
        name="Branch Filter Gate",
        category="exclusion",
        phase=1,
        priority=950,
        weight_label="FILTER",
        if_clause="student.branch ≠ 'Any' AND strict_mode = TRUE AND book.branch ≠ student.branch",
        then_clause="EXCLUDE book outside selected branch",
        example="IF branch is 'CSE' (strict mode) THEN show only CSE books.",
        evaluate=_eval_r05b_branch_gate,
    ),
    ProductionRule(
        rule_id="R06",
        name="Minimum Rating Match",
        category="quality",
        phase=1,
        priority=900,
        weight_label="+15 / FILTER",
        if_clause="book.rating ≥ student.min_rating",
        then_clause="ACCEPT book AND score += 15 (ELSE exclude)",
        example="IF minimum rating is 4.0 THEN keep textbooks rated 4.0★ or higher.",
        evaluate=_eval_r06_rating_threshold,
    ),
    ProductionRule(
        rule_id="R02",
        name="Subject Category Match",
        category="preference",
        phase=2,
        priority=800,
        weight_label="+30 pts",
        if_clause="book.category ∈ student.preferred_categories",
        then_clause="score += 30 AND log exact category match",
        example="IF student picks 'Core CS & Algorithms' THEN boost CLRS & Horowitz.",
        evaluate=_eval_r02_category_match,
    ),
    ProductionRule(
        rule_id="R04",
        name="Preferred Author Match",
        category="preference",
        phase=2,
        priority=780,
        weight_label="+25 pts",
        if_clause="book.author ∈ student.preferred_authors",
        then_clause="score += 25 AND prioritize author",
        example="IF student picks 'Abraham Silberschatz' THEN boost his OS & DBMS texts.",
        evaluate=_eval_r04_author_match,
    ),
    ProductionRule(
        rule_id="R05",
        name="Branch Match",
        category="preference",
        phase=2,
        priority=760,
        weight_label="+20 pts",
        if_clause="student.branch ≠ 'Any' AND book.branch = student.branch",
        then_clause="score += 20 AND log branch match",
        example="IF student selects 'AI & ML' THEN boost BAI/BCS AI & ML books.",
        evaluate=_eval_r05_branch_match,
    ),
    ProductionRule(
        rule_id="R08",
        name="Study Topic Alignment",
        category="interest",
        phase=2,
        priority=720,
        weight_label="+8 pts / match",
        if_clause="book.tags ∪ book.description matches student.study_topics",
        then_clause="score += 8 × matched_topics (capped at +24)",
        example="IF topic is 'SQL & Normalization' THEN boost Elmasri & Silberschatz.",
        evaluate=_eval_r08_topic_match,
    ),
    ProductionRule(
        rule_id="R03",
        name="Related Subject Affinity",
        category="inference",
        phase=2,
        priority=700,
        weight_label="+12 pts",
        if_clause="book.category ∉ preferred AND book.category ∈ AFFINITY(preferred)",
        then_clause="score += 12 AND infer complementary subject",
        example="IF student studies 'AI & ML' THEN suggest 'Engineering Mathematics'.",
        evaluate=_eval_r03_related_category,
    ),
    ProductionRule(
        rule_id="R07",
        name="Top-Rated VTU Standard",
        category="quality",
        phase=2,
        priority=680,
        weight_label="+10 pts",
        if_clause="book.rating ≥ 4.5",
        then_clause="score += 10 AND tag as standard syllabus reference",
        example="IF rating ≥ 4.5 ★ THEN award +10 excellence bonus.",
        evaluate=_eval_r07_high_rating_bonus,
    ),
    ProductionRule(
        rule_id="R13",
        name="Study History Affinity",
        category="inference",
        phase=2,
        priority=650,
        weight_label="+5 to +10 pts",
        if_clause="book shares author (+10) or category (+5) with studied book",
        then_clause="score += affinity_points AND link to prior subject",
        example="IF student studied Silberschatz OS THEN boost Silberschatz DBMS.",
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
        example="IF category, author, AND min-rating fire THEN add +15 bonus.",
        evaluate=_eval_r09_triple_synergy,
    ),
    ProductionRule(
        rule_id="R10",
        name="Complete Syllabus Match",
        category="synergy",
        phase=3,
        priority=480,
        weight_label="+10 pts",
        if_clause="FIRED(R02) AND FIRED(R05) AND FIRED(R08)",
        then_clause="score += 10 (chained syllabus-cohesion bonus)",
        example="IF category, branch, AND study topic fire THEN add +10 bonus.",
        evaluate=_eval_r10_syllabus_synergy,
    ),
    ProductionRule(
        rule_id="R11",
        name="Recommended New Author",
        category="quality",
        phase=3,
        priority=440,
        weight_label="+6 pts",
        if_clause="book.rating ≥ 4.3 AND (FIRED(R02) OR FIRED(R03)) AND unread author",
        then_clause="score += 6 AND highlight new reference author",
        example="IF book is ≥4.3★ in a relevant subject by a new author THEN +6.",
        evaluate=_eval_r11_fresh_reference,
    ),
    ProductionRule(
        rule_id="R12",
        name="VTU Essential Pick",
        category="fallback",
        phase=3,
        priority=400,
        weight_label="+5 pts",
        if_clause="no category, author, or topic selected AND book.rating ≥ 4.5",
        then_clause="score += 5 (highlight essential VTU reference)",
        example="IF exploring freely THEN highlight top-rated syllabus classics.",
        evaluate=_eval_r12_essential_pick,
    ),
]


def get_rule_catalog() -> List[Dict[str, Any]]:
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
