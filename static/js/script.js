/* ============================================================================
   BookWise — Interactive Frontend Behavior
   - Sticky nav & mobile menu
   - Smooth scroll reveal animations
   - Random Book Discovery modal (/api/random)
   - Quick-view book modal on Homepage
   - Preferences builder live profile summary & searchable checklists
   - Recommendations page instant search, filter, sort & "Why Recommended?"
   - How It Works live IF-THEN Rule Evaluation Simulator (/api/simulate)
   ============================================================================ */

document.addEventListener("DOMContentLoaded", () => {
  initHeaderAndNav();
  initScrollReveal();
  initModals();
  initQuickView();
  initRandomDiscovery();
  initPreferencesPage();
  initRecommendationsPage();
  initRuleSimulator();
  initAgentDrawer();
  initVtuHub();
  initFlashDismiss();
});

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str == null ? "" : String(str);
  return div.innerHTML;
}

/* ---------- Header & Mobile Nav ---------- */
function initHeaderAndNav() {
  const header = document.getElementById("siteHeader");
  const toggle = document.getElementById("navToggle");
  const nav = document.getElementById("mainNav");

  if (header) {
    window.addEventListener(
      "scroll",
      () => {
        header.classList.toggle("scrolled", window.scrollY > 12);
      },
      { passive: true }
    );
  }

  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }
}

/* ---------- Reveal Animations ---------- */
function initScrollReveal() {
  const items = document.querySelectorAll(".reveal");
  if (!items.length) return;

  if (!("IntersectionObserver" in window)) {
    items.forEach((el) => el.classList.add("visible"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.08 }
  );

  items.forEach((el) => observer.observe(el));
}

/* ---------- Modal Helpers ---------- */
function openModal(id) {
  const modal = document.getElementById(id);
  if (!modal) return;
  modal.hidden = false;
  modal.setAttribute("aria-hidden", "false");
  document.body.style.overflow = "hidden";
}

function closeModal(id) {
  const modal = document.getElementById(id);
  if (!modal) return;
  modal.hidden = true;
  modal.setAttribute("aria-hidden", "true");
  document.body.style.overflow = "";
}

function initModals() {
  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
  });

  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeModal(backdrop.id);
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.querySelectorAll(".modal-backdrop:not([hidden])").forEach((m) => {
        closeModal(m.id);
      });
    }
  });
}

function renderBookModalMarkup(book) {
  const tags = (book.tags || "")
    .split(",")
    .map((t) => t.trim())
    .filter(Boolean);

  return `
    <div class="modal-book-layout">
      <img src="${escapeHtml(book.cover_image)}" alt="${escapeHtml(book.title)} cover" />
      <div>
        <div class="rec-badges-row">
          <span class="genre-pill">${escapeHtml(book.subject_code ? `${book.subject_code} · ` : "")}${escapeHtml(book.genre)}</span>
          <span class="lang-pill-sm">${escapeHtml(book.branch || book.language)}${book.semester ? ` · Sem ${escapeHtml(book.semester)}` : ""}</span>
          <span class="rating-pill">★ ${Number(book.rating).toFixed(1)}</span>
        </div>
        <h3 id="detailModalTitle">${escapeHtml(book.title)}</h3>
        <p class="modal-book-author">by ${escapeHtml(book.author)}${book.year ? ` · ${escapeHtml(book.year)}` : ""}${book.pages ? ` · ${escapeHtml(book.pages)} pp.` : ""}</p>
        <p class="modal-book-desc">${escapeHtml(book.description)}</p>
        ${
          tags.length
            ? `<div class="modal-tags">${tags
                .map((t) => `<span class="modal-tag">${escapeHtml(t)}</span>`)
                .join("")}</div>`
            : ""
        }
      </div>
    </div>
  `;
}

