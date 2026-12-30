"""
database.py — SQLite database initialization, schema definition, seeding of 68
authentic books across 11 genres and multiple languages, and offline SVG cover
art generation for BookWise.
"""

from __future__ import annotations

import hashlib
import html
import os
import shutil
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "static" / "images"

# On read-only serverless platforms (e.g., Vercel), copy bundled SQLite DB + starter PDFs to /tmp
if os.environ.get("VERCEL"):
    _TMP_ROOT = Path("/tmp/bookwise")
    DB_DIR = _TMP_ROOT / "database"
    DB_PATH = DB_DIR / "books.db"
    VTU_UPLOAD_DIR = _TMP_ROOT / "uploads" / "vtu"
    _BUNDLED_DB = BASE_DIR / "database" / "books.db"
    _BUNDLED_UPLOADS = BASE_DIR / "uploads" / "vtu"
    if not DB_PATH.exists() and _BUNDLED_DB.exists():
        DB_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(_BUNDLED_DB, DB_PATH)
    if _BUNDLED_UPLOADS.exists():
        VTU_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        for _src in _BUNDLED_UPLOADS.glob("*"):
            _dst = VTU_UPLOAD_DIR / _src.name
            if not _dst.exists() and _src.is_file():
                shutil.copy2(_src, _dst)
else:
    DB_DIR = BASE_DIR / "database"
    DB_PATH = DB_DIR / "books.db"
    VTU_UPLOAD_DIR = BASE_DIR / "uploads" / "vtu"

VTU_BRANCHES: List[str] = ["CSE", "ISE", "AI & ML", "ECE", "EEE", "ME", "CIVIL", "Basic Science"]
VTU_SCHEMES: List[str] = ["2022 Scheme", "2021 Scheme", "2018 Scheme"]
VTU_RESOURCE_TYPES: List[str] = ["Textbook", "Notes", "Question Paper", "Lab Manual", "Solved Answers"]

SAMPLE_VTU_RESOURCES: List[Dict[str, Any]] = [
    {"title": "Analysis & Design of Algorithms — Complete Notes", "subject_code": "BCS401", "subject_name": "Analysis & Design of Algorithms", "branch": "CSE", "semester": 4, "scheme": "2022 Scheme", "resource_type": "Notes", "module_info": "Modules 1–5", "author": "Dept. of CSE Faculty Notes", "description": "Module-wise notes covering asymptotic notation, divide & conquer, greedy algorithms, dynamic programming, backtracking, and NP-completeness."},
    {"title": "Data Structures and Applications Textbook Summary", "subject_code": "BCS304", "subject_name": "Data Structures and Applications", "branch": "CSE", "semester": 3, "scheme": "2022 Scheme", "resource_type": "Textbook", "module_info": "Modules 1–5", "author": "Horowitz Reference Notes", "description": "Stacks, queues, linked lists, trees, graphs, hashing, and C implementations aligned to BCS304."},
    {"title": "Database Management Systems — Module Notes", "subject_code": "BCS403", "subject_name": "Database Management Systems", "branch": "CSE", "semester": 4, "scheme": "2022 Scheme", "resource_type": "Notes", "module_info": "Modules 1–5", "author": "VTU Study Circle", "description": "ER diagrams, relational algebra, SQL queries, normalization (1NF–BCNF), concurrency control, and recovery protocols."},
    {"title": "Operating Systems — Previous Solved Papers", "subject_code": "BCS303", "subject_name": "Operating Systems", "branch": "CSE", "semester": 3, "scheme": "2022 Scheme", "resource_type": "Solved Answers", "module_info": "2022–2025 Exams", "author": "Academic Exam Archive", "description": "Step-by-step solved questions on CPU scheduling, deadlocks, semaphores, paging, and disk scheduling."},
    {"title": "Microcontrollers & Embedded Systems Lab Manual", "subject_code": "BCS402", "subject_name": "Microcontrollers", "branch": "CSE", "semester": 4, "scheme": "2022 Scheme", "resource_type": "Lab Manual", "module_info": "Experiments 1–10", "author": "Embedded Systems Lab", "description": "ARM assembly & embedded C lab programs with algorithms, pin diagrams, outputs, and viva questions."},
    {"title": "Computer Networks — Exam Preparation Notes", "subject_code": "BCS502", "subject_name": "Computer Networks", "branch": "CSE", "semester": 5, "scheme": "2022 Scheme", "resource_type": "Notes", "module_info": "Modules 1–5", "author": "CSE & ISE Study Notes", "description": "OSI vs TCP/IP, framing, sliding window, IPv4 subnetting, OSPF/BGP routing, congestion control, and DNS/HTTP."},
    {"title": "Artificial Intelligence — Expert Systems & Search", "subject_code": "BCS515B", "subject_name": "Artificial Intelligence", "branch": "AI & ML", "semester": 5, "scheme": "2022 Scheme", "resource_type": "Textbook", "module_info": "Modules 1–5", "author": "AI & ML Dept. Reference", "description": "BFS, A* search, first-order logic, production-rule expert systems, forward/backward chaining, and planning."},
    {"title": "Software Engineering & Project Management", "subject_code": "BCS501", "subject_name": "Software Engineering & Project Management", "branch": "ISE", "semester": 5, "scheme": "2022 Scheme", "resource_type": "Notes", "module_info": "Modules 1–5", "author": "ISE Faculty Archive", "description": "SDLC models, Agile/Scrum, SRS docs, UML design, testing strategies, COCOMO estimation, and risk management."},
    {"title": "Theory of Computation — Model Question Paper", "subject_code": "BCS503", "subject_name": "Theory of Computation", "branch": "CSE", "semester": 5, "scheme": "2022 Scheme", "resource_type": "Question Paper", "module_info": "Full Syllabus", "author": "VTU Model Paper Set", "description": "Practice paper covering DFA/NFA, regular expressions, CFG, PDA, Turing machines, and decidability."},
    {"title": "Mathematics-I for CSE Stream — Formula Handbook", "subject_code": "BMATS101", "subject_name": "Mathematics-I for CSE Stream", "branch": "Basic Science", "semester": 1, "scheme": "2022 Scheme", "resource_type": "Notes", "module_info": "Modules 1–5", "author": "First-Year Science Cell", "description": "Quick-revision handbook for polar curves, partial differentiation, ODEs, linear algebra, eigenvalues, and modular arithmetic."},
    {"title": "Digital Signal Processing — Reference Notes", "subject_code": "BEC502", "subject_name": "Digital Signal Processing", "branch": "ECE", "semester": 5, "scheme": "2022 Scheme", "resource_type": "Notes", "module_info": "Modules 1–4", "author": "Dept. of ECE Notes", "description": "DFT properties, FFT butterfly structures, IIR Butterworth/Chebyshev filters, FIR window design, and solved numericals."},
    {"title": "Data Visualization & Python Lab Guide", "subject_code": "BAI402", "subject_name": "Data Visualization with Python", "branch": "AI & ML", "semester": 4, "scheme": "2022 Scheme", "resource_type": "Lab Manual", "module_info": "All Lab Exercises", "author": "AI & ML Lab Team", "description": "Hands-on Matplotlib, Seaborn, Plotly, and Pandas visualization workflows for VTU practical assessments."},
]


