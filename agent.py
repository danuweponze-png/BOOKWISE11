"""
agent.py — BookWise VTU Rule-Based AI Study Advisor Agent.

100% local, zero external APIs, zero ML — strictly grounded in:
- BookWise VTU's 36 standard engineering textbooks (`books` table)
- BookWise VTU's uploadable/downloadable notes vault (`vtu_resources` table)
- BookWise's 14 IF-THEN production rules (`rules.py` + `inference_engine.py`)
- All 8 official Visvesvaraya Technological University portals (`vtu.ac.in`)
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode

from database import get_all_books, get_metadata, get_vtu_metadata, get_vtu_resources
from inference_engine import InferenceEngine
from recommendation import generate_recommendations, normalize_preferences
from rules import get_rule_catalog

CATEGORY_SYNONYMS: Dict[str, str] = {
    "algorithms": "Core CS & Algorithms",
    "algorithm": "Core CS & Algorithms",
    "ada": "Core CS & Algorithms",
    "dsa": "Core CS & Algorithms",
    "data structures": "Core CS & Algorithms",
    "toc": "Core CS & Algorithms",
    "automata": "Core CS & Algorithms",
    "compiler": "Core CS & Algorithms",
    "compilers": "Core CS & Algorithms",
    "dbms": "Databases & OS",
    "database": "Databases & OS",
    "databases": "Databases & OS",
    "sql": "Databases & OS",
    "operating system": "Databases & OS",
    "operating systems": "Databases & OS",
    "os": "Databases & OS",
    "ai": "AI & Machine Learning",
    "ml": "AI & Machine Learning",
    "machine learning": "AI & Machine Learning",
    "artificial intelligence": "AI & Machine Learning",
    "deep learning": "AI & Machine Learning",
    "data visualization": "AI & Machine Learning",
    "computer networks": "Computer Networks",
    "networking": "Computer Networks",
    "networks": "Computer Networks",
    "cn": "Computer Networks",
    "cryptography": "Computer Networks",
    "security": "Computer Networks",
    "software engineering": "Software Engineering",
    "sepm": "Software Engineering",
    "uml": "Software Engineering",
    "programming": "Programming & Web",
    "java": "Programming & Web",
    "c programming": "Programming & Web",
    "web": "Programming & Web",
    "flask": "Programming & Web",
    "cloud": "Programming & Web",
    "electronics": "Electronics & ECE",
    "dsp": "Electronics & ECE",
    "microcontroller": "Electronics & ECE",
    "microcontrollers": "Electronics & ECE",
    "embedded": "Electronics & ECE",
    "communication": "Electronics & ECE",
    "electrical": "Electrical & EEE",
    "power system": "Electrical & EEE",
    "machines": "Electrical & EEE",
    "mechanical": "Mechanical & Civil",
    "thermodynamics": "Mechanical & Civil",
    "civil": "Mechanical & Civil",
    "strength of materials": "Mechanical & Civil",
    "mathematics": "Engineering Mathematics",
    "maths": "Engineering Mathematics",
    "math": "Engineering Mathematics",
    "dms": "Engineering Mathematics",
    "discrete math": "Engineering Mathematics",
    "physics": "Applied Science",
    "chemistry": "Applied Science",
    "science": "Applied Science",
}

BRANCH_ALIASES: Dict[str, str] = {
    "cse": "CSE",
    "computer science": "CSE",
    "cs": "CSE",
    "ise": "ISE",
    "information science": "ISE",
    "ai & ml": "AI & ML",
    "ai/ml": "AI & ML",
    "ai ml": "AI & ML",
    "aiml": "AI & ML",
    "ece": "ECE",
    "electronics branch": "ECE",
    "eee": "EEE",
    "electrical branch": "EEE",
    "me": "ME",
    "mech": "ME",
    "mechanical": "ME",
    "civil": "CIVIL",
    "basic science": "Basic Science",
    "first year": "Basic Science",
    "1st year": "Basic Science",
}

TOPIC_SYNONYMS: Dict[str, List[str]] = {
    "Algorithms & Complexity": ["algorithm", "ada", "dsa", "complexity", "graph", "dynamic programming"],
    "SQL & Normalization": ["sql", "dbms", "normalization", "er diagram", "database"],
    "Operating Systems": ["operating system", "deadlock", "scheduling", "paging", "kernel"],
    "Neural Networks & AI": ["neural", "deep learning", "machine learning", "expert system", "ai"],
    "Networking Protocols": ["tcp", "udp", "osi", "routing", "http", "dns", "crypto", "network"],
    "System Design": ["uml", "architecture", "sdlc", "agile", "system design"],
    "C / Python / Java": ["python", "java", "c ", "oop", "pandas", "numpy"],
    "Cloud & Web Tech": ["web", "html", "css", "flask", "cloud", "docker"],
    "Circuits & Signals": ["dsp", "fft", "mosfet", "bjt", "arm", "circuit", "signal"],
    "Formulas & Derivations": ["formula", "derivation", "laplace", "fourier", "calculus", "numerical"],
    "Lab Programs & Viva": ["lab", "viva", "practical", "program"],
    "Exam Prep & VTU PYQs": ["exam", "pyq", "previous paper", "question paper", "solved"],
    "Core Theory": ["theory", "automata", "turing", "proof", "logic"],
}

VTU_SUBJECT_ALIASES: Dict[str, str] = {
    "ada": "BCS401",
    "algorithms": "BCS401",
    "dsa": "BCS304",
    "data structures": "BCS304",
    "dbms": "BCS403",
    "database": "BCS403",
    "os": "BCS303",
    "operating system": "BCS303",
    "operating systems": "BCS303",
    "microcontroller": "BCS402",
    "microcontrollers": "BCS402",
    "cn": "BCS502",
    "computer network": "BCS502",
    "computer networks": "BCS502",
    "se": "BCS501",
    "sepm": "BCS501",
    "software engineering": "BCS501",
    "toc": "BCS503",
    "theory of computation": "BCS503",
    "artificial intelligence": "BCS515B",
    "dsp": "BEC502",
    "maths": "BMATS101",
    "math": "BMATS101",
    "mathematics": "BMATS101",
    "python": "BAI402",
    "data visualization": "BAI402",
}


class BookWiseAgent:
    """VTU-only conversational rule-based AI study advisor."""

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

    def _extract_entities(self, text: str, last_book_ids: List[int]) -> Dict[str, Any]:
        low = text.lower().strip()

        genres: List[str] = []
        excluded_genres: List[str] = []
        for kw, canonical in sorted(CATEGORY_SYNONYMS.items(), key=lambda x: -len(x[0])):
            m = re.search(rf"(?<![a-z]){re.escape(kw)}(?![a-z])", low)
            if not m:
                continue
            prefix = low[max(0, m.start() - 14) : m.start()]
            if re.search(r"\b(not|no|without|except|skip|exclude|avoid)\s+$", prefix):
                if canonical not in excluded_genres:
                    excluded_genres.append(canonical)
            else:
                if canonical not in genres and canonical not in excluded_genres:
                    genres.append(canonical)

        authors: List[str] = []
        for alias, canonical in self._author_index:
            if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", low):
                if canonical not in authors:
                    authors.append(canonical)

        matched_books: List[Dict[str, Any]] = []
        used_text = low
        for title_low, book in self._title_index:
            if title_low in used_text and len(title_low) >= 6:
                if re.search(rf"(?<![a-z]){re.escape(title_low)}(?![a-z])", used_text):
                    matched_books.append(book)
                    used_text = used_text.replace(title_low, " " * len(title_low))

        # Common shorthand book nicknames
        if re.search(r"\bclrs\b", low):
            clrs = next((b for b in self.books if "CLRS" in b["title"]), None)
            if clrs and clrs not in matched_books:
                matched_books.append(clrs)
        if re.search(r"\bdinosaur book\b", low):
            osb = next((b for b in self.books if b["title"] == "Operating System Concepts"), None)
            if osb and osb not in matched_books:
                matched_books.append(osb)
        if re.search(r"\bdragon book\b", low):
            cb = next((b for b in self.books if "Compilers:" in b["title"]), None)
            if cb and cb not in matched_books:
                matched_books.append(cb)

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

        # Subject codes (e.g., BCS401, BAI402, BEC502, BMATS101)
        code_m = re.search(
            r"\b((?:bcs|bai|bis|bec|bee|bme|bcv|bmats|bphys|bches|bpop)\d{3}[a-z]?|bpops\d{3})\b",
            low,
        )
        subject_code = code_m.group(1).upper() if code_m else None

        # Semester (Sem 1–8)
        sem_m = re.search(r"\bsem(?:ester)?\s*([1-8])\b", low)
        semester = int(sem_m.group(1)) if sem_m else None

        # Branches
        branches_found: List[str] = []
        for alias, canonical in sorted(BRANCH_ALIASES.items(), key=lambda x: -len(x[0])):
            if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", low):
                if canonical not in branches_found:
                    branches_found.append(canonical)
        branch = branches_found[0] if len(branches_found) == 1 else None

        # Rating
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
        elif re.search(r"highly rated|top rated|best rated|acclaimed|best books|top books", low):
            min_rating = 4.5

        interests: List[str] = []
        for topic, kws in TOPIC_SYNONYMS.items():
            if any(re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", low) for k in kws):
                interests.append(topic)

        return {
            "genres": genres,
            "excluded_genres": excluded_genres,
            "authors": authors,
            "matched_books": matched_books,
            "language": branch,
            "languages_found": branches_found,
            "subject_code": subject_code,
            "semester": semester,
            "min_rating": min_rating,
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

        if re.search(r"\bupload\b", low):
            return "vtu_upload_help"

        if re.search(
            r"\b(results?|circulars?|time ?table|e-?shikshana|consortium|official site|official website|vtu website|vtu portal|vtu site|vtu link|syllabus)\b",
            low,
        ):
            return "vtu_portal"

        if re.search(
            r"\b(notes|lab manual|lab manuals|question paper|question papers|model paper|solved paper|download)\b",
            low,
        ):
            return "vtu"

        if re.search(r"\b(hi|hello|hey|good morning|good evening|namaste|help|what can you do)\b", low) and not (
            entities["genres"]
            or entities["authors"]
            or entities["matched_books"]
            or entities["languages_found"]
            or entities["subject_code"]
        ):
            return "greeting"

        if re.search(r"\b(compare|vs\.?|versus|difference between|better between)\b", low) and len(
            entities["matched_books"]
        ) >= 2:
            return "compare"

        if re.search(r"\b(why|explain|trace|reason|score breakdown)\b", low):
            return "explain"

        if (
            re.search(
                r"\b(already read|have read|i read|already studied|studied|finished|exclude|skip|mark .* read|completed)\b",
                low,
            )
            and entities["matched_books"]
        ):
            return "exclude_read"

        if re.search(r"\b(surprise|random|pick one|pick a book|anything)\b", low):
            return "random"

        if re.search(
            r"\b(how many|stats|statistics|catalog|database|count|available branches|what branches|list branches)\b",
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
            or entities["subject_code"]
            or entities["semester"]
            or entities["min_rating"] is not None
            or entities["interests"]
            or re.search(r"\b(recommend|suggest|find|show|give me|want|looking for|book|books|textbook|read|only|instead)\b", low)
        ):
            return "recommend"

        if entities["matched_books"]:
            return "explain"

        return "fallback"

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
            "genre": b.get("subject_code") or b["genre"],
            "language": f"{b.get('branch', b['language'])} · Sem {b.get('semester', '-')}",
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
                reply="Ask me for any VTU subject code (e.g., BCS401), branch & semester notes, standard textbook comparisons, or official VTU links!",
                intent="greeting",
                entities={},
                tools_called=[],
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                quick_actions=["CSE Sem 4 notes", "CLRS / ADA books", "VTU Results & Syllabus"],
            )

        entities = self._extract_entities(text, last_ids)
        intent = self._detect_intent(text, entities)

        if intent == "clear_chat":
            return self._build_reply(
                reply="Click the **↺** icon at the top-right of this drawer to clear the chat transcript while keeping your saved VTU preferences.",
                intent=intent,
                entities=entities,
                tools_called=["tool_ui_hint(clear_chat)"],
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                quick_actions=["Reset preferences", "CSE Sem 4 notes", "VTU Results"],
            )

        if intent == "reset":
            tools_called.append("tool_update_memory(reset=True)")
            return self._build_reply(
                reply="I've cleared your VTU study preferences and studied-book exclusions. What branch, semester, or subject are you preparing for?",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=normalize_preferences({}),
                memory_updated=True,
                last_book_ids=[],
                quick_actions=["CSE Sem 4 books", "AI & ML textbooks", "VTU notes for DBMS"],
            )

        if intent == "vtu_upload_help":
            return self._build_reply(
                reply=(
                    "Open the **VTU Books & Notes Vault**, click **Upload Book / Notes**, drag & drop your "
                    "**PDF, DOCX, PPTX, or TXT** file (max 25 MB), and add the subject code, branch, semester, and scheme."
                ),
                intent=intent,
                entities=entities,
                tools_called=["tool_vtu_upload_guide()"],
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                cta={"label": "Open VTU Upload Vault", "href": "/vtu"},
                quick_actions=["CSE Sem 4 notes", "Show VTU lab manuals", "VTU Results"],
            )

        if intent == "vtu_portal":
            low = text.lower()
            portal_links = {
                "result": ("VTU Results Portal", "https://results.vtu.ac.in/"),
                "syllabus": ("B.E. Scheme & Syllabus", "https://vtu.ac.in/en/b-e-scheme-syllabus/"),
                "circular": ("Exam Circulars", "https://vtu.ac.in/en/exam-circulars/"),
                "time table": ("Exam Circulars", "https://vtu.ac.in/en/exam-circulars/"),
                "shikshana": ("VTU e-Shikshana", "https://eshikshana.vtu.ac.in/"),
                "consortium": ("VTU Consortium E-Library", "https://consortium.vtu.ac.in/"),
            }
            label, href = "Official VTU Website", "https://vtu.ac.in/"
            for key, info in portal_links.items():
                if key in low:
                    label, href = info
                    break
            return self._build_reply(
                reply=(
                    f"Connected directly to official VTU portals! Open **{label}** below, or see all 8 official "
                    "VTU links (Syllabus, Model Papers, Results, Circulars, e-Shikshana, Consortium) on `/vtu`."
                ),
                intent=intent,
                entities=entities,
                tools_called=[f"tool_vtu_official_link('{label}')"],
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                cta={"label": f"Open {label}", "href": href},
                quick_actions=["VTU syllabus", "VTU results", "CSE Sem 4 notes"],
            )

        if intent == "vtu":
            low = text.lower()
            vtu_meta = get_vtu_metadata()
            branch = entities["language"] or ""
            sem = entities["semester"]

            rtype = ""
            if "textbook" in low:
                rtype = "Textbook"
            elif "lab manual" in low or re.search(r"\blab\b", low):
                rtype = "Lab Manual"
            elif "question paper" in low or "model paper" in low:
                rtype = "Question Paper"
            elif "solved" in low:
                rtype = "Solved Answers"
            elif "note" in low:
                rtype = "Notes"

            q_term = entities["subject_code"] or ""
            if not q_term:
                for alias, code in sorted(VTU_SUBJECT_ALIASES.items(), key=lambda x: -len(x[0])):
                    if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", low):
                        q_term = code
                        break

            items = get_vtu_resources(
                q=q_term,
                branch=branch or "All",
                semester=sem,
                resource_type=rtype or "All",
            )
            if not items and q_term:
                items = get_vtu_resources(q=q_term)

            tools_called.append(
                f"tool_query_vtu(branch={branch or 'All'}, sem={sem or 'All'}, type={rtype or 'All'}, q={q_term or '-'})"
            )
            compact_vtu = [
                {
                    "id": it["id"],
                    "title": it["title"],
                    "subject_code": it["subject_code"],
                    "branch": it["branch"],
                    "semester": it["semester"],
                    "resource_type": it["resource_type"],
                    "file_ext": it["file_ext"].upper(),
                    "file_size_kb": it["file_size_kb"],
                    "download_url": f"/vtu/download/{it['id']}?download=1",
                    "preview_url": f"/vtu/download/{it['id']}",
                }
                for it in items[:5]
            ]

            params: Dict[str, Any] = {}
            if branch:
                params["branch"] = branch
            if sem:
                params["semester"] = sem
            if rtype:
                params["type"] = rtype
            if q_term:
                params["q"] = q_term
            vtu_href = "/vtu" + (f"?{urlencode(params)}" if params else "")

            msg = (
                f"Found **{len(items)}** downloadable VTU resource(s) (of {vtu_meta['total_resources']} in the vault). "
                "Preview, download, or upload your own PDF/DOCX/PPTX notes anytime!"
                if items
                else f"No exact note match—there are **{vtu_meta['total_resources']}** resources in `/vtu`, and you can upload new notes anytime."
            )
            return self._build_reply(
                reply=msg,
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                vtu_items=compact_vtu,
                cta={"label": "Open VTU Books & Notes Hub", "href": vtu_href},
                quick_actions=["VTU notes for DBMS", "Show VTU lab manuals", "How to upload notes"],
            )

        if intent == "greeting":
            vtu_meta = get_vtu_metadata()
            return self._build_reply(
                reply=(
                    f"Hello! I'm the **BookWise VTU AI Agent**—powered 100% locally by IF-THEN rules over "
                    f"**{self.meta['total_books']}** VTU textbooks, **{vtu_meta['total_resources']}** downloadable notes/PDFs, "
                    "and all **8 official VTU portals**."
                ),
                intent=intent,
                entities=entities,
                tools_called=["tool_read_working_memory()"],
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                quick_actions=[
                    "CSE Sem 4 notes",
                    "AI & ML textbooks",
                    "Compare CLRS and Data Structures",
                    "VTU Results & Syllabus",
                ],
            )

        if intent == "stats":
            tools_called.append("tool_catalog_stats()")
            vtu_meta = get_vtu_metadata()
            br_summary = ", ".join(
                f"{b} ({self.meta['branch_counts'][b]})" for b in self.meta["branches"][:6]
            )
            return self._build_reply(
                reply=(
                    f"BookWise VTU holds **{self.meta['total_books']}** standard engineering textbooks "
                    f"(avg {self.meta['avg_rating']}★) + **{vtu_meta['total_resources']}** downloadable/uploaded VTU PDFs "
                    f"across {len(self.meta['branches'])} branches: {br_summary}."
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                cta={"label": "Explore VTU Catalog", "href": "/recommendations"},
                quick_actions=["CSE Sem 4 notes", "ECE textbooks", "First-year Maths & Science"],
            )

        if intent == "rules_help":
            tools_called.append("tool_rule_catalog()")
            catalog = get_rule_catalog()
            summary = " · ".join(f"{r['rule_id']} ({r['name']})" for r in catalog[:6])
            return self._build_reply(
                reply=(
                    f"My engine evaluates **{len(catalog)}** IF-THEN production rules across 3 phases: "
                    f"Phase 1 gates, Phase 2 VTU subject/branch/topic matching, and Phase 3 synergy bonuses. "
                    f"Key rules: {summary}, plus R09 & R10."
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=last_ids,
                cta={"label": "Open Live Rule Simulator", "href": "/how-it-works#simulator"},
                quick_actions=["CSE Sem 4 books", "Why #1?", "How many VTU books?"],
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
                f = [b for b in pool if (b.get("branch") or b["language"]) == entities["language"]]
                if f:
                    pool = f
            pick = random.choice(pool or self.books)
            return self._build_reply(
                reply=f"Recommended VTU pick: **{pick['title']}** ({pick.get('subject_code','')}) by {pick['author']} — {pick['rating']:.1f}★ {pick.get('branch','')} Sem {pick.get('semester','-')}.",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=[pick["id"]],
                books=[self._compact_book(pick)],
                quick_actions=[f"Why {pick['title']}?", f"More like {pick['title']}", "Surprise me again"],
            )

        if intent == "compare":
            a, b = entities["matched_books"][0], entities["matched_books"][1]
            tools_called.append(f"tool_compare_books('{a['title']}', '{b['title']}')")
            comp = self._tool_compare_books(a, b, prefs)
            shared = f" Shared topics: {', '.join(comp['shared_themes'])}." if comp["shared_themes"] else ""
            verdict = "Tie!" if comp["winner"] == "Tie" else f"**{comp['winner']}** ranks higher under your active rules."
            return self._build_reply(
                reply=f"Comparing **{a['title']}** ({a.get('subject_code','')}) vs **{b['title']}** ({b.get('subject_code','')}).{shared} {verdict}",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=False,
                last_book_ids=[a["id"], b["id"]],
                comparison=comp,
                quick_actions=[f"I studied {a['title']}", f"Books like {b['title']}", "Reset preferences"],
            )

        if intent == "explain":
            target = (
                entities["matched_books"][0]
                if entities["matched_books"]
                else (self.books_by_id.get(last_ids[0]) if last_ids else None)
            )
            if not target:
                return self._build_reply(
                    reply="Tell me which VTU textbook to explain—e.g. `'Why CLRS?'` or `'Why #1?'`—and I'll list every rule that fired.",
                    intent=intent,
                    entities=entities,
                    tools_called=[],
                    prefs=prefs,
                    memory_updated=False,
                    last_book_ids=last_ids,
                    quick_actions=["Why CLRS?", "CSE Sem 4 books", "VTU syllabus"],
                )
            tools_called.append(f"tool_explain_book('{target['title']}')")
            trace = self._tool_explain_book(target, prefs)
            msg = (
                f"**{target['title']}** ({target.get('subject_code','')}) is **excluded**: {trace['exclusion_reason']}."
                if trace["excluded"]
                else f"**{target['title']}** ({target.get('subject_code','')}) scores **{trace['total_score']} pts** across {len(trace['fired_rules'])} rule(s):"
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
                quick_actions=[f"Books like {target['title']}", f"I studied {target['title']}", "CSE Sem 4 notes"],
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
            tools_called.extend(["tool_update_memory(studied_books)", "tool_run_inference(limit=4)"])
            top = self._tool_run_inference(prefs, limit=4)["recommendations"]
            label = ", ".join(added) if added else ", ".join(b["title"] for b in entities["matched_books"])
            return self._build_reply(
                reply=f"Marked **{label}** as studied (excluded by Rule R01; Rule R13 boosts similar VTU references). Top updated picks:",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=True,
                last_book_ids=[b["id"] for b in top],
                books=[self._compact_book(b) for b in top],
                cta={"label": "View All Ranked Textbooks", "href": "/recommendations"},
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
                reply=f"Similar VTU references to **{anchor['title']}** ({anchor.get('subject_code','')}, excluded via R01):",
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=True,
                last_book_ids=[b["id"] for b in top],
                books=[self._compact_book(b) for b in top],
                cta={"label": "View All Similar Textbooks", "href": "/recommendations"},
                quick_actions=["Why #1?", "VTU syllabus", "Reset preferences"],
            )

        if intent == "recommend":
            low = text.lower()
            is_refinement = bool(
                re.search(r"\b(only|also|add|narrow|filter|instead|switch to|change to|keep|higher)\b", low)
            )
            has_new = bool(
                entities["genres"]
                or entities["authors"]
                or entities["languages_found"]
                or entities["interests"]
                or entities["subject_code"]
                or entities["semester"]
            )
            if has_new and not is_refinement:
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
            if entities["subject_code"]:
                exact = [b for b in pool if (b.get("subject_code") or "").upper() == entities["subject_code"]]
                if exact:
                    pool = exact
                    tools_called.append(f"tool_filter_code({entities['subject_code']})")
            if entities["semester"]:
                sem_pool = [b for b in pool if int(b.get("semester") or 0) == entities["semester"]]
                if sem_pool:
                    pool = sem_pool
                    tools_called.append(f"tool_filter_sem({entities['semester']})")
            if entities["excluded_genres"]:
                pool = [b for b in pool if b["genre"] not in entities["excluded_genres"]]
                tools_called.append(f"tool_exclude_categories({', '.join(entities['excluded_genres'])})")

            dual_branches = entities["languages_found"]
            if len(dual_branches) > 1:
                prefs["language"] = "Any"
                prefs["strict_language"] = False
                pool = [b for b in pool if (b.get("branch") or b["language"]) in set(dual_branches)]
                tools_called.append(f"tool_filter_branches({', '.join(sorted(dual_branches))})")
            else:
                tools_called.append("tool_update_memory()" if memory_updated else "tool_read_working_memory()")

            tools_called.append("tool_run_inference(limit=4)")
            output = self._tool_run_inference(prefs, pool=pool, limit=4)
            top = output["recommendations"]
            stats = output["engine_stats"]

            relaxed_note = ""
            if not top and prefs["strict_language"] and prefs["language"] != "Any":
                tools_called.append("tool_relax_constraint(strict_branch=False)")
                prefs["strict_language"] = False
                output = self._tool_run_inference(prefs, pool=pool, limit=4)
                top = output["recommendations"]
                stats = output["engine_stats"]
                relaxed_note = " (Relaxed strict branch filter so you still get relevant VTU references!)"

            if not top:
                return self._build_reply(
                    reply="Strict VTU filters excluded every textbook. Lower the minimum rating or say `'reset preferences'` to widen results.",
                    intent=intent,
                    entities=entities,
                    tools_called=tools_called,
                    prefs=prefs,
                    memory_updated=memory_updated,
                    last_book_ids=[],
                    quick_actions=["Reset preferences", "CSE Sem 4 notes", "VTU syllabus"],
                )

            criteria = []
            if entities["subject_code"]:
                criteria.append(entities["subject_code"])
            if prefs["genres"]:
                criteria.append(", ".join(prefs["genres"]))
            if prefs["authors"]:
                criteria.append(f"by {', '.join(prefs['authors'])}")
            if entities["semester"]:
                criteria.append(f"Sem {entities['semester']}")
            if len(dual_branches) > 1:
                criteria.append(f"for {' or '.join(sorted(dual_branches))}")
            elif prefs["language"] != "Any":
                criteria.append(f"for {prefs['language']}")
            if prefs["min_rating"] > 0:
                criteria.append(f"rated ≥ {prefs['min_rating']:.1f}★")
            crit_text = " ".join(criteria) if criteria else "across all VTU subjects"

            # Attach matching downloadable PDFs if a subject code was explicitly queried
            vtu_extra = []
            if entities["subject_code"]:
                for it in get_vtu_resources(q=entities["subject_code"])[:2]:
                    vtu_extra.append(
                        {
                            "id": it["id"],
                            "title": it["title"],
                            "subject_code": it["subject_code"],
                            "branch": it["branch"],
                            "semester": it["semester"],
                            "resource_type": it["resource_type"],
                            "file_ext": it["file_ext"].upper(),
                            "file_size_kb": it["file_size_kb"],
                            "download_url": f"/vtu/download/{it['id']}?download=1",
                            "preview_url": f"/vtu/download/{it['id']}",
                        }
                    )

            return self._build_reply(
                reply=(
                    f"Evaluated **{stats['total_scanned']}** VTU textbook(s) ({stats['total_rule_firings']} rule firings) "
                    f"{crit_text}{relaxed_note}. Top recommendations:"
                ),
                intent=intent,
                entities=entities,
                tools_called=tools_called,
                prefs=prefs,
                memory_updated=memory_updated,
                last_book_ids=[b["id"] for b in top],
                books=[self._compact_book(b) for b in top],
                vtu_items=vtu_extra,
                cta={"label": f"Open All {stats['total_accepted']} VTU Matches", "href": "/recommendations"},
                quick_actions=["Why #1?", f"I studied {top[0]['title']}", "VTU syllabus"],
            )

        return self._build_reply(
            reply=(
                "I'm specialized for **VTU engineering books, notes, and official portals**! Try asking `'BCS401 ADA books'`, "
                "`'CSE sem 4 VTU notes'`, `'AI & ML textbooks'`, `'Compare CLRS and Data Structures'`, or `'VTU results'`."
            ),
            intent=intent,
            entities=entities,
            tools_called=["tool_intent_fallback()"],
            prefs=prefs,
            memory_updated=False,
            last_book_ids=last_ids,
            quick_actions=["CSE Sem 4 notes", "CLRS / ADA books", "VTU Results & Syllabus", "How to upload notes"],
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
        comparison: Optional[Dict[str, Any]] = None,
        rule_trace: Optional[List[Dict[str, Any]]] = None,
        cta: Optional[Dict[str, str]] = None,
        quick_actions: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        extracted: List[str] = []
        if entities.get("subject_code"):
            extracted.append(f"code={entities['subject_code']}")
        if entities.get("semester"):
            extracted.append(f"sem={entities['semester']}")
        if entities.get("genres"):
            extracted.append(f"categories={entities['genres']}")
        if entities.get("excluded_genres"):
            extracted.append(f"excluded={entities['excluded_genres']}")
        if entities.get("authors"):
            extracted.append(f"authors={entities['authors']}")
        if entities.get("languages_found"):
            extracted.append(f"branches={entities['languages_found']}")
        if entities.get("min_rating") is not None:
            extracted.append(f"min_rating={entities['min_rating']}")
        if entities.get("interests"):
            extracted.append(f"topics={entities['interests']}")
        if entities.get("matched_books"):
            extracted.append(f"books={[b['title'] for b in entities['matched_books']]}")

        return {
            "reply": reply,
            "books": books or [],
            "vtu_items": vtu_items or [],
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