/* ---------- Homepage Quick View ---------- */
function initQuickView() {
  const body = document.getElementById("detailModalBody");
  if (!body) return;

  document.querySelectorAll("[data-book-quickview]").forEach((btn) => {
    btn.addEventListener("click", () => {
      try {
        const book = JSON.parse(btn.dataset.bookQuickview);
        body.innerHTML =
          `<div class="modal-eyebrow">Book Preview</div>` +
          renderBookModalMarkup(book) +
          `<div class="modal-actions">
             <button type="button" class="btn btn-outline" data-close-inline>Close</button>
             <a href="/recommendations?genre=${encodeURIComponent(book.genre)}" class="btn btn-primary">Explore More ${escapeHtml(book.genre)} →</a>
           </div>`;
        body
          .querySelector("[data-close-inline]")
          .addEventListener("click", () => closeModal("detailModal"));
        openModal("detailModal");
      } catch (err) {
        console.error("Quick view parse error:", err);
      }
    });
  });
}

/* ---------- Random Book Discovery ---------- */
function initRandomDiscovery() {
  const btn = document.getElementById("surpriseBtn");
  const againBtn = document.getElementById("randomAgainBtn");
  const body = document.getElementById("randomModalBody");
  if (!btn || !body) return;

  let lastId = null;

  async function loadRandomBook() {
    body.innerHTML = `<div class="loading-pulse">Picking a book from the shelves…</div>`;
    openModal("randomModal");
    try {
      const url = lastId ? `/api/random?exclude_id=${lastId}` : "/api/random";
      const res = await fetch(url);
      if (!res.ok) throw new Error("Failed to fetch random book");
      const data = await res.json();
      lastId = data.book.id;
      body.innerHTML = renderBookModalMarkup(data.book);
    } catch (err) {
      body.innerHTML = `<div class="loading-pulse">Could not load a random book. Please try again.</div>`;
    }
  }

  btn.addEventListener("click", loadRandomBook);
  if (againBtn) againBtn.addEventListener("click", loadRandomBook);
}

