"""
agent.py — BookWise Autonomous Rule-Based AI Book Advisor Agent.

Implements a transparent, 100% local (no external AI APIs / no ML) agentic loop:
  Perceive (NL Intent & Entity Extraction)
    -> Plan & Select Tools
    -> Act (Invoke SQLite + InferenceEngine + Working Memory Tools)
    -> Reflect & Explain (Structured books, comparisons, rule traces, follow-ups)

Every recommendation is strictly computed by BookWise's 14 IF-THEN production
rules in `rules.py` via `inference_engine.py` and `recommendation.py`.
"""

from __future__ import annotations

import json
import random
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus, urlencode

from database import get_all_books, get_metadata, get_vtu_metadata, get_vtu_resources
from inference_engine import InferenceEngine
from recommendation import generate_recommendations, normalize_preferences
from rules import get_rule_catalog

GENRE_SYNONYMS: Dict[str, str] = {
    "sci-fi": "Science Fiction",
    "scifi": "Science Fiction",
    "sci fi": "Science Fiction",
    "science fiction": "Science Fiction",
    "sf": "Science Fiction",
    "fantasy": "Fantasy",
    "magical": "Fantasy",
    "fiction": "Fiction",
    "literary": "Fiction",
    "romance": "Romance",
    "romantic": "Romance",
    "love story": "Romance",
    "love stories": "Romance",
    "rom-com": "Romance",
    "mystery": "Mystery",
    "mysteries": "Mystery",
    "detective": "Mystery",
    "whodunit": "Mystery",
    "thriller": "Thriller",
    "thrillers": "Thriller",
    "suspense": "Thriller",
    "crime": "Thriller",
    "horror": "Horror",
    "scary": "Horror",
    "spooky": "Horror",
    "ghost": "Horror",
    "biography": "Biography",
    "biographies": "Biography",
    "autobiography": "Biography",
    "memoir": "Biography",
    "memoirs": "Biography",
    "history": "History",
    "historical": "History",
    "self-help": "Self-Help",
    "self help": "Self-Help",
    "selfhelp": "Self-Help",
    "productivity": "Self-Help",
    "motivation": "Self-Help",
    "motivational": "Self-Help",
    "personal development": "Self-Help",
    "adventure": "Adventure",
    "adventures": "Adventure",
    "expedition": "Adventure",
}

INTEREST_SYNONYMS: Dict[str, List[str]] = {
    "Magic & Mythology": ["magic", "myth", "mythology", "wizard", "dragon", "epic fantasy"],
    "Space Exploration": ["space", "planet", "mars", "astronaut", "galaxy", "alien", "cosmos"],
    "Personal Growth": ["habit", "habits", "growth", "self improvement", "focus", "mindset", "wisdom"],
    "Historical Drama": ["historical drama", "ancient", "empire", "war", "colonial"],
    "Psychological Suspense": ["psychological", "mind games", "twist", "twisty", "suspenseful"],
    "Classic Literature": ["classic", "classics", "timeless", "masterpiece", "old classic"],
    "Indian Culture & Heritage": ["indian", "india", "mahabharata", "bengali", "kerala", "malnad", "desi"],
    "Epic Journeys": ["journey", "quest", "voyage", "travel", "wilderness"],
    "True Stories": ["true story", "true stories", "real life", "nonfiction", "non-fiction"],
    "Human Relationships": ["family", "friendship", "relationship", "emotional", "heartwarming"],
    "Crime & Detective": ["detective", "murder", "heist", "investigation", "sherlock", "poirot"],
    "Philosophy & Mind": ["philosophy", "philosophical", "meaning", "ethics", "deep", "thought-provoking"],
}

LANGUAGE_ALIASES: Dict[str, str] = {
    "english": "English",
    "hindi": "Hindi",
    "kannada": "Kannada",
    "spanish": "Spanish",
    "french": "French",
    "japanese": "Japanese",
    "portuguese": "Portuguese",
    "world language": "Other",
    "world languages": "Other",
    "other language": "Other",
    "other languages": "Other",
    "foreign": "Other",
}

# Common dictionary-word surnames require "by <name>" or full name
COMMON_STOP_SURNAMES = {"king", "green", "brown", "clear", "card", "lee", "roy"}

PUBLIC_DOMAIN_AUTHORS = {
    "Jane Austen",
    "Bram Stoker",
    "Mary Shelley",
    "Arthur Conan Doyle",
    "Robert Louis Stevenson",
    "Alexandre Dumas",
    "Munshi Premchand",
}

_OL_LINKS_PATH = Path(__file__).resolve().parent / "openlibrary_links.json"
try:
    _OPENLIBRARY_LINKS: Dict[str, Dict[str, str]] = json.loads(
        _OL_LINKS_PATH.read_text(encoding="utf-8")
    )
except (OSError, json.JSONDecodeError):
    _OPENLIBRARY_LINKS = {}

