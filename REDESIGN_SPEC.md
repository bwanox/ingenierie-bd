# DATABASE Module Website — REDESIGN SPECIFICATION
**Version:** 1.0  
**Author:** Akari (Academic Study Companion)  
**Target:** Rebuild CSS/JS layer for `site-akari-revise`  
**Design Principles:** Intuitivity • Interactivity • Accessibility • Performance  

---

## 1. INTUITIVE NAVIGATION

### 1.1 Visual Hierarchy & Information Architecture

| Level | Element | Visual Treatment | Purpose |
|-------|---------|------------------|---------|
| L0 | Site Header | Fixed, elevated (shadow), logo + title + dark-mode toggle | Global identity, primary actions |
| L1 | Primary Nav | Horizontal tabs (desktop) / bottom sheet (mobile) | Module chapters (SQL, NoSQL, Transactions, etc.) |
| L2 | Chapter Sidebar | Sticky left rail (desktop ≥1024px), collapsible | Sections within chapter |
| L3 | In-Page TOC | Right sticky rail (desktop ≥1280px), auto-highlights active heading | On-page navigation |
| L4 | Content Blocks | Cards with numbered headers, progressive disclosure | Conceptual units |

**Progressive Disclosure Rules**
- Chapter sidebar collapsed by default on mobile (<1024px), expandable via hamburger
- In-page TOC shows only H2/H3 by default; "Show all" toggle reveals H4+
- Code blocks collapsed by default on mobile; "Expand" button with line count
- Long explanations: summary card → "Read more" expands inline (no page jump)

### 1.2 Breadcrumbs
```html
<nav aria-label="Breadcrumb" class="breadcrumb">
  <ol>
    <li><a href="/">Home</a></li>
    <li><a href="/sql">SQL Fundamentals</a></li>
    <li aria-current="page">Joins & Subqueries</li>
  </ol>
</nav>
```
- Always visible below header (sticky on scroll)
- Truncate middle segments with `…` on narrow viewports
- Keyboard accessible: `Tab` moves between links, `Enter` activates

### 1.3 Sticky Table of Contents (Right Rail)
- **Desktop (≥1280px):** Fixed right column, 280px width
- **Tablet (768–1279px):** Collapsible drawer, triggered by 📑 icon in header
- **Mobile (<768px):** Bottom sheet (see §4.3)
- Auto-scrolls to keep active heading centered
- Smooth scroll on click (`scroll-behavior: smooth` respecting `prefers-reduced-motion`)

### 1.4 Global Search & Filter
**Search Index** (built at build time via script):
- Indexes all headings (H1–H4), code block captions, glossary terms, quiz questions
- Lunr.js or MiniSearch for client-side fuzzy search (<50KB gzipped)

**Search UI:**
```html
<div class="search-overlay" role="dialog" aria-modal="true" aria-label="Search">
  <input type="search" placeholder="Search concepts, code, quizzes…" aria-label="Search query">
  <ul class="search-results" role="listbox"></ul>
  <kbd>⌘</kbd><kbd>K</kbd> to open
</div>
```
- Keyboard shortcut: `⌘K` / `Ctrl+K` opens overlay
- Results grouped by type: Chapters • Sections • Code Examples • Quizzes • Glossary
- Highlight matched terms in results
- Recent searches persisted in `localStorage` (max 10)

**Filter Chips** (per chapter page):
- Difficulty: Beginner / Intermediate / Advanced
- Type: Theory / Code / Diagram / Quiz
- Tags: `ACID` `Indexing` `Normalization` `Replication` …

---

## 2. INTERACTIVE ELEMENTS

### 2.1 Collapsible Sections (Disclosure Pattern)
```html
<section class="collapsible" data-collapsible>
  <header>
    <h3><button aria-expanded="false" aria-controls="content-1">▸ Normal Forms</button></h3>
    <span class="badge">15 min</span>
  </header>
  <div id="content-1" hidden>…</div>
</section>
```
- **Animation:** Height transition (CSS `grid-template-rows: 0fr → 1fr` for smoothness)
- **State persistence:** `localStorage` key `collapsible:{section-id}` → survives reload
- **Keyboard:** `Space`/`Enter` toggles; `ArrowDown` moves into content

### 2.2 Tabbed Content Panels
```html
<div class="tabs" role="tablist" aria-label="Join types">
  <button role="tab" aria-selected="true" aria-controls="panel-inner">Inner Join</button>
  <button role="tab" aria-selected="false" aria-controls="panel-left">Left Join</button>
  <button role="tab" aria-selected="false" aria-controls="panel-right">Right Join</button>
  <button role="tab" aria-selected="false" aria-controls="panel-full">Full Outer</button>
</div>
<div role="tabpanel" id="panel-inner" hidden>…</div>
```
- **Auto-rotation:** Optional carousel mode for comparison (pause on hover/focus)
- **Deep linking:** `#tab=left-join` updates URL hash, restores on load
- **Swipe:** Touch swipe left/right on mobile (see §4.2)

