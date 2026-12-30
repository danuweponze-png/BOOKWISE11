# BookWise VTU — Engineering Books, Notes Vault & Rule-Based Recommender

**BookWise VTU** is a full-stack **Production-Rule-Based Expert System** built for Visvesvaraya Technological University (VTU) engineering students:

1. **VTU Textbook Recommender** — 14 formal IF-THEN rules (`R01`–`R13`) evaluating **36 standard VTU engineering textbooks** across **11 subject categories** and **8 branches** (`CSE`, `ISE`, `AI & ML`, `ECE`, `EEE`, `ME`, `CIVIL`, `Basic Science`, Semesters 1–8, 2022 Scheme).
2. **VTU Books & Notes Upload Vault (`/vtu`)** — Browse, preview, download, and upload **PDF, DOC, DOCX, PPT, PPTX, TXT, MD** notes, textbooks, lab manuals, question papers, and solved answers (up to **25 MB** each), pre-seeded with **12 previewable starter PDFs**.
3. **Local Rule-Based VTU AI Agent (`agent.py`)** — Floating conversational assistant on every page with zero external APIs or ML. Understands subject codes (`BCS401`), acronyms (`ADA`, `DBMS`, `OS`, `CN`, `DSA`), branches, semesters, textbook comparisons, and studied-book exclusions.
4. **Interactive Live Rule Simulator (`/how-it-works`)** — Test any VTU textbook against custom preferences and inspect every IF-THEN rule firing live.

---

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000/**