/* ---------- Preferences Page ---------- */
function initPreferencesPage() {
  const form = document.getElementById("preferencesForm");
  if (!form) return;

  // Sync strict language checkbox -> hidden input (including bfcache restore)
  const strictToggle = document.getElementById("strictLangToggle");
  const strictHidden = document.getElementById("strictLangHidden");
  function syncStrictLang(lang) {
    if (!strictToggle || !strictHidden) return;
    strictHidden.value = strictToggle.checked ? "true" : "false";
    const row = strictToggle.closest(".toggle-row");
    const isAny = lang === "Any";
    strictToggle.disabled = isAny;
    if (row) row.style.opacity = isAny ? "0.5" : "1";
  }
  if (strictToggle && strictHidden) {
    strictToggle.addEventListener("change", () => updateSummary());
  }

  // Search filter for Authors & Read Books
  function wireChecklistSearch(inputId, containerId, countLabelId, noun) {
    const input = document.getElementById(inputId);
    const container = document.getElementById(containerId);
    const label = document.getElementById(countLabelId);
    if (!input || !container) return;

    const tiles = Array.from(container.querySelectorAll("[data-search]"));
    input.addEventListener("input", () => {
      const q = input.value.trim().toLowerCase();
      let shown = 0;
      tiles.forEach((tile) => {
        const match = !q || tile.dataset.search.includes(q);
        tile.style.display = match ? "" : "none";
        if (match) shown += 1;
      });
      if (label) label.textContent = `${shown} ${noun}`;
    });
  }

  wireChecklistSearch("authorSearch", "authorList", "authorCountLabel", "authors");
  wireChecklistSearch("readBookSearch", "readBookList", "readBookCountLabel", "books");

  // Quick VTU Taste Presets (one-click demo profiles)
  const PRESETS = {
    cse4: {
      genres: ["Core CS & Algorithms", "Databases & OS"],
      authors: ["Thomas H. Cormen"],
      language: "CSE",
      strict_language: true,
      min_rating: "4.0",
      interests: ["Algorithms & Complexity", "SQL & Normalization"],
    },
    aiml: {
      genres: ["AI & Machine Learning"],
      authors: ["Stuart Russell"],
      language: "AI & ML",
      strict_language: true,
      min_rating: "4.0",
      interests: ["Neural Networks & AI", "C / Python / Java"],
    },
    netse: {
      genres: ["Computer Networks", "Software Engineering"],
      authors: ["James F. Kurose"],
      language: "Any",
      strict_language: false,
      min_rating: "4.0",
      interests: ["Networking Protocols", "System Design"],
    },
    ece: {
      genres: ["Electronics & ECE"],
      authors: ["Alan V. Oppenheim"],
      language: "ECE",
      strict_language: true,
      min_rating: "4.0",
      interests: ["Circuits & Signals", "Formulas & Derivations"],
    },
    fy: {
      genres: ["Engineering Mathematics", "Applied Science", "Programming & Web"],
      authors: ["B.S. Grewal"],
      language: "Basic Science",
      strict_language: true,
      min_rating: "4.0",
      interests: ["Formulas & Derivations", "Exam Prep & VTU PYQs"],
    },
  };

  function applyPreset(key) {
    const preset = PRESETS[key];
    if (!preset) return;
    form.querySelectorAll('input[name="genres"]').forEach((el) => {
      el.checked = preset.genres.includes(el.value);
    });
    form.querySelectorAll('input[name="authors"]').forEach((el) => {
      el.checked = preset.authors.includes(el.value);
    });
    form.querySelectorAll('input[name="interests"]').forEach((el) => {
      el.checked = preset.interests.includes(el.value);
    });
    const langRadio = form.querySelector(`input[name="language"][value="${preset.language}"]`);
    if (langRadio) langRadio.checked = true;
    if (strictToggle) strictToggle.checked = !!preset.strict_language;
    const ratingRadio = form.querySelector(`input[name="min_rating"][value="${preset.min_rating}"]`);
    if (ratingRadio) ratingRadio.checked = true;

    document.querySelectorAll(".preset-pill").forEach((b) => {
      b.classList.toggle("active-preset", b.dataset.preset === key);
    });
    updateSummary();
  }

  document.querySelectorAll(".preset-pill").forEach((btn) => {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
  });

  // Removable Selected Pills Trays for Authors & Read Books
  function renderSelectedTray(inputName, trayId, pillClass, labelFn) {
    const tray = document.getElementById(trayId);
    if (!tray) return;
    const checked = Array.from(form.querySelectorAll(`input[name="${inputName}"]:checked`));
    if (!checked.length) {
      tray.hidden = true;
      tray.innerHTML = "";
      return;
    }
    tray.hidden = false;
    tray.innerHTML = checked
      .map(
        (cb) => `
      <span class="selected-pill ${pillClass}">
        ${escapeHtml(labelFn(cb))}
        <button type="button" data-uncheck-name="${inputName}" data-uncheck-val="${escapeHtml(cb.value)}" aria-label="Remove">&times;</button>
      </span>`
      )
      .join("");
  }

  form.addEventListener("click", (e) => {
    const rm = e.target.closest("[data-uncheck-name]");
    if (!rm) return;
    const name = rm.dataset.uncheckName;
    const val = rm.dataset.uncheckVal;
    const target = Array.from(form.querySelectorAll(`input[name="${name}"]`)).find(
      (el) => el.value === val
    );
    if (target) {
      target.checked = false;
      updateSummary();
    }
  });

  // Live sidebar summary
  function updateSummary() {
    const genres = form.querySelectorAll('input[name="genres"]:checked').length;
    const authors = form.querySelectorAll('input[name="authors"]:checked').length;
    const interests = form.querySelectorAll('input[name="interests"]:checked').length;
    const read = form.querySelectorAll('input[name="read_books"]:checked').length;
    const langEl = form.querySelector('input[name="language"]:checked');
    const lang = langEl ? langEl.value : "Any";
    const ratingEl = form.querySelector('input[name="min_rating"]:checked');
    const minRating = ratingEl ? parseFloat(ratingEl.value) : 0;
    syncStrictLang(lang);

    document.getElementById("sumGenres").textContent = genres ? `${genres} selected` : "Any";
    document.getElementById("sumAuthors").textContent = authors ? `${authors} selected` : "Any";
    document.getElementById("sumLang").textContent =
      lang === "Any" ? "Any" : strictToggle?.checked ? `${lang} (strict)` : lang;
    document.getElementById("sumRating").textContent = minRating > 0 ? `${minRating.toFixed(1)}★+` : "Any";
    document.getElementById("sumInterests").textContent = interests ? `${interests} selected` : "Any";
    document.getElementById("sumRead").textContent = read ? `${read} excluded` : "None";

    // Profile Completeness Meter
    let completeness = 0;
    if (genres > 0) completeness += 25;
    if (authors > 0) completeness += 15;
    if (lang !== "Any") completeness += 15;
    if (minRating > 0) completeness += 15;
    if (interests > 0) completeness += 15;
    if (read > 0) completeness += 15;
    const pctEl = document.getElementById("profileStrengthPct");
    const barEl = document.getElementById("profileStrengthBar");
    if (pctEl) pctEl.textContent = `${completeness}%`;
    if (barEl) barEl.style.width = `${completeness}%`;

    renderSelectedTray("authors", "selectedAuthorsTray", "", (cb) => cb.value);
    renderSelectedTray("read_books", "selectedBooksTray", "pill-read", (cb) => {
      const strong = cb.closest(".check-tile")?.querySelector("strong");
      return strong ? strong.textContent : `Book #${cb.value}`;
    });

    const pills = [];
    if (read > 0) pills.push("R01 Studied", "R13 History");
    if (lang !== "Any" && strictToggle?.checked) pills.push("R05b Branch");
    if (minRating > 0) pills.push("R06 Rating");
    if (genres > 0) pills.push("R02 Subject", "R03 Affinity");
    if (authors > 0) pills.push("R04 Author");
    if (lang !== "Any") pills.push("R05 Branch");
    if (interests > 0) pills.push("R08 Topics");
    pills.push("R07 ≥4.5★");
    if (genres > 0 && authors > 0 && minRating > 0) pills.push("R09 Synergy");
    if (genres > 0 && lang !== "Any" && interests > 0) pills.push("R10 Syllabus");
    if (!genres && !authors && !interests) pills.push("R12 Essential");

    const preview = document.getElementById("activeRulePreview");
    if (preview) {
      preview.innerHTML = pills
        .map((p) => `<span class="mini-rule-pill">${escapeHtml(p)}</span>`)
        .join("");
    }
  }

  form.addEventListener("change", updateSummary);
  form.addEventListener("submit", () => {
    const langEl = form.querySelector('input[name="language"]:checked');
    syncStrictLang(langEl ? langEl.value : "Any");
  });
  window.addEventListener("pageshow", updateSummary);
  updateSummary();
}

/* ---------- Recommendations Page (Live Search, Filter, Sort & Drawers) ---------- */
function initRecommendationsPage() {
  const grid = document.getElementById("recGrid");
  if (!grid) return;

  // Toggle "Why Recommended?" drawers
  grid.addEventListener("click", (e) => {
    const toggle = e.target.closest(".why-toggle");
    if (!toggle) return;
    const expanded = toggle.getAttribute("aria-expanded") === "true";
    toggle.setAttribute("aria-expanded", expanded ? "false" : "true");
    const body = toggle.nextElementSibling;
    if (body) body.hidden = expanded;
  });

  const searchInput = document.getElementById("resultSearch");
  const genreSelect = document.getElementById("genreFilter");
  const ratingSelect = document.getElementById("ratingFilter");
  const sortSelect = document.getElementById("sortSelect");
  const clearBtn = document.getElementById("clearFiltersBtn");
  const emptyClearBtn = document.getElementById("emptyClearBtn");
  const emptyState = document.getElementById("clientEmptyState");
  const countLabel = document.getElementById("visibleCountLabel");

  const cards = Array.from(grid.querySelectorAll(".rec-card"));

  function applyFiltersAndSort() {
    const q = (searchInput?.value || "").trim().toLowerCase();
    const genre = genreSelect?.value || "All";
    const minRating = parseFloat(ratingSelect?.value || "0") || 0;
    const sortBy = sortSelect?.value || "score";

    const sorted = [...cards].sort((a, b) => {
      if (sortBy === "rating") {
        return (
          Number(b.dataset.rating) - Number(a.dataset.rating) ||
          Number(b.dataset.score) - Number(a.dataset.score) ||
          a.dataset.title.localeCompare(b.dataset.title)
        );
      }
      if (sortBy === "year") {
        return (
          Number(b.dataset.year) - Number(a.dataset.year) ||
          Number(b.dataset.score) - Number(a.dataset.score)
        );
      }
      if (sortBy === "title") {
        return a.dataset.title.localeCompare(b.dataset.title);
      }
      // Default: score
      return (
        Number(b.dataset.score) - Number(a.dataset.score) ||
        Number(b.dataset.rating) - Number(a.dataset.rating) ||
        a.dataset.title.localeCompare(b.dataset.title)
      );
    });

    let visibleCount = 0;
    sorted.forEach((card) => {
      const text = [
        card.dataset.title,
        card.dataset.author,
        card.dataset.genre.toLowerCase(),
        card.dataset.language,
        card.dataset.description,
        card.dataset.tags,
      ].join(" ");

      const matchQuery = !q || text.includes(q);
      const matchGenre = genre === "All" || card.dataset.genre === genre;
      const matchRating = Number(card.dataset.rating) >= minRating;
      const show = matchQuery && matchGenre && matchRating;

      card.style.display = show ? "" : "none";
      grid.appendChild(card);

      if (show) {
        visibleCount += 1;
        const rank = card.querySelector(".rank-badge");
        if (rank) rank.textContent = `#${visibleCount}`;
      }
    });

    if (countLabel) {
      countLabel.innerHTML = `Showing <strong>${visibleCount}</strong> recommendation${visibleCount === 1 ? "" : "s"}`;
    }
    if (emptyState) {
      emptyState.hidden = visibleCount > 0;
    }
  }

  function clearFilters() {
    if (searchInput) searchInput.value = "";
    if (genreSelect) genreSelect.value = "All";
    if (ratingSelect) ratingSelect.value = "0";
    if (sortSelect) sortSelect.value = "score";
    applyFiltersAndSort();
  }

  searchInput?.addEventListener("input", applyFiltersAndSort);
  genreSelect?.addEventListener("change", applyFiltersAndSort);
  ratingSelect?.addEventListener("change", applyFiltersAndSort);
  sortSelect?.addEventListener("change", applyFiltersAndSort);
  clearBtn?.addEventListener("click", clearFilters);
  emptyClearBtn?.addEventListener("click", clearFilters);

  // Run once on load in case query params populated dropdowns
  applyFiltersAndSort();
}