### 2.3 Interactive Code Playgrounds

#### 2.3.1 SQL Playground (Client-Side SQLite via sql.js / WASM)
```html
<div class="playground" data-playground="sql">
  <div class="playground-toolbar">
    <select data-preset>▾ Load example: SELECT basics / Joins / Window functions</select>
    <button data-action="run" aria-label="Run query">▶ Run</button>
    <button data-action="reset" aria-label="Reset">↺ Reset</button>
    <button data-action="copy" aria-label="Copy SQL">📋 Copy</button>
  </div>
  <textarea class="editor" spellcheck="false" aria-label="SQL editor"></textarea>
  <div class="output" aria-live="polite">
    <table class="result-grid"></table>
    <pre class="error" hidden></pre>
  </div>
</div>
```
- **Editor:** CodeMirror 6 (lightweight, ~60KB) with SQL mode
- **Engine:** `sql.js` (WASM) — runs entirely in browser, no backend
- **Features:**
  - Pre-loaded sample databases per chapter (Chinook, Northwind, custom)
  - Query history (last 20, persisted)
  - Explain plan button (SQLite `EXPLAIN QUERY PLAN`)
  - Result export: CSV / JSON / Markdown table

#### 2.3.2 Generic Code Runner (Optional: Pyodide for Python, QuickJS for JS)
- Isolated iframe per snippet for security
- Timeout: 5s, memory limit: 128MB
- Output capture: stdout, stderr, return value

### 2.4 Quiz / Flashcard Mode

#### 2.4.1 Quiz Component
```html
<section class="quiz" data-quiz="sql-joins">
  <header><h3>Check Your Understanding</h3></header>
  <form class="quiz-form">
    <fieldset class="question" data-q="1">
      <legend>Which join returns only matching rows?</legend>
      <div class="options">
        <label><input type="radio" name="q1" value="a"> INNER JOIN</label>
        <label><input type="radio" name="q1" value="b"> LEFT JOIN</label>
        <label><input type="radio" name="q1" value="c"> CROSS JOIN</label>
      </div>
      <button type="button" class="check" data-answer="a">Check</button>
      <div class="feedback" hidden>
        <p class="explanation">INNER JOIN returns rows where the join condition matches in both tables.</p>
        <a href="#inner-join-section" class="review-link">Review concept →</a>
      </div>
    </fieldset>
  </form>
  <div class="quiz-summary" hidden>
    <output>Score: <span>0</span>/3</output>
    <button data-action="retry">Retry</button>
  </div>
</section>
```
- **Question types:** Single choice, Multiple choice, Code completion (fill-in-the-blank), Ordering
- **Adaptive:** Wrong answers → show "Review concept" link to relevant section
- **Persistence:** Progress saved per quiz in `localStorage`; sync to backend if auth later

#### 2.4.2 Flashcard Mode (Spaced Repetition Lite)
- Transform any definition/glossary term into flip card
- **Algorithm:** SM-2 simplified (ease factor, interval, repetitions)
- **UI:** Swipe left (again) / right (good) / up (easy) on mobile
- **Deck builder:** User selects chapters → generates mixed deck

### 2.5 Progress Tracking

#### 2.5.1 Chapter Progress Bar (Header)
```html
<progress class="chapter-progress" value="0.62" max="1" aria-label="Chapter progress: 62%"></progress>
```
- Calculated from: visited sections + completed quizzes + played code examples
- Weight: sections 40%, quizzes 40%, code runs 20%
- Persisted per chapter in `localStorage`

#### 2.5.2 Global Dashboard (Home Page)
- Circular progress rings per module
- Streak counter (days with any activity)
- "Continue where you left off" deep link
- Export progress report (JSON/PDF)

#### 2.5.3 Analytics Events (Privacy-First, No Cookies)
```js
analytics.track('section_view', { chapter: 'sql', section: 'joins', depth: 0.8 });
analytics.track('quiz_complete', { quiz: 'sql-joins', score: 0.83, attempts: 2 });
analytics.track('playground_run', { lang: 'sql', preset: 'window-functions', success: true });
```
- Stored in `localStorage`; user can export/clear anytime
- No external tracking by default

---

## 3. MODERN VISUAL DESIGN

### 3.1 Design Tokens (CSS Custom Properties)

