# BookWise — Production-Rule-Based Book Recommendation System

**BookWise** is a full-stack, explainable book recommendation web application powered by a **Production Rule-Based Expert System** (IF-THEN rules + deterministic forward-chaining inference engine). It uses **no machine learning** and **no external AI APIs**—every recommendation score and explanation traces directly back to explicit rules stored in `rules.py`.

---

## Features

- **Genuine Forward-Chaining Expert System** — 14 formal IF-THEN production rules organized across three evaluation phases (Exclusion Gates → Preference & Inference Rules → Chained Synergy & Discovery Rules).
- **100% Explainable Recommendations** — Every book card includes a **“Why Recommended?”** breakdown listing exact Rule IDs (`R01`–`R13`), point deltas, and plain-English explanations.
- **Live Rule Evaluation Simulator** — Interactive lab on the **How It Works** page allowing users to test any book against custom preferences and watch each rule fire, exclude, match, or skip in real time.
- **Rich Multilingual Catalog** — Auto-initialized SQLite database (`database/books.db`) pre-seeded with **70+ real books** spanning all **11 genres** and multiple languages (**English**, **Hindi**, **Kannada**, **Spanish**, **French**, **Japanese**, **Portuguese**).
- **Offline Editorial SVG Covers** — Bespoke typographic SVG book covers generated locally in `static/images/` during initialization (zero broken external image URLs).
- **Local Rule-Based AI Book Advisor Agent (`agent.py`)** — Floating conversational assistant on every page (zero external APIs / zero ML) with multi-turn follow-ups (`"Why #1?"`), read-book exclusions (`"I read Dune"`), negated genres (`"not fantasy"`), page limits (`"under 300 pages"`), dual-language queries (`"Hindi or Kannada classics"`), side-by-side book comparisons, and expandable **Agent Reasoning Traces**.
- **Modern Bookstore UI/UX** — Responsive editorial layout with sticky navigation, interactive preference builder with live summary, searchable author & read-book checklists, instant search/filter/sort controls, random **Surprise Me** book discovery modal, and smooth scroll-reveal animations.

---

## Project Structure

```text
book_recommender/
├── app.py                  # Flask server, routes, JSON APIs, and error handlers
├── database.py             # SQLite schema, auto-seeding & SVG cover art generator
├── rules.py                # 14 declarative IF-THEN rules, affinity map & keyword dict
├── inference_engine.py     # Forward-chaining inference engine with working memory
├── recommendation.py       # Scoring normalization, ranking, filtering & explanations
├── requirements.txt        # Python dependencies (Flask)
├── README.md               # Documentation
├── database/
│   └── books.db            # Auto-created SQLite database
├── templates/
│   ├── base.html           # Shared layout, navigation, footer & modals
│   ├── index.html          # Homepage (Hero, Featured Books, Genres, Preview)
│   ├── preferences.html    # Interactive preference wizard + live summary
│   ├── recommendations.html# Ranked results, telemetry, search/filter/sort & traces
│   ├── how_it_works.html   # 6-step pipeline, Live Rule Simulator & full Rule Base
│   └── error.html          # Styled 404 / 500 error page
└── static/
    ├── css/style.css       # Editorial bookstore design system & responsive styles
    ├── js/script.js        # Interactivity, filtering, simulator & modals
    └── images/             # Auto-generated SVG book covers
```

---

## Production Rules Overview

| Phase | Rule ID | Rule Name | Effect |
| --- | --- | --- | --- |
| 1 | `R01` | Reading History Exclusion | **EXCLUDE** books marked as already read |
| 1 | `R05b` | Language Filter Gate | **FILTER** non-matching languages (when strict mode is on) |
| 1 | `R06` | Minimum Rating Match | **+15 pts** if `rating ≥ min_rating`, else **EXCLUDE** |
| 2 | `R02` | Preferred Genre Match | **+30 pts** for exact genre match |
| 2 | `R04` | Preferred Author Match | **+25 pts** for preferred author match |
| 2 | `R05` | Language Preference Match | **+20 pts** for preferred language match |
| 2 | `R08` | Reading Interest Alignment | **+8 pts** per matched theme/keyword (max +24) |
| 2 | `R03` | Related Genre Affinity | **+12 pts** inferred via domain Genre Affinity Map |
| 2 | `R07` | Acclaimed Rating Bonus | **+10 pts** if `rating ≥ 4.5 ★` |
| 2 | `R13` | Reading History Affinity | **+10 / +5 pts** for same author / genre as read books |
| 3 | `R09` | Multi-Preference Synergy | **+15 pts** chained when `R02 ∧ R04 ∧ R06` fire |
| 3 | `R10` | Complete Profile Match | **+10 pts** chained when `R02 ∧ R05 ∧ R08` fire |
| 3 | `R11` | Fresh Author Discovery | **+6 pts** for ≥4.3★ relevant book by an unread author |
| 3 | `R12` | Editor's Explorer Pick | **+5 pts** fallback highlight when browsing freely |

---

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Open your browser at: **http://127.0.0.1:5000/**

> The SQLite database (`database/books.db`) and all SVG book covers in `static/images/` are created automatically on first run. To re-seed manually, run `python database.py`.

---

## API Endpoints

- `GET /api/books` — Browse or search the SQLite catalog (`?q=`, `?genre=`)
- `GET /api/random` — Random book discovery (automatically excludes already-read books)
- `POST /api/recommendations` — Run the inference engine via JSON and receive ranked results + telemetry
- `POST /api/simulate` — Evaluate every production rule step-by-step for one book and preference profile
- `POST /api/agent` — Conversational local rule-based AI Book Advisor endpoint
- `POST /api/agent/clear` — Clear the agent chat history
