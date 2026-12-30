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
  initBookReader();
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
          <span class="genre-pill">${escapeHtml(book.genre)}</span>
          <span class="lang-pill-sm">${escapeHtml(book.language)}</span>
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
             <a href="/recommendations?genre=${encodeURIComponent(book.genre)}" class="btn btn-ghost">More ${escapeHtml(book.genre)}</a>
             <a href="/read/${encodeURIComponent(book.id)}" class="btn btn-primary">Read Book →</a>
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
      body.innerHTML =
        renderBookModalMarkup(data.book) +
        `<div style="margin-top:14px;"><a href="/read/${encodeURIComponent(data.book.id)}" class="btn btn-primary btn-sm">Read This Book →</a></div>`;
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

  // Quick Taste Presets (one-click demo profiles)
  const PRESETS = {
    fantasy: {
      genres: ["Fantasy", "Adventure"],
      authors: ["J.R.R. Tolkien"],
      language: "English",
      strict_language: true,
      min_rating: "4.0",
      interests: ["Magic & Mythology", "Epic Journeys"],
    },
    scifi: {
      genres: ["Science Fiction"],
      authors: ["Andy Weir"],
      language: "English",
      strict_language: true,
      min_rating: "4.0",
      interests: ["Space Exploration", "Philosophy & Mind"],
    },
    indian: {
      genres: ["Fiction", "History"],
      authors: ["Munshi Premchand", "R.K. Narayan"],
      language: "Any",
      strict_language: false,
      min_rating: "4.0",
      interests: ["Indian Culture & Heritage", "Classic Literature"],
    },
    thriller: {
      genres: ["Mystery", "Thriller"],
      authors: ["Agatha Christie"],
      language: "English",
      strict_language: true,
      min_rating: "4.0",
      interests: ["Crime & Detective", "Psychological Suspense"],
    },
    growth: {
      genres: ["Self-Help", "Biography"],
      authors: ["A.P.J. Abdul Kalam", "James Clear"],
      language: "English",
      strict_language: true,
      min_rating: "4.5",
      interests: ["Personal Growth", "True Stories"],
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
    if (read > 0) pills.push("R01 Exclude", "R13 History");
    if (lang !== "Any" && strictToggle?.checked) pills.push("R05b Gate");
    if (minRating > 0) pills.push("R06 Rating");
    if (genres > 0) pills.push("R02 Genre", "R03 Affinity");
    if (authors > 0) pills.push("R04 Author");
    if (lang !== "Any") pills.push("R05 Lang");
    if (interests > 0) pills.push("R08 Interests");
    pills.push("R07 ≥4.5★");
    if (genres > 0 && authors > 0 && minRating > 0) pills.push("R09 Synergy");
    if (genres > 0 && lang !== "Any" && interests > 0) pills.push("R10 Profile");
    if (!genres && !authors && !interests) pills.push("R12 Explorer");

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
            <div>
              <a class="agent-read-link" href="/read/${encodeURIComponent(b.id)}">Read Book →</a>
              <button type="button" class="agent-loc-btn" data-agent-prompt="Where is ${escapeHtml(b.title)} available?">Locations</button>
            </div>
          </div>
        </div>`
        )
        .join("")}</div>`;
    }

    if (data.map_data && data.map_data.embed_url) {
      const m = data.map_data;
      html += `<div class="agent-map-card" data-map-card data-city="${escapeHtml(m.city)}" data-lat="${escapeHtml(m.lat)}" data-lon="${escapeHtml(m.lon)}" data-use-coords="false">
        <div class="agent-map-head">
          <strong data-map-city>Google Map: ${escapeHtml(m.city)} (${m.mode === "library" ? "Libraries" : "Bookstores"})</strong>
          <button type="button" class="agent-gps-btn" data-use-gps>◎ My Location</button>
        </div>
        <iframe
          class="agent-map-frame"
          data-map-frame
          src="${escapeHtml(m.embed_url)}"
          loading="lazy"
          referrerpolicy="no-referrer-when-downgrade"
          title="Google Maps inside BookWise AI Agent — ${escapeHtml(m.city)}"
        ></iframe>
        <div class="agent-map-actions">
          <button type="button" class="agent-map-tab ${m.mode !== "library" ? "active" : ""}" data-map-mode="bookstore">Bookstores</button>
          <button type="button" class="agent-map-tab ${m.mode === "library" ? "active" : ""}" data-map-mode="library">Libraries</button>
        </div>
      </div>`;
    }

    if (data.locations && data.locations.length) {
      html += `<div class="agent-loc-grid">${data.locations
        .map((loc) =>
          loc.map_mode
            ? `<button type="button" class="agent-loc-card agent-loc-map-btn" data-inline-map-mode="${escapeHtml(loc.map_mode === "Libraries" ? "library" : "bookstore")}">
                 <span class="agent-loc-cat">${escapeHtml(loc.category)}</span>
                 <strong>${escapeHtml(loc.label)}</strong>
               </button>`
            : `<a class="agent-loc-card" href="${escapeHtml(loc.url)}" target="_blank" rel="noopener noreferrer">
                 <span class="agent-loc-cat">${escapeHtml(loc.category)}</span>
                 <strong>${escapeHtml(loc.label)} ↗</strong>
               </a>`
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
      html += `<a class="agent-cta-link" href="${escapeHtml(data.cta.href)}">${escapeHtml(data.cta.label)} →</a>`;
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
        "Hi! I'm the **BookWise AI Agent**—a local, rule-based book advisor powered by our 14 IF-THEN production rules (zero external APIs). Ask me to recommend books, exclude read titles, explain a score, or compare two books!",
      agent_trace: {
        intent: "ready",
        extracted_facts: [],
        tools_called: ["agent_initialized(rules=14, books=80)"],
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

  function handleChipClick(e) {
    const chip = e.target.closest("[data-agent-prompt]");
    if (!chip) return;
    if (drawer.hidden) toggleDrawer(true);
    sendMessage(chip.dataset.agentPrompt);
  }
  suggestionsEl?.addEventListener("click", handleChipClick);
  messagesEl.addEventListener("click", handleChipClick);

  // In-agent Google Maps switcher (Bookstores / Libraries / My Location — NEVER opens a new tab!)
  function updateEmbeddedGoogleMap(card, mode) {
    if (!card) return;
    const frame = card.querySelector("[data-map-frame]");
    const cityLabel = card.querySelector("[data-map-city]");
    const placeWord = mode === "library" ? "public library" : "bookstore";
    const modeLabel = mode === "library" ? "Libraries" : "Bookstores";
    const useCoords = card.dataset.useCoords === "true";
    const query = useCoords
      ? `${placeWord} near ${card.dataset.lat},${card.dataset.lon}`
      : `${placeWord} in ${card.dataset.city || "Bengaluru"}`;
    if (frame) {
      frame.src = `https://maps.google.com/maps?q=${encodeURIComponent(query)}&t=&z=13&ie=UTF8&iwloc=&output=embed`;
    }
    if (cityLabel) {
      cityLabel.textContent = `Google Map: ${useCoords ? "Your Location" : card.dataset.city} (${modeLabel})`;
    }
    card.querySelectorAll("[data-map-mode]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mapMode === mode);
    });
  }

  messagesEl.addEventListener("click", (e) => {
    // Switch between Bookstores and Libraries right inside the map card
    const modeBtn = e.target.closest("[data-map-mode]");
    if (modeBtn) {
      updateEmbeddedGoogleMap(modeBtn.closest("[data-map-card]"), modeBtn.dataset.mapMode);
      return;
    }

    // Location grid "Show Bookstores / Show Libraries" buttons update the map in the same message
    const inlineBtn = e.target.closest("[data-inline-map-mode]");
    if (inlineBtn) {
      const msgWrap = inlineBtn.closest(".agent-msg");
      const card = msgWrap?.querySelector("[data-map-card]");
      if (card) {
        updateEmbeddedGoogleMap(card, inlineBtn.dataset.inlineMapMode);
        card.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
      return;
    }

    // Live GPS centering for the in-agent embedded Google Map
    const gpsBtn = e.target.closest("[data-use-gps]");
    if (!gpsBtn) return;
    const card = gpsBtn.closest("[data-map-card]");
    if (!navigator.geolocation) {
      gpsBtn.textContent = "GPS unavailable";
      return;
    }
    gpsBtn.textContent = "Locating…";
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        if (!card) return;
        card.dataset.lat = pos.coords.latitude.toFixed(5);
        card.dataset.lon = pos.coords.longitude.toFixed(5);
        card.dataset.useCoords = "true";
        const activeMode = card.querySelector("[data-map-mode].active")?.dataset.mapMode || "bookstore";
        updateEmbeddedGoogleMap(card, activeMode);
        gpsBtn.textContent = "✓ Located";
      },
      () => {
        gpsBtn.textContent = "Allow location";
      },
      { timeout: 8000 }
    );
  });

  // Allow page buttons (e.g., Reader "Open Locations in AI Agent") to launch drawer & query
  document.addEventListener("click", (e) => {
    const trigger = e.target.closest("[data-agent-open-prompt]");
    if (!trigger) return;
    if (drawer.hidden) toggleDrawer(true);
    sendMessage(trigger.dataset.agentOpenPrompt);
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !drawer.hidden) toggleDrawer(false);
  });
}

