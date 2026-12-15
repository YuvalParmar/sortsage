# SortSage UI Design Direction

## Subject & Audience
**Product**: SortSage - "Ask anything about recycling. Get expert answers."
**Audience**: Environmentally-conscious individuals who need quick, authoritative recycling guidance for their specific city
**Primary Job**: Upload a waste photo → get instant AI classification + local recycling rules; or ask a natural language question → get cited answer

---

## Color Palette (Intentional, not default)

| Token | Hex | Usage | Rationale |
|-------|-----|-------|-----------|
| `--color-forest` | #1B4D3E | Primary brand, headers, CTAs | Deep forest green - evokes nature, recycling, growth without being "generic eco-green" |
| `--color-forest-light` | #2D6B5E | Hover states, secondary actions | Lighter variant for interaction feedback |
| `--color-forest-pale` | #E8F4F0 | Subtle backgrounds, selected states | 5% opacity - barely there, not a "wash" |
| `--color-soil` | #8B6B4A | Accent for "organic" category | Warm earth tone - distinguishes organic waste from plastic/metal |
| `--color-steel` | #5A6B7B | Accent for "metal" category | Cool industrial tone - distinguishes metal |
| `--color-pet` | #3D8B9C | Accent for "plastic" category | Clear water tone - evokes PET bottles |
| `--color-paper` | #C9B896 | Accent for "paper" category | Kraft paper tone |
| `--color-surface` | #FFFFFF | Card backgrounds, modals | Pure white - clean, clinical feel for accuracy |
| `--color-background` | #F0F5F2 | Page background | Very subtle green-tinted off-white, not gray |
| `--color-border` | #D1DCD6 | Dividers, input borders | Subtle, not heavy |
| `--color-text-primary` | #1A2E26 | Body text, headings | Near-black with green undertone |
| `--color-text-secondary` | #5A6E62 | Captions, metadata | Muted but readable |
| `--color-success` | #2E7D32 | Accepted badges, positive feedback | Clear green, not the primary brand green |
| `--color-error` | #C62828 | Rejected badges, errors | Clear red |
| `--color-warning` | #EF6C00 | Partial acceptance, cautions | Amber |

