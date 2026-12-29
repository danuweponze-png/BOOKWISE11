"""
database.py — SQLite database initialization for BookWise (VTU-Only Edition).

Manages:
1. `books` table — 36 curated VTU engineering standard textbooks & reference books
   covering CSE, ISE, AI & ML, ECE, EEE, ME, CIVIL, and Basic Science (Sem 1–8),
   complete with offline VTU-branded SVG covers.
2. `vtu_resources` table — Uploadable VTU PDF/DOCX/PPTX/TXT textbooks, lecture
   notes, lab manuals, question papers, and solved answers (12 starter PDFs seeded).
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

# On read-only serverless platforms (e.g., Vercel), store writable SQLite + uploads in /tmp
if os.environ.get("VERCEL"):
    _TMP_ROOT = Path("/tmp/bookwise_vtu")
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

GENRES: List[str] = [
    "Core CS & Algorithms",
    "Databases & OS",
    "AI & Machine Learning",
    "Computer Networks",
    "Software Engineering",
    "Programming & Web",
    "Electronics & ECE",
    "Electrical & EEE",
    "Mechanical & Civil",
    "Engineering Mathematics",
    "Applied Science",
]

VTU_BRANCHES: List[str] = [
    "CSE",
    "ISE",
    "AI & ML",
    "ECE",
    "EEE",
    "ME",
    "CIVIL",
    "Basic Science",
]

VTU_SCHEMES: List[str] = ["2022 Scheme", "2021 Scheme", "2018 Scheme"]

VTU_RESOURCE_TYPES: List[str] = [
    "Textbook",
    "Notes",
    "Question Paper",
    "Lab Manual",
    "Solved Answers",
]

# Editorial color palettes per VTU subject category: (bg1, bg2, accent, ink, motif)
GENRE_PALETTES: Dict[str, tuple[str, str, str, str, str]] = {
    "Core CS & Algorithms": ("#15332B", "#0B1D18", "#E6B85C", "#F8F4EC", "grid"),
    "Databases & OS": ("#1E2B4A", "#10182B", "#6EC6CA", "#F4F8FA", "layers"),
    "AI & Machine Learning": ("#2C1E42", "#160F22", "#E2955D", "#F9F4F0", "nodes"),
    "Computer Networks": ("#12263A", "#091420", "#5CC4B8", "#EFF8F8", "orbit"),
    "Software Engineering": ("#3D3428", "#221D15", "#D9AE6C", "#FAF4E8", "frame"),
    "Programming & Web": ("#1E4D47", "#112E2B", "#F0C374", "#F5FBF9", "code"),
    "Electronics & ECE": ("#4A2622", "#261210", "#F1B37A", "#FAF3EE", "wave"),
    "Electrical & EEE": ("#3E3118", "#21190B", "#E8C55A", "#FBF7EC", "bolt"),
    "Mechanical & Civil": ("#2E3B33", "#18211C", "#DC9B56", "#F7F3EB", "gear"),
    "Engineering Mathematics": ("#242938", "#12151E", "#D9A85B", "#F5F3EE", "curve"),
    "Applied Science": ("#1B3B3A", "#0E2120", "#82C9B6", "#F2FAF8", "atom"),
}

# 36 authentic VTU Engineering Textbooks & Standard References
SAMPLE_BOOKS: List[Dict[str, Any]] = [
    # --- Core CS & Algorithms (5) ---
    {
        "title": "Introduction to Algorithms (CLRS)",
        "author": "Thomas H. Cormen",
        "genre": "Core CS & Algorithms",
        "subject_code": "BCS401",
        "branch": "CSE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.9,
        "language": "CSE",
        "year": 2022,
        "pages": 1312,
        "tags": "Algorithms & Complexity,Exam Prep & VTU PYQs,Core Theory",
        "description": "The gold-standard VTU BCS401 reference covering asymptotic analysis, divide-and-conquer, greedy strategies, dynamic programming, graph algorithms, and NP-completeness.",
    },
    {
        "title": "Fundamentals of Data Structures in C",
        "author": "Ellis Horowitz",
        "genre": "Core CS & Algorithms",
        "subject_code": "BCS304",
        "branch": "CSE",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.8,
        "language": "CSE",
        "year": 2008,
        "pages": 640,
        "tags": "Algorithms & Complexity,C / Python / Java,Lab Programs & Viva",
        "description": "Prescribed VTU BCS304 textbook covering arrays, stacks, queues, linked lists, trees, graphs, sorting, and hashing with practical C implementations.",
    },
    {
        "title": "Introduction to the Design and Analysis of Algorithms",
        "author": "Anany Levitin",
        "genre": "Core CS & Algorithms",
        "subject_code": "BCS401",
        "branch": "ISE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "ISE",
        "year": 2012,
        "pages": 592,
        "tags": "Algorithms & Complexity,Exam Prep & VTU PYQs,Core Theory",
        "description": "Highly student-friendly VTU ADA text emphasizing brute force, decrease-and-conquer, transform-and-conquer, space-time tradeoffs, and backtracking.",
    },
    {
        "title": "Introduction to Automata Theory, Languages & Computation",
        "author": "John E. Hopcroft",
        "genre": "Core CS & Algorithms",
        "subject_code": "BCS503",
        "branch": "CSE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.6,
        "language": "CSE",
        "year": 2013,
        "pages": 550,
        "tags": "Core Theory,Formulas & Derivations,Exam Prep & VTU PYQs",
        "description": "Official VTU BCS503 Theory of Computation reference explaining DFA/NFA, regular expressions, pumping lemma, CFG, PDA, and Turing machines.",
    },
    {
        "title": "Compilers: Principles, Techniques, and Tools",
        "author": "Alfred V. Aho",
        "genre": "Core CS & Algorithms",
        "subject_code": "BCS602",
        "branch": "CSE",
        "semester": 6,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "CSE",
        "year": 2014,
        "pages": 1009,
        "tags": "Core Theory,Algorithms & Complexity,System Design",
        "description": "Classic Dragon Book for VTU Compiler Design covering lexical analysis, LL/LR parsing, syntax-directed translation, intermediate code, and optimization.",
    },
    # --- Databases & OS (4) ---
    {
        "title": "Fundamentals of Database Systems",
        "author": "Ramez Elmasri",
        "genre": "Databases & OS",
        "subject_code": "BCS403",
        "branch": "CSE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.8,
        "language": "CSE",
        "year": 2016,
        "pages": 1272,
        "tags": "SQL & Normalization,System Design,Exam Prep & VTU PYQs",
        "description": "Prescribed VTU BCS403 DBMS book detailing ER modeling, relational algebra, SQL queries, normalization (1NF–BCNF), indexing, and transactions.",
    },
    {
        "title": "Database System Concepts",
        "author": "Abraham Silberschatz",
        "genre": "Databases & OS",
        "subject_code": "BCS403",
        "branch": "ISE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "ISE",
        "year": 2019,
        "pages": 1376,
        "tags": "SQL & Normalization,Core Theory,Lab Programs & Viva",
        "description": "Clear VTU database textbook covering relational design, query processing, concurrency control, crash recovery, and modern NoSQL concepts.",
    },
    {
        "title": "Operating System Concepts",
        "author": "Abraham Silberschatz",
        "genre": "Databases & OS",
        "subject_code": "BCS303",
        "branch": "CSE",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.8,
        "language": "CSE",
        "year": 2018,
        "pages": 976,
        "tags": "Operating Systems,System Design,Exam Prep & VTU PYQs",
        "description": "Standard VTU BCS303 Dinosaur Book covering processes, threads, CPU scheduling, synchronization, deadlocks, virtual memory, and file systems.",
    },
    {
        "title": "Operating Systems: Internals and Design Principles",
        "author": "William Stallings",
        "genre": "Databases & OS",
        "subject_code": "BCS303",
        "branch": "ISE",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.5,
        "language": "ISE",
        "year": 2018,
        "pages": 800,
        "tags": "Operating Systems,Core Theory,Exam Prep & VTU PYQs",
        "description": "Comprehensive OS companion focused on kernel architecture, concurrency, memory management, I/O scheduling, and Linux/Windows case studies.",
    },
    # --- AI & Machine Learning (4) ---
    {
        "title": "Artificial Intelligence: A Modern Approach",
        "author": "Stuart Russell",
        "genre": "AI & Machine Learning",
        "subject_code": "BCS515B",
        "branch": "AI & ML",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.9,
        "language": "AI & ML",
        "year": 2021,
        "pages": 1136,
        "tags": "Neural Networks & AI,Algorithms & Complexity,Core Theory",
        "description": "Core VTU AI textbook covering intelligent agents, heuristic search (A*), CSP, first-order logic, production-rule expert systems, and planning.",
    },
    {
        "title": "Machine Learning",
        "author": "Tom M. Mitchell",
        "genre": "AI & Machine Learning",
        "subject_code": "BCS602",
        "branch": "AI & ML",
        "semester": 6,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "AI & ML",
        "year": 2017,
        "pages": 432,
        "tags": "Neural Networks & AI,Formulas & Derivations,Core Theory",
        "description": "Prescribed VTU ML foundation covering decision trees, concept learning, artificial neural networks, Bayesian learning, SVM, and reinforcement learning.",
    },
    {
        "title": "Deep Learning",
        "author": "Ian Goodfellow",
        "genre": "AI & Machine Learning",
        "subject_code": "BAI701",
        "branch": "AI & ML",
        "semester": 7,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.6,
        "language": "AI & ML",
        "year": 2016,
        "pages": 800,
        "tags": "Neural Networks & AI,Formulas & Derivations,Cloud & Web Tech",
        "description": "VTU Deep Learning reference covering backpropagation, CNNs, RNNs, autoencoders, regularization, optimization, and generative models.",
    },
    {
        "title": "Python for Data Analysis & Visualization",
        "author": "Wes McKinney",
        "genre": "AI & Machine Learning",
        "subject_code": "BAI402",
        "branch": "AI & ML",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Lab Manual",
        "rating": 4.6,
        "language": "AI & ML",
        "year": 2022,
        "pages": 579,
        "tags": "C / Python / Java,Lab Programs & Viva,Neural Networks & AI",
        "description": "Hands-on VTU BAI402 lab guide covering NumPy, Pandas dataframes, data cleaning, Matplotlib, Seaborn, and practical data storytelling.",
    },
    # --- Computer Networks (3) ---
    {
        "title": "Computer Networking: A Top-Down Approach",
        "author": "James F. Kurose",
        "genre": "Computer Networks",
        "subject_code": "BCS502",
        "branch": "CSE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.8,
        "language": "CSE",
        "year": 2021,
        "pages": 800,
        "tags": "Networking Protocols,System Design,Exam Prep & VTU PYQs",
        "description": "Prescribed VTU BCS502 text walking top-down through HTTP/DNS, TCP/UDP congestion control, IPv4/IPv6 routing (OSPF/BGP), and link layer.",
    },
    {
        "title": "Data Communications and Networking",
        "author": "Behrouz A. Forouzan",
        "genre": "Computer Networks",
        "subject_code": "BCS502",
        "branch": "ISE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "ISE",
        "year": 2017,
        "pages": 1264,
        "tags": "Networking Protocols,Exam Prep & VTU PYQs,Core Theory",
        "description": "Widely loved VTU reference packed with crystal-clear diagrams on OSI layers, error detection, framing, subnetting, and switching.",
    },
    {
        "title": "Cryptography and Network Security",
        "author": "William Stallings",
        "genre": "Computer Networks",
        "subject_code": "BCS703",
        "branch": "CSE",
        "semester": 7,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.6,
        "language": "CSE",
        "year": 2020,
        "pages": 768,
        "tags": "Networking Protocols,Core Theory,Formulas & Derivations",
        "description": "VTU Network Security standard covering AES, RSA, Diffie-Hellman, SHA hashing, digital signatures, TLS/SSL, and firewall architectures.",
    },
    # --- Software Engineering (3) ---
    {
        "title": "Software Engineering: A Practitioner's Approach",
        "author": "Roger S. Pressman",
        "genre": "Software Engineering",
        "subject_code": "BCS501",
        "branch": "ISE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.5,
        "language": "ISE",
        "year": 2019,
        "pages": 704,
        "tags": "System Design,Exam Prep & VTU PYQs,Core Theory",
        "description": "Prescribed VTU BCS501 textbook covering SDLC, Agile/Scrum, SRS documentation, UML design, testing metrics, and project management.",
    },
    {
        "title": "Software Engineering",
        "author": "Ian Sommerville",
        "genre": "Software Engineering",
        "subject_code": "BCS501",
        "branch": "CSE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.6,
        "language": "CSE",
        "year": 2016,
        "pages": 816,
        "tags": "System Design,Core Theory,Exam Prep & VTU PYQs",
        "description": "Clear VTU engineering guide spanning requirements engineering, architectural patterns, dependability, DevOps, and software evolution.",
    },
    {
        "title": "Object-Oriented Modeling and Design with UML",
        "author": "Michael Blaha",
        "genre": "Software Engineering",
        "subject_code": "BIS601",
        "branch": "ISE",
        "semester": 6,
        "scheme": "2022 Scheme",
        "resource_type": "Notes",
        "rating": 4.3,
        "language": "ISE",
        "year": 2011,
        "pages": 496,
        "tags": "System Design,Lab Programs & Viva,Exam Prep & VTU PYQs",
        "description": "Practical UML class, sequence, state, and activity diagram reference ideal for VTU software architecture and mini-project reports.",
    },
    # --- Programming & Web (4) ---
    {
        "title": "Java: The Complete Reference",
        "author": "Herbert Schildt",
        "genre": "Programming & Web",
        "subject_code": "BCS306A",
        "branch": "CSE",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "CSE",
        "year": 2021,
        "pages": 1280,
        "tags": "C / Python / Java,Lab Programs & Viva,System Design",
        "description": "Prescribed VTU OOP with Java reference covering classes, inheritance, interfaces, exceptions, multithreading, generics, and collections.",
    },
    {
        "title": "Programming in ANSI C",
        "author": "E. Balagurusamy",
        "genre": "Programming & Web",
        "subject_code": "BPOPS103",
        "branch": "Basic Science",
        "semester": 1,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.6,
        "language": "Basic Science",
        "year": 2019,
        "pages": 572,
        "tags": "C / Python / Java,Lab Programs & Viva,Exam Prep & VTU PYQs",
        "description": "Popular first-year VTU C programming textbook with solved examples covering loops, arrays, functions, pointers, structures, and file handling.",
    },
    {
        "title": "Web Programming: HTML5, CSS3, JS & Flask",
        "author": "Chris Bates",
        "genre": "Programming & Web",
        "subject_code": "BCS601",
        "branch": "ISE",
        "semester": 6,
        "scheme": "2022 Scheme",
        "resource_type": "Notes",
        "rating": 4.4,
        "language": "ISE",
        "year": 2018,
        "pages": 640,
        "tags": "Cloud & Web Tech,Lab Programs & Viva,C / Python / Java",
        "description": "Full-stack VTU web technology guide covering semantic HTML5, responsive CSS, DOM JavaScript, REST APIs, Flask/Django, and SQLite.",
    },
    {
        "title": "Cloud Computing: Concepts, Technology & Architecture",
        "author": "Thomas Erl",
        "genre": "Programming & Web",
        "subject_code": "BCS702",
        "branch": "CSE",
        "semester": 7,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.5,
        "language": "CSE",
        "year": 2015,
        "pages": 528,
        "tags": "Cloud & Web Tech,System Design,Exam Prep & VTU PYQs",
        "description": "VTU Cloud Computing text exploring virtualization, IaaS/PaaS/SaaS, containers, load balancing, multi-tenancy, and cloud security.",
    },
    # --- Electronics & ECE (4) ---
    {
        "title": "Digital Signal Processing",
        "author": "Alan V. Oppenheim",
        "genre": "Electronics & ECE",
        "subject_code": "BEC502",
        "branch": "ECE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.8,
        "language": "ECE",
        "year": 2014,
        "pages": 1120,
        "tags": "Circuits & Signals,Formulas & Derivations,Exam Prep & VTU PYQs",
        "description": "Premier VTU BEC502 DSP text on discrete-time signals, Z-transforms, DFT/FFT butterflies, IIR Butterworth/Chebyshev, and FIR filter design.",
    },
    {
        "title": "Microelectronic Circuits",
        "author": "Adel S. Sedra",
        "genre": "Electronics & ECE",
        "subject_code": "BEC304",
        "branch": "ECE",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "ECE",
        "year": 2020,
        "pages": 1440,
        "tags": "Circuits & Signals,Formulas & Derivations,Core Theory",
        "description": "Standard VTU analog & electronic circuits textbook covering diodes, BJTs, MOSFETs, op-amps, differential amplifiers, and oscillators.",
    },
    {
        "title": "ARM System Developer's Guide",
        "author": "Andrew N. Sloss",
        "genre": "Electronics & ECE",
        "subject_code": "BCS402",
        "branch": "CSE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.6,
        "language": "CSE",
        "year": 2015,
        "pages": 704,
        "tags": "Circuits & Signals,Lab Programs & Viva,Operating Systems",
        "description": "VTU Microcontrollers & Embedded Systems guide explaining ARM architecture, assembly instruction sets, interrupts, and embedded C labs.",
    },
    {
        "title": "Communication Systems",
        "author": "Simon Haykin",
        "genre": "Electronics & ECE",
        "subject_code": "BEC401",
        "branch": "ECE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.5,
        "language": "ECE",
        "year": 2016,
        "pages": 816,
        "tags": "Circuits & Signals,Formulas & Derivations,Exam Prep & VTU PYQs",
        "description": "Prescribed VTU ECE text on AM/FM modulation, PCM, digital modulation (ASK/PSK/FSK), noise analysis, and information theory.",
    },
    # --- Electrical & EEE (2) ---
    {
        "title": "Electric Machinery",
        "author": "A.E. Fitzgerald",
        "genre": "Electrical & EEE",
        "subject_code": "BEE401",
        "branch": "EEE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.6,
        "language": "EEE",
        "year": 2017,
        "pages": 720,
        "tags": "Circuits & Signals,Formulas & Derivations,Exam Prep & VTU PYQs",
        "description": "Classic VTU EEE reference on transformers, DC motors/generators, synchronous machines, and three-phase induction motors.",
    },
    {
        "title": "Power System Analysis",
        "author": "John J. Grainger",
        "genre": "Electrical & EEE",
        "subject_code": "BEE502",
        "branch": "EEE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.5,
        "language": "EEE",
        "year": 2016,
        "pages": 787,
        "tags": "Formulas & Derivations,Core Theory,Exam Prep & VTU PYQs",
        "description": "Comprehensive VTU EEE textbook covering per-unit modeling, Y-bus/Z-bus, load flow analysis, symmetrical faults, and power stability.",
    },
    # --- Mechanical & Civil (2) ---
    {
        "title": "Engineering Thermodynamics",
        "author": "P.K. Nag",
        "genre": "Mechanical & Civil",
        "subject_code": "BME301",
        "branch": "ME",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "ME",
        "year": 2017,
        "pages": 872,
        "tags": "Formulas & Derivations,Exam Prep & VTU PYQs,Core Theory",
        "description": "Widely prescribed VTU ME textbook covering laws of thermodynamics, entropy, pure substances, Rankine/Brayton cycles, and solved numericals.",
    },
    {
        "title": "Strength of Materials",
        "author": "S.S. Bhavikatti",
        "genre": "Mechanical & Civil",
        "subject_code": "BCV301",
        "branch": "CIVIL",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.5,
        "language": "CIVIL",
        "year": 2018,
        "pages": 640,
        "tags": "Formulas & Derivations,Exam Prep & VTU PYQs,Core Theory",
        "description": "Clear VTU Civil & Mechanical text covering stress-strain, SFD/BMD, bending and shear stresses, torsion, and columns.",
    },
    # --- Engineering Mathematics (3) ---
    {
        "title": "Higher Engineering Mathematics",
        "author": "B.S. Grewal",
        "genre": "Engineering Mathematics",
        "subject_code": "BMATS101",
        "branch": "Basic Science",
        "semester": 1,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.9,
        "language": "Basic Science",
        "year": 2020,
        "pages": 1350,
        "tags": "Formulas & Derivations,Exam Prep & VTU PYQs,Core Theory",
        "description": "The must-have VTU mathematics textbook spanning calculus, linear algebra, ODEs, Laplace/Fourier transforms, PDEs, and numerical methods.",
    },
    {
        "title": "Discrete Mathematical Structures",
        "author": "Ralph P. Grimaldi",
        "genre": "Engineering Mathematics",
        "subject_code": "BCS301",
        "branch": "CSE",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.6,
        "language": "CSE",
        "year": 2019,
        "pages": 1008,
        "tags": "Formulas & Derivations,Algorithms & Complexity,Exam Prep & VTU PYQs",
        "description": "Prescribed VTU DMS text covering propositional logic, induction, counting, relations, posets, graph theory, and generating functions.",
    },
    {
        "title": "Advanced Engineering Mathematics",
        "author": "Erwin Kreyszig",
        "genre": "Engineering Mathematics",
        "subject_code": "BMATS201",
        "branch": "Basic Science",
        "semester": 2,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.7,
        "language": "Basic Science",
        "year": 2015,
        "pages": 1280,
        "tags": "Formulas & Derivations,Core Theory,Exam Prep & VTU PYQs",
        "description": "Global engineering math standard recommended by VTU for vector calculus, complex analysis, probability, and linear systems.",
    },
    # --- Applied Science (2) ---
    {
        "title": "A Textbook of Engineering Physics",
        "author": "M.N. Avadhanulu",
        "genre": "Applied Science",
        "subject_code": "BPHYS102",
        "branch": "Basic Science",
        "semester": 1,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.4,
        "language": "Basic Science",
        "year": 2019,
        "pages": 820,
        "tags": "Formulas & Derivations,Exam Prep & VTU PYQs,Lab Programs & Viva",
        "description": "VTU first-year physics text covering lasers, optical fibers, quantum mechanics, superconductivity, and semiconductor physics.",
    },
    {
        "title": "A Textbook of Engineering Chemistry",
        "author": "P.C. Jain",
        "genre": "Applied Science",
        "subject_code": "BCHES102",
        "branch": "Basic Science",
        "semester": 2,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "rating": 4.3,
        "language": "Basic Science",
        "year": 2018,
        "pages": 790,
        "tags": "Formulas & Derivations,Exam Prep & VTU PYQs,Core Theory",
        "description": "Prescribed VTU chemistry reference on electrochemistry, battery technology, corrosion science, polymers, nanomaterials, and water chemistry.",
    },
]

# 12 real downloadable starter VTU PDFs inside uploads/vtu/
SAMPLE_VTU_RESOURCES: List[Dict[str, Any]] = [
    {
        "title": "Analysis & Design of Algorithms — Complete Notes",
        "subject_code": "BCS401",
        "subject_name": "Analysis & Design of Algorithms",
        "branch": "CSE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Notes",
        "module_info": "Modules 1–5",
        "author": "Dept. of CSE Faculty Notes",
        "description": "Concise module-wise notes covering asymptotic notation, divide & conquer, greedy algorithms, dynamic programming, backtracking, and NP-completeness.",
    },
    {
        "title": "Data Structures and Applications Textbook Summary",
        "subject_code": "BCS304",
        "subject_name": "Data Structures and Applications",
        "branch": "CSE",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "module_info": "Modules 1–5",
        "author": "Ellis Horowitz Reference Notes",
        "description": "Structured reference companion on stacks, queues, linked lists, trees, graphs, hashing, and C implementations aligned to VTU BCS304.",
    },
    {
        "title": "Database Management Systems — Module Notes",
        "subject_code": "BCS403",
        "subject_name": "Database Management Systems",
        "branch": "CSE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Notes",
        "module_info": "Modules 1–5",
        "author": "VTU Study Circle",
        "description": "ER diagrams, relational algebra, SQL queries, normalization (1NF–BCNF), transaction concurrency control, and recovery protocols.",
    },
    {
        "title": "Operating Systems — Previous Solved Papers",
        "subject_code": "BCS303",
        "subject_name": "Operating Systems",
        "branch": "CSE",
        "semester": 3,
        "scheme": "2022 Scheme",
        "resource_type": "Solved Answers",
        "module_info": "2022–2025 Exams",
        "author": "Academic Exam Archive",
        "description": "Important VTU exam questions with step-by-step solutions on CPU scheduling, deadlocks, semaphores, paging, and disk scheduling.",
    },
    {
        "title": "Microcontrollers & Embedded Systems Lab Manual",
        "subject_code": "BCS402",
        "subject_name": "Microcontrollers",
        "branch": "CSE",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Lab Manual",
        "module_info": "Experiments 1–10",
        "author": "Embedded Systems Lab",
        "description": "ARM7 / Cortex assembly & embedded C lab programs with algorithms, pin diagrams, expected outputs, and viva questions.",
    },
    {
        "title": "Computer Networks — Exam Preparation Notes",
        "subject_code": "BCS502",
        "subject_name": "Computer Networks",
        "branch": "CSE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Notes",
        "module_info": "Modules 1–5",
        "author": "ISE & CSE Study Notes",
        "description": "OSI vs TCP/IP layers, framing, sliding window protocols, IPv4 subnetting, OSPF/BGP routing, TCP congestion control, and DNS/HTTP.",
    },
    {
        "title": "Artificial Intelligence — Expert Systems & Search",
        "subject_code": "BCS515B",
        "subject_name": "Artificial Intelligence",
        "branch": "AI & ML",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Textbook",
        "module_info": "Modules 1–5",
        "author": "AI & ML Dept. Reference",
        "description": "Informed/uninformed search (BFS, A*), first-order logic, production-rule expert systems, forward/backward chaining, and planning.",
    },
    {
        "title": "Software Engineering & Project Management",
        "subject_code": "BCS501",
        "subject_name": "Software Engineering & Project Management",
        "branch": "ISE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Notes",
        "module_info": "Modules 1–5",
        "author": "ISE Faculty Archive",
        "description": "SDLC models, Agile/Scrum workflows, SRS documentation, UML design, testing strategies, COCOMO estimation, and risk management.",
    },
    {
        "title": "Theory of Computation — Model Question Paper",
        "subject_code": "BCS503",
        "subject_name": "Theory of Computation",
        "branch": "CSE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Question Paper",
        "module_info": "Full Syllabus",
        "author": "VTU Model Paper Set",
        "description": "Practice question paper covering DFA/NFA conversions, regular expressions, CFG, PDA, Turing machines, and decidability.",
    },
    {
        "title": "Mathematics-I for CSE Stream — Formula Handbook",
        "subject_code": "BMATS101",
        "subject_name": "Mathematics-I for CSE Stream",
        "branch": "Basic Science",
        "semester": 1,
        "scheme": "2022 Scheme",
        "resource_type": "Notes",
        "module_info": "Modules 1–5",
        "author": "First-Year Science Cell",
        "description": "Quick-revision handbook covering polar curves, partial differentiation, ODEs, linear algebra, eigenvalues, and modular arithmetic.",
    },
    {
        "title": "Digital Signal Processing — Reference Notes",
        "subject_code": "BEC502",
        "subject_name": "Digital Signal Processing",
        "branch": "ECE",
        "semester": 5,
        "scheme": "2022 Scheme",
        "resource_type": "Notes",
        "module_info": "Modules 1–4",
        "author": "Dept. of ECE Notes",
        "description": "DFT properties, FFT butterfly structures, IIR Butterworth/Chebyshev filters, FIR window design, and solved numericals.",
    },
    {
        "title": "Data Visualization & Python Lab Guide",
        "subject_code": "BAI402",
        "subject_name": "Data Visualization with Python",
        "branch": "AI & ML",
        "semester": 4,
        "scheme": "2022 Scheme",
        "resource_type": "Lab Manual",
        "module_info": "All Lab Exercises",
        "author": "AI & ML Lab Team",
        "description": "Hands-on Matplotlib, Seaborn, Plotly, and Pandas visualization workflows formatted for VTU practical assessments.",
    },
]


def _wrap_text(text: str, max_chars: int = 17, max_lines: int = 3) -> List[str]:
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
    used = sum(len(l.split()) for l in lines)
    if used < len(words):
        tail = " ".join(words[used:])
        if len(lines[-1]) + 1 + len(tail) <= max_chars + 4:
            lines[-1] = f"{lines[-1]} {tail}"
        else:
            lines[-1] = lines[-1][: max_chars - 1].rstrip() + "…"
    return lines[:max_lines]


def _motif_svg(motif: str, accent: str) -> str:
    if motif == "grid":
        return (
            f'<rect x="176" y="42" width="32" height="32" rx="4" fill="{accent}" opacity="0.24"/>'
            f'<rect x="218" y="42" width="32" height="32" rx="4" fill="none" stroke="{accent}" stroke-width="1.3" opacity="0.55"/>'
            f'<rect x="176" y="84" width="32" height="32" rx="4" fill="none" stroke="{accent}" stroke-width="1.3" opacity="0.45"/>'
            f'<rect x="218" y="84" width="32" height="32" rx="4" fill="{accent}" opacity="0.4"/>'
            f'<line x1="192" y1="74" x2="234" y2="84" stroke="{accent}" stroke-width="1.3" opacity="0.7"/>'
        )
    if motif == "layers":
        return (
            f'<ellipse cx="212" cy="54" rx="44" ry="12" fill="{accent}" opacity="0.3"/>'
            f'<path d="M168 54 L168 82 A44 12 0 0 0 256 82 L256 54" fill="{accent}" opacity="0.14"/>'
            f'<path d="M168 82 L168 110 A44 12 0 0 0 256 110 L256 82" fill="{accent}" opacity="0.22"/>'
            f'<ellipse cx="212" cy="82" rx="44" ry="12" fill="none" stroke="{accent}" stroke-width="1.2" opacity="0.55"/>'
        )
    if motif == "nodes":
        return (
            f'<line x1="172" y1="54" x2="218" y2="78" stroke="{accent}" stroke-width="1.2" opacity="0.55"/>'
            f'<line x1="172" y1="108" x2="218" y2="78" stroke="{accent}" stroke-width="1.2" opacity="0.55"/>'
            f'<line x1="218" y1="78" x2="258" y2="54" stroke="{accent}" stroke-width="1.2" opacity="0.55"/>'
            f'<line x1="218" y1="78" x2="258" y2="108" stroke="{accent}" stroke-width="1.2" opacity="0.55"/>'
            f'<circle cx="172" cy="54" r="7" fill="{accent}" opacity="0.65"/>'
            f'<circle cx="172" cy="108" r="7" fill="{accent}" opacity="0.45"/>'
            f'<circle cx="218" cy="78" r="10" fill="{accent}" opacity="0.82"/>'
            f'<circle cx="258" cy="54" r="6" fill="{accent}" opacity="0.5"/>'
            f'<circle cx="258" cy="108" r="6" fill="{accent}" opacity="0.7"/>'
        )
    if motif == "orbit":
        return (
            f'<ellipse cx="208" cy="84" rx="58" ry="22" transform="rotate(-20 208 84)" fill="none" stroke="{accent}" stroke-width="1.3" opacity="0.55"/>'
            f'<ellipse cx="208" cy="84" rx="40" ry="15" transform="rotate(24 208 84)" fill="none" stroke="{accent}" stroke-width="1" opacity="0.38"/>'
            f'<circle cx="208" cy="84" r="14" fill="{accent}" opacity="0.28"/>'
            f'<circle cx="258" cy="66" r="4.5" fill="{accent}" opacity="0.9"/>'
        )
    if motif == "wave":
        return (
            f'<path d="M150 84 Q168 38 186 84 T222 84 T258 84" fill="none" stroke="{accent}" stroke-width="2.2" opacity="0.75"/>'
            f'<path d="M150 96 Q168 62 186 96 T222 96 T258 96" fill="none" stroke="{accent}" stroke-width="1.2" opacity="0.4"/>'
            f'<line x1="150" y1="84" x2="262" y2="84" stroke="{accent}" stroke-width="0.8" opacity="0.3"/>'
        )
    if motif == "curve":
        return (
            f'<path d="M158 118 C184 114, 198 52, 260 44" fill="none" stroke="{accent}" stroke-width="2.2" opacity="0.8"/>'
            f'<line x1="158" y1="118" x2="262" y2="118" stroke="{accent}" stroke-width="1" opacity="0.4"/>'
            f'<line x1="158" y1="118" x2="158" y2="40" stroke="{accent}" stroke-width="1" opacity="0.4"/>'
        )
    if motif == "bolt":
        return (
            f'<polygon points="222,36 184,88 210,88 198,128 242,74 214,74" fill="{accent}" opacity="0.62"/>'
            f'<circle cx="212" cy="82" r="40" fill="none" stroke="{accent}" stroke-width="1" opacity="0.28"/>'
        )
    if motif == "gear":
        return (
            f'<circle cx="212" cy="82" r="32" fill="none" stroke="{accent}" stroke-width="6" stroke-dasharray="10 8" opacity="0.48"/>'
            f'<circle cx="212" cy="82" r="14" fill="{accent}" opacity="0.35"/>'
        )
    if motif == "code":
        return (
            f'<path d="M188 62 L166 84 L188 106" fill="none" stroke="{accent}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" opacity="0.72"/>'
            f'<path d="M234 62 L256 84 L234 106" fill="none" stroke="{accent}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" opacity="0.72"/>'
            f'<line x1="218" y1="54" x2="204" y2="114" stroke="{accent}" stroke-width="2.2" stroke-linecap="round" opacity="0.5"/>'
        )
    if motif == "atom":
        return (
            f'<ellipse cx="212" cy="84" rx="44" ry="15" transform="rotate(30 212 84)" fill="none" stroke="{accent}" stroke-width="1.3" opacity="0.55"/>'
            f'<ellipse cx="212" cy="84" rx="44" ry="15" transform="rotate(-30 212 84)" fill="none" stroke="{accent}" stroke-width="1.3" opacity="0.55"/>'
            f'<circle cx="212" cy="84" r="6" fill="{accent}" opacity="0.85"/>'
        )
    return (
        f'<rect x="172" y="40" width="84" height="84" rx="8" fill="none" stroke="{accent}" stroke-width="1.5" opacity="0.48"/>'
        f'<line x1="186" y1="64" x2="242" y2="64" stroke="{accent}" stroke-width="2" opacity="0.65"/>'
        f'<line x1="186" y1="84" x2="230" y2="84" stroke="{accent}" stroke-width="1.5" opacity="0.45"/>'
        f'<line x1="186" y1="102" x2="218" y2="102" stroke="{accent}" stroke-width="1.5" opacity="0.35"/>'
    )


def generate_cover_svg(book: Dict[str, Any], filename: str) -> str:
    """Create a crisp VTU-branded SVG textbook cover saved in static/images/."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    bg1, bg2, accent, ink, motif = GENRE_PALETTES.get(
        book["genre"], ("#1B4D3E", "#0F2B22", "#E6B85C", "#FAF6EE", "frame")
    )
    digest = hashlib.md5(f"{book['title']}_{book.get('subject_code','')}".encode("utf-8")).hexdigest()
    grad_id = f"vtu_{digest[:8]}"

    title_lines = _wrap_text(book["title"], max_chars=16, max_lines=3)
    font_size = 24 if len(title_lines) <= 2 else 21
    line_height = font_size + 6
    start_y = 228 - ((len(title_lines) - 1) * (line_height // 2))

    title_tspans = "\n".join(
        f'    <tspan x="28" y="{start_y + i * line_height}">{html.escape(line)}</tspan>'
        for i, line in enumerate(title_lines)
    )
    code_label = html.escape((book.get("subject_code") or "VTU").upper())
    branch_label = html.escape((book.get("branch") or book.get("language") or "VTU").upper())
    sem_label = f"SEM {book.get('semester', '-')}"
    author_text = html.escape(book["author"].upper())
    if len(author_text) > 26:
        author_text = author_text[:24].rstrip() + "…"
    scheme_label = html.escape((book.get("scheme") or "2022 Scheme").upper())

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 420" width="300" height="420" role="img" aria-label="{html.escape(book['title'])} VTU cover">
  <defs>
    <linearGradient id="{grad_id}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{bg1}"/>
      <stop offset="100%" stop-color="{bg2}"/>
    </linearGradient>
  </defs>
  <rect width="300" height="420" fill="url(#{grad_id})"/>
  <rect x="0" y="0" width="12" height="420" fill="#000000" opacity="0.24"/>
  <line x1="14" y1="0" x2="14" y2="420" stroke="#FFFFFF" stroke-width="1" opacity="0.1"/>
  <rect x="20" y="20" width="260" height="380" rx="2" fill="none" stroke="{accent}" stroke-width="0.9" opacity="0.34"/>
  {_motif_svg(motif, accent)}
  <rect x="28" y="34" width="84" height="24" rx="5" fill="{accent}"/>
  <text x="70" y="50" text-anchor="middle" font-family="monospace" font-size="11.5" fill="#131D18" font-weight="700">{code_label}</text>
  <text x="28" y="79" font-family="-apple-system, 'Segoe UI', Arial, sans-serif" font-size="10" letter-spacing="1.6" fill="{accent}" font-weight="700">{branch_label} · {sem_label}</text>
  <line x1="28" y1="166" x2="78" y2="166" stroke="{accent}" stroke-width="2" opacity="0.88"/>
  <text font-family="Georgia, 'Times New Roman', serif" font-size="{font_size}" font-weight="700" fill="{ink}">
{title_tspans}
  </text>
  <line x1="28" y1="312" x2="272" y2="312" stroke="{accent}" stroke-width="0.7" opacity="0.35"/>
  <text x="28" y="339" font-family="-apple-system, 'Segoe UI', Arial, sans-serif" font-size="11" letter-spacing="1.2" fill="{ink}" opacity="0.92" font-weight="600">{author_text}</text>
  <text x="28" y="376" font-family="-apple-system, 'Segoe UI', Arial, sans-serif" font-size="9.5" letter-spacing="1.4" fill="{accent}" opacity="0.9">VTU · {scheme_label}</text>
</svg>
"""
    (IMAGES_DIR / filename).write_text(svg, encoding="utf-8")
    return f"/static/images/{filename}"


def _pdf_escape(text: str) -> str:
    ascii_text = text.encode("ascii", "replace").decode("ascii")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_pdf_lines(text: str, width: int = 76) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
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
    """Generate a real, valid, browser-previewable PDF starter document in pure Python."""
    VTU_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    lines: List[tuple[str, int, str]] = [
        ("F2", 18, "BookWise VTU  |  Books & Notes Vault"),
        ("F1", 10, "Visvesvaraya Technological University  -  Starter Study Reference"),
        ("F1", 10, "-" * 78),
        ("F2", 14, resource["title"]),
        ("F1", 11, f"Subject Code : {resource['subject_code']}"),
        ("F1", 11, f"Subject Name : {resource['subject_name']}"),
        ("F1", 11, f"Branch / Sem : {resource['branch']}  |  Semester {resource['semester']}  |  {resource['scheme']}"),
        ("F1", 11, f"Resource Type: {resource['resource_type']}  |  Coverage: {resource['module_info']}"),
        ("F1", 11, f"Author/Source: {resource['author']}"),
        ("F1", 10, "-" * 78),
        ("F2", 12, "Syllabus Focus & Overview"),
    ]
    for wrapped in _wrap_pdf_lines(resource["description"], width=74):
        lines.append(("F1", 11, wrapped))

    lines.extend(
        [
            ("F1", 10, ""),
            ("F2", 12, "Official VTU Study Links"),
            ("F1", 10, "Main Portal      : https://vtu.ac.in/"),
            ("F1", 10, "Scheme/Syllabus  : https://vtu.ac.in/en/b-e-scheme-syllabus/"),
            ("F1", 10, "Results Portal   : https://results.vtu.ac.in/"),
            ("F1", 10, "e-Shikshana      : https://eshikshana.vtu.ac.in/"),
            ("F1", 10, "VTU Consortium   : https://consortium.vtu.ac.in/"),
            ("F1", 10, ""),
            ("F1", 9, "Note: Starter PDF auto-generated by BookWise VTU. Upload full textbooks"),
            ("F1", 9, "or handwritten PDF/DOCX/PPTX notes anytime at /vtu."),
        ]
    )

    content_ops = ["BT"]
    y = 758
    for font_key, font_size, line_text in lines:
        safe = _pdf_escape(line_text)
        content_ops.append(f"/{font_key} {font_size} Tf")
        content_ops.append(f"1 0 0 1 54 {y} Tm")
        content_ops.append(f"({safe}) Tj")
        y -= int(font_size * 1.65)
        if y < 60:
            break
    content_ops.append("ET")
    stream_bytes = "\n".join(content_ops).encode("ascii")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
        f"6 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
        + stream_bytes
        + b"\nendstream\nendobj\n",
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )

    out_path = VTU_UPLOAD_DIR / filename
    out_path.write_bytes(bytes(buf))
    return round(len(buf) / 1024.0, 1)


def get_connection() -> sqlite3.Connection:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _clear_old_svgs() -> None:
    if IMAGES_DIR.exists():
        for old in IMAGES_DIR.glob("cover_*.svg"):
            try:
                old.unlink()
            except OSError:
                pass


def init_db(force_reseed: bool = False) -> None:
    """Create tables and seed VTU-only textbooks, SVG covers, and starter PDFs."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    VTU_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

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
                tags TEXT DEFAULT '',
                subject_code TEXT DEFAULT '',
                branch TEXT DEFAULT 'CSE',
                semester INTEGER DEFAULT 4,
                scheme TEXT DEFAULT '2022 Scheme',
                resource_type TEXT DEFAULT 'Textbook'
            )
            """
        )

        # Ensure VTU columns exist if upgrading an older schema
        existing_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(books)").fetchall()
        }
        for col, col_def in [
            ("year", "INTEGER"),
            ("pages", "INTEGER"),
            ("tags", "TEXT DEFAULT ''"),
            ("subject_code", "TEXT DEFAULT ''"),
            ("branch", "TEXT DEFAULT 'CSE'"),
            ("semester", "INTEGER DEFAULT 4"),
            ("scheme", "TEXT DEFAULT '2022 Scheme'"),
            ("resource_type", "TEXT DEFAULT 'Textbook'"),
        ]:
            if col not in existing_cols:
                conn.execute(f"ALTER TABLE books ADD COLUMN {col} {col_def}")

        # Auto-migrate if non-VTU books (empty subject_code) are still present
        non_vtu_count = conn.execute(
            "SELECT COUNT(*) FROM books WHERE subject_code IS NULL OR subject_code = ''"
        ).fetchone()[0]
        count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]

        if force_reseed or count == 0 or non_vtu_count > 0:
            _clear_old_svgs()
            conn.execute("DELETE FROM books")
            conn.execute("DELETE FROM sqlite_sequence WHERE name='books'")
            rows_to_insert = []
            for idx, book in enumerate(SAMPLE_BOOKS, start=1):
                fname = f"cover_vtu_{idx:02d}.svg"
                cover_url = generate_cover_svg(book, fname)
                rows_to_insert.append(
                    (
                        book["title"],
                        book["author"],
                        book["genre"],
                        float(book["rating"]),
                        book["branch"],  # store branch in `language` for schema compatibility
                        book["description"],
                        cover_url,
                        book.get("year"),
                        book.get("pages"),
                        book.get("tags", ""),
                        book["subject_code"],
                        book["branch"],
                        int(book["semester"]),
                        book["scheme"],
                        book.get("resource_type", "Textbook"),
                    )
                )
            conn.executemany(
                """
                INSERT INTO books (
                    title, author, genre, rating, language, description, cover_image,
                    year, pages, tags, subject_code, branch, semester, scheme, resource_type
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows_to_insert,
            )
            conn.commit()
        else:
            for row in conn.execute("SELECT * FROM books").fetchall():
                b = dict(row)
                fname = os.path.basename(b["cover_image"])
                if not (IMAGES_DIR / fname).exists():
                    generate_cover_svg(b, fname)

        # VTU downloadable/uploadable resources table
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
                vtu_rows.append(
                    (
                        res["title"],
                        res["subject_code"],
                        res["subject_name"],
                        res["branch"],
                        int(res["semester"]),
                        res["scheme"],
                        res["resource_type"],
                        res["module_info"],
                        res["author"],
                        res["description"],
                        disk_name,
                        f"{res['subject_code']}_{res['resource_type'].replace(' ', '_')}.pdf",
                        size_kb,
                        "pdf",
                        "2026-12-29",
                        1,
                    )
                )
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


# ---------------------------------------------------------------------------
# VTU Textbooks Queries
# ---------------------------------------------------------------------------

def get_all_books() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM books ORDER BY rating DESC, title ASC").fetchall()
    return [dict(row) for row in rows]


def get_book_by_id(book_id: int) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return dict(row) if row else None


def get_metadata() -> Dict[str, Any]:
    books = get_all_books()
    genre_counts: Dict[str, int] = {}
    branch_counts: Dict[str, int] = {}
    authors_set = set()
    interests_set = set()

    for b in books:
        genre_counts[b["genre"]] = genre_counts.get(b["genre"], 0) + 1
        branch_key = b.get("branch") or b["language"]
        branch_counts[branch_key] = branch_counts.get(branch_key, 0) + 1
        authors_set.add(b["author"])
        if b.get("tags"):
            for t in b["tags"].split(","):
                tc = t.strip()
                if tc:
                    interests_set.add(tc)

    ordered_genres = [g for g in GENRES if g in genre_counts] + sorted(
        g for g in genre_counts if g not in GENRES
    )
    ordered_branches = [br for br in VTU_BRANCHES if br in branch_counts] + sorted(
        br for br in branch_counts if br not in VTU_BRANCHES
    )

    return {
        "total_books": len(books),
        "genres": ordered_genres,
        "genre_counts": genre_counts,
        "authors": sorted(authors_set),
        "languages": ordered_branches,  # branch list aliased for engine compatibility
        "language_counts": branch_counts,
        "branches": ordered_branches,
        "branch_counts": branch_counts,
        "interests": sorted(interests_set),
        "avg_rating": round(sum(b["rating"] for b in books) / len(books), 2) if books else 0.0,
    }


def get_featured_books(limit: int = 8) -> List[Dict[str, Any]]:
    books = get_all_books()
    seen_genres = set()
    featured: List[Dict[str, Any]] = []
    for b in books:
        if b["genre"] not in seen_genres:
            featured.append(b)
            seen_genres.add(b["genre"])
        if len(featured) == limit:
            return featured
    used = {b["id"] for b in featured}
    for b in books:
        if b["id"] not in used:
            featured.append(b)
        if len(featured) == limit:
            break
    return featured


# ---------------------------------------------------------------------------
# VTU Uploaded Notes & PDFs CRUD Helpers
# ---------------------------------------------------------------------------

def get_vtu_resources(
    *,
    q: str = "",
    branch: str = "",
    semester: int | None = None,
    scheme: str = "",
    resource_type: str = "",
) -> List[Dict[str, Any]]:
    clauses: List[str] = []
    params: List[Any] = []

    if branch and branch != "All":
        clauses.append("branch = ?")
        params.append(branch)
    if semester is not None and 1 <= semester <= 8:
        clauses.append("semester = ?")
        params.append(int(semester))
    if scheme and scheme != "All":
        clauses.append("scheme = ?")
        params.append(scheme)
    if resource_type and resource_type != "All":
        clauses.append("resource_type = ?")
        params.append(resource_type)
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        clauses.append(
            "(LOWER(title) LIKE ? OR LOWER(subject_code) LIKE ? OR LOWER(subject_name) LIKE ? "
            "OR LOWER(author) LIKE ? OR LOWER(description) LIKE ? OR LOWER(module_info) LIKE ?)"
        )
        params.extend([like, like, like, like, like, like])

    sql = "SELECT * FROM vtu_resources"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY is_sample ASC, id DESC"

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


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
                data["title"],
                data["subject_code"],
                data["subject_name"],
                data["branch"],
                int(data["semester"]),
                data["scheme"],
                data["resource_type"],
                data.get("module_info", "Full Syllabus") or "Full Syllabus",
                data.get("author", "Student Upload") or "Student Upload",
                data.get("description", ""),
                data["file_name"],
                data["original_filename"],
                float(data.get("file_size_kb", 0.0)),
                data.get("file_ext", "pdf"),
                data["uploaded_at"],
                int(data.get("is_sample", 0)),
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
    vmeta = get_vtu_metadata()
    print(
        f"Re-seeded BookWise VTU-Only database with {meta['total_books']} VTU textbooks/references "
        f"({len(meta['genres'])} categories, {len(meta['branches'])} branches) and "
        f"{vmeta['total_resources']} downloadable VTU PDFs."
    )