/* ---------- BookWise Distraction-Free Reader ---------- */
function initBookReader() {
  const shell = document.getElementById("readerShell");
  if (!shell) return;

  const bookId = shell.dataset.bookId;
  const page = document.getElementById("readerPage");
  const chapters = Array.from(shell.querySelectorAll(".reader-chapter"));
  const tocBtns = Array.from(shell.querySelectorAll(".toc-btn"));
  const progressFill = document.getElementById("readerProgressFill");
  const themeBtns = Array.from(shell.querySelectorAll("[data-reader-theme]"));
  const fontDec = document.getElementById("fontDecBtn");
  const fontInc = document.getElementById("fontIncBtn");
  const markReadBtn = document.getElementById("markReadBtn");
  const finishBtn = document.getElementById("finishReadingBtn");
  const notesInput = document.getElementById("readerNotesInput");
  const notesStatus = document.getElementById("notesSavedStatus");
  const clearNotesBtn = document.getElementById("clearNotesBtn");

  const themeKey = "bookwise_reader_theme";
  const fontKey = "bookwise_reader_font";
  const notesKey = `bookwise_notes_${bookId}`;
  const secKey = `bookwise_section_${bookId}`;

  // Theme restore & switch
  function applyTheme(theme) {
    shell.dataset.theme = theme;
    themeBtns.forEach((b) => b.classList.toggle("active", b.dataset.readerTheme === theme));
    try { localStorage.setItem(themeKey, theme); } catch {}
  }
  try {
    const savedTheme = localStorage.getItem(themeKey);
    if (savedTheme && ["light", "sepia", "dark"].includes(savedTheme)) applyTheme(savedTheme);
  } catch {}
  themeBtns.forEach((b) => b.addEventListener("click", () => applyTheme(b.dataset.readerTheme)));

  // Font size restore & controls
  let fontSize = 18;
  try {
    const savedSize = parseInt(localStorage.getItem(fontKey) || "18", 10);
    if (savedSize >= 14 && savedSize <= 26) fontSize = savedSize;
  } catch {}
  function applyFont() {
    if (page) page.style.setProperty("--reader-font-size", `${fontSize}px`);
    try { localStorage.setItem(fontKey, String(fontSize)); } catch {}
  }
  applyFont();
  fontDec?.addEventListener("click", () => { fontSize = Math.max(14, fontSize - 2); applyFont(); });
  fontInc?.addEventListener("click", () => { fontSize = Math.min(26, fontSize + 2); applyFont(); });

  // Chapter navigation + progress bar
  let activeIdx = 0;
  function showChapter(idx) {
    activeIdx = Math.max(0, Math.min(chapters.length - 1, idx));
    chapters.forEach((ch, i) => ch.classList.toggle("hidden-chapter", i !== activeIdx));
    const activeId = chapters[activeIdx].dataset.chapter;
    tocBtns.forEach((btn) => btn.classList.toggle("active", btn.dataset.chapterTarget === activeId));
    const pct = Math.round(((activeIdx + 1) / chapters.length) * 100);
    if (progressFill) progressFill.style.width = `${pct}%`;
    try { localStorage.setItem(secKey, String(activeIdx)); } catch {}
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  try {
    const savedIdx = parseInt(localStorage.getItem(secKey) || "0", 10);
    if (!Number.isNaN(savedIdx) && savedIdx >= 0 && savedIdx < chapters.length) showChapter(savedIdx);
  } catch {}

  // Jump straight to "Where This Book Is Available" if #where-to-read hash is set
  if (window.location.hash === "#where-to-read") {
    const idx = chapters.findIndex((c) => c.dataset.chapter === "where-to-read");
    if (idx >= 0) showChapter(idx);
  }

  tocBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = chapters.findIndex((c) => c.dataset.chapter === btn.dataset.chapterTarget);
      if (idx >= 0) showChapter(idx);
    });
  });

  shell.addEventListener("click", (e) => {
    const stepBtn = e.target.closest("[data-step-chapter]");
    if (!stepBtn) return;
    showChapter(activeIdx + parseInt(stepBtn.dataset.stepChapter, 10));
  });

  // Reading Notes auto-save
  if (notesInput) {
    try { notesInput.value = localStorage.getItem(notesKey) || ""; } catch {}
    let timer = null;
    notesInput.addEventListener("input", () => {
      if (notesStatus) notesStatus.textContent = "Saving…";
      clearTimeout(timer);
      timer = setTimeout(() => {
        try {
          localStorage.setItem(notesKey, notesInput.value);
          if (notesStatus) notesStatus.textContent = "Saved locally.";
        } catch {}
      }, 280);
    });
    clearNotesBtn?.addEventListener("click", () => {
      notesInput.value = "";
      try { localStorage.removeItem(notesKey); } catch {}
      if (notesStatus) notesStatus.textContent = "Notes cleared.";
    });
  }

  // Mark as Read toggle (updates Flask session -> Rule R01 exclusion!)
  async function toggleRead(forceMarkOnly = false) {
    if (forceMarkOnly && markReadBtn?.dataset.isRead === "true") return;
    try {
      const res = await fetch(`/read/${encodeURIComponent(bookId)}/mark-read`, { method: "POST" });
      if (!res.ok) return;
      const data = await res.json();
      if (markReadBtn) {
        markReadBtn.dataset.isRead = data.is_read ? "true" : "false";
        markReadBtn.textContent = data.is_read ? "✓ Marked as Read (R01)" : "Mark as Read";
        markReadBtn.classList.toggle("btn-outline", data.is_read);
        markReadBtn.classList.toggle("btn-primary", !data.is_read);
      }
      if (finishBtn) {
        finishBtn.textContent = data.is_read ? "✓ Finished" : "Finish & Mark Read ✓";
      }
    } catch {}
  }

  markReadBtn?.addEventListener("click", () => toggleRead(false));
  finishBtn?.addEventListener("click", () => toggleRead(true));

  // Copy direct external link fallback (if present)
  shell.querySelectorAll("[data-copy-url]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const url = btn.dataset.copyUrl;
      try {
        await navigator.clipboard.writeText(url);
        const orig = btn.textContent;
        btn.textContent = "copied!";
        setTimeout(() => (btn.textContent = orig), 1600);
      } catch {
        window.prompt("Copy this Open Library link:", url);
      }
    });
  });
}

