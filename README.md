# BookWise VTU — Engineering Books, Notes Vault & Rule-Based Recommender

**BookWise VTU** is a **100% VTU-focused** (Visvesvaraya Technological University) full-stack web application combining:

1. **Production-Rule-Based VTU Textbook Recommender** — 14 formal IF-THEN rules (`R01`–`R13`) evaluating **36 standard VTU engineering textbooks** across **11 subject categories** and **8 branches** (`CSE`, `ISE`, `AI & ML`, `ECE`, `EEE`, `ME`, `CIVIL`, `Basic Science`, Semesters 1–8, 2022 Scheme).
2. **VTU Books & Notes Upload Vault (`/vtu`)** — Browse, preview, download, and upload **PDF, DOC, DOCX, PPT, PPTX, TXT, MD** notes, textbooks, lab manuals, question papers, and solved answers (up to **25 MB** each), pre-seeded with **12 previewable starter PDFs**.
3. **Connected Official VTU Portals** — Direct links to `vtu.ac.in`, B.E. Scheme & Syllabus, Model Question Papers, VTU Results (`results.vtu.ac.in`), Exam & Academic Circulars, e-Shikshana (`eshikshana.vtu.ac.in`), and VTU Consortium (`consortium.vtu.ac.in`).
4. **Local Rule-Based VTU AI Agent (`agent.py`)** — Floating conversational assistant on every page with zero external APIs or ML. Understands subject codes (`BCS401`), acronyms (`ADA`, `DBMS`, `OS`, `CN`, `DSA`), branches, semesters, textbook comparisons, studied-book exclusions, and official VTU links.
5. **Interactive Live Rule Simulator (`/how-it-works`)** — Test any VTU textbook against custom preferences and inspect every IF-THEN rule firing live.

---

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000/**

> `database/books.db`, all 36 VTU SVG covers in `static/images/`, and all 12 starter PDFs in `uploads/vtu/` are created automatically on first run.