# Built-in city coordinates for instant offline-safe embedded OpenStreetMap inside AI Agent
CITY_COORDS: Dict[str, Tuple[str, float, float]] = {
    "bengaluru": ("Bengaluru", 12.9716, 77.5946),
    "bangalore": ("Bengaluru", 12.9716, 77.5946),
    "mysuru": ("Mysuru", 12.2958, 76.6394),
    "mysore": ("Mysuru", 12.2958, 76.6394),
    "mangaluru": ("Mangaluru", 12.9141, 74.8560),
    "mangalore": ("Mangaluru", 12.9141, 74.8560),
    "hubballi": ("Hubballi", 15.3647, 75.1240),
    "hubli": ("Hubballi", 15.3647, 75.1240),
    "dharwad": ("Dharwad", 15.4589, 75.0078),
    "belagavi": ("Belagavi", 15.8497, 74.4977),
    "belgaum": ("Belagavi", 15.8497, 74.4977),
    "shivamogga": ("Shivamogga", 13.9299, 75.5681),
    "shimoga": ("Shivamogga", 13.9299, 75.5681),
    "tumakuru": ("Tumakuru", 13.3379, 77.1173),
    "tumkur": ("Tumakuru", 13.3379, 77.1173),
    "davanagere": ("Davanagere", 14.4644, 75.9218),
    "udupi": ("Udupi", 13.3409, 74.7421),
    "manipal": ("Manipal", 13.3525, 74.7868),
    "hassan": ("Hassan", 13.0033, 76.1004),
    "mumbai": ("Mumbai", 19.0760, 72.8777),
    "delhi": ("Delhi", 28.6139, 77.2090),
    "new delhi": ("New Delhi", 28.6139, 77.2090),
    "hyderabad": ("Hyderabad", 17.3850, 78.4867),
    "chennai": ("Chennai", 13.0827, 80.2707),
    "pune": ("Pune", 18.5204, 73.8567),
    "kolkata": ("Kolkata", 22.5726, 88.3639),
    "ahmedabad": ("Ahmedabad", 23.0225, 72.5714),
    "jaipur": ("Jaipur", 26.9124, 75.7873),
    "kochi": ("Kochi", 9.9312, 76.2673),
    "coimbatore": ("Coimbatore", 11.0168, 76.9558),
    "london": ("London", 51.5074, -0.1278),
    "new york": ("New York", 40.7128, -74.0060),
}