**No warm cream (#F4F1EA), no terracotta (#D97757), no acid green, no near-black (#0B0B0B).**

---

## Typography

| Role | Font | Size/Weight | Notes |
|------|------|-------------|-------|
| Display/Logo | **Space Grotesk** | 2.5rem / 600 | Geometric, slightly technical - fits "AI concierge" |
| Headings | **Space Grotesk** | H1: 2rem/600, H2: 1.5rem/500, H3: 1.125rem/500 | Single family, clear hierarchy |
| Body | **DM Sans** | 1rem / 400, line-height 1.6 | Humanist, readable at small sizes |
| Mono/Data | **JetBrains Mono** | 0.875rem / 400 | Polymer codes, confidence %, technical details |

**Scale**: 1rem = 16px base. Modular scale ratio 1.25.
- H1: 2rem (32px)
- H2: 1.6rem (25.6px)
- H3: 1.28rem (20.5px)
- Body: 1rem (16px)
- Small: 0.8rem (12.8px)
- Tiny: 0.64rem (10.2px)

**No all-caps labels. No single-word highlighting. Sentence case throughout.**

---

## Spacing System

Base unit: **8px** (0.5rem)

| Token | Value | Use |
|-------|-------|-----|
| `--space-1` | 4px | Icon gaps, tight inline |
| `--space-2` | 8px | Default component padding |
| `--space-3` | 12px | Form field gaps |
| `--space-4` | 16px | Card padding, section spacing |
| `--space-5` | 24px | Section vertical rhythm |
| `--space-6` | 32px | Major section breaks |
| `--space-8` | 48px | Page-level margins |

**Layout alignment**: Left-aligned content, max-width 720px (45rem). Centered hero only.

---

## Border Radius

| Token | Value | Use |
|-------|-------|-----|
| `--radius-sm` | 4px | Badges, chips, small inputs |
| `--radius-md` | 8px | Buttons, cards, dropdowns |
| `--radius-lg` | 16px | Modals, upload zone, major containers |
| `--radius-full` | 9999px | Pills, avatar, progress rings |

**Not everything the same radius. Hierarchy matters.**

---

## Shadows / Elevation

| Token | Value | Use |
|-------|-------|-----|
| `--shadow-sm` | 0 1px 2px rgba(26,46,38,0.06) | Cards at rest |
| `--shadow-md` | 0 4px 12px rgba(26,46,38,0.08) | Hovered cards, dropdowns |
| `--shadow-lg` | 0 8px 24px rgba(26,46,38,0.12) | Modals, upload zone active |

**No soft grey rgba(0,0,0,.1) on everything. Shadows use brand color tint.**

---

## Icon Style

**Lucide** (already in use) - 2px stroke, 24x24 default, 20x20 compact
- Outline style, not filled
- Consistent 2px stroke weight
- Semantic: recycling symbols, leaf for organic, factory for metal, bottle for plastic

---

## Component Variants

### Buttons
| Variant | Style | Use |
|---------|-------|-----|
| Primary | Forest bg, white text, md radius | Main CTAs (Analyze, Ask) |
| Secondary | White bg, forest border/text, md radius | Alternative actions |
| Ghost | Transparent, forest text, md radius | Tertiary, "Change city" |
| Destructive | Error bg, white text | Delete, "Not accepted" feedback |

**States**: Hover (lighten 10%), Active (darken 10%), Focus (ring: 2px forest-pale), Disabled (30% opacity)

### Inputs
- Border: `--color-border`, 1px
- Focus: 2px solid `--color-forest`, no outline
- Error: 2px solid `--color-error`
- Radius: `--radius-md`
- Padding: 12px 16px
- Placeholder: `--color-text-secondary` at 60% opacity

### Cards
- Background: `--color-surface`
- Border: 1px `--color-border`
- Radius: `--radius-lg`
- Padding: `--space-4`
- Shadow: `--shadow-sm` at rest, `--shadow-md` on hover
- **No gradient washes**

### Badges (Material Status)
| Status | Style |
|--------|-------|
| Accepted | `--color-success` bg (10%), `--color-success` text, `--radius-full` |
| Not Accepted | `--color-error` bg (10%), `--color-error` text, `--radius-full` |
| Partial | `--color-warning` bg (10%), `--color-warning` text |

### Upload Zone
- Border: 2px dashed `--color-border`
- Active drag: 2px solid `--color-forest`, bg `--color-forest-pale`
- Radius: `--radius-lg`
- Centered icon + text, no "dropzone" library styling

---

## Motion Principles

| Principle | Value |
|-----------|-------|
| Single orchestrated moment | Page load: hero fades in (200ms), sections slide up staggered (300ms each, 50ms delay) |
| Action-driven motion | Button press: scale 0.98 (50ms). Upload: progress ring rotates. Results: cards slide up (300ms) |
| No scatter | No hover transitions on every card. No fade-in on every list item. |
| Respect reduced motion | `@media (prefers-reduced-motion: reduce)` → all animations 0.01ms |
| Easing | `cubic-bezier(0.2, 0.8, 0.2, 1)` (Material standard) |
| Durations | Fast: 150ms, Normal: 300ms, Slow: 500ms |

**Keyframes**:
- `fadeIn`: opacity 0→1
- `slideUp`: translateY(16px) + opacity 0 → 0 + 1
- `scaleIn`: scale(0.95) + opacity 0 → 1 + 1
- `pulseSoft`: opacity 1 → 0.7 → 1 (for loading)

---

## Layout Wireframes

### Mobile (320px+)
```
┌─────────────────────┐
│  SortSage (logo)    │
│  Tagline            │
├─────────────────────┤
│  [City Selector ▼]  │
├─────────────────────┤
│  ┌───────────────┐  │
│  │  UPLOAD ZONE  │  │  ← Full width, tall
│  │  [icon]       │  │
│  └───────────────┘  │
├─────────────────────┤
│  Ask a Question     │
│  [input........][Ask]│
├─────────────────────┤
│  Results (stacked)  │
│  ┌───────────────┐  │
│  │ Material Card │  │
│  └───────────────┘  │
│  ┌───────────────┐  │
│  │ Material Card │  │
│  └───────────────┘  │
│  Impact Summary     │
└─────────────────────┘
```

### Desktop (768px+)
```
┌─────────────────────────────────────┐
│           SortSage                  │
│    Ask anything about recycling.    │
├─────────────────────────────────────┤
│ [City ▼]                            │
├──────────────────┬──────────────────┤
│  UPLOAD ZONE     │  Ask a Question  │
│  (tall, square)  │  [input........] │
│                  │  [Ask]           │
├──────────────────┼──────────────────┤
│  RESULTS (2-col) │  Chat History    │
│  ┌─────┬─────┐   │  (collapsible)   │
│  │Card │Card │   │                  │
│  └─────┴─────┘   │                  │
│  Impact Card     │                  │
└──────────────────┴──────────────────┘
```

---

## Accessibility Baseline

- **Contrast**: All text ≥ 4.5:1 (AA), large text ≥ 3:1
- **Focus**: Visible 2px ring on all interactive elements
- **ARIA**: `aria-live="polite"` on results, `aria-label` on icon buttons
- **Keyboard**: Full operability, logical tab order
- **Screen reader**: Semantic HTML, no div soup
- **Reduced motion**: Respected globally

---

## Empty & Error States

- **Empty upload**: Illustration + "Drop a waste photo to begin"
- **Empty chat**: "Try: 'Can I recycle pizza boxes in Seattle?'"
- **Error**: Inline, specific ("File too large (max 10MB)"), actionable ("Try a smaller image")
- **Offline**: Banner "Connection lost. Retrying..." with retry button

---

## What Makes This Distinctive

1. **Forest green system** - not generic eco-green, not warm cream. Deep, authoritative.
2. **Category-specific accents** - plastic=water blue, metal=steel, organic=soil, paper=kraft. The UI teaches the material categories.
3. **Single type family for display (Space Grotesk)** - technical but human, fits "AI concierge"
4. **Left-aligned, generous whitespace** - not centered "hero" default
5. **No gradient washes, no card kit repetition** - each section has purposeful structure
6. **Motion answers actions** - not decorative entrance animations
7. **Technical mono for data** - polymer codes, confidence %, sources feel precise

---

## Implementation Notes

- Tailwind config extends with these tokens
- CSS custom properties for dynamic theming (future: dark mode)
- Components in `frontend/src/components/`
- Animations in `frontend/index.html` tailwind config
- Reduced motion media query in global CSS