```css
:root {
  /* Color — Light (default) */
  --color-bg: #fafafa;
  --color-bg-elevated: #ffffff;
  --color-bg-hover: #f0f0f0;
  --color-border: #e0e0e0;
  --color-border-strong: #d0d0d0;
  --color-text: #1a1a2e;
  --color-text-muted: #5a5a6e;
  --color-text-inverse: #ffffff;
  --color-primary: #2563eb;
  --color-primary-hover: #1d4ed8;
  --color-primary-light: #dbeafe;
  --color-secondary: #7c3aed;
  --color-success: #059669;
  --color-warning: #d97706;
  --color-error: #dc2626;
  --color-code-bg: #1e1e2e;
  --color-code-text: #e4e4e7;

  /* Spacing Scale (base = 4px) */
  --space-1: 4px;   --space-2: 8px;   --space-3: 12px;
  --space-4: 16px;  --space-5: 20px;  --space-6: 24px;
  --space-8: 32px;  --space-10: 40px; --space-12: 48px;
  --space-16: 64px; --space-20: 80px;

  /* Typography */
  --font-sans: 'Inter', system-ui, sans-serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace;
  --text-xs: 0.75rem;   --text-sm: 0.875rem;  --text-base: 1rem;
  --text-lg: 1.125rem;  --text-xl: 1.25rem;   --text-2xl: 1.5rem;
  --text-3xl: 1.875rem; --text-4xl: 2.25rem;
  --leading-tight: 1.2; --leading-normal: 1.5; --leading-relaxed: 1.75;

  /* Shadows */
  --shadow-sm: 0 1px 2px rgb(0 0 0 / 0.05);
  --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
  --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);
  --shadow-xl: 0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1);

  /* Border Radius */
  --radius-sm: 4px; --radius-md: 8px; --radius-lg: 12px; --radius-xl: 16px; --radius-full: 9999px;

  /* Transitions */
  --transition-fast: 120ms ease-out;
  --transition-normal: 200ms ease-out;
  --transition-slow: 300ms ease-out;

  /* Z-Index Scale */
  --z-dropdown: 100; --z-sticky: 200; --z-modal: 300; --z-toast: 400; --z-tooltip: 500;
}

/* Dark Mode */
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --color-bg: #0f0f1a;
    --color-bg-elevated: #181828;
    --color-bg-hover: #222238;
    --color-border: #2a2a4a;
    --color-border-strong: #3a3a5a;
    --color-text: #f0f0f5;
    --color-text-muted: #9a9ab8;
    --color-primary: #3b82f6;
    --color-primary-hover: #60a5fa;
    --color-primary-light: #1e3a5f;
    --color-code-bg: #0d0d1a;
  }
}

/* Forced Light/Dark via [data-theme] */
[data-theme="light"] { /* light tokens */ }
[data-theme="dark"]  { /* dark tokens */ }
```

### 3.2 Card-Based Layout System

```css
.card {
  background: var(--color-bg-elevated);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  padding: var(--space-6);
  transition: box-shadow var(--transition-normal), transform var(--transition-fast);
}
.card:hover { box-shadow: var(--shadow-md); transform: translateY(-2px); }
.card:focus-within { box-shadow: 0 0 0 3px var(--color-primary-light); }

/* Variants */
.card--bordered { border-width: 2px; }
.card--elevated { box-shadow: var(--shadow-lg); }
.card--interactive { cursor: pointer; }
.card--interactive:active { transform: translateY(0) scale(0.99); }
```

**Card Types:**
| Type | Use Case | Visual Distinction |
|------|----------|-------------------|
| `card--concept` | Definitions, theorems | Left accent border (primary) |
| `card--code` | Code examples | Mono font, dark bg, copy button |
| `card--diagram` | Mermaid/Excalidraw | Aspect-ratio box, full bleed |
| `card--quiz` | Question blocks | Subtle gradient top border |
| `card--tip` | Pro tips, gotchas | Amber left border, icon |
| `card--warning` | Common mistakes | Red left border, ⚠ icon |

### 3.3 Gradients & Accent System
```css
/* Subtle, purposeful gradients */
.gradient-primary { background: linear-gradient(135deg, var(--color-primary), var(--color-secondary)); }
.gradient-subtle  { background: linear-gradient(180deg, var(--color-bg), var(--color-bg-elevated)); }
.gradient-hero    { background: radial-gradient(ellipse at 50% 0%, var(--color-primary-light) 0%, transparent 70%); }

/* Text gradient for headings */
.text-gradient { background: linear-gradient(135deg, var(--color-primary), var(--color-secondary)); -webkit-background-clip: text; background-clip: text; color: transparent; }
```

### 3.4 Consistent Spacing System
- **Layout grid:** 12-column, max-width 1200px (content) / 1400px (wide)
- **Vertical rhythm:** Baseline grid = 4px; all margins/padding multiples of 4px
- **Component spacing:** Use `--space-*` tokens exclusively; no magic numbers

### 3.5 Dark Mode Toggle
```html
<button id="theme-toggle" aria-label="Toggle dark mode" aria-pressed="false">
  <svg class="icon-sun" aria-hidden="true">…</svg>
  <svg class="icon-moon" aria-hidden="true">…</svg>
</button>
```
- **Behavior:** Respects `prefers-color-scheme` initially; toggle overrides to `localStorage`
- **Transition:** Cross-fade (150ms) on switch; no layout shift
- **Persistence:** `localStorage.setItem('theme', 'dark'|'light'|'system')`