class BookWiseAgent:
    """Rule-based conversational AI agent orchestrating BookWise's tools."""

    def __init__(self) -> None:
        self.books = get_all_books()
        self.meta = get_metadata()
        self.books_by_id = {b["id"]: b for b in self.books}
        self._author_index = self._build_author_index()
        self._title_index = sorted(
            [(b["title"].lower(), b) for b in self.books],
            key=lambda pair: -len(pair[0]),
        )

    def _build_author_index(self) -> List[Tuple[str, str]]:
        surname_counts: Dict[str, int] = {}
        for author in self.meta["authors"]:
            parts = [p.strip(".").lower() for p in author.split() if p.strip(".")]
            if parts:
                surname_counts[parts[-1]] = surname_counts.get(parts[-1], 0) + 1

        pairs: List[Tuple[str, str]] = []
        for author in self.meta["authors"]:
            pairs.append((author.lower(), author))
            parts = [p.strip(".").lower() for p in author.split() if p.strip(".")]
            if parts and len(parts[-1]) >= 4 and surname_counts.get(parts[-1], 0) == 1:
                pairs.append((parts[-1], author))
        pairs.sort(key=lambda x: -len(x[0]))
        return pairs

    # ------------------------------------------------------------------
    # Perception: Intent & Grounded Entity Extraction
    # ------------------------------------------------------------------

    def _extract_entities(self, text: str, last_book_ids: List[int]) -> Dict[str, Any]:
        low = text.lower().strip()

        genres: List[str] = []
        excluded_genres: List[str] = []
        for kw, canonical in sorted(GENRE_SYNONYMS.items(), key=lambda x: -len(x[0])):
            m = re.search(rf"(?<![a-z]){re.escape(kw)}(?![a-z])", low)
            if not m:
                continue
            prefix = low[max(0, m.start() - 14) : m.start()]
            if re.search(r"\b(not|no|without|except|skip|exclude|avoid)\s+$", prefix):
                if canonical not in excluded_genres:
                    excluded_genres.append(canonical)
            elif canonical not in genres and canonical not in excluded_genres:
                genres.append(canonical)

        authors: List[str] = []
        for alias, canonical in self._author_index:
            if alias in COMMON_STOP_SURNAMES and f"by {alias}" not in low and not any(
                a.lower() in low for a in self.meta["authors"] if a.lower().split()[-1] == alias
            ):
                continue
            if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", low):
                if canonical not in authors:
                    authors.append(canonical)

        matched_books: List[Dict[str, Any]] = []
        used_text = low
        for title_low, book in self._title_index:
            if title_low in used_text and len(title_low) >= 4:
                if re.search(rf"(?<![a-z]){re.escape(title_low)}(?![a-z])", used_text):
                    matched_books.append(book)
                    used_text = used_text.replace(title_low, " " * len(title_low))

        # Guard for short title "It" when explicitly referenced
        if re.search(
            r'["\']it["\']|\bstephen king\'s it\b|\bbook it\b|\bwhy it\??$|\bcompare it\b',
            text,
            re.IGNORECASE,
        ):
            it_book = next((b for b in self.books if b["title"] == "It"), None)
            if it_book and it_book not in matched_books:
                matched_books.append(it_book)

        ordinals = {
            "#1": 0, "1st": 0, "first": 0, "top one": 0, "top book": 0, "number 1": 0,
            "#2": 1, "2nd": 1, "second": 1, "number 2": 1,
            "#3": 2, "3rd": 2, "third": 2, "number 3": 2,
        }
        for phrase, idx in ordinals.items():
            if phrase in low and idx < len(last_book_ids):
                ref = self.books_by_id.get(last_book_ids[idx])
                if ref and ref not in matched_books:
                    matched_books.append(ref)

        languages_found: List[str] = []
        for alias, canonical in sorted(LANGUAGE_ALIASES.items(), key=lambda x: -len(x[0])):
            if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", low):
                if canonical not in languages_found:
                    languages_found.append(canonical)
        language: Optional[str] = languages_found[0] if len(languages_found) == 1 else None

        min_rating: Optional[float] = None
        rating_match = re.search(
            r"(?:rating|rated|above|over|at least|minimum|min|>=?|≥)?\s*([34](?:\.\d)?|5(?:\.0)?)\s*(?:\+|stars?|★|or higher|and above|plus)?",
            low,
        )
        if rating_match and re.search(
            r"rating|rated|above|over|at least|minimum|min|>=?|≥|stars?|★|\+|higher", low
        ):
            try:
                val = float(rating_match.group(1))
                if 1.0 <= val <= 5.0:
                    min_rating = val
            except ValueError:
                pass
        elif re.search(r"highly rated|top rated|best rated|acclaimed|highest rated|best books", low):
            min_rating = 4.5

        max_pages: Optional[int] = None
        pages_m = re.search(r"(?:under|below|less than|max|<=?)\s*(\d{2,4})\s*pages?", low)
        if pages_m:
            max_pages = int(pages_m.group(1))
        elif re.search(r"\b(short book|short books|quick read|quick reads)\b", low):
            max_pages = 250

        interests: List[str] = []
        for interest, kws in INTEREST_SYNONYMS.items():
            if any(re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", low) for k in kws):
                interests.append(interest)

        return {
            "genres": genres,
            "excluded_genres": excluded_genres,
            "authors": authors,
            "matched_books": matched_books,
            "language": language,
            "languages_found": languages_found,
            "min_rating": min_rating,
            "max_pages": max_pages,
            "interests": interests,
        }

    def _detect_intent(self, text: str, entities: Dict[str, Any]) -> str:
        low = text.lower().strip()

        if re.search(r"\bclear chat\b", low):
            return "clear_chat"

        if (
            re.search(r"\b(reset|clear|start over|forget|wipe)\b", low)
            and re.search(r"pref|filter|history|memory|all|profile|rules|it", low)
        ) or low in {"reset", "start over"}:
            return "reset"

        if re.search(r"\b(hi|hello|hey|good morning|good evening|namaste|help|what can you do)\b", low) and not (
            entities["genres"]
            or entities["authors"]
            or entities["matched_books"]
            or entities["languages_found"]
        ):
            return "greeting"

        if re.search(r"\b(compare|vs\.?|versus|difference between|better between)\b", low) and len(
            entities["matched_books"]
        ) >= 2:
            return "compare"

        if (
            re.search(r"\b(vtu|lab manual|lab manuals|question paper|question papers|solved paper|subject code|upload notes)\b", low)
            or re.search(r"\b(bcs|bai|bec|bee|bme|bcv|bmats)\d{3}[a-z]?\b", low)
            or (re.search(r"\bsem(?:ester)?\s*[1-8]\b", low) and re.search(r"\b(note|notes|pdf|manual|paper|cse|ise|ece|aiml)\b", low))
        ):
            return "vtu"

        if re.search(
            r"\b(where to (buy|get|find|borrow|read)|where is|where can i|available|location|locations|bookstore|bookstores|library|libraries|buy|maps?)\b",
            low,
        ):
            return "where_available"

        if re.search(r"\b(why|explain|trace|reason|score breakdown)\b", low):
            return "explain"

        if (
            re.search(
                r"\b(already read|have read|i read|read already|finished|exclude|skip|mark .* read|seen)\b",
                low,
            )
            and entities["matched_books"]
        ):
            return "exclude_read"

        if re.search(r"\b(surprise|random|pick one|pick a book|dealer'?s choice|anything)\b", low):
            return "random"

        if re.search(
            r"\b(how many|stats|statistics|catalog|database|count|available genres|available languages|what genres|what languages|list genres)\b",
            low,
        ):
            return "stats"

        if re.search(
            r"\b(what rules|list rules|if-then|if then|how do you work|how does it work|inference engine|production rules|show rules)\b",
            low,
        ) and not (entities["genres"] or entities["authors"] or entities["matched_books"]):
            return "rules_help"

        if re.search(r"\b(like|similar to)\b", low) and entities["matched_books"]:
            return "similar_to"

        if (
            entities["genres"]
            or entities["excluded_genres"]
            or entities["authors"]
            or entities["languages_found"]
            or entities["min_rating"] is not None
            or entities["max_pages"] is not None
            or entities["interests"]
            or re.search(
                r"\b(recommend|suggest|find|show|give me|want|looking for|book|books|read|only|instead)\b",
                low,
            )
        ):
            return "recommend"

        if entities["matched_books"]:
            return "explain"

        return "fallback"

    # ------------------------------------------------------------------
    # Tool Layer
    # ------------------------------------------------------------------

    def _tool_run_inference(
        self,
        prefs: Dict[str, Any],
        *,
        pool: Optional[List[Dict[str, Any]]] = None,
        limit: int = 4,
    ) -> Dict[str, Any]:
        return generate_recommendations(
            books=pool if pool is not None else self.books,
            raw_preferences=prefs,
            sort_by="score",
            limit=limit,
        )

    def _tool_explain_book(self, book: Dict[str, Any], prefs: Dict[str, Any]) -> Dict[str, Any]:
        engine = InferenceEngine()
        wm = engine._build_working_memory(prefs, self.books)
        wm["fired_rule_ids"] = set()
        fired_rules: List[Dict[str, Any]] = []
        total_score = 0
        excluded = False
        exclusion_reason = None

        for rule in engine.rules:
            result = rule.evaluate(book, prefs, wm)
            if result is None:
                continue
            wm["fired_rule_ids"].add(rule.rule_id)
            total_score += result.score_delta
            if result.excluded:
                excluded = True
                exclusion_reason = result.exclusion_reason or result.rule_name
            fired_rules.append(
                {
                    "rule_id": rule.rule_id,
                    "name": rule.name,
                    "score_delta": result.score_delta,
                    "explanation": result.explanation,
                    "excluded": result.excluded,
                }
            )
            if excluded:
                break

        return {
            "book": book,
            "total_score": total_score,
            "excluded": excluded,
            "exclusion_reason": exclusion_reason,
            "fired_rules": fired_rules,
        }

    @staticmethod
    def _tool_find_locations(book: Dict[str, Any], city: str = "") -> List[Dict[str, str]]:
        """Build online store, library, and Google Maps availability links for the AI Agent."""
        ol_info = _OPENLIBRARY_LINKS.get(str(book["id"]), {})
        ol_key = (ol_info.get("ol_key") or "").strip()
        ol_access = (ol_info.get("ol_access") or "").strip()
        is_pd = book["author"] in PUBLIC_DOMAIN_AUTHORS

        if ol_key.startswith("/works/"):
            ol_url = f"https://openlibrary.org{ol_key}"
        else:
            title_clean = book["title"].split(":")[0].strip()
            author_last = book["author"].split("&")[0].strip().split()[-1]
            ol_url = f"https://openlibrary.org/search?title={quote_plus(title_clean)}&author={quote_plus(author_last)}"

        ol_label = (
            "Read Free on Open Library"
            if (ol_access == "public" or is_pd)
            else "Borrow on Open Library"
            if ol_access == "borrowable"
            else "Open Library Editions"
        )
        google_q = quote_plus(f"{book['title']} {book['author']}")
        loc_phrase = f"in {city}" if city else "near me"

        locations: List[Dict[str, str]] = []
        if is_pd:
            locations.append(
                {
                    "category": "Free Public Domain",
                    "label": "Project Gutenberg (Free Text)",
                    "url": f"https://www.gutenberg.org/ebooks/search/?query={quote_plus(book['title'])}",
                }
            )
        locations.extend(
            [
                {"category": "Online Library", "label": ol_label, "url": ol_url},
                {
                    "category": "Digital Preview",
                    "label": "Google Books Preview",
                    "url": f"https://books.google.com/books?q={google_q}",
                },
                {
                    "category": "Buy Print / Kindle",
                    "label": "Amazon India",
                    "url": f"https://www.amazon.in/s?k={google_q}",
                },
                {
                    "category": "Buy Print Copy",
                    "label": "Flipkart",
                    "url": f"https://www.flipkart.com/search?q={google_q}",
                },
                {
                    "category": "Library Holdings",
                    "label": "WorldCat Libraries",
                    "url": f"https://www.worldcat.org/search?q={google_q}",
                },
                {
                    "category": "In-Agent Map",
                    "label": f"Show Bookstores {loc_phrase}",
                    "map_query": f"bookstore {loc_phrase}",
                    "map_mode": "Bookstores",
                },
                {
                    "category": "In-Agent Map",
                    "label": f"Show Libraries {loc_phrase}",
                    "map_query": f"public library {loc_phrase}",
                    "map_mode": "Libraries",
                },
            ]
        )
        return locations

    @staticmethod
    def _build_map_data(city: str = "", mode: str = "bookstore") -> Dict[str, Any]:
        """Build an embedded Google Maps payload rendered strictly inside the AI Agent."""
        key = (city or "").strip().lower()
        display_city, lat, lon = CITY_COORDS.get(key, ("Bengaluru", 12.9716, 77.5946))
        if city and key not in CITY_COORDS:
            display_city = city.title()

        place_word = "public library" if "librar" in mode.lower() else "bookstore"
        bookstore_q = f"bookstore in {display_city}"
        library_q = f"public library in {display_city}"
        active_q = f"{place_word} in {display_city}"

        return {
            "city": display_city,
            "lat": lat,
            "lon": lon,
            "mode": "library" if place_word == "public library" else "bookstore",
            "embed_url": f"https://maps.google.com/maps?q={quote_plus(active_q)}&t=&z=13&ie=UTF8&iwloc=&output=embed",
            "bookstore_embed_url": f"https://maps.google.com/maps?q={quote_plus(bookstore_q)}&t=&z=13&ie=UTF8&iwloc=&output=embed",
            "library_embed_url": f"https://maps.google.com/maps?q={quote_plus(library_q)}&t=&z=13&ie=UTF8&iwloc=&output=embed",
        }

    def _tool_compare_books(
        self, book_a: Dict[str, Any], book_b: Dict[str, Any], prefs: Dict[str, Any]
    ) -> Dict[str, Any]:
        trace_a = self._tool_explain_book(book_a, prefs)
        trace_b = self._tool_explain_book(book_b, prefs)
        tags_a = {t.strip() for t in (book_a.get("tags") or "").split(",") if t.strip()}
        tags_b = {t.strip() for t in (book_b.get("tags") or "").split(",") if t.strip()}
        return {
            "a": {**book_a, "score": trace_a["total_score"], "fired_count": len(trace_a["fired_rules"])},
            "b": {**book_b, "score": trace_b["total_score"], "fired_count": len(trace_b["fired_rules"])},
            "shared_themes": sorted(tags_a & tags_b),
            "winner": (
                book_a["title"]
                if (trace_a["total_score"], book_a["rating"]) > (trace_b["total_score"], book_b["rating"])
                else book_b["title"]
                if (trace_b["total_score"], book_b["rating"]) > (trace_a["total_score"], book_a["rating"])
                else "Tie"
            ),
        }

    @staticmethod
    def _compact_book(b: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": b["id"],
            "title": b["title"],
            "author": b["author"],
            "genre": b["genre"],
            "language": b["language"],
            "rating": float(b["rating"]),
            "year": b.get("year"),
            "pages": b.get("pages"),
            "cover_image": b["cover_image"],
            "score": b.get("score"),
            "match_pct": b.get("match_pct"),
            "match_tier": b.get("match_tier"),
            "why_summary": b.get("why_summary") or b.get("description", "")[:120],
            "fired_rule_ids": b.get("fired_rule_ids", []),
        }

    # ------------------------------------------------------------------
    # Main Agent Turn Execution
    # ------------------------------------------------------------------

    def handle_message(
        self,
        message: str,
        current_prefs: Dict[str, Any],
        last_book_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        text = (message or "").strip()
        prefs = normalize_preferences(current_prefs)
        last_ids = [int(x) for x in (last_book_ids or []) if str(x).isdigit()]
        tools_called: List[str] = []
        memory_updated = False

        if not text:
            return self._build_reply(
                reply="Tell me a genre, author, language, rating, or book you've read—and I'll run BookWise's IF-THEN production rules for you.",
                intent="greeting",
                entities={},
                tools_called=[],
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                quick_actions=[
                    "English fantasy above 4.0",
                    "Hindi or Kannada classics",
                    "Surprise me with a book",
                ],
            )

        entities = self._extract_entities(text, last_ids)
        intent = self._detect_intent(text, entities)

        if intent == "clear_chat":
            return self._build_reply(
                reply="Click the **↺** button at the top right of this drawer to clear our chat history while keeping your saved reading preferences.",
                intent=intent,
                entities=entities,
                tools_called=["tool_ui_hint(clear_chat)"],
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                quick_actions=["Reset preferences", "English fantasy above 4.0", "Surprise me"],
            )

        if intent == "reset":
            tools_called.append("tool_update_memory(reset=True)")
            return self._build_reply(
                reply="I've cleared your active reading preferences and exclusions from working memory. Start fresh anytime—what kind of book are you in the mood for?",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=normalize_preferences({}),
                memory_updated=True,
                last_book_ids=[],
                quick_actions=[
                    "Recommend sci-fi by Andy Weir",
                    "Hindi or Kannada classics",
                    "How many books are in BookWise?",
                ],
            )

        if intent == "greeting":
            return self._build_reply(
                reply=(
                    "Hello! I'm the **BookWise AI Agent**—powered 100% locally by IF-THEN production rules and SQLite "
                    f"({self.meta['total_books']} books across {len(self.meta['genres'])} genres & {len(self.meta['languages'])} languages). "
                    "Ask me to recommend books, exclude read titles, explain rule scores, compare two books, or pick something random!"
                ),
                intent=intent,
                entities=entities,
                tools_called=["tool_read_working_memory()"],
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                quick_actions=[
                    "Fantasy by Tolkien rated 4.0+",
                    "Hindi or Kannada classics",
                    "Compare Dune and Project Hail Mary",
                    "Show me the production rules",
                ],
            )

        if intent == "stats":
            tools_called.append("tool_catalog_stats()")
            top_genres = ", ".join(
                f"{g} ({self.meta['genre_counts'][g]})" for g in self.meta["genres"][:6]
            )
            langs = ", ".join(
                f"{l} ({self.meta['language_counts'][l]})" for l in self.meta["languages"]
            )
            return self._build_reply(
                reply=(
                    f"BookWise holds **{self.meta['total_books']}** curated books across {len(self.meta['genres'])} genres "
                    f"and {len(self.meta['authors'])} authors (avg {self.meta['avg_rating']}★). "
                    f"Top genres: {top_genres}. Languages: {langs}."
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                cta={"label": "Explore Full Catalog", "href": "/recommendations"},
                quick_actions=["Show Hindi books", "Show Kannada books", "Recommend top self-help books"],
            )

        if intent == "rules_help":
            tools_called.append("tool_rule_catalog()")
            catalog = get_rule_catalog()
            summary = " · ".join(f"{r['rule_id']} ({r['name']})" for r in catalog[:6])
            return self._build_reply(
                reply=(
                    f"My reasoning runs on **{len(catalog)}** deterministic IF-THEN production rules across 3 phases: "
                    "Phase 1 gates (exclusions), Phase 2 preference/quality/affinity matching, and Phase 3 chained synergy rules. "
                    f"Key rules: {summary}, plus synergy rules R09 & R10."
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                cta={"label": "Open Rule Base & Simulator", "href": "/how-it-works#simulator"},
                quick_actions=["Fantasy by Tolkien above 4.0", "Why #1?", "How many books are in BookWise?"],
            )

        if intent == "random":
            tools_called.append("tool_random_discovery()")
            read_set = set(prefs["read_books"])
            pool = [b for b in self.books if b["id"] not in read_set]
            if entities["genres"]:
                f = [b for b in pool if b["genre"] in entities["genres"]]
                if f:
                    pool = f
            if entities["language"]:
                f = (
                    [b for b in pool if b["language"] not in {"English", "Hindi", "Kannada"}]
                    if entities["language"] == "Other"
                    else [b for b in pool if b["language"] == entities["language"]]
                )
                if f:
                    pool = f
            pick = random.choice(pool or self.books)
            return self._build_reply(
                reply=f"How about **{pick['title']}** by {pick['author']}? It's a {pick['rating']:.1f}★ {pick['language']} {pick['genre']} title.",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=[pick["id"]],
                books=[self._compact_book(pick)],
                quick_actions=[
                    f"More books like {pick['title']}",
                    f"Why {pick['title']}?",
                    "Surprise me again",
                ],
            )

        if intent == "compare":
            book_a, book_b = entities["matched_books"][0], entities["matched_books"][1]
            tools_called.append(f"tool_compare_books('{book_a['title']}', '{book_b['title']}')")
            comp = self._tool_compare_books(book_a, book_b, prefs)
            shared_txt = f" Both share themes of {', '.join(comp['shared_themes'])}." if comp["shared_themes"] else ""
            verdict = "They're currently tied!" if comp["winner"] == "Tie" else f"Based on your active rules, **{comp['winner']}** edges ahead."
            return self._build_reply(
                reply=f"Here's a side-by-side rule comparison of {book_a['title']} and {book_b['title']}.{shared_txt} {verdict}",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=[book_a["id"], book_b["id"]],
                comparison=comp,
                quick_actions=[f"I've read {book_a['title']}", f"Books like {book_b['title']}", "Reset preferences"],
            )

        if intent == "vtu":
            low = text.lower()
            vtu_meta = get_vtu_metadata()
            branch = ""
            for k, val in {
                "cse": "CSE", "ise": "ISE", "ai & ml": "AI & ML", "ai/ml": "AI & ML",
                "aiml": "AI & ML", "ece": "ECE", "eee": "EEE", "me": "ME", "civil": "CIVIL",
            }.items():
                if re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", low):
                    branch = val
                    break
            sem_m = re.search(r"\bsem(?:ester)?\s*([1-8])\b", low)
            sem = int(sem_m.group(1)) if sem_m else None
            rtype = ""
            if "textbook" in low:
                rtype = "Textbook"
            elif "lab" in low:
                rtype = "Lab Manual"
            elif "question paper" in low:
                rtype = "Question Paper"
            elif "solved" in low:
                rtype = "Solved Answers"
            elif "note" in low:
                rtype = "Notes"
            code_m = re.search(r"\b((?:bcs|bai|bec|bee|bme|bcv|bmats)\d{3}[a-z]?)\b", low)
            q_term = code_m.group(1).upper() if code_m else ""
            if not q_term:
                for alias, code in {
                    "ada": "BCS401", "dbms": "BCS403", "os": "BCS303", "cn": "BCS502",
                    "dsa": "BCS304", "se": "BCS501", "toc": "BCS503", "dsp": "BEC502",
                    "maths": "BMATS101", "python": "BAI402",
                }.items():
                    if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", low):
                        q_term = code
                        break
            items = get_vtu_resources(q=q_term, branch=branch or "All", semester=sem, resource_type=rtype or "All")
            if not items and q_term:
                items = get_vtu_resources(q=q_term)
            tools_called.append(f"tool_query_vtu(branch={branch or 'All'}, sem={sem or 'All'}, q={q_term or '-'})")
            params = {}
            if branch: params["branch"] = branch
            if sem: params["semester"] = sem
            if rtype: params["type"] = rtype
            if q_term: params["q"] = q_term
            vtu_items = [
                {
                    "id": it["id"], "title": it["title"], "subject_code": it["subject_code"],
                    "branch": it["branch"], "semester": it["semester"], "resource_type": it["resource_type"],
                    "file_ext": it["file_ext"].upper(), "file_size_kb": it["file_size_kb"],
                    "download_url": f"/vtu/download/{it['id']}?download=1",
                    "preview_url": f"/vtu/download/{it['id']}",
                }
                for it in items[:5]
            ]
            return self._build_reply(
                reply=f"Found **{len(items)}** resource(s) in the **VTU Resource Hub** ({vtu_meta['total_resources']} total). Preview, download, or upload more PDF/DOCX/PPTX notes at `/vtu`!",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                vtu_items=vtu_items,
                cta={"label": "Open VTU Resource Hub", "href": "/vtu" + (f"?{urlencode(params)}" if params else "")},
                quick_actions=["CSE sem 4 VTU notes", "Find BCS401 notes", "English fantasy above 4.0"],
            )

        if intent == "where_available":
            target = (
                entities["matched_books"][0]
                if entities["matched_books"]
                else (self.books_by_id.get(last_ids[0]) if last_ids else None)
            )

            # Detect known city name anywhere in text, or "in <City>"
            city = ""
            low_text = text.lower()
            for ck, (display, _, _) in sorted(CITY_COORDS.items(), key=lambda x: -len(x[0])):
                if re.search(rf"(?<![a-z]){re.escape(ck)}(?![a-z])", low_text):
                    city = display
                    break
            if not city:
                city_m = re.search(
                    r"\bin\s+([A-Za-z][A-Za-z\s]{2,28}?)(?:\s+(?:for|to|near)\b|[?.!,]|$)",
                    text,
                    re.IGNORECASE,
                )
                cand = city_m.group(1).strip() if city_m else ""
                if cand.lower() not in {"english", "hindi", "kannada", "spanish", "french", "japanese", "portuguese", "bookwise", "print", "agent", "the"}:
                    city = cand

            init_mode = "library" if re.search(r"\blibrar(y|ies)\b", low_text) else "bookstore"
            map_data = self._build_map_data(city, mode=init_mode)

            if not target:
                tools_called.append(f"tool_open_agent_map(city='{map_data['city']}')")
                return self._build_reply(
                    reply=(
                        f"Here's the interactive **in-agent map** centered on **{map_data['city']}**. "
                        "Tap **Use My Location** to center on your real GPS position, or ask `'Where is The Hobbit available?'` to also list store & library links!"
                    ),
                    intent=intent,
                    entities=entities,
                    tools_called=tools_called,
                    prefs=prefs,
                    memory_updated=False,
                    last_book_ids=last_ids,
                    map_data=map_data,
                    quick_actions=[
                        "Where is The Hobbit available?",
                        "Bookstores in Mysuru",
                        "Libraries in Mumbai",
                    ],
                )

            locations = self._tool_find_locations(target, city=city)
            tools_called.append(f"tool_find_locations('{target['title']}', city='{map_data['city']}')")
            tools_called.append(f"tool_open_agent_map(city='{map_data['city']}')")
            return self._build_reply(
                reply=(
                    f"Here's the **in-agent map** ({map_data['city']}) and all verified locations where "
                    f"**{target['title']}** by {target['author']} is available:"
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=[target["id"]],
                books=[self._compact_book(target)],
                locations=locations,
                map_data=map_data,
                quick_actions=[
                    f"Map of {target['title']} in Mysuru",
                    f"Why {target['title']}?",
                    f"Books like {target['title']}",
                ],
            )

        if intent == "explain":
            target = (
                entities["matched_books"][0]
                if entities["matched_books"]
                else (self.books_by_id.get(last_ids[0]) if last_ids else None)
            )
            if not target:
                return self._build_reply(
                    reply="Tell me which book title you want explained—for example, `'Why The Hobbit?'`—and I'll show every rule that fires.",
                    intent=intent,
                    entities=entities,
                    tools_called=[],
                    prefs=prefs,
                    memory_updated=False,
                    last_book_ids=last_ids,
                    quick_actions=["Why The Hobbit?", "Why Dune?", "Fantasy above 4.0"],
                )
            tools_called.append(f"tool_explain_book('{target['title']}')")
            trace = self._tool_explain_book(target, prefs)
            msg = (
                f"**{target['title']}** is currently **excluded** by rule logic: {trace['exclusion_reason']}."
                if trace["excluded"]
                else f"**{target['title']}** scores **{trace['total_score']} pts** under your active profile, triggering {len(trace['fired_rules'])} production rule(s):"
            )
            return self._build_reply(
                reply=msg,
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=[target["id"]],
                books=[self._compact_book({**target, "score": trace["total_score"]})],
                rule_trace=trace["fired_rules"],
                cta={"label": "Open Live Rule Simulator", "href": "/how-it-works#simulator"},
                quick_actions=[f"Books like {target['title']}", f"I've read {target['title']}", "Show all recommendations"],
            )

        if intent == "exclude_read":
            added = []
            read_set = set(prefs["read_books"])
            for b in entities["matched_books"]:
                if b["id"] not in read_set:
                    read_set.add(b["id"])
                    added.append(b["title"])
                    if not prefs["genres"]:
                        prefs["genres"] = [b["genre"]]
            prefs["read_books"] = sorted(read_set)
            memory_updated = True
            tools_called.extend(["tool_update_memory(read_books)", "tool_run_inference(limit=4)"])
            top = self._tool_run_inference(prefs, limit=4)["recommendations"]
            excluded_txt = ", ".join(added) if added else ", ".join(b["title"] for b in entities["matched_books"])
            return self._build_reply(
                reply=(
                    f"Got it—I've marked **{excluded_txt}** as already read (Rule R01 will exclude it) "
                    "and used Rule R13 to boost similar authors and genres. Here are your refreshed top picks:"
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=True,
                last_book_ids=[b["id"] for b in top],
                books=[self._compact_book(b) for b in top],
                cta={"label": "View All Ranked Results", "href": "/recommendations"},
                quick_actions=["Why #1?", "Only rated 4.5+", "Reset preferences"],
            )

        if intent == "similar_to":
            anchor = entities["matched_books"][0]
            anchor_tags = [t.strip() for t in (anchor.get("tags") or "").split(",") if t.strip()]
            prefs = {
                **prefs,
                "genres": [anchor["genre"]],
                "authors": [],
                "language": "Any",
                "min_rating": 0.0,
                "interests": anchor_tags[:2],
                "read_books": sorted(set(prefs["read_books"]) | {anchor["id"]}),
                "strict_language": False,
            }
            memory_updated = True
            tools_called.extend([f"tool_update_memory(anchor='{anchor['title']}')", "tool_run_inference(limit=4)"])
            top = self._tool_run_inference(prefs, limit=4)["recommendations"]
            return self._build_reply(
                reply=(
                    f"Using **{anchor['title']}** ({anchor['genre']}) as an anchor—and excluding it via Rule R01—here are "
                    "the closest rule-matched recommendations (Rule R13 boosts same author/genre):"
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=True,
                last_book_ids=[b["id"] for b in top],
                books=[self._compact_book(b) for b in top],
                cta={"label": "View All Similar Books", "href": "/recommendations"},
                quick_actions=[
                    "Why #1?",
                    f"Compare {anchor['title']} and {top[0]['title']}" if top else "Surprise me",
                    "Only English",
                ],
            )

        if intent == "recommend":
            low = text.lower()
            is_refinement = bool(
                re.search(r"\b(only|also|add|narrow|filter|instead|switch to|change to|keep|higher)\b", low)
            )
            has_new_criteria = bool(
                entities["genres"]
                or entities["authors"]
                or entities["languages_found"]
                or entities["interests"]
            )
            # Clear stale taste slots on fresh standalone queries (preserving read_books!)
            if has_new_criteria and not is_refinement:
                prefs = {**normalize_preferences({}), "read_books": prefs["read_books"]}
                memory_updated = True

            if entities["genres"]:
                prefs["genres"] = (
                    sorted(set(prefs["genres"]) | set(entities["genres"]))
                    if is_refinement and ("also" in low or "add" in low)
                    else entities["genres"]
                )
                memory_updated = True
            if entities["authors"]:
                prefs["authors"] = (
                    sorted(set(prefs["authors"]) | set(entities["authors"]))
                    if is_refinement and ("also" in low or "add" in low)
                    else entities["authors"]
                )
                memory_updated = True
            if entities["language"]:
                prefs["language"] = entities["language"]
                prefs["strict_language"] = True
                memory_updated = True
            if entities["min_rating"] is not None:
                prefs["min_rating"] = entities["min_rating"]
                memory_updated = True
            if entities["interests"]:
                prefs["interests"] = (
                    sorted(set(prefs["interests"]) | set(entities["interests"]))
                    if is_refinement
                    else entities["interests"]
                )
                memory_updated = True

            pool = list(self.books)
            if entities["excluded_genres"]:
                pool = [b for b in pool if b["genre"] not in entities["excluded_genres"]]
                tools_called.append(f"tool_exclude_genres({', '.join(entities['excluded_genres'])})")
            if entities["max_pages"] is not None:
                pool = [b for b in pool if (b.get("pages") or 9999) <= entities["max_pages"]]
                tools_called.append(f"tool_filter_pages(<={entities['max_pages']})")

            dual_langs = entities["languages_found"]
            if len(dual_langs) > 1:
                prefs["language"] = "Any"
                prefs["strict_language"] = False
                memory_updated = True
                tools_called.append(f"tool_query_languages({', '.join(sorted(dual_langs))})")
                pool = [b for b in pool if b["language"] in set(dual_langs)]
            else:
                tools_called.append("tool_update_memory()" if memory_updated else "tool_read_working_memory()")

            tools_called.append("tool_run_inference(limit=4)")
            output = self._tool_run_inference(prefs, pool=pool, limit=4)
            top = output["recommendations"]
            stats = output["engine_stats"]

            relaxed_note = ""
            if not top and prefs["strict_language"] and prefs["language"] != "Any":
                tools_called.append("tool_relax_constraint(strict_language=False)")
                prefs["strict_language"] = False
                output = self._tool_run_inference(prefs, pool=pool, limit=4)
                top = output["recommendations"]
                stats = output["engine_stats"]
                relaxed_note = " (I relaxed the strict language gate so you still get strong matches!)"

            if not top:
                return self._build_reply(
                    reply="Strict rule constraints filtered out every matching book. Try lowering the minimum rating or say `'reset preferences'` to widen results.",
                    intent=intent,
                    entities=entities,
                    tools_called=tools_called,
                    prefs=prefs,
                    memory_updated=memory_updated,
                    last_book_ids=[],
                    quick_actions=["Reset preferences", "Surprise me with a book", "Mystery rated 3.5+"],
                )

            criteria = []
            if prefs["genres"]:
                criteria.append(", ".join(prefs["genres"]))
            if entities["excluded_genres"]:
                criteria.append(f"excluding {', '.join(entities['excluded_genres'])}")
            if prefs["authors"]:
                criteria.append(f"by {', '.join(prefs['authors'])}")
            if len(dual_langs) > 1:
                criteria.append(f"in {' or '.join(sorted(dual_langs))}")
            elif prefs["language"] != "Any":
                criteria.append(f"in {prefs['language']}")
            if prefs["min_rating"] > 0:
                criteria.append(f"rated ≥ {prefs['min_rating']:.1f}★")
            if entities["max_pages"] is not None:
                criteria.append(f"under {entities['max_pages']} pages")
            crit_text = " ".join(criteria) if criteria else "across the full catalog"

            return self._build_reply(
                reply=(
                    f"I evaluated **{stats['total_scanned']}** books ({stats['total_rule_firings']} rule firings) "
                    f"{crit_text}{relaxed_note}. Here are your top {len(top)} recommendations:"
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=memory_updated,
                last_book_ids=[b["id"] for b in top],
                books=[self._compact_book(b) for b in top],
                cta={"label": f"Open All {stats['total_accepted']} Results", "href": "/recommendations"},
                quick_actions=[
                    "Why #1?",
                    f"I've read {top[0]['title']}",
                    "Only rated 4.5+" if prefs["min_rating"] < 4.5 else "Reset preferences",
                ],
            )

        return self._build_reply(
            reply=(
                "I work best with BookWise's rule-based catalog queries! Try asking for a genre, author, language, rating, "
                "excluding a book you've read, comparing two titles, or asking `'Why The Hobbit?'`."
            ),
            intent=intent,
            entities=entities,
            tools_called=["tool_intent_fallback()"],
            prefs=prefs,
            memory_updated=False,
            last_book_ids=last_ids,
            quick_actions=[
                "English fantasy above 4.0",
                "Hindi or Kannada classics",
                "Compare Dune and Project Hail Mary",
                "Surprise me with a book",
            ],
        )

    @staticmethod
    def _build_reply(
        *,
        reply: str,
        intent: str,
        entities: Dict[str, Any],
        tools_called: List[str],
        prefs: Dict[str, Any],
        memory_updated: bool,
        last_book_ids: List[int],
        books: Optional[List[Dict[str, Any]]] = None,
        vtu_items: Optional[List[Dict[str, Any]]] = None,
        locations: Optional[List[Dict[str, str]]] = None,
        map_data: Optional[Dict[str, Any]] = None,
        comparison: Optional[Dict[str, Any]] = None,
        rule_trace: Optional[List[Dict[str, Any]]] = None,
        cta: Optional[Dict[str, str]] = None,
        quick_actions: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        extracted: List[str] = []
        if entities.get("genres"):
            extracted.append(f"genres={entities['genres']}")
        if entities.get("excluded_genres"):
            extracted.append(f"excluded_genres={entities['excluded_genres']}")
        if entities.get("authors"):
            extracted.append(f"authors={entities['authors']}")
        if entities.get("languages_found"):
            extracted.append(f"languages={entities['languages_found']}")
        if entities.get("min_rating") is not None:
            extracted.append(f"min_rating={entities['min_rating']}")
        if entities.get("max_pages") is not None:
            extracted.append(f"max_pages={entities['max_pages']}")
        if entities.get("interests"):
            extracted.append(f"interests={entities['interests']}")
        if entities.get("matched_books"):
            extracted.append(f"books={[b['title'] for b in entities['matched_books']]}")

        return {
            "reply": reply,
            "books": books or [],
            "vtu_items": vtu_items or [],
            "locations": locations or [],
            "map_data": map_data,
            "comparison": comparison,
            "rule_trace": rule_trace,
            "cta": cta,
            "quick_actions": quick_actions or [],
            "preferences": prefs,
            "last_book_ids": last_book_ids,
            "agent_trace": {
                "intent": intent,
                "extracted_facts": extracted,
                "tools_called": tools_called,
                "memory_updated": memory_updated,
            },
        }