/* ---------- Live Rule Simulator (How It Works Page) ---------- */
function initRuleSimulator() {
  const form = document.getElementById("simForm");
  const output = document.getElementById("simOutput");
  if (!form || !output) return;

  async function runSimulation() {
    const bookId = Number(document.getElementById("simBook").value);
    const genre = document.getElementById("simGenre").value;
    const author = document.getElementById("simAuthor").value;
    const language = document.getElementById("simLanguage").value;
    const minRating = Number(document.getElementById("simRating").value || 0);
    const interest = document.getElementById("simInterest").value;
    const pretendRead = document.getElementById("simReadToggle").checked;

    output.innerHTML = `<div class="loading-pulse">Evaluating IF-THEN rules through working memory…</div>`;

    try {
      const res = await fetch("/api/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          book_id: bookId,
          genres: genre ? [genre] : [],
          authors: author ? [author] : [],
          language,
          strict_language: true,
          min_rating: minRating,
          interests: interest ? [interest] : [],
          read_books: pretendRead ? [bookId] : [],
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Simulation error");

      const statusBadgeLabel = (step) => {
        if (step.status === "fired") return step.score_delta > 0 ? `+${step.score_delta} pts` : "FIRED";
        if (step.status === "excluded") return "EXCLUDED";
        if (step.status === "skipped") return "SKIPPED";
        return "FALSE";
      };

      const verdictHtml = data.excluded
        ? `<span class="sim-verdict excluded">Excluded · ${escapeHtml(data.exclusion_reason)}</span>`
        : `<span class="sim-verdict accepted">Recommended · ${data.total_score} pts</span>`;

      output.innerHTML = `
        <div class="sim-result-head">
          <div class="sim-book-mini">
            <img src="${escapeHtml(data.book.cover_image)}" alt="" />
            <div>
              <strong>${escapeHtml(data.book.title)}</strong>
              <span>${escapeHtml(data.book.author)} · ${escapeHtml(data.book.genre)} · ${escapeHtml(data.book.language)} · ★ ${Number(data.book.rating).toFixed(1)}</span>
            </div>
          </div>
          ${verdictHtml}
        </div>
        <div class="sim-trace-list">
          ${data.steps
            .map(
              (s) => `
            <div class="sim-step status-${escapeHtml(s.status)}">
              <span class="rule-id-badge">${escapeHtml(s.rule_id)}</span>
              <div class="sim-step-desc">
                <strong>${escapeHtml(s.name)} <span style="font-weight:400;color:var(--ink-muted);">(Phase ${s.phase})</span></strong>
                <small>${escapeHtml(s.explanation)}</small>
              </div>
              <span class="sim-step-badge">${statusBadgeLabel(s)}</span>
            </div>
          `
            )
            .join("")}
        </div>
      `;
    } catch (err) {
      output.innerHTML = `<div class="sim-empty">Error: ${escapeHtml(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    runSimulation();
  });

  // Also re-run live when any control changes
  form.addEventListener("change", runSimulation);

  // Auto-run once on load so the lab feels immediately alive
  runSimulation();
}

/* ---------- BookWise Local AI Book Advisor Agent ---------- */
function initAgentDrawer() {
  const fab = document.getElementById("agentFab");
  const drawer = document.getElementById("agentDrawer");
  const closeBtn = document.getElementById("agentCloseBtn");
  const clearBtn = document.getElementById("agentClearBtn");
  const messagesEl = document.getElementById("agentMessages");
  const suggestionsEl = document.getElementById("agentSuggestions");
  const form = document.getElementById("agentForm");
  const input = document.getElementById("agentInput");
  const sendBtn = document.getElementById("agentSendBtn");

  if (!fab || !drawer || !messagesEl || !form) return;

  function formatInlineBold(text) {
    return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  }

  function appendUserMessage(text) {
    const wrap = document.createElement("div");
    wrap.className = "agent-msg user";
    wrap.innerHTML = `<div class="agent-bubble">${escapeHtml(text)}</div>`;
    messagesEl.appendChild(wrap);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function appendAgentMessage(data) {
    const wrap = document.createElement("div");
    wrap.className = "agent-msg bot";

    let html = `<div class="agent-bubble">${formatInlineBold(data.reply || "")}</div>`;

    if (data.books && data.books.length) {
      html += `<div class="agent-book-list">${data.books
        .map(
          (b) => `
        <div class="agent-book-card">
          <img src="${escapeHtml(b.cover_image)}" alt="${escapeHtml(b.title)}" />
          <div>
            <strong>${escapeHtml(b.title)}</strong>
            <span>${escapeHtml(b.author)} · ${escapeHtml(b.genre)} · ${escapeHtml(b.language)} · ★ ${Number(b.rating).toFixed(1)}</span>
            ${
              b.score != null
                ? `<div class="agent-score-pill">${escapeHtml(b.score)} pts${b.match_pct != null ? ` · ${escapeHtml(b.match_pct)}%` : ""}</div>`
                : ""
            }
          </div>
        </div>`
        )
        .join("")}</div>`;
    }

    if (data.vtu_items && data.vtu_items.length) {
      html += `<div class="agent-book-list">${data.vtu_items
        .map(
          (v) => `
        <div class="agent-vtu-card">
          <div class="agent-vtu-meta">
            <span class="vtu-code-pill">${escapeHtml(v.subject_code)}</span>
            <span>${escapeHtml(v.branch)} · Sem ${escapeHtml(v.semester)} · ${escapeHtml(v.resource_type)}</span>
          </div>
          <strong>${escapeHtml(v.title)}</strong>
          <div class="agent-vtu-links">
            <a href="${escapeHtml(v.preview_url)}" target="_blank" rel="noopener">Preview</a>
            <a href="${escapeHtml(v.download_url)}">Download (${escapeHtml(v.file_ext)}, ${escapeHtml(v.file_size_kb)} KB)</a>
          </div>
        </div>`
        )
        .join("")}</div>`;
    }

    if (data.comparison) {
      const { a, b } = data.comparison;
      html += `<div class="agent-comp-grid">
        <div class="agent-comp-col">
          <strong>${escapeHtml(a.title)}</strong>
          <div>${escapeHtml(a.author)}</div>
          <div>${escapeHtml(a.genre)} · ${escapeHtml(a.language)}</div>
          <div>★ ${Number(a.rating).toFixed(1)} · ${escapeHtml(a.pages || "?")} pp.</div>
          <div><b>${escapeHtml(a.score)} pts</b> (${escapeHtml(a.fired_count)} rules)</div>
        </div>
        <div class="agent-comp-col">
          <strong>${escapeHtml(b.title)}</strong>
          <div>${escapeHtml(b.author)}</div>
          <div>${escapeHtml(b.genre)} · ${escapeHtml(b.language)}</div>
          <div>★ ${Number(b.rating).toFixed(1)} · ${escapeHtml(b.pages || "?")} pp.</div>
          <div><b>${escapeHtml(b.score)} pts</b> (${escapeHtml(b.fired_count)} rules)</div>
        </div>
      </div>`;
    }

    if (data.rule_trace && data.rule_trace.length) {
      html += `<div class="agent-rule-list">${data.rule_trace
        .map(
          (r) => `
        <div class="agent-rule-row">
          <span class="rule-id-badge">${escapeHtml(r.rule_id)}</span>
          <span>${escapeHtml(r.explanation)}</span>
          <strong>${r.excluded ? "EXCL" : r.score_delta > 0 ? `+${r.score_delta}` : "PASS"}</strong>
        </div>`
        )
        .join("")}</div>`;
    }

    if (data.cta && data.cta.href) {
      const isExternal = /^https?:\/\//i.test(data.cta.href);
      html += `<a class="agent-cta-link" href="${escapeHtml(data.cta.href)}"${
        isExternal ? ' target="_blank" rel="noopener noreferrer"' : ""
      }>${escapeHtml(data.cta.label)} ${isExternal ? "↗" : "→"}</a>`;
    }

    if (data.agent_trace) {
      const t = data.agent_trace;
      html += `<details class="agent-trace">
        <summary>Agent Reasoning Trace (${escapeHtml(t.intent)})</summary>
        <div class="agent-trace-body">
          <div><b>intent:</b> ${escapeHtml(t.intent)}</div>
          <div><b>facts:</b> ${t.extracted_facts?.length ? escapeHtml(t.extracted_facts.join("; ")) : "none"}</div>
          <div><b>tools:</b> ${t.tools_called?.length ? escapeHtml(t.tools_called.join(" → ")) : "none"}</div>
          <div><b>memory_updated:</b> ${t.memory_updated ? "true" : "false"}</div>
        </div>
      </details>`;
    }

    if (data.quick_actions && data.quick_actions.length) {
      html += `<div class="agent-quick-row">${data.quick_actions
        .map(
          (q) =>
            `<button type="button" class="agent-chip" data-agent-prompt="${escapeHtml(q)}">${escapeHtml(q)}</button>`
        )
        .join("")}</div>`;
    }

    wrap.innerHTML = html;
    messagesEl.appendChild(wrap);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function showWelcome() {
    messagesEl.innerHTML = "";
    appendAgentMessage({
      reply:
        "Hi! I'm the **BookWise VTU AI Agent**—100% local, rule-based, and built exclusively for **VTU engineering textbooks, PDF notes, uploads, and official vtu.ac.in portals**. Try asking for `'CSE sem 4 notes'`, `'BCS401 ADA books'`, or `'VTU results'`!",
      agent_trace: {
        intent: "ready",
        extracted_facts: [],
        tools_called: ["agent_initialized(rules=14, vtu_only=true)"],
        memory_updated: false,
      },
    });
  }

  function toggleDrawer(open) {
    drawer.hidden = !open;
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    fab.setAttribute("aria-expanded", open ? "true" : "false");
    if (open && !messagesEl.children.length) showWelcome();
    if (open) setTimeout(() => input.focus(), 80);
  }

  async function sendMessage(text) {
    const msg = (text || "").trim();
    if (!msg) return;
    appendUserMessage(msg);
    input.value = "";
    sendBtn.disabled = true;

    const thinking = document.createElement("div");
    thinking.className = "agent-msg bot";
    thinking.innerHTML = `<div class="agent-bubble" style="color:var(--ink-muted)">Reasoning with IF-THEN rules…</div>`;
    messagesEl.appendChild(thinking);
    messagesEl.scrollTop = messagesEl.scrollHeight;

    try {
      const res = await fetch("/api/agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg }),
      });
      const data = await res.json();
      thinking.remove();
      if (!res.ok) {
        appendAgentMessage({ reply: `Error: ${data.error || "Unable to process request."}` });
        return;
      }
      appendAgentMessage(data);
    } catch (err) {
      thinking.remove();
      appendAgentMessage({ reply: "Could not reach the BookWise Agent server. Please try again." });
    } finally {
      sendBtn.disabled = false;
      input.focus();
    }
  }

  fab.addEventListener("click", () => toggleDrawer(drawer.hidden));
  closeBtn?.addEventListener("click", () => toggleDrawer(false));

  clearBtn?.addEventListener("click", async () => {
    await fetch("/api/agent/clear", { method: "POST" }).catch(() => {});
    showWelcome();
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(input.value);
  });

  // Delegate clicks on quick-action chips inside suggestions & messages
  function handleChipClick(e) {
    const chip = e.target.closest("[data-agent-prompt]");
    if (!chip) return;
    if (drawer.hidden) toggleDrawer(true);
    sendMessage(chip.dataset.agentPrompt);
  }
  suggestionsEl?.addEventListener("click", handleChipClick);
  messagesEl.addEventListener("click", handleChipClick);

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !drawer.hidden) toggleDrawer(false);
  });
}

/* ---------- Flash Toast Dismiss ---------- */
function initFlashDismiss() {
  document.querySelectorAll(".flash-close").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest(".flash-toast")?.remove());
  });
}

/* ---------- VTU Books & Notes Upload Modal & Dropzone ---------- */
function initVtuHub() {
  const openBtn = document.getElementById("openUploadModalBtn");
  const modal = document.getElementById("vtuUploadModal");
  const dropzone = document.getElementById("vtuDropzone");
  const fileInput = document.getElementById("vtuFileInput");
  const dzTitle = document.getElementById("dropzoneTitle");
  const dzSub = document.getElementById("dropzoneSub");

  if (openBtn && modal) {
    openBtn.addEventListener("click", () => openModal("vtuUploadModal"));
  }
  document.querySelectorAll("[data-trigger-upload]").forEach((b) => {
    b.addEventListener("click", () => openModal("vtuUploadModal"));
  });

  if (dropzone && fileInput) {
    function showFileName(file) {
      if (!file) return;
      if (dzTitle) dzTitle.textContent = `Selected: ${file.name}`;
      if (dzSub) dzSub.textContent = `${(file.size / 1024).toFixed(1)} KB · ready to upload`;
      // Auto-fill Title if left blank
      const titleInput = document.getElementById("vtuTitle");
      if (titleInput && !titleInput.value.trim()) {
        titleInput.value = file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ");
      }
    }

    fileInput.addEventListener("change", () => showFileName(fileInput.files[0]));

    ["dragenter", "dragover"].forEach((ev) => {
      dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((ev) => {
      dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
      });
    });
    dropzone.addEventListener("drop", (e) => {
      const files = e.dataTransfer?.files;
      if (files && files.length) {
        fileInput.files = files;
        showFileName(files[0]);
      }
    });
  }

  // Confirm before deleting a VTU resource
  document.querySelectorAll("[data-confirm-delete]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      const title = form.dataset.confirmDelete;
      if (!window.confirm(`Delete "${title}" from the VTU Vault?`)) {
        e.preventDefault();
      }
    });
  });
}