/* ---------- Flash Toast Dismiss ---------- */
function initFlashDismiss() {
  document.querySelectorAll(".flash-close").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest(".flash-toast")?.remove());
  });
}

/* ---------- VTU Resource Hub Upload Modal & Dropzone ---------- */
function initVtuHub() {
  const openBtn = document.getElementById("openUploadModalBtn");
  const modal = document.getElementById("vtuUploadModal");
  const dropzone = document.getElementById("vtuDropzone");
  const fileInput = document.getElementById("vtuFileInput");
  const dzTitle = document.getElementById("dropzoneTitle");
  const dzSub = document.getElementById("dropzoneSub");

  if (openBtn && modal) openBtn.addEventListener("click", () => openModal("vtuUploadModal"));
  document.querySelectorAll("[data-trigger-upload]").forEach((b) => {
    b.addEventListener("click", () => openModal("vtuUploadModal"));
  });

  if (dropzone && fileInput) {
    function showFile(file) {
      if (!file) return;
      if (dzTitle) dzTitle.textContent = `Selected: ${file.name}`;
      if (dzSub) dzSub.textContent = `${(file.size / 1024).toFixed(1)} KB · ready to upload`;
      const titleInput = document.getElementById("vtuTitle");
      if (titleInput && !titleInput.value.trim()) {
        titleInput.value = file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ");
      }
    }
    fileInput.addEventListener("change", () => showFile(fileInput.files[0]));
    ["dragenter", "dragover"].forEach((ev) => dropzone.addEventListener(ev, (e) => { e.preventDefault(); dropzone.classList.add("dragover"); }));
    ["dragleave", "drop"].forEach((ev) => dropzone.addEventListener(ev, (e) => { e.preventDefault(); dropzone.classList.remove("dragover"); }));
    dropzone.addEventListener("drop", (e) => {
      if (e.dataTransfer?.files?.length) {
        fileInput.files = e.dataTransfer.files;
        showFile(e.dataTransfer.files[0]);
      }
    });
  }

  document.querySelectorAll("[data-confirm-delete]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      if (!window.confirm(`Delete "${form.dataset.confirmDelete}" from the VTU Hub?`)) e.preventDefault();
    });
  });
}
