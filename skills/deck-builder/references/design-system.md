# Default deck design system — reference

Optional catalog for the runtime's built-in design system. Load this only
when building a deck **with** the default system; skip it entirely when the
deck ships its own design.

Fonts: Space Grotesk (display) · IBM Plex Sans (text) · IBM Plex Mono (data).
Canvas: 1920×1080 logical px by default (`canvas` in the manifest).

## Tokens

All styling resolves through `--deck-*` custom properties. Core names
(overridable via manifest `palette`, camelCase keys map to kebab-case):

- Brand: `brand`, `brandStrong`, `accent`, `grad`
- Semantic: `ok`, `warn`, `danger` (+ `-bg` variants in CSS)
- Surfaces: `bg`, `slideBg`, `card`, `sunken`
- Text: `fg`, `body`, `muted`, `subtle`
- Lines: `border`, `borderSubtle`
- Fonts: `fontDisplay`, `fontSans`, `fontMono`
- Type scale: `--deck-text-xs` … `--deck-text-4xl` (CSS only)

Any *other* palette key defines a new token (`"pink": "#e9479b"` →
`--deck-pink`) usable from `deck.css` and fragments.

## Structure conventions

- Content slides scaffold: `.eyebrow` kicker → `<h2>` → `<p class="lead">` →
  one content block.
- One `<span class="gradient-text">…</span>` highlight per hero/divider title.
- `.badge` / `.chip` for metadata and tags; numbers as `.stats` figures.
- The glow backdrop is automatic on `hero`, `divider`, `closing` (add class
  `glow` elsewhere).
- Prefer a `grid-3` of `.card`s or a `.timeline` over long bullet lists;
  `grid-N` holds exactly N items.

## Pattern catalog

**Hero / title** (slide `class: "hero"`):

```html
<span class="eyebrow">Acme Corp · Board Review · Q3 2026</span>
<h1>Ship <span class="gradient-text">twice as fast</span> without breaking trust</h1>
<p class="subtitle">A plan for the platform team</p>
<div class="byline">
  <span><strong>Dana Reyes</strong> · VP Engineering</span>
  <span><strong>Sam Ortiz</strong> · Product</span>
</div>
```

**Section divider** (slide `class: "divider"` — big gradient numeral):

```html
<div class="numeral">02</div>
<div>
  <span class="eyebrow">Part two</span>
  <h2>What we build</h2>
  <p>Three workstreams, one shared platform layer underneath them.</p>
  <div class="chips"><span class="chip">infra</span><span class="chip">tooling</span></div>
</div>
```

**Content scaffold + card grid** (default slide, no class):

```html
<span class="eyebrow">Product · Capabilities</span>
<h2>Three pillars</h2>
<p class="lead">Each pillar ships independently but compounds with the others.</p>
<div class="grid-3">
  <div class="card"><h3>Observe</h3><p>Every run traced end to end.</p></div>
  <div class="card"><h3>Detect</h3><p>Regressions caught before rollout.</p></div>
  <div class="card"><h3>Explain</h3><p>Every decision attributable.</p></div>
</div>
```

**Stat row**:

```html
<span class="eyebrow">Impact · Measured</span>
<h2>What changed in 90 days</h2>
<div class="stats">
  <div class="stat"><span class="value">−38%</span><span class="label">Lead time</span><span class="note">Idea to production</span></div>
  <div class="stat"><span class="value">4.2×</span><span class="label">Deploy frequency</span></div>
  <div class="stat"><span class="value">99.98%</span><span class="label">Uptime</span><span class="note">Rolling 12 months</span></div>
</div>
```

**Timeline / roadmap**:

```html
<span class="eyebrow">Plan · H1</span>
<h2>Roadmap</h2>
<div class="timeline">
  <div class="step"><span class="node">M1</span><div><h3>Baseline</h3><p>Instrument the current pipeline.</p></div></div>
  <div class="step"><span class="node">M2</span><div><h3>Detection</h3><p>Alert on capability loss pre-rollout.</p></div></div>
  <div class="step"><span class="node">M3</span><div><h3>Validation</h3><p>Clinician sign-off workflow.</p></div></div>
</div>
```

**Split** (main content + narrow aside):

```html
<span class="eyebrow">Team · Partners</span>
<h2>Who's building this</h2>
<div class="split">
  <div class="timeline">…steps…</div>
  <div class="card">
    <span class="eyebrow">Backed by</span>
    <div class="chips"><span class="chip">CHU Brest</span><span class="chip">France 2030</span></div>
  </div>
</div>
```

**Comparison** (`.compare`, winning column `highlight`):

```html
<span class="eyebrow">Approach</span>
<h2>Manual review vs. agentic triage</h2>
<div class="compare">
  <div class="col"><h3>Today</h3><ul><li>Sequential handoffs</li><li>45 min median</li></ul></div>
  <div class="col highlight"><h3>With agents</h3><ul><li>Parallel retrieval</li><li>12 min median</li></ul></div>
</div>
```

**Quote** (slide `class: "quote"`):

```html
<blockquote>Minutes saved from arrival to thrombolysis become neurons saved.</blockquote>
<cite><strong>Prof. A. Muller</strong> · Head of Neurology, CHU Brest</cite>
```

**Closing** (slide `class: "closing"`):

```html
<span class="eyebrow">Thank you</span>
<h1>Let's <span class="gradient-text">build it</span></h1>
<p class="subtitle">dana@acme.dev · acme.dev/platform</p>
```

Custom slides mix freely with these: reuse the tokens
(`var(--deck-brand)`, `var(--deck-card)`, `var(--deck-font-mono)`) inside
custom CSS so the deck stays coherent across themes.