### 3.6 Smooth Animations (Respect `prefers-reduced-motion`)

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}

/* Default animations */
@keyframes fade-in { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes slide-in-right { from { opacity: 0; transform: translateX(16px); } to { opacity: 1; transform: none; } }
@keyframes pulse-soft { 0%, 100% { opacity: 1; } 50% { opacity: 0.6; } }

.animate-fade-in { animation: fade-in var(--transition-normal) forwards; }
.animate-slide-in { animation: slide-in-right var(--transition-normal) forwards; }
.stagger-children > * { opacity: 0; }
.stagger-children > *:nth-child(n) { animation: fade-in var(--transition-normal) calc(var(--transition-fast) * n) forwards; }
```

**Motion Guidelines:**
- Page transitions: 200ms cross-fade (Astro view transitions / Turbo)
- Micro-interactions: 120–200ms (button press, hover, focus)
- Content reveal: Staggered 60ms per item (max 300ms total)
- No parallax, no auto-playing video/GIF

---

## 4. MOBILE-FIRST UX

### 4.1 Breakpoints & Fluid Typography

```css
/* Mobile-first breakpoints */
--bp-sm: 480px;   /* Large phones */
--bp-md: 768px;   /* Tablets */
--bp-lg: 1024px;  /* Small laptops */
--bp-xl: 1280px;  /* Desktop */
--bp-2xl: 1536px; /* Large desktop */

/* Fluid type clamp() */
:root {
  --text-base: clamp(1rem, 0.95rem + 0.25vw, 1.125rem);
  --text-lg: clamp(1.125rem, 1rem + 0.5vw, 1.25rem);
  --text-xl: clamp(1.25rem, 1.1rem + 0.75vw, 1.5rem);
  --text-2xl: clamp(1.5rem, 1.25rem + 1.25vw, 2rem);
  --text-3xl: clamp(1.875rem, 1.5rem + 1.875vw, 2.5rem);
}
```

### 4.2 Touch-Friendly Targets
- **Minimum tap target:** 44×44px (iOS) / 48×48dp (Material)
- **Spacing between interactive elements:** ≥8px
- **Hit area expansion:** `::before` pseudo with negative margin for small icons
```css
.touch-target { min-height: 44px; min-width: 44px; }
.touch-target::before { content: ''; position: absolute; inset: -8px; }
```

### 4.3 Swipe Gestures (Hammer.js or native PointerEvents)

| Gesture | Target | Action |
|---------|--------|--------|
| Swipe left/right | Tab panels | Next/previous tab |
| Swipe up | Bottom sheet (TOC, quiz) | Expand to full |
| Swipe down | Bottom sheet | Collapse |
| Swipe right | Chapter sidebar (edge) | Open sidebar |
| Pull to refresh | Home page | Reload progress data |
| Long press | Code block | Context menu (copy, run, explain) |

### 4.4 Bottom Sheet Navigation (Mobile <768px)

```html
<!-- Chapter Navigation Sheet -->
<div class="bottom-sheet" id="sheet-chapters" role="dialog" aria-modal="true" aria-label="Chapters">
  <header class="sheet-handle" aria-hidden="true"><span></span></header>
  <nav class="sheet-content">
    <h2>Chapters</h2>
    <ul>…</ul>
  </nav>
</div>

<!-- In-Page TOC Sheet -->
<div class="bottom-sheet" id="sheet-toc" role="dialog" aria-modal="true" aria-label="Table of contents">…</div>
```

**Behavior:**
- Drag handle to resize: peek (40%) → half (60%) → full (90%)
- Backdrop tap / `Escape` / swipe down → close
- `position: fixed; bottom: 0; width: 100%; border-radius: var(--radius-xl) var(--radius-xl) 0 0;`
- Safe area inset support: `padding-bottom: env(safe-area-inset-bottom);`

### 4.5 Offline-Capable (Service Worker)

**Workbox Configuration (`sw.js`):**
```js
// Precache all static assets (HTML, CSS, JS, fonts, images, WASM)
workbox.precaching.precacheAndRoute(self.__WB_MANIFEST);

// Runtime caching strategies
workbox.routing.registerRoute(
  ({ url }) => url.pathname.startsWith('/api/'),
  new workbox.strategies.NetworkFirst({ cacheName: 'api', networkTimeoutSeconds: 3 })
);

workbox.routing.registerRoute(
  ({ request }) => request.destination === 'image',
  new workbox.strategies.CacheFirst({ cacheName: 'images', plugins: [new workbox.expiration.Plugin({ maxEntries: 100, maxAgeSeconds: 30 * 24 * 60 * 60 })] })
);

// Offline fallback page
workbox.routing.setCatchHandler(({ event }) => {
  if (event.request.mode === 'navigate') return caches.match('/offline.html');
  return Response.error();
});

// Background sync for analytics
workbox.backgroundSync.Queue('analytics').pushRequest({ request: '/analytics', ... });
```

**Offline Features:**
- Full content browse (all pre-cached)
- SQL playground works (WASM cached)
- Quizzes work (questions in HTML)
- Progress syncs when online (IndexedDB queue → background sync)
- "You're offline" banner (non-intrusive)

---

## 5. ACCESSIBILITY (WCAG 2.2 AA)

### 5.1 ARIA & Semantic HTML Checklist

| Component | Required ARIA | Notes |
|-----------|---------------|-------|
| Header nav | `role="navigation" aria-label="Main navigation"` | `<nav>` preferred |
| Chapter sidebar | `role="navigation" aria-label="Chapter sections"` | `aria-current="page"` on active |
| TOC | `role="navigation" aria-label="On this page"` | `<nav>` + `<ol>` |
| Collapsible | `aria-expanded`, `aria-controls`, `aria-hidden` on panel | |
| Tabs | `role="tablist"`, `role="tab"`, `role="tabpanel"` | `aria-selected`, `aria-controls`, `hidden` |
| Search | `role="search"`, `role="dialog" aria-modal="true"` on overlay | `aria-activedescendant` for results |
| Playground | `role="region" aria-label="SQL playground"` | Live region for output |
| Quiz | `role="group" aria-labelledby="quiz-title"` | `aria-live="polite"` on feedback |
| Progress | `<progress value="…" max="1">` + text fallback | |
| Toasts | `role="status" aria-live="polite"` | Auto-dismiss ≥5s |
| Tooltips | `role="tooltip"` + `aria-describedby` | Show on focus + hover |

### 5.2 Keyboard Navigation

| Key | Context | Action |
|-----|---------|--------|
| `Tab` / `Shift+Tab` | Global | Focus order: header → sidebar → main → TOC → footer |
| `Enter` / `Space` | Buttons, links, tabs, collapsible triggers | Activate |
| `Arrow Keys` | Tab list, menu, carousel | Navigate within component |
| `Home` / `End` | Tab list, menus | First / last item |
| `Escape` | Modals, sheets, search overlay, dropdowns | Close |
| `⌘K` / `Ctrl+K` | Global | Open search |
| `?` | Global | Show keyboard shortcuts help |

**Focus Management:**
- Focus trap in modals/sheets (Tab cycles within)
- Restore focus to trigger on close
- Visible focus ring: `outline: 3px solid var(--color-primary); outline-offset: 2px;`
- Skip link: `<a href="#main" class="skip-link">Skip to content</a>` (visible on focus)

### 5.3 Reduced Motion
```css
@media (prefers-reduced-motion: reduce) {
  .animate-fade-in, .animate-slide-in { animation: none; opacity: 1; transform: none; }
  .stagger-children > * { opacity: 1; }
  .collapsible[open] .content { display: block; } /* no height transition */
  html { scroll-behavior: auto; }
}
```
- All animations gated by this media query
- User toggle in settings overrides system preference

### 5.4 Color & Contrast
- **Text:** ≥4.5:1 (AA), ≥7:1 (AAA for body)
- **UI elements (borders, icons):** ≥3:1
- **Focus indicators:** ≥3:1 against adjacent
- **Dark mode:** Re-verified all contrasts
- **Color-blind safe:** Primary/secondary distinguishable in protanopia/deuteranopia (tested via Stark/Color Oracle)

### 5.5 Screen Reader Optimizations
- Heading hierarchy: Single H1 → H2 → H3 → H4 (no skips)
- Landmarks: `<header>`, `<nav>`, `<main>`, `<aside>`, `<footer>`
- Live regions for dynamic content (quiz feedback, playground output, toast)
- `lang="fr"` on French pages; `lang="en"` on English
- Math/chemical formulas: MathML or `role="img" aria-label="…"`

---

## 6. CONTENT ENHANCEMENTS

### 6.1 Interactive Diagrams (Mermaid)

```html
<div class="mermaid-container" data-mermaid>
```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ LINE_ITEM : contains
    PRODUCT ||--o{ LINE_ITEM : "is in"
```
</div>
<script>mermaid.init({ startOnLoad: true, theme: 'base', themeVariables: { primaryColor: 'var(--color-primary)', ... } }, document.querySelectorAll('[data-mermaid]')); </script>
```

**Features:**
- **Theme sync:** CSS variables → Mermaid themeVariables (auto light/dark)
- **Pan/zoom:** `mermaid-pan-zoom` wrapper (double-click reset)
- **Export:** Right-click → "Save as SVG" / "Copy SVG"
- **Accessibility:** `<figcaption>` with text description; `role="img" aria-labelledby="desc-id"`
- **Interactive:** Click nodes → highlight related (custom JS overlay)

**Supported Diagram Types:**
- ER diagrams (database schema)
- Sequence diagrams (transaction flow)
- Flowcharts (query execution plan)
- State diagrams (lock states, replication)
- Class diagrams (ORM mappings)

### 6.2 Copy-to-Clipboard with Feedback

```html
<pre class="code-block" data-copyable>
  <code class="language-sql">SELECT * FROM users WHERE active = true;</code>
  <button class="copy-btn" aria-label="Copy code" data-feedback="Copied!">
    <svg class="icon-copy" aria-hidden="true">…</svg>
    <span class="copy-toast" aria-live="polite"></span>
  </button>
</pre>
```

```js
async function copyCode(btn) {
  const code = btn.closest('[data-copyable]').querySelector('code').textContent;
  await navigator.clipboard.writeText(code);
  btn.dataset.feedback = 'Copied!';
  btn.classList.add('copied');
  setTimeout(() => { btn.classList.remove('copied'); delete btn.dataset.feedback; }, 2000);
}
```

**Feedback States:**
- Default: Copy icon
- Hover: "Copy" tooltip
- Success: Green checkmark + "Copied!" toast (2s)
- Error: Red alert + "Failed" toast

### 6.3 Code Run Buttons (Feasibility Assessment)

| Language | Approach | Feasibility | Bundle Cost |
|----------|----------|-------------|-------------|
| **SQL** | sql.js (WASM) | ✅ Full | ~1.2MB (cached) |
| **Python** | Pyodide | ⚠️ Heavy | ~6MB (lazy load) |
| **JavaScript** | QuickJS / eval in Worker | ✅ Light | ~200KB |
| **Bash** | WebContainer (StackBlitz) | ❌ Too heavy | — |

**Recommendation:** Ship SQL playground (core need). Python/JS as **opt-in lazy-loaded** modules — only load when user clicks "Run" on a Python/JS block.

**Implementation:**
```html
<pre class="code-block" data-lang="python" data-runnable>
  <code>…</code>
  <button class="run-btn" data-load="pyodide">▶ Run</button>
</pre>
```
- First click → dynamic `import('pyodide')` → initialize → run
- Subsequent clicks reuse instance
- Output in `<output>` element below

### 6.4 PDF Download with Preview

**Generate PDF Client-Side (pdf-lib + html2canvas) or Server-Side (Playwright/WeasyPrint)**

**Client-Side Approach (for offline):**
```js
async function generatePDF(chapterSlug) {
  const doc = await PDFLib.PDFDocument.create();
  const pages = document.querySelectorAll(`[data-chapter="${chapterSlug}"] .print-page`);
  for (const page of pages) {
    const canvas = await html2canvas(page, { scale: 2, useCORS: true });
    const img = await doc.embedPng(canvas.toDataURL());
    const pdfPage = doc.addPage([img.width, img.height]);
    pdfPage.drawImage(img, { x: 0, y: 0, width: img.width, height: img.height });
  }
  const bytes = await doc.save();
  download(bytes, `${chapterSlug}.pdf`);
}
```

**Server-Side (Recommended for Quality):**
- GitHub Action / Netlify Function / Cloudflare Worker runs Playwright
- Generates PDF on deploy (one per chapter + full book)
- Served from `/pdf/{chapter}.pdf` and `/pdf/full-book.pdf`

**Preview Modal:**
```html
<dialog class="pdf-preview" id="pdf-preview">
  <iframe src="/pdf/sql-fundamentals.pdf#toolbar=0"></iframe>
  <menu>
    <button @click="download">Download</button>
    <button @click="print">Print</button>
    <button @click="close">Close</button>
  </menu>
</dialog>
```

**Print CSS (`@media print`):**
- Hide: header, sidebar, TOC, copy buttons, run buttons, quiz controls
- Show: full code blocks, diagrams as images, page breaks at sections
- URLs visible after links: `a[href]::after { content: " (" attr(href) ")"; }`

---

## 7. TECHNICAL ARCHITECTURE

### 7.1 Recommended Stack

| Layer | Choice | Rationale |
|-------|--------|-----------|
| **Framework** | Astro (Content Collections + View Transitions) | Static-first, islands for interactivity, excellent Markdown/MDX support |
| **Styling** | CSS Custom Properties + `@layer` (no framework) | Zero runtime, full token control, native cascade layers |
| **Interactivity** | Vanilla JS modules + Web Components (lit optional) | No framework lock-in, tree-shakeable, progressive enhancement |
| **Editor** | CodeMirror 6 (SQL mode) | Lightweight, accessible, mobile-friendly |
| **SQL Engine** | sql.js (WASM) | Runs in browser, no backend |
| **Diagrams** | Mermaid (client-rendered) | Markdown-native, themeable |
| **Search** | MiniSearch (client-side index) | <10KB, fuzzy, no backend |
| **PWA** | Workbox (GenerateSW) | Offline-first, background sync |
| **Deploy** | Cloudflare Pages / Netlify / GitHub Pages | Free, global CDN, edge functions |

### 7.2 Project Structure

```
site-akari-revise/
├── public/
│   ├── fonts/              # Inter, JetBrains Mono (WOFF2, subset)
│   ├── wasm/               # sql.wasm (sql.js)
│   ├── sw.js               # Service worker (Workbox injectManifest)
│   └── offline.html        # Offline fallback
├── src/
│   ├── components/         # Astro components (layout, cards, tabs, etc.)
│   │   ├── ui/             # Primitive: Button, Icon, Tooltip, Toast
│   │   ├── layout/         # Header, Sidebar, TOC, Footer, Breadcrumbs
│   │   ├── interactive/    # Collapsible, Tabs, Playground, Quiz, Flashcard
│   │   └── content/        # CodeBlock, MermaidDiagram, Callout, GlossaryTerm
│   ├── content/            # Content collections (chapters, glossary, quizzes)
│   │   ├── chapters/       # .mdx files per section
│   │   ├── glossary/       # .json terms
│   │   └── quizzes/        # .json quiz definitions
│   ├── layouts/            # BaseLayout, ChapterLayout, HomeLayout
│   ├── pages/              # Astro routes (index, chapter/[slug], search, pdf)
│   ├── scripts/            # Client-side JS modules (ESM)
│   │   ├── main.js         # Entry: theme, nav, search, progress
│   │   ├── playground/     # SQL playground logic
│   │   ├── quiz/           # Quiz/flashcard engine
│   │   ├── mermaid/        # Diagram init + pan/zoom
│   │   ├── pdf/            # PDF preview/download
│   │   └── analytics/      # Local analytics + sync
│   ├── styles/
│   │   ├── tokens.css      # Design tokens (custom properties)
│   │   ├── reset.css       # Modern reset
│   │   ├── layers.css      # @layer base, components, utilities
│   │   ├── components/     # Component-scoped styles
│   │   └── print.css       # @media print
│   └── utils/              # Helpers (storage, dom, format)
├── scripts/
│   ├── build-search-index.js  # Generates search-index.json
│   ├── generate-pdf.js        # Playwright PDF generation
│   └── validate-content.js    # Frontmatter/structure validation
├── astro.config.mjs
├── package.json
├── tsconfig.json
└── README.md
```

### 7.3 Content Schema (Astro Content Collections)

```ts
// src/content/config.ts
import { defineCollection, z } from 'astro:content';

const chapters = defineCollection({
  type: 'content',
  schema: z.object({
    title: z.string(),
    description: z.string(),
    order: z.number(),
    difficulty: z.enum(['beginner', 'intermediate', 'advanced']),
    tags: z.array(z.string()),
    estimatedTime: z.string(), // "45 min"
    prerequisites: z.array(z.string()).optional(),
    learningObjectives: z.array(z.string()),
  }),
});

const quizzes = defineCollection({
  type: 'data',
  schema: z.object({
    id: z.string(),
    chapter: z.string(),
    title: z.string(),
    questions: z.array(z.object({
      id: z.string(),
      type: z.enum(['single', 'multiple', 'completion', 'ordering']),
      prompt: z.string(),
      options: z.array(z.object({ id: z.string(), text: z.string() })).optional(),
      answer: z.union([z.string(), z.array(z.string())]),
      explanation: z.string(),
      reviewLink: z.string().optional(),
    })),
  }),
});

const glossary = defineCollection({
  type: 'data',
  schema: z.object({
    term: z.string(),
    definition: z.string(),
    chapter: z.string().optional(),
    related: z.array(z.string()).optional(),
  }),
});

export const collections = { chapters, quizzes, glossary };
```

### 7.4 Build & Deploy Pipeline

```yaml
# .github/workflows/deploy.yml
name: Deploy
on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: npm ci
      - run: npm run build
      - run: npm run build:search-index
      - run: npm run generate:pdf  # Playwright headless
      - uses: actions/upload-pages-artifact@v3
        with: { path: './dist' }
  deploy:
    needs: build
    runs-on: ubuntu-latest
    permissions: { pages: write, id-token: read }
    steps:
      - uses: actions/deploy-pages@v4
```

---

## 8. IMPLEMENTATION ROADMAP

### Phase 1: Foundation (Week 1–2)
- [ ] Astro project init + TypeScript + content collections
- [ ] Design tokens (`tokens.css`) + CSS layers architecture
- [ ] Base layout: Header, Sidebar, TOC, Footer, Breadcrumbs
- [ ] Theme system (light/dark/system + toggle + persistence)
- [ ] Responsive breakpoints + fluid typography
- [ ] Skip links, focus styles, reduced motion support

### Phase 2: Navigation & Search (Week 2–3)
- [ ] Chapter sidebar (desktop sticky, mobile bottom sheet)
- [ ] In-page TOC (desktop right rail, mobile bottom sheet)
- [ ] Breadcrumbs + progressive disclosure
- [ ] Global search (MiniSearch index build + overlay UI)
- [ ] Filter chips on chapter pages
- [ ] Keyboard shortcuts (`⌘K`, `?`, tab navigation)

### Phase 3: Interactive Components (Week 3–5)
- [ ] Collapsible sections + state persistence
- [ ] Tabbed panels + deep linking + swipe
- [ ] Code blocks: syntax highlight (Shiki), copy button, line numbers
- [ ] **SQL Playground** (CodeMirror 6 + sql.js WASM)
- [ ] Quiz engine (single/multiple/completion/ordering)
- [ ] Flashcard mode (SM-2 lite)
- [ ] Progress tracking (chapter + global dashboard)

### Phase 4: Content Enhancements (Week 5–6)
- [ ] Mermaid diagrams + theme sync + pan/zoom
- [ ] PDF generation (Playwright CI) + preview modal + print CSS
- [ ] Glossary tooltips + deck builder
- [ ] Code run buttons (lazy-load Pyodide for Python)
- [ ] Analytics events (local + export)

### Phase 5: PWA & Polish (Week 6–7)
- [ ] Service Worker (Workbox) + offline.html
- [ ] Background sync for analytics
- [ ] Install prompt + splash screen
- [ ] Performance audit (Lighthouse ≥95)
- [ ] Accessibility audit (axe-core, manual testing)
- [ ] Cross-browser testing (Safari, Firefox, Chrome, Edge)

### Phase 6: Content Migration (Week 7+)
- [ ] Convert existing content to MDX collections
- [ ] Author quizzes per chapter
- [ ] Build glossary
- [ ] Create Mermaid diagrams for key concepts
- [ ] Record estimated times, prerequisites, objectives

---

## 9. QUALITY GATES

| Gate | Tool | Threshold |
|------|------|-----------|
| **Type Safety** | `tsc --noEmit` | 0 errors |
| **Lint** | `eslint . --ext .ts,.astro` | 0 errors, 0 warnings |
| **Format** | `prettier --check .` | Pass |
| **CSS** | `stylelint src/**/*.css` | 0 errors |
| **A11y (auto)** | `axe-core` in CI | 0 violations (WCAG AA) |
| **A11y (manual)** | Screen reader (NVDA/VoiceOver) | Pass key flows |
| **Performance** | Lighthouse CI | Perf ≥95, A11y ≥95, Best Practices ≥95, SEO ≥95 |
| **Bundle Size** | `vite-bundle-analyzer` | JS <150KB gzipped (initial) |
| **PWA** | Lighthouse PWA | All criteria met |
| **Search** | Manual test | <200ms results, relevant |

---

## 10. ESTIMATED BUNDLE BUDGET

| Asset | Target (gzipped) | Notes |
|-------|------------------|-------|
| **Initial HTML** | <15KB | Astro static HTML |
| **Critical CSS** | <8KB | Inlined, `@layer` |
| **Main JS** | <50KB | Core: theme, nav, search, progress |
| **CodeMirror (SQL)** | ~60KB | Loaded on demand (playground) |
| **sql.js WASM** | ~1.2MB | Cached, only if playground used |
| **Mermaid** | ~80KB | Loaded on demand (diagrams) |
| **MiniSearch Index** | ~30KB | Fetched after load |
| **Fonts (subset)** | ~40KB | Inter + JetBrains Mono, WOFF2 |
| **Total (cold, no playground)** | **<200KB** | Excellent for 3G |
| **Total (with playground)** | **~1.4MB** | Acceptable, cached |

---

## 11. OPEN QUESTIONS / DECISIONS NEEDED

1. **Hosting target:** GitHub Pages / Cloudflare Pages / Netlify / self-hosted?
2. **Analytics backend:** None (local only) / Plausible / Umami / custom?
3. **Authentication:** Needed for cross-device progress sync? (If yes: GitHub OAuth / Magic link)
4. **PDF generation:** Client-side (offline) vs Server-side (quality) — hybrid?
5. **Multi-language:** French/English toggle? (Content collections support i18n)
6. **Video embeds:** Any lecture recordings to embed? (YouTube / self-hosted)
7. **Print book:** Full-course PDF as primary deliverable?

---

## 12. APPENDIX: KEYBOARD SHORTCUTS REFERENCE

| Shortcut | Action |
|----------|--------|
| `⌘K` / `Ctrl+K` | Open global search |
| `?` | Show shortcuts help modal |
| `←` / `→` | Previous/next chapter (in chapter view) |
| `J` / `K` | Next/previous section (in chapter view) |
| `T` | Toggle chapter sidebar |
| `C` | Toggle TOC (table of contents) |
| `D` | Toggle dark mode |
| `P` | Open SQL playground (if on page) |
| `Q` | Focus first quiz on page |
| `Escape` | Close any modal/sheet/overlay |
| `Tab` / `Shift+Tab` | Navigate focusable elements |

---

*End of Specification*  
*Generated by Akari — Academic Study Companion*  
*Save location: `/Users/bilalsahili/Studies/database/site-akari-revise/REDESIGN_SPEC.md`*