def _pdf_escape(text: str) -> str:
    ascii_text = text.encode("ascii", "replace").decode("ascii")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_pdf_lines(text: str, width: int = 74) -> List[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= width or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def generate_sample_vtu_pdf(resource: Dict[str, Any], filename: str) -> float:
    """Generate a valid previewable starter PDF using pure Python."""
    VTU_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    lines: List[tuple[str, int, str]] = [
        ("F2", 18, "BookWise  |  VTU Resource Hub"),
        ("F1", 10, "Extra Feature - Starter Study Reference PDF"),
        ("F1", 10, "-" * 78),
        ("F2", 14, resource["title"]),
        ("F1", 11, f"Subject Code : {resource['subject_code']}"),
        ("F1", 11, f"Subject Name : {resource['subject_name']}"),
        ("F1", 11, f"Branch / Sem : {resource['branch']}  |  Semester {resource['semester']}  |  {resource['scheme']}"),
        ("F1", 11, f"Resource Type: {resource['resource_type']}  |  Coverage: {resource['module_info']}"),
        ("F1", 11, f"Author/Source: {resource['author']}"),
        ("F1", 10, "-" * 78),
        ("F2", 12, "Overview & Key Topics"),
    ]
    for wl in _wrap_pdf_lines(resource["description"]):
        lines.append(("F1", 11, wl))
    lines.extend([
        ("F1", 10, ""),
        ("F2", 12, "Study Checklist"),
        ("F1", 10, "1. Review definitions, formulas, and diagrams module by module."),
        ("F1", 10, "2. Solve previous exam numericals and lab viva questions."),
        ("F1", 10, "3. Upload your complete PDF/DOCX/PPTX notes in BookWise (/vtu)."),
    ])
    ops = ["BT"]
    y = 758
    for fkey, fsz, ltxt in lines:
        ops.extend([f"/{fkey} {fsz} Tf", f"1 0 0 1 54 {y} Tm", f"({_pdf_escape(ltxt)}) Tj"])
        y -= int(fsz * 1.65)
        if y < 60:
            break
    ops.append("ET")
    stream = "\n".join(ops).encode("ascii")
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
        f"6 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream\nendobj\n",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offs = [0]
    for o in objs:
        offs.append(len(buf))
        buf.extend(o)
    xp = len(buf)
    buf.extend(f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offs[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xp}\n%%EOF\n".encode("ascii"))
    (VTU_UPLOAD_DIR / filename).write_bytes(bytes(buf))
    return round(len(buf) / 1024.0, 1)

GENRES: List[str] = [
    "Fiction",
    "Fantasy",
    "Romance",
    "Mystery",
    "Thriller",
    "Science Fiction",
    "Horror",
    "Biography",
    "History",
    "Self-Help",
    "Adventure",
]

# Genre-specific editorial color palettes: (bg_primary, bg_secondary, accent, ink, motif)
GENRE_PALETTES: Dict[str, tuple[str, str, str, str, str]] = {
    "Fiction": ("#2C3E35", "#1C2822", "#E2A86C", "#FAF5EB", "arch"),
    "Fantasy": ("#1E2B4A", "#10182B", "#E6B85C", "#F8F3E6", "stars"),
    "Romance": ("#6E353A", "#471F23", "#F1C4AE", "#FFF8F4", "botanical"),
    "Mystery": ("#232931", "#13171C", "#D49B4B", "#F3EFE6", "lens"),
    "Thriller": ("#3B1F24", "#1D0E11", "#E05A47", "#F7F1EE", "diagonal"),
    "Science Fiction": ("#12263A", "#091420", "#5CC4B8", "#EFF8F8", "orbit"),
    "Horror": ("#1D1A21", "#0D0B0F", "#C84B31", "#EFEAE4", "moon"),
    "Biography": ("#3D3428", "#241E16", "#D9AE6C", "#FAF4E8", "frame"),
    "History": ("#4A3122", "#2C1C13", "#DFB36B", "#FAF2E5", "columns"),
    "Self-Help": ("#1E4D47", "#112E2B", "#E8C07D", "#F5FBF9", "horizon"),
    "Adventure": ("#244032", "#14261D", "#E69F45", "#F9F4E9", "peaks"),
}

# Authentic, curated catalog of 68 real books spanning all 11 genres and
# English, Hindi, Kannada, Spanish, French, Japanese, and Portuguese.
SAMPLE_BOOKS: List[Dict[str, Any]] = [
    # --- FANTASY (8) ---
    {
        "title": "The Hobbit",
        "author": "J.R.R. Tolkien",
        "genre": "Fantasy",
        "rating": 4.8,
        "language": "English",
        "year": 1937,
        "pages": 310,
        "tags": "Magic & Mythology,Epic Journeys,Classic Literature",
        "description": "Reluctant homebody Bilbo Baggins is swept into a perilous quest with Gandalf and thirteen dwarves to reclaim a dragon-guarded mountain kingdom.",
    },
    {
        "title": "Harry Potter and the Prisoner of Azkaban",
        "author": "J.K. Rowling",
        "genre": "Fantasy",
        "rating": 4.7,
        "language": "English",
        "year": 1999,
        "pages": 435,
        "tags": "Magic & Mythology,Psychological Suspense,Epic Journeys",
        "description": "During his third year at Hogwarts, Harry confronts dark rumors surrounding an escaped prisoner while uncovering hidden truths about his family's past.",
    },
    {
        "title": "The Name of the Wind",
        "author": "Patrick Rothfuss",
        "genre": "Fantasy",
        "rating": 4.6,
        "language": "English",
        "year": 2007,
        "pages": 662,
        "tags": "Magic & Mythology,Epic Journeys,Philosophy & Mind",
        "description": "A gifted young arcanist and musician recounts his extraordinary rise from a tragedy-stricken troupe orphan to the most legendary wizard of his age.",
    },
    {
        "title": "The Immortals of Meluha",
        "author": "Amish Tripathi",
        "genre": "Fantasy",
        "rating": 4.3,
        "language": "English",
        "year": 2010,
        "pages": 415,
        "tags": "Magic & Mythology,Indian Culture & Heritage,Epic Journeys",
        "description": "In a reimagined ancient India, a brave Tibetan tribal leader travels to the refined empire of Meluha and discovers a prophecy surrounding his destiny.",
    },
    {
        "title": "Mistborn: The Final Empire",
        "author": "Brandon Sanderson",
        "genre": "Fantasy",
        "rating": 4.5,
        "language": "English",
        "year": 2006,
        "pages": 541,
        "tags": "Magic & Mythology,Epic Journeys,Crime & Detective",
        "description": "Under an ash-choked sky ruled by an immortal tyrant, a street orphan discovers metal-fueled magic and joins a daring heist to topple an empire.",
    },
    {
        "title": "The Fellowship of the Ring",
        "author": "J.R.R. Tolkien",
        "genre": "Fantasy",
        "rating": 4.9,
        "language": "English",
        "year": 1954,
        "pages": 423,
        "tags": "Magic & Mythology,Epic Journeys,Classic Literature",
        "description": "Frodo Baggins inherits a ring of immense dark power and sets out alongside a diverse fellowship to save Middle-earth from rising shadow.",
    },
    {
        "title": "The Palace of Illusions",
        "author": "Chitra Banerjee Divakaruni",
        "genre": "Fantasy",
        "rating": 4.4,
        "language": "English",
        "year": 2008,
        "pages": 384,
        "tags": "Magic & Mythology,Indian Culture & Heritage,Historical Drama",
        "description": "A luminous retelling of the Mahabharata from Draupadi's perspective, blending royal intrigue, destiny, courage, and timeless mythic drama.",
    },
    {
        "title": "Piranesi",
        "author": "Susanna Clarke",
        "genre": "Fantasy",
        "rating": 4.2,
        "language": "English",
        "year": 2020,
        "pages": 245,
        "tags": "Magic & Mythology,Crime & Detective,Philosophy & Mind",
        "description": "Inside an infinite labyrinth of marble halls and trapped oceans, a gentle observer begins uncovering clues that challenge everything he believes.",
    },
    # --- SCIENCE FICTION (7) ---
    {
        "title": "Dune",
        "author": "Frank Herbert",
        "genre": "Science Fiction",
        "rating": 4.7,
        "language": "English",
        "year": 1965,
        "pages": 688,
        "tags": "Space Exploration,Epic Journeys,Philosophy & Mind",
        "description": "On the desert planet Arrakis, young Paul Atreides navigates imperial betrayal, ecology, and prophecy over the galaxy's most precious resource.",
    },
    {
        "title": "Project Hail Mary",
        "author": "Andy Weir",
        "genre": "Science Fiction",
        "rating": 4.8,
        "language": "English",
        "year": 2021,
        "pages": 496,
        "tags": "Space Exploration,Epic Journeys,Human Relationships",
        "description": "A lone astronaut awakens aboard a distant starship with fragmented memories and must solve a desperate scientific puzzle to save Earth.",
    },
    {
        "title": "The Martian",
        "author": "Andy Weir",
        "genre": "Science Fiction",
        "rating": 4.6,
        "language": "English",
        "year": 2014,
        "pages": 387,
        "tags": "Space Exploration,Epic Journeys,True Stories",
        "description": "Stranded alone on Mars after a dust storm, botanist Mark Watney relies on ingenuity, humor, and relentless science to survive until rescue.",
    },
    {
        "title": "Foundation",
        "author": "Isaac Asimov",
        "genre": "Science Fiction",
        "rating": 4.4,
        "language": "English",
        "year": 1951,
        "pages": 255,
        "tags": "Space Exploration,Classic Literature,Philosophy & Mind",
        "description": "Mathematician Hari Seldon predicts the collapse of a galactic empire and establishes a hidden refuge of scholars to shorten the coming dark age.",
    },
    {
        "title": "1984",
        "author": "George Orwell",
        "genre": "Science Fiction",
        "rating": 4.6,
        "language": "English",
        "year": 1949,
        "pages": 328,
        "tags": "Classic Literature,Philosophy & Mind,Psychological Suspense",
        "description": "In a chilling totalitarian future watched by Big Brother, Winston Smith quietly dares to remember truth and reclaim his own thoughts.",
    },
    {
        "title": "The Three-Body Problem",
        "author": "Cixin Liu",
        "genre": "Science Fiction",
        "rating": 4.3,
        "language": "English",
        "year": 2008,
        "pages": 400,
        "tags": "Space Exploration,Philosophy & Mind,Historical Drama",
        "description": "A secret military radio signal reaches an endangered alien civilization, setting off a breathtaking game of physics, strategy, and survival.",
    },
    {
        "title": "Ender's Game",
        "author": "Orson Scott Card",
        "genre": "Science Fiction",
        "rating": 4.5,
        "language": "English",
        "year": 1985,
        "pages": 324,
        "tags": "Space Exploration,Psychological Suspense,Philosophy & Mind",
        "description": "Recruited to an orbital battle school, brilliant young strategist Ender Wiggin faces escalating tactical trials meant to prepare humanity's defense.",
    },
    # --- FICTION (9) ---
    {
        "title": "To Kill a Mockingbird",
        "author": "Harper Lee",
        "genre": "Fiction",
        "rating": 4.8,
        "language": "English",
        "year": 1960,
        "pages": 336,
        "tags": "Classic Literature,Human Relationships,Historical Drama",
        "description": "Through young Scout Finch's eyes, a quiet Southern town confronts prejudice, moral courage, and empathy during an unforgettable courtroom trial.",
    },
    {
        "title": "Malgudi Days",
        "author": "R.K. Narayan",
        "genre": "Fiction",
        "rating": 4.6,
        "language": "English",
        "year": 1943,
        "pages": 246,
        "tags": "Indian Culture & Heritage,Classic Literature,Human Relationships",
        "description": "Warm, witty short stories set in the fictional South Indian town of Malgudi, capturing everyday hopes, quirks, and quiet humanity.",
    },
    {
        "title": "The God of Small Things",
        "author": "Arundhati Roy",
        "genre": "Fiction",
        "rating": 4.3,
        "language": "English",
        "year": 1997,
        "pages": 340,
        "tags": "Indian Culture & Heritage,Human Relationships,Historical Drama",
        "description": "Lyrical and deeply moving, this Kerala family saga traces how small transgressions and unspoken rules ripple across generations.",
    },
    {
        "title": "The Kite Runner",
        "author": "Khaled Hosseini",
        "genre": "Fiction",
        "rating": 4.6,
        "language": "English",
        "year": 2003,
        "pages": 371,
        "tags": "Human Relationships,Historical Drama,Epic Journeys",
        "description": "A haunting story of friendship, betrayal, and redemption spanning peaceful childhood afternoons in Kabul and a turbulent journey back home.",
    },
    {
        "title": "The Namesake",
        "author": "Jhumpa Lahiri",
        "genre": "Fiction",
        "rating": 4.2,
        "language": "English",
        "year": 2003,
        "pages": 291,
        "tags": "Indian Culture & Heritage,Human Relationships,Classic Literature",
        "description": "Caught between Bengali heritage and American life, Gogol Ganguli searches for identity, belonging, and reconciliation with his parents' legacy.",
    },
    {
        "title": "The Blue Umbrella",
        "author": "Ruskin Bond",
        "genre": "Fiction",
        "rating": 4.1,
        "language": "English",
        "year": 1980,
        "pages": 90,
        "tags": "Indian Culture & Heritage,Human Relationships,Classic Literature",
        "description": "In a misty Himalayan village, a little girl's prized blue umbrella sparks envy and ultimately reveals the quiet beauty of generosity.",
    },
    {
        "title": "Godan",
        "author": "Munshi Premchand",
        "genre": "Fiction",
        "rating": 4.7,
        "language": "Hindi",
        "year": 1936,
        "pages": 352,
        "tags": "Indian Culture & Heritage,Classic Literature,Human Relationships",
        "description": "Premchand's timeless Hindi masterpiece (गोदान) portrays the resilience, dignity, and struggles of peasant farmer Hori in rural North India.",
    },
    {
        "title": "Samskara",
        "author": "U.R. Ananthamurthy",
        "genre": "Fiction",
        "rating": 4.5,
        "language": "Kannada",
        "year": 1965,
        "pages": 158,
        "tags": "Indian Culture & Heritage,Philosophy & Mind,Classic Literature",
        "description": "A landmark Kannada novel (ಸಂಸ್ಕಾರ) examining tradition, conscience, and moral renewal when an orthodox village faces an ethical dilemma.",
    },
    {
        "title": "One Hundred Years of Solitude",
        "author": "Gabriel García Márquez",
        "genre": "Fiction",
        "rating": 4.5,
        "language": "Spanish",
        "year": 1967,
        "pages": 417,
        "tags": "Classic Literature,Magic & Mythology,Human Relationships",
        "description": "Seven generations of the Buendía family unfold in the mythical town of Macondo in this soaring pillar of magical realism.",
    },
    # --- ROMANCE (6) ---
    {
        "title": "Pride and Prejudice",
        "author": "Jane Austen",
        "genre": "Romance",
        "rating": 4.7,
        "language": "English",
        "year": 1813,
        "pages": 432,
        "tags": "Classic Literature,Human Relationships,Historical Drama",
        "description": "Sharp-witted Elizabeth Bennet and reserved Mr. Darcy overcome pride, misunderstandings, and social expectations in Regency England.",
    },
    {
        "title": "The Fault in Our Stars",
        "author": "John Green",
        "genre": "Romance",
        "rating": 4.2,
        "language": "English",
        "year": 2012,
        "pages": 313,
        "tags": "Human Relationships,Personal Growth",
        "description": "Hazel and Augustus share a fierce, witty, and unforgettable love story shaped by humor, literature, and the courage to live fully.",
    },
    {
        "title": "Gunahon Ka Devta",
        "author": "Dharamvir Bharati",
        "genre": "Romance",
        "rating": 4.8,
        "language": "Hindi",
        "year": 1949,
        "pages": 324,
        "tags": "Indian Culture & Heritage,Human Relationships,Classic Literature",
        "description": "Beloved Hindi classic (गुनाहों का देवता) chronicling the tender, selfless devotion between Chander and Sudha amidst quiet social restraints in Allahabad.",
    },
    {
        "title": "Book Lovers",
        "author": "Emily Henry",
        "genre": "Romance",
        "rating": 4.1,
        "language": "English",
        "year": 2022,
        "pages": 384,
        "tags": "Human Relationships,Personal Growth",
        "description": "A sharp literary agent and a brooding editor repeatedly cross paths in a small town, discovering that real life rarely follows familiar tropes.",
    },
    {
        "title": "Norwegian Wood",
        "author": "Haruki Murakami",
        "genre": "Romance",
        "rating": 4.2,
        "language": "Japanese",
        "year": 1987,
        "pages": 296,
        "tags": "Human Relationships,Philosophy & Mind,Classic Literature",
        "description": "A poignant coming-of-age love story set in 1960s Tokyo, steeped in memory, music, quiet grief, and youthful longing.",
    },
    {
        "title": "Chitralekha",
        "author": "Bhagwati Charan Verma",
        "genre": "Romance",
        "rating": 4.5,
        "language": "Hindi",
        "year": 1934,
        "pages": 212,
        "tags": "Indian Culture & Heritage,Philosophy & Mind,Historical Drama",
        "description": "Set in Mauryan India, this lyrical Hindi classic (चित्रलेखा) explores love, sin, and virtue through the intertwined fates of a dancer and an ascetic.",
    },
    # --- MYSTERY (6) ---
    {
        "title": "Murder on the Orient Express",
        "author": "Agatha Christie",
        "genre": "Mystery",
        "rating": 4.5,
        "language": "English",
        "year": 1934,
        "pages": 256,
        "tags": "Crime & Detective,Classic Literature,Psychological Suspense",
        "description": "When a snowdrift halts a luxury train across Europe, detective Hercule Poirot must unravel a murder where every passenger hides a secret.",
    },
    {
        "title": "And Then There Were None",
        "author": "Agatha Christie",
        "genre": "Mystery",
        "rating": 4.6,
        "language": "English",
        "year": 1939,
        "pages": 272,
        "tags": "Crime & Detective,Psychological Suspense,Classic Literature",
        "description": "Ten strangers lured to an isolated island mansion vanish one by one following an eerie nursery rhyme, with no obvious way off the rock.",
    },
    {
        "title": "The Adventures of Sherlock Holmes",
        "author": "Arthur Conan Doyle",
        "genre": "Mystery",
        "rating": 4.7,
        "language": "English",
        "year": 1892,
        "pages": 307,
        "tags": "Crime & Detective,Classic Literature,Philosophy & Mind",
        "description": "Twelve celebrated cases showcasing Sherlock Holmes's dazzling deductive logic alongside loyal chronicler Dr. John Watson in Victorian London.",
    },
    {
        "title": "Jugari Cross",
        "author": "Poornachandra Tejaswi",
        "genre": "Mystery",
        "rating": 4.6,
        "language": "Kannada",
        "year": 1994,
        "pages": 268,
        "tags": "Crime & Detective,Indian Culture & Heritage,Psychological Suspense",
        "description": "A gripping Kannada thriller-mystery (ಜುಗಾರಿ ಕ್ರಾಸ್) where an ordinary cardamom farmer stumbles into a high-stakes nocturnal underworld web.",
    },
    {
        "title": "The Shadow of the Wind",
        "author": "Carlos Ruiz Zafón",
        "genre": "Mystery",
        "rating": 4.5,
        "language": "Spanish",
        "year": 2001,
        "pages": 487,
        "tags": "Crime & Detective,Historical Drama,Human Relationships",
        "description": "In postwar Barcelona, a bookseller's son chooses a forgotten novel from a secret library and discovers someone is burning every copy in existence.",
    },
    {
        "title": "The Thursday Murder Club",
        "author": "Richard Osman",
        "genre": "Mystery",
        "rating": 4.0,
        "language": "English",
        "year": 2020,
        "pages": 382,
        "tags": "Crime & Detective,Human Relationships",
        "description": "Four clever friends in a peaceful retirement village meet weekly to solve cold cases—until a real murder erupts right on their doorstep.",
    },
    # --- THRILLER (6) ---
    {
        "title": "The Silent Patient",
        "author": "Alex Michaelides",
        "genre": "Thriller",
        "rating": 4.2,
        "language": "English",
        "year": 2019,
        "pages": 336,
        "tags": "Psychological Suspense,Crime & Detective",
        "description": "A famous painter stops speaking after a shocking act of violence, and a determined psychotherapist risks everything to unlock her silence.",
    },
    {
        "title": "Gone Girl",
        "author": "Gillian Flynn",
        "genre": "Thriller",
        "rating": 4.1,
        "language": "English",
        "year": 2012,
        "pages": 432,
        "tags": "Psychological Suspense,Crime & Detective,Human Relationships",
        "description": "On his fifth wedding anniversary, Nick Dunne finds his wife missing—and every clue twists public sympathy into a relentless media storm.",
    },
    {
        "title": "The Da Vinci Code",
        "author": "Dan Brown",
        "genre": "Thriller",
        "rating": 4.0,
        "language": "English",
        "year": 2003,
        "pages": 454,
        "tags": "Crime & Detective,Historical Drama,Epic Journeys",
        "description": "A murder inside the Louvre propels symbologist Robert Langdon through coded paintings, ancient societies, and a breathless race across Europe.",
    },
    {
        "title": "The Girl with the Dragon Tattoo",
        "author": "Stieg Larsson",
        "genre": "Thriller",
        "rating": 4.3,
        "language": "English",
        "year": 2005,
        "pages": 465,
        "tags": "Crime & Detective,Psychological Suspense",
        "description": "A disgraced journalist and a brilliant hacker investigate a decades-old disappearance inside a wealthy, secretive Swedish family dynasty.",
    },
    {
        "title": "Shutter Island",
        "author": "Dennis Lehane",
        "genre": "Thriller",
        "rating": 4.3,
        "language": "English",
        "year": 2003,
        "pages": 369,
        "tags": "Psychological Suspense,Crime & Detective",
        "description": "Two federal marshals sail to an isolated hospital for the criminally insane to search for a vanished patient as a fierce hurricane cuts off escape.",
    },
    {
        "title": "Ghachar Ghochar",
        "author": "Vivek Shanbhag",
        "genre": "Thriller",
        "rating": 4.1,
        "language": "Kannada",
        "year": 2013,
        "pages": 118,
        "tags": "Psychological Suspense,Indian Culture & Heritage,Human Relationships",
        "description": "A razor-sharp Kannada psychological drama (ಘಾಚರ್ ಘೋಚರ್) tracing how sudden family wealth breeds quiet menace inside a Bengaluru household.",
    },
    # --- HORROR (5) ---
    {
        "title": "The Shining",
        "author": "Stephen King",
        "genre": "Horror",
        "rating": 4.5,
        "language": "English",
        "year": 1977,
        "pages": 447,
        "tags": "Psychological Suspense,Classic Literature",
        "description": "Winter isolation inside the grand Overlook Hotel awakens malevolent forces that threaten to consume a struggling father and his gifted son.",
    },
    {
        "title": "Dracula",
        "author": "Bram Stoker",
        "genre": "Horror",
        "rating": 4.2,
        "language": "English",
        "year": 1897,
        "pages": 418,
        "tags": "Classic Literature,Magic & Mythology,Historical Drama",
        "description": "Through letters and journals, a determined band of friends confronts an ancient Transylvanian count spreading terror across Victorian England.",
    },
    {
        "title": "The Haunting of Hill House",
        "author": "Shirley Jackson",
        "genre": "Horror",
        "rating": 4.1,
        "language": "English",
        "year": 1959,
        "pages": 246,
        "tags": "Psychological Suspense,Classic Literature",
        "description": "Four strangers gather inside an eerie, architecturally unnerving mansion to study paranormal phenomena—only for the house to single one out.",
    },
    {
        "title": "Frankenstein",
        "author": "Mary Shelley",
        "genre": "Horror",
        "rating": 4.3,
        "language": "English",
        "year": 1818,
        "pages": 280,
        "tags": "Classic Literature,Philosophy & Mind,Space Exploration",
        "description": "An ambitious young scientist creates sentient life and abandons it, igniting a haunting tragedy about responsibility, isolation, and ambition.",
    },
    {
        "title": "It",
        "author": "Stephen King",
        "genre": "Horror",
        "rating": 4.4,
        "language": "English",
        "year": 1986,
        "pages": 1138,
        "tags": "Psychological Suspense,Human Relationships,Epic Journeys",
        "description": "Seven outcast friends confront a shape-shifting ancient terror beneath the town of Derry, returning twenty-seven years later to finish the fight.",
    },
    # --- BIOGRAPHY (6) ---
    {
        "title": "Wings of Fire",
        "author": "A.P.J. Abdul Kalam",
        "genre": "Biography",
        "rating": 4.8,
        "language": "English",
        "year": 1999,
        "pages": 180,
        "tags": "True Stories,Indian Culture & Heritage,Personal Growth",
        "description": "The inspiring autobiography of India's Missile Man and former President, tracing his journey from Rameswaram to pioneering space and defense.",
    },
    {
        "title": "The Diary of a Young Girl",
        "author": "Anne Frank",
        "genre": "Biography",
        "rating": 4.6,
        "language": "English",
        "year": 1947,
        "pages": 283,
        "tags": "True Stories,Historical Drama,Classic Literature",
        "description": "Written while hiding in an Amsterdam annex, Anne Frank's candid diary preserves remarkable warmth, curiosity, and hope during dark history.",
    },
    {
        "title": "Steve Jobs",
        "author": "Walter Isaacson",
        "genre": "Biography",
        "rating": 4.4,
        "language": "English",
        "year": 2011,
        "pages": 656,
        "tags": "True Stories,Personal Growth,Philosophy & Mind",
        "description": "An intimate, candid portrait of the obsessive visionary who reshaped personal computing, animated film, music, and mobile design.",
    },
    {
        "title": "The Story of My Experiments with Truth",
        "author": "Mahatma Gandhi",
        "genre": "Biography",
        "rating": 4.5,
        "language": "English",
        "year": 1927,
        "pages": 480,
        "tags": "True Stories,Indian Culture & Heritage,Philosophy & Mind",
        "description": "Gandhi's unsparingly honest memoir charting the formative experiences that shaped his commitment to nonviolence, simplicity, and truth.",
    },
    {
        "title": "Educated",
        "author": "Tara Westover",
        "genre": "Biography",
        "rating": 4.5,
        "language": "English",
        "year": 2018,
        "pages": 334,
        "tags": "True Stories,Personal Growth,Human Relationships",
        "description": "Born to survivalists in rural Idaho without formal schooling, Tara teaches herself enough to earn a doctorate at Cambridge University.",
    },
    {
        "title": "Becoming",
        "author": "Michelle Obama",
        "genre": "Biography",
        "rating": 4.6,
        "language": "English",
        "year": 2018,
        "pages": 448,
        "tags": "True Stories,Personal Growth,Human Relationships",
        "description": "A warm, reflective memoir tracing Michelle Obama's roots on Chicago's South Side to her years balancing family and purpose in the White House.",
    },
    # --- HISTORY (6) ---
    {
        "title": "Sapiens: A Brief History of Humankind",
        "author": "Yuval Noah Harari",
        "genre": "History",
        "rating": 4.6,
        "language": "English",
        "year": 2011,
        "pages": 443,
        "tags": "Historical Drama,Philosophy & Mind,True Stories",
        "description": "A sweeping narrative examining how Homo sapiens shaped societies, myths, economies, and science from ancient foraging bands to today.",
    },
    {
        "title": "The Discovery of India",
        "author": "Jawaharlal Nehru",
        "genre": "History",
        "rating": 4.5,
        "language": "English",
        "year": 1946,
        "pages": 595,
        "tags": "Indian Culture & Heritage,Historical Drama,Philosophy & Mind",
        "description": "Written during imprisonment, Nehru's panoramic meditation traces five millennia of Indian philosophy, art, science, and cultural synthesis.",
    },
    {
        "title": "India After Gandhi",
        "author": "Ramachandra Guha",
        "genre": "History",
        "rating": 4.5,
        "language": "English",
        "year": 2007,
        "pages": 941,
        "tags": "Indian Culture & Heritage,Historical Drama,True Stories",
        "description": "An authoritative chronicle of the world's largest democracy—its constitutional triumphs, crises, regional diversity, and resilient spirit.",
    },
    {
        "title": "Parva",
        "author": "S.L. Bhyrappa",
        "genre": "History",
        "rating": 4.8,
        "language": "Kannada",
        "year": 1979,
        "pages": 756,
        "tags": "Indian Culture & Heritage,Historical Drama,Philosophy & Mind",
        "description": "S.L. Bhyrappa's monumental Kannada novel (ಪರ್ವ) reinterprets the Mahabharata as grounded, deeply human historical realism.",
    },
    {
        "title": "Kitne Pakistan",
        "author": "Kamleshwar",
        "genre": "History",
        "rating": 4.4,
        "language": "Hindi",
        "year": 2000,
        "pages": 360,
        "tags": "Indian Culture & Heritage,Historical Drama,Philosophy & Mind",
        "description": "Sahitya Akademi-winning Hindi work (कितने पाकिस्तान) staging a courtroom of history to question borders, memory, and human division.",
    },
    {
        "title": "Guns, Germs, and Steel",
        "author": "Jared Diamond",
        "genre": "History",
        "rating": 4.1,
        "language": "English",
        "year": 1997,
        "pages": 480,
        "tags": "Historical Drama,True Stories,Philosophy & Mind",
        "description": "An ambitious global synthesis exploring how geography, agriculture, and ecology shaped the uneven trajectories of civilizations.",
    },
    # --- SELF-HELP (6) ---
    {
        "title": "Atomic Habits",
        "author": "James Clear",
        "genre": "Self-Help",
        "rating": 4.8,
        "language": "English",
        "year": 2018,
        "pages": 320,
        "tags": "Personal Growth,Philosophy & Mind",
        "description": "A practical, evidence-backed guide to building lasting habits, breaking stubborn patterns, and compounding tiny one-percent improvements.",
    },
    {
        "title": "Ikigai",
        "author": "Héctor García & Francesc Miralles",
        "genre": "Self-Help",
        "rating": 4.3,
        "language": "English",
        "year": 2016,
        "pages": 208,
        "tags": "Personal Growth,Philosophy & Mind,Human Relationships",
        "description": "Drawing on Okinawa's longevity traditions, this calming book reveals how purpose, community, and mindful flow foster a joyful life.",
    },
    {
        "title": "Deep Work",
        "author": "Cal Newport",
        "genre": "Self-Help",
        "rating": 4.4,
        "language": "English",
        "year": 2016,
        "pages": 296,
        "tags": "Personal Growth,Philosophy & Mind",
        "description": "Rules for cultivating focused, distraction-free concentration to master complex skills and produce meaningful work in a noisy world.",
    },
    {
        "title": "Man's Search for Meaning",
        "author": "Viktor E. Frankl",
        "genre": "Self-Help",
        "rating": 4.7,
        "language": "English",
        "year": 1946,
        "pages": 165,
        "tags": "Philosophy & Mind,Personal Growth,True Stories",
        "description": "Psychiatrist Viktor Frankl distills survival and resilience into logotherapy—showing how discovering purpose sustains us through adversity.",
    },
    {
        "title": "The Psychology of Money",
        "author": "Morgan Housel",
        "genre": "Self-Help",
        "rating": 4.6,
        "language": "English",
        "year": 2020,
        "pages": 256,
        "tags": "Personal Growth,Philosophy & Mind,True Stories",
        "description": "Nineteen lucid stories reveal how patience, humility, and human emotion matter far more than spreadsheets when building lasting wealth.",
    },
    {
        "title": "Madhushala",
        "author": "Harivansh Rai Bachchan",
        "genre": "Self-Help",
        "rating": 4.6,
        "language": "Hindi",
        "year": 1935,
        "pages": 144,
        "tags": "Indian Culture & Heritage,Philosophy & Mind,Classic Literature",
        "description": "Celebrated Hindi philosophical verse (मधुशाला) using the metaphor of life's tavern to reflect on unity, impermanence, and joyful living.",
    },
    # --- ADVENTURE (7) ---
    {
        "title": "The Alchemist",
        "author": "Paulo Coelho",
        "genre": "Adventure",
        "rating": 4.3,
        "language": "Portuguese",
        "year": 1988,
        "pages": 208,
        "tags": "Epic Journeys,Philosophy & Mind,Personal Growth",
        "description": "Andalusian shepherd Santiago travels across the Sahara in pursuit of a recurring dream and learns to listen to the language of the world.",
    },
    {
        "title": "Life of Pi",
        "author": "Yann Martel",
        "genre": "Adventure",
        "rating": 4.4,
        "language": "English",
        "year": 2001,
        "pages": 319,
        "tags": "Epic Journeys,Indian Culture & Heritage,Philosophy & Mind",
        "description": "After a shipwreck, Pondicherry teenager Pi Patel drifts across the Pacific in a lifeboat alongside a formidable Bengal tiger named Richard Parker.",
    },
    {
        "title": "Into the Wild",
        "author": "Jon Krakauer",
        "genre": "Adventure",
        "rating": 4.1,
        "language": "English",
        "year": 1996,
        "pages": 207,
        "tags": "True Stories,Epic Journeys,Philosophy & Mind",
        "description": "A haunting nonfiction account tracing Christopher McCandless's solitary pilgrimage from conventional comfort into the Alaskan wilderness.",
    },
    {
        "title": "Karvalo",
        "author": "Poornachandra Tejaswi",
        "genre": "Adventure",
        "rating": 4.7,
        "language": "Kannada",
        "year": 1980,
        "pages": 182,
        "tags": "Indian Culture & Heritage,Epic Journeys,Classic Literature",
        "description": "An enchanting Kannada expedition (ಕರ್ವಾಲೋ) through the Western Ghats rainforest as an eccentric scientist searches for a rare flying lizard.",
    },
    {
        "title": "Malegalalli Madumagalu",
        "author": "Kuvempu",
        "genre": "Adventure",
        "rating": 4.8,
        "language": "Kannada",
        "year": 1967,
        "pages": 712,
        "tags": "Indian Culture & Heritage,Epic Journeys,Human Relationships",
        "description": "Kuvempu's soaring Kannada epic (ಮಲೆಗಳಲ್ಲಿ ಮದುಮಗಳು) steeped in the mist, forests, loves, and journeys of the Malnad hills.",
    },
    {
        "title": "The Little Prince",
        "author": "Antoine de Saint-Exupéry",
        "genre": "Adventure",
        "rating": 4.8,
        "language": "French",
        "year": 1943,
        "pages": 96,
        "tags": "Classic Literature,Philosophy & Mind,Epic Journeys",
        "description": "A stranded desert aviator meets a golden-haired traveler from a tiny asteroid in this timeless fable about wonder, friendship, and love.",
    },
    {
        "title": "The Count of Monte Cristo",
        "author": "Alexandre Dumas",
        "genre": "Adventure",
        "rating": 4.7,
        "language": "English",
        "year": 1844,
        "pages": 1276,
        "tags": "Classic Literature,Historical Drama,Epic Journeys",
        "description": "Wrongfully imprisoned for fourteen years, sailor Edmond Dantès escapes to claim hidden treasure and orchestrate an unforgettable reckoning.",
    },
    # --- Additional Hindi & Kannada favorites for richer multilingual filtering ---
    {
        "title": "Rag Darbari",
        "author": "Shrilal Shukla",
        "genre": "Fiction",
        "rating": 4.5,
        "language": "Hindi",
        "year": 1968,
        "pages": 368,
        "tags": "Indian Culture & Heritage,Classic Literature,Philosophy & Mind",
        "description": "Sharp, hilarious Hindi satire (राग दरबारी) portraying small-town politics, education, and human folly in post-independence rural India.",
    },
    {
        "title": "Rashmirathi",
        "author": "Ramdhari Singh Dinkar",
        "genre": "History",
        "rating": 4.8,
        "language": "Hindi",
        "year": 1952,
        "pages": 196,
        "tags": "Indian Culture & Heritage,Magic & Mythology,Historical Drama",
        "description": "Electric Hindi epic poem (रश्मिरथी) celebrating Karna's valor, loyalty, and defiance against fate and prejudice in the Mahabharata.",
    },
    {
        "title": "Mookajjiya Kanasugalu",
        "author": "K. Shivaram Karanth",
        "genre": "Fiction",
        "rating": 4.6,
        "language": "Kannada",
        "year": 1968,
        "pages": 258,
        "tags": "Indian Culture & Heritage,Philosophy & Mind,Classic Literature",
        "description": "Jnanpith-winning Kannada classic (ಮೂಕಜ್ಜಿಯ ಕನಸುಗಳು) weaving the intuitive visions of an elder grandmother into reflections on human civilization.",
    },
    {
        "title": "Ret Samadhi",
        "author": "Geetanjali Shree",
        "genre": "Fiction",
        "rating": 4.3,
        "language": "Hindi",
        "year": 2018,
        "pages": 560,
        "tags": "Indian Culture & Heritage,Human Relationships,Historical Drama",
        "description": "International Booker-winning Hindi novel (रेत समाधि) following an eighty-year-old woman's vibrant second awakening and journey toward closure.",
    },
    {
        "title": "Treasure Island",
        "author": "Robert Louis Stevenson",
        "genre": "Adventure",
        "rating": 4.2,
        "language": "English",
        "year": 1883,
        "pages": 292,
        "tags": "Classic Literature,Epic Journeys",
        "description": "Young Jim Hawkins discovers a weathered pirate map and sails aboard the Hispaniola into mutiny, riddles, and high-seas treasure hunting.",
    },
    {
        "title": "The Hound of the Baskervilles",
        "author": "Arthur Conan Doyle",
        "genre": "Mystery",
        "rating": 4.4,
        "language": "English",
        "year": 1902,
        "pages": 256,
        "tags": "Crime & Detective,Psychological Suspense,Classic Literature",
        "description": "Across fog-drenched Dartmoor, Holmes and Watson investigate a lethal ancestral curse said to haunt the heirs of Baskerville Hall.",
    },
    {
        "title": "Chomana Dudi",
        "author": "K. Shivaram Karanth",
        "genre": "Fiction",
        "rating": 4.4,
        "language": "Kannada",
        "year": 1933,
        "pages": 124,
        "tags": "Indian Culture & Heritage,Classic Literature,Human Relationships",
        "description": "Poignant Kannada masterpiece (ಚೋಮನ ದುಡಿ) about a landless laborer whose simple dream of cultivating his own soil echoes through his drum.",
    },
    {
        "title": "Nirmala",
        "author": "Munshi Premchand",
        "genre": "Romance",
        "rating": 4.2,
        "language": "Hindi",
        "year": 1928,
        "pages": 240,
        "tags": "Indian Culture & Heritage,Human Relationships,Classic Literature",
        "description": "Emotionally resonant Hindi social novel (निर्मला) portraying compassion, sacrifice, and the quiet burdens faced by a young bride.",
    },
]


def _wrap_text(text: str, max_chars: int = 16, max_lines: int = 3) -> List[str]:
    """Word-wrap a book title into clean balanced lines for SVG cover art."""
    words = text.split()
    lines: List[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines - 1:
                break
    if current:
        lines.append(current)
    # Append remaining words cleanly if truncated early
    used = sum(len(l.split()) for l in lines)
    if used < len(words):
        tail = " ".join(words[used:])
        if len(lines[-1]) + 1 + len(tail) <= max_chars + 4:
            lines[-1] = f"{lines[-1]} {tail}"
        else:
            lines[-1] = lines[-1][: max_chars - 1].rstrip() + "…"
    return lines[:max_lines]


def _motif_svg(motif: str, accent: str) -> str:
    """Return subtle geometric editorial motif SVG elements."""
    if motif == "stars":
        return (
            f'<circle cx="215" cy="70" r="38" fill="{accent}" opacity="0.12"/>'
            f'<circle cx="215" cy="70" r="22" fill="none" stroke="{accent}" stroke-width="1" opacity="0.5"/>'
            f'<path d="M215 36 L218 66 L248 70 L218 74 L215 104 L212 74 L182 70 L212 66 Z" fill="{accent}" opacity="0.72"/>'
            f'<circle cx="62" cy="84" r="2" fill="{accent}" opacity="0.6"/>'
            f'<circle cx="152" cy="48" r="1.5" fill="{accent}" opacity="0.5"/>'
            f'<circle cx="255" cy="148" r="2" fill="{accent}" opacity="0.45"/>'
        )
    if motif == "orbit":
        return (
            f'<ellipse cx="205" cy="95" rx="78" ry="26" transform="rotate(-24 205 95)" fill="none" stroke="{accent}" stroke-width="1.2" opacity="0.55"/>'
            f'<ellipse cx="205" cy="95" rx="52" ry="18" transform="rotate(18 205 95)" fill="none" stroke="{accent}" stroke-width="0.9" opacity="0.35"/>'
            f'<circle cx="205" cy="95" r="20" fill="{accent}" opacity="0.22"/>'
            f'<circle cx="268" cy="68" r="4" fill="{accent}" opacity="0.9"/>'
            f'<circle cx="72" cy="56" r="2" fill="{accent}" opacity="0.55"/>'
        )
    if motif == "botanical":
        return (
            f'<path d="M210 155 C210 95, 250 70, 260 35 C220 42, 185 80, 195 145 Z" fill="{accent}" opacity="0.22"/>'
            f'<path d="M180 155 C175 110, 150 85, 132 62 C160 66, 192 92, 196 142 Z" fill="{accent}" opacity="0.16"/>'
            f'<path d="M195 155 Q208 92 252 44" fill="none" stroke="{accent}" stroke-width="1.2" opacity="0.6"/>'
            f'<circle cx="150" cy="48" r="2.2" fill="{accent}" opacity="0.5"/>'
        )
    if motif == "lens":
        return (
            f'<circle cx="212" cy="86" r="44" fill="none" stroke="{accent}" stroke-width="1.4" opacity="0.45"/>'
            f'<circle cx="212" cy="86" r="28" fill="{accent}" opacity="0.12"/>'
            f'<line x1="244" y1="118" x2="278" y2="152" stroke="{accent}" stroke-width="3" opacity="0.55"/>'
            f'<circle cx="212" cy="86" r="4" fill="{accent}" opacity="0.75"/>'
        )
    if motif == "diagonal":
        return (
            f'<polygon points="150,0 300,0 300,150" fill="{accent}" opacity="0.14"/>'
            f'<line x1="120" y1="0" x2="300" y2="180" stroke="{accent}" stroke-width="1.5" opacity="0.5"/>'
            f'<line x1="168" y1="0" x2="300" y2="132" stroke="{accent}" stroke-width="1" opacity="0.32"/>'
            f'<circle cx="222" cy="54" r="6" fill="{accent}" opacity="0.78"/>'
        )
    if motif == "moon":
        return (
            f'<circle cx="218" cy="78" r="34" fill="{accent}" opacity="0.16"/>'
            f'<path d="M226 48 A30 30 0 1 0 226 108 A22 22 0 1 1 226 48 Z" fill="{accent}" opacity="0.72"/>'
            f'<line x1="36" y1="142" x2="264" y2="142" stroke="{accent}" stroke-width="0.8" opacity="0.25"/>'
        )
    if motif == "peaks":
        return (
            f'<path d="M24 148 L96 76 L150 126 L208 58 L276 148 Z" fill="{accent}" opacity="0.16"/>'
            f'<path d="M62 148 L128 84 L178 134 L228 74 L276 148" fill="none" stroke="{accent}" stroke-width="1.3" opacity="0.55"/>'
            f'<circle cx="218" cy="36" r="10" fill="{accent}" opacity="0.65"/>'
        )
    if motif == "horizon":
        return (
            f'<circle cx="150" cy="112" r="42" fill="{accent}" opacity="0.22"/>'
            f'<line x1="32" y1="112" x2="268" y2="112" stroke="{accent}" stroke-width="1.2" opacity="0.65"/>'
            f'<line x1="58" y1="126" x2="242" y2="126" stroke="{accent}" stroke-width="0.9" opacity="0.4"/>'
            f'<line x1="88" y1="140" x2="212" y2="140" stroke="{accent}" stroke-width="0.7" opacity="0.28"/>'
        )
    if motif == "columns":
        return (
            f'<rect x="172" y="42" width="12" height="96" rx="2" fill="{accent}" opacity="0.2"/>'
            f'<rect x="200" y="42" width="12" height="96" rx="2" fill="{accent}" opacity="0.28"/>'
            f'<rect x="228" y="42" width="12" height="96" rx="2" fill="{accent}" opacity="0.2"/>'
            f'<rect x="158" y="34" width="96" height="6" fill="{accent}" opacity="0.55"/>'
            f'<rect x="158" y="138" width="96" height="6" fill="{accent}" opacity="0.55"/>'
        )
    if motif == "frame":
        return (
            f'<rect x="166" y="36" width="92" height="106" rx="4" fill="none" stroke="{accent}" stroke-width="1.4" opacity="0.5"/>'
            f'<rect x="176" y="46" width="72" height="86" rx="2" fill="{accent}" opacity="0.12"/>'
            f'<circle cx="212" cy="78" r="14" fill="{accent}" opacity="0.5"/>'
            f'<path d="M188 124 Q212 96 236 124" fill="{accent}" opacity="0.38"/>'
        )
    # Default: "arch" (Fiction)
    return (
        f'<path d="M168 148 L168 88 A44 44 0 0 1 256 88 L256 148 Z" fill="{accent}" opacity="0.16"/>'
        f'<path d="M182 148 L182 90 A30 30 0 0 1 242 90 L242 148" fill="none" stroke="{accent}" stroke-width="1.2" opacity="0.55"/>'
        f'<circle cx="212" cy="84" r="7" fill="{accent}" opacity="0.72"/>'
    )


def generate_cover_svg(book: Dict[str, Any], filename: str) -> str:
    """Create a crisp editorial SVG book cover saved in static/images/."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    bg1, bg2, accent, ink, motif = GENRE_PALETTES.get(
        book["genre"], ("#263832", "#16221E", "#D9A45B", "#FAF6EE", "arch")
    )
    digest = hashlib.md5(book["title"].encode("utf-8")).hexdigest()
    grad_id = f"g_{digest[:8]}"

    title_lines = _wrap_text(book["title"], max_chars=15, max_lines=3)
    font_size = 27 if len(title_lines) <= 2 else 23
    line_height = font_size + 7
    start_y = 228 - ((len(title_lines) - 1) * (line_height // 2))

    title_tspans = "\n".join(
        f'    <tspan x="30" y="{start_y + i * line_height}">{html.escape(line)}</tspan>'
        for i, line in enumerate(title_lines)
    )
    author_text = html.escape(book["author"].upper())
    if len(author_text) > 28:
        author_text = author_text[:26].rstrip() + "…"

    genre_label = html.escape(book["genre"].upper())
    lang_label = html.escape(book["language"].upper())
    year_label = str(book.get("year") or "")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 420" width="300" height="420" role="img" aria-label="{html.escape(book['title'])} cover">
  <defs>
    <linearGradient id="{grad_id}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{bg1}"/>
      <stop offset="100%" stop-color="{bg2}"/>
    </linearGradient>
  </defs>
  <rect width="300" height="420" fill="url(#{grad_id})"/>
  <rect x="0" y="0" width="12" height="420" fill="#000000" opacity="0.22"/>
  <line x1="14" y1="0" x2="14" y2="420" stroke="#FFFFFF" stroke-width="1" opacity="0.1"/>
  <rect x="20" y="20" width="260" height="380" rx="2" fill="none" stroke="{accent}" stroke-width="0.9" opacity="0.34"/>
  {_motif_svg(motif, accent)}
  <text x="30" y="50" font-family="Georgia, serif" font-size="10.5" letter-spacing="2.4" fill="{accent}" font-weight="600">{genre_label}</text>
  <line x1="30" y1="168" x2="78" y2="168" stroke="{accent}" stroke-width="2" opacity="0.85"/>
  <text font-family="Georgia, 'Times New Roman', serif" font-size="{font_size}" font-weight="700" fill="{ink}">
{title_tspans}
  </text>
  <line x1="30" y1="312" x2="270" y2="312" stroke="{accent}" stroke-width="0.7" opacity="0.35"/>
  <text x="30" y="340" font-family="-apple-system, 'Segoe UI', Arial, sans-serif" font-size="11.5" letter-spacing="1.4" fill="{ink}" opacity="0.9" font-weight="600">{author_text}</text>
  <text x="30" y="376" font-family="-apple-system, 'Segoe UI', Arial, sans-serif" font-size="10" letter-spacing="1.6" fill="{accent}" opacity="0.85">{lang_label}</text>
  <text x="270" y="376" text-anchor="end" font-family="Georgia, serif" font-size="10.5" fill="{ink}" opacity="0.58">{year_label}</text>
</svg>
"""
    path = IMAGES_DIR / filename
    path.write_text(svg, encoding="utf-8")
    return f"/static/images/{filename}"


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection configured with dict-like Row factory."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(force_reseed: bool = False) -> None:
    """Create the books table and seed sample books + SVG covers if empty."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                genre TEXT NOT NULL,
                rating REAL NOT NULL,
                language TEXT NOT NULL,
                description TEXT NOT NULL,
                cover_image TEXT NOT NULL,
                year INTEGER,
                pages INTEGER,
                tags TEXT DEFAULT ''
            )
            """
        )

        # Ensure optional enrichment columns exist if upgrading an older DB
        existing_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(books)").fetchall()
        }
        for col, col_def in [
            ("year", "INTEGER"),
            ("pages", "INTEGER"),
            ("tags", "TEXT DEFAULT ''"),
        ]:
            if col not in existing_cols:
                conn.execute(f"ALTER TABLE books ADD COLUMN {col} {col_def}")

        count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        if force_reseed or count == 0:
            if force_reseed:
                conn.execute("DELETE FROM books")
                conn.execute("DELETE FROM sqlite_sequence WHERE name='books'")
            rows_to_insert = []
            for idx, book in enumerate(SAMPLE_BOOKS, start=1):
                filename = f"cover_{idx:02d}.svg"
                cover_url = generate_cover_svg(book, filename)
                rows_to_insert.append(
                    (
                        book["title"],
                        book["author"],
                        book["genre"],
                        float(book["rating"]),
                        book["language"],
                        book["description"],
                        cover_url,
                        book.get("year"),
                        book.get("pages"),
                        book.get("tags", ""),
                    )
                )
            conn.executemany(
                """
                INSERT INTO books
                    (title, author, genre, rating, language, description, cover_image, year, pages, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows_to_insert,
            )
            conn.commit()
        else:
            # Verify generated cover SVGs exist on disk
            existing = conn.execute("SELECT * FROM books").fetchall()
            for row in existing:
                b = dict(row)
                fname = os.path.basename(b["cover_image"])
                if not (IMAGES_DIR / fname).exists():
                    generate_cover_svg(b, fname)

        # VTU Resource Hub table (extra feature; leaves main 80-book catalog untouched)
        VTU_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vtu_resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                subject_code TEXT NOT NULL,
                subject_name TEXT NOT NULL,
                branch TEXT NOT NULL,
                semester INTEGER NOT NULL,
                scheme TEXT NOT NULL,
                resource_type TEXT NOT NULL,
                module_info TEXT DEFAULT 'Full Syllabus',
                author TEXT DEFAULT 'Faculty Notes',
                description TEXT DEFAULT '',
                file_name TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                file_size_kb REAL DEFAULT 0.0,
                file_ext TEXT DEFAULT 'pdf',
                uploaded_at TEXT NOT NULL,
                is_sample INTEGER DEFAULT 0
            )
            """
        )
        vtu_count = conn.execute("SELECT COUNT(*) FROM vtu_resources").fetchone()[0]
        if force_reseed or vtu_count == 0:
            if force_reseed:
                conn.execute("DELETE FROM vtu_resources")
                conn.execute("DELETE FROM sqlite_sequence WHERE name='vtu_resources'")
            vtu_rows = []
            for idx, res in enumerate(SAMPLE_VTU_RESOURCES, start=1):
                safe_code = res["subject_code"].lower().replace(" ", "_")
                disk_name = f"sample_{idx:02d}_{safe_code}.pdf"
                size_kb = generate_sample_vtu_pdf(res, disk_name)
                vtu_rows.append((
                    res["title"], res["subject_code"], res["subject_name"], res["branch"],
                    int(res["semester"]), res["scheme"], res["resource_type"], res["module_info"],
                    res["author"], res["description"], disk_name,
                    f"{res['subject_code']}_{res['resource_type'].replace(' ', '_')}.pdf",
                    size_kb, "pdf", "2026-12-31", 1,
                ))
            conn.executemany(
                """
                INSERT INTO vtu_resources (
                    title, subject_code, subject_name, branch, semester, scheme,
                    resource_type, module_info, author, description, file_name,
                    original_filename, file_size_kb, file_ext, uploaded_at, is_sample
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                vtu_rows,
            )
            conn.commit()
        else:
            for row in conn.execute("SELECT * FROM vtu_resources WHERE is_sample = 1").fetchall():
                rdict = dict(row)
                if not (VTU_UPLOAD_DIR / rdict["file_name"]).exists():
                    generate_sample_vtu_pdf(rdict, rdict["file_name"])


def get_all_books() -> List[Dict[str, Any]]:
    """Return every book in the database as a list of plain dicts."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM books ORDER BY rating DESC, title ASC").fetchall()
    return [dict(row) for row in rows]


def get_book_by_id(book_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single book by its primary key."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return dict(row) if row else None


def get_metadata() -> Dict[str, Any]:
    """Return available genres, authors, languages, interests, and counts."""
    books = get_all_books()
    genre_counts: Dict[str, int] = {}
    lang_counts: Dict[str, int] = {}
    authors_set = set()
    interests_set = set()

    for b in books:
        genre_counts[b["genre"]] = genre_counts.get(b["genre"], 0) + 1
        lang_counts[b["language"]] = lang_counts.get(b["language"], 0) + 1
        authors_set.add(b["author"])
        if b.get("tags"):
            for t in b["tags"].split(","):
                t_clean = t.strip()
                if t_clean:
                    interests_set.add(t_clean)

    ordered_genres = [g for g in GENRES if g in genre_counts] + sorted(
        g for g in genre_counts if g not in GENRES
    )
    primary_langs = ["English", "Hindi", "Kannada"]
    ordered_langs = [l for l in primary_langs if l in lang_counts] + sorted(
        l for l in lang_counts if l not in primary_langs
    )

    return {
        "total_books": len(books),
        "genres": ordered_genres,
        "genre_counts": genre_counts,
        "authors": sorted(authors_set),
        "languages": ordered_langs,
        "language_counts": lang_counts,
        "interests": sorted(interests_set),
        "avg_rating": round(sum(b["rating"] for b in books) / len(books), 2) if books else 0.0,
    }


def get_featured_books(limit: int = 8) -> List[Dict[str, Any]]:
    """Return a curated, genre-diverse slice of top-rated books for the homepage."""
    books = get_all_books()
    seen_genres = set()
    featured: List[Dict[str, Any]] = []
    # First pick one top book per genre (preferring a mix of languages too)
    for b in books:
        if b["genre"] not in seen_genres:
            featured.append(b)
            seen_genres.add(b["genre"])
        if len(featured) == limit:
            return featured
    # Top up if needed
    used_ids = {b["id"] for b in featured}
    for b in books:
        if b["id"] not in used_ids:
            featured.append(b)
        if len(featured) == limit:
            break
    return featured


def get_vtu_resources(
    *, q: str = "", branch: str = "", semester: int | None = None,
    scheme: str = "", resource_type: str = "",
) -> List[Dict[str, Any]]:
    clauses: List[str] = []
    params: List[Any] = []
    if branch and branch != "All":
        clauses.append("branch = ?"); params.append(branch)
    if semester is not None and 1 <= semester <= 8:
        clauses.append("semester = ?"); params.append(int(semester))
    if scheme and scheme != "All":
        clauses.append("scheme = ?"); params.append(scheme)
    if resource_type and resource_type != "All":
        clauses.append("resource_type = ?"); params.append(resource_type)
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        clauses.append(
            "(LOWER(title) LIKE ? OR LOWER(subject_code) LIKE ? OR LOWER(subject_name) LIKE ? "
            "OR LOWER(author) LIKE ? OR LOWER(description) LIKE ? OR LOWER(module_info) LIKE ?)"
        )
        params.extend([like] * 6)
    sql = "SELECT * FROM vtu_resources" + (" WHERE " + " AND ".join(clauses) if clauses else "") + " ORDER BY is_sample ASC, id DESC"
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_vtu_resource_by_id(resource_id: int) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM vtu_resources WHERE id = ?", (resource_id,)).fetchone()
    return dict(row) if row else None


def insert_vtu_resource(data: Dict[str, Any]) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO vtu_resources (
                title, subject_code, subject_name, branch, semester, scheme,
                resource_type, module_info, author, description, file_name,
                original_filename, file_size_kb, file_ext, uploaded_at, is_sample
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["title"], data["subject_code"], data["subject_name"], data["branch"],
                int(data["semester"]), data["scheme"], data["resource_type"],
                data.get("module_info", "Full Syllabus") or "Full Syllabus",
                data.get("author", "Student Upload") or "Student Upload",
                data.get("description", ""), data["file_name"], data["original_filename"],
                float(data.get("file_size_kb", 0.0)), data.get("file_ext", "pdf"),
                data["uploaded_at"], int(data.get("is_sample", 0)),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def delete_vtu_resource(resource_id: int) -> Optional[Dict[str, Any]]:
    existing = get_vtu_resource_by_id(resource_id)
    if not existing:
        return None
    with get_connection() as conn:
        conn.execute("DELETE FROM vtu_resources WHERE id = ?", (resource_id,))
        conn.commit()
    return existing


def get_vtu_metadata() -> Dict[str, Any]:
    rows = get_vtu_resources()
    branch_counts: Dict[str, int] = {}
    type_counts: Dict[str, int] = {}
    sem_counts: Dict[int, int] = {}
    for r in rows:
        branch_counts[r["branch"]] = branch_counts.get(r["branch"], 0) + 1
        type_counts[r["resource_type"]] = type_counts.get(r["resource_type"], 0) + 1
        sem_counts[r["semester"]] = sem_counts.get(r["semester"], 0) + 1
    return {
        "total_resources": len(rows),
        "branches": VTU_BRANCHES,
        "schemes": VTU_SCHEMES,
        "resource_types": VTU_RESOURCE_TYPES,
        "branch_counts": branch_counts,
        "type_counts": type_counts,
        "sem_counts": sem_counts,
        "active_branches": len(branch_counts),
        "notes_count": type_counts.get("Notes", 0),
        "textbooks_count": type_counts.get("Textbook", 0),
        "uploads_count": sum(1 for r in rows if not r.get("is_sample")),
    }


if __name__ == "__main__":
    init_db(force_reseed=True)
    meta = get_metadata()
    print(
        f"Initialized BookWise database at {DB_PATH} with "
        f"{meta['total_books']} books, {len(meta['genres'])} genres, "
        f"{len(meta['authors'])} authors, and {len(meta['languages'])} languages."
    )
