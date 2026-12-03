---
name: design-system
description: Use this design system when building or updating the video editing workspace interface.
tags: ["light", "rounded", "accented", "serif"]
---
# Design System

## 1. Visual Theme & Atmosphere

Friendly, approachable design with rounded shapes and generous whitespace.

**Key Characteristics:**
- Newsreader as the heading font
- Nunito as the body font for all running text
- Heading weight 500, letter-spacing -0.336px
- Light/white background (#faf8f2) as the primary canvas
- Primary accent `#e6bf7e` used for CTAs and brand highlights
- 8 shadow level(s) detected — tinted shadows
- Rounded corners (50px+) creating a friendly, approachable feel
- Tags: light, rounded, accented, serif

## 2. Color Palette & Roles

### Primary
- **Primary Accent** (`#e6bf7e`) · `--color-primary`: Brand color, CTA backgrounds, link text, interactive highlights.
- **Secondary Accent** (`#b58748`) · `--color-secondary`: Secondary brand, hover states, complementary highlights.
- **Background** (`#faf8f2`) · `--color-bg`: Page background, primary canvas.
- **Background Secondary** (`#faf2e5`) · `--color-bg-secondary`: Cards, surfaces, alternating sections.

### Text
- **Text Primary** (`#2d3d52`) · `--color-text`: Headings and body text.
- **Text Secondary** (`#5c6b7e`) · `--color-text-secondary`: Muted text, captions, placeholders.

### Borders & Surfaces
- **Border** (`#fffefa`) · `--color-border`: Dividers, outlines, input borders.

### Full Color Palette

| # | Hex | CSS Variable | Role | Area | Contrast |
|---|---|---|---|---|---|
| 1 | `#ffffff` | `--palette-1` | block | large | text-dark |
| 2 | `#faf2e5` | `--palette-2` | block | medium | text-dark |
| 3 | `#2d3d52` | `--palette-3` | text-accent | medium | text-light |
| 4 | `#e8b7b1` | `--palette-4` | block | medium | text-dark |
| 5 | `#e1eee7` | `--palette-5` | button | medium | text-dark |
| 6 | `#8fbfa8` | `--palette-6` | badge | medium | text-dark |
| 7 | `#5c6b7e` | `--palette-7` | text-accent | medium | text-light |
| 8 | `#e6bf7e` | `--palette-8` | badge | small | text-dark |
| 9 | `#e3eef4` | `--palette-9` | badge | small | text-dark |
| 10 | `#5b8e76` | `--palette-10` | text-accent | small | text-light |
| 11 | `#f7ebd0` | `--palette-11` | badge | small | text-dark |
| 12 | `#b58748` | `--palette-12` | text-accent | small | text-dark |

## 3. Typography Rules

- **Heading Font:** `Newsreader`, sans-serif
- **Body Font:** `Nunito`, sans-serif

### Type Hierarchy

| Role | Font | Size | Weight | Line Height | Letter Spacing |
|---|---|---|---|---|---|
| H1 | Newsreader | 28px | 500 | 32.2px | -0.336px |
| H2 | Newsreader | 18px | 500 | 22.5px | -0.216px |
| Body | Nunito | 13px | 400 | 18.85px | normal |

### Type Scale

| Token | Size | Suggested Usage |
|---|---|---|
| Display | `110px` | headings |
| H1 | `56px` | headings |
| H2 | `28px` | headings |
| H3 | `24px` | headings |
| H4 | `22px` | headings |
| Body L | `20px` | body / supporting text |
| Body | `19px` | body / supporting text |
| Small | `18px` | body / supporting text |
| XS | `16px` | body / supporting text |
| Caption | `15px` | body / supporting text |

## 4. Component Stylings

### Primary Button

```css
.btn-primary {
  background: #e1eee7;
  color: #5b8e76;
  border-radius: 14px;
  padding: 10px 12px;
  font-size: 13.5px;
  font-weight: 600;
  border: none;
  cursor: pointer;
}
```

### Ghost Button

```css
.btn-ghost {
  background: transparent;
  color: #5c6b7e;
  border-radius: 14px;
  padding: 10px 12px;
  font-size: 13.5px;
  font-weight: 600;
  border: none;
  cursor: pointer;
}
```

### Pill Button

```css
.btn-pill {
  background: #fffefa;
  color: #2d3d52;
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 700;
  border: 0.854701px solid rgba(45, 61, 82, 0.14);
  cursor: pointer;
}
```

### Pill Button 2

```css
.btn-pill-2 {
  background: #8fbfa8;
  color: #fffefa;
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 700;
  border: 0.854701px solid rgb(143, 191, 168);
  cursor: pointer;
}
```

### Pill Button 3

```css
.btn-pill-3 {
  background: transparent;
  color: #5c6b7e;
  border-radius: 999px;
  padding: 0px 12px;
  font-size: 12.5px;
  font-weight: 800;
  border: none;
  cursor: pointer;
}
```

### Pill Button 4

```css
.btn-pill-4 {
  background: transparent;
  color: #ffffff;
  border-radius: 999px;
  padding: 0px 12px;
  font-size: 12.5px;
  font-weight: 800;
  border: none;
  cursor: pointer;
}
```

### Card

```css
.card {
  background: #fffefa;
  border-radius: 20px;
  padding: 12px;
  box-shadow: rgba(45, 61, 82, 0.04) 0px 2px 8px 0px;
}
```

## 5. Layout Principles

- **Base spacing unit:** `5px` — use multiples (10px, 15px, 20px, etc.)

### Spacing Scale

| Token | Value | Role |
|---|---|---|
| spacing-1 | `5px` | element |
| spacing-2 | `10px` | element |
| spacing-3 | `8px` | element |
| spacing-4 | `24px` | card |
| spacing-5 | `6px` | element |
| spacing-6 | `7px` | element |
| spacing-7 | `3px` | element |
| spacing-8 | `12px` | element |

### Border Radius Scale

| Token | Value | Element |
|---|---|---|
| radius-card | `50px` | card |
| radius-button | `14px` | button |
| radius-card | `99px` | card |
| radius-card | `24px` | card |
| radius-card | `32px` | card |
| radius-button | `12px` | button |

## 6. Depth & Elevation

| Level | Shadow | Usage |
|---|---|---|
| Deep | `rgba(45, 61, 82, 0.04) 0px 16px 36px 0px, rgba(255, 255, 255, 0.5) 0px 1px 0px 0...` | Hero sections, deep layers |
| Low | `rgba(255, 255, 255, 0.9) 0px 1px 2px 0px inset, rgba(45, 61, 82, 0.02) 0px 4px 1...` | Cards, subtle elevation |
| Low | `rgba(45, 61, 82, 0.03) 0px 1px 2px 0px` | Cards, subtle elevation |
| Mid | `rgba(45, 61, 82, 0.03) 0px 2px 6px 0px` | Dropdowns, popovers |
| Mid | `rgba(45, 61, 82, 0.06) 0px 2px 6px 0px` | Dropdowns, popovers |

> **Note:** This site uses chromatic (color-tinted) shadows rather than pure black — this is a deliberate brand choice that adds warmth to elevation.

## 7. Do's and Don'ts

### Do
- Use `#faf8f2` as the primary background color
- Use `Newsreader` for all headings and `Nunito` for body text
- Use `#e6bf7e` as the single dominant accent/CTA color
- Maintain `5px` as the base spacing unit — all gaps should be multiples
- Use rounded corners (`50px`+) consistently for all interactive elements
- Use serif fonts for headlines to maintain editorial authority
- Apply the defined shadow values for elevation
- Use weight 500 for headings to match the brand's typographic voice

### Don't
- Don't use colors outside the defined palette without justification
- Don't substitute Newsreader/Nunito with generic alternatives
- Don't use irregular spacing — stick to 5px grid
- Don't use dark/black backgrounds — this is a light-themed design
- Don't use sharp corners — they feel hostile in this rounded design language
- Don't mix in geometric sans-serif headlines — it breaks the editorial tone
- Don't use pure black (#000000) for text — use `#2d3d52` instead
- Use badges, banners, and other decorations only when they convey information or support a task

## 8. Responsive Behavior

| Breakpoint | Width | Notes |
|---|---|---|
| Mobile | < 640px | Single column, stack sections, reduce font sizes ~80% |
| Tablet | 640–1024px | 2-column where appropriate, maintain spacing ratios |
| Desktop | 1024–1440px | Full layout as designed |
| Wide | > 1440px | Max-width container, center content |

- Touch targets: minimum 44×44px on mobile
- Maintain 5px base unit across breakpoints — only scale multipliers

## 9. Agent Prompt Guide

### Quick Color Reference

```
Background:  #faf8f2
Text:        #2d3d52
Accent:      #e6bf7e
Secondary:   #b58748
Border:      #fffefa
```

### Example Prompts

1. "Build a hero section with a `#faf8f2` background, `Newsreader` heading in `#2d3d52`, and a `#e6bf7e` CTA button with 14px radius."
2. "Create a pricing card using background `#faf2e5`, border `#fffefa`, `Nunito` for text, and 15px padding."
3. "Design a navigation bar — `#faf8f2` background, `#2d3d52` links, `#e6bf7e` for active state."
4. "Build a feature grid with 3 columns, 15px gap, each card using the card component style."
5. "Create a footer with `#2d3d52` background, `#faf8f2` text, and 10px padding."

### Iteration Guide

1. Start with layout structure (sections, grid, spacing)
2. Apply colors from the palette — background first, then text, then accents
3. Set typography — font families, sizes from the type scale, weights
4. Add components — buttons, cards, inputs using the specs above
5. Apply border-radius consistently across all elements
6. Use the defined shadow values for depth
7. Check responsive behavior — test mobile and tablet layouts
8. Final pass — verify all colors match, spacing is consistent, fonts are correct

## 10. CSS Custom Properties

> Custom properties for the design system.

### Color Variables

| Variable | Value |
|---|---|
| `--rice` | `#fbf7ee` |
| `--rice-deep` | `#f4e9d0` |
| `--paper` | `#fffdf7` |
| `--paper-warm` | `#fbf1df` |
| `--ink` | `#2d3d52` |
| `--ink-soft` | `#5c6b7e` |
| `--pencil` | `#a5a89f` |
| `--line` | `#2d3d5224` |
| `--line-soft` | `#2d3d5214` |
| `--jade` | `#8fbfa8` |
| `--jade-deep` | `#5b8e76` |
| `--jade-soft` | `#e1eee7` |
| `--sky` | `#9ec2d6` |
| `--sky-deep` | `#6b96ae` |
| `--sky-soft` | `#e3eef4` |
| `--blossom` | `#e8b7b1` |
| `--blossom-deep` | `#bf7e78` |
| `--red-deep` | `#d32f2f` |
| `--blossom-soft` | `#f8e5e1` |
| `--amber` | `#e6bf7e` |
| `--amber-deep` | `#b58748` |
| `--amber-soft` | `#f7ebd0` |
| `--plum` | `#b19bb5` |
| `--plum-soft` | `#ece3ee` |
| `--plum-deep` | `#6f5677` |
| `--clay` | `#c08e6e` |
| `--clay-soft` | `#f3e4d8` |
| `--clay-deep` | `#9a6440` |
| `--shadow-paper` | `0 1px 0 #fff9 inset, 0 8px 24px #2d3d520f, 0 1px 0 #2d3d520a` |
| `--shadow-card` | `0 1px 0 #fff9 inset, 0 14px 36px #2d3d521a, 0 2px 0 #2d3d520f` |
| ... | *(6 more)* |

### Spacing Variables

| Variable | Value |
|---|---|
| `--r-sm` | `10px` |
| `--r-md` | `14px` |
| `--r-lg` | `20px` |
| `--r-xl` | `26px` |
| `--r-pill` | `999px` |
| `--bottomnav-clearance` | `88px` |
| `--glass-blur-sm` | `8px` |
| `--glass-blur-md` | `16px` |
| `--glass-blur-lg` | `24px` |
| `--grain-opacity` | `.42` |

### Typography Variables

| Variable | Value |
|---|---|
| `--font-display` | `"Newsreader", "Source Serif 4", "Times New Roman", serif` |
| `--font-body` | `"Nunito", "Plus Jakarta Sans", system-ui, sans-serif` |
| `--font-hand` | `"Nunito", "Plus Jakarta Sans", system-ui, sans-serif` |
| `--font-zh` | `"Noto Serif SC", "Songti SC", serif` |

### Other Variables

| Variable | Value |
|---|---|
| `--ease-spring` | `cubic-bezier(.4, 0, .2, 1)` |
| `--ease-soft` | `cubic-bezier(.4, 0, .2, 1)` |
| `--ease-ink` | `cubic-bezier(.4, 0, .2, 1)` |
| `--ease-bounce` | `cubic-bezier(.4, 0, .2, 1)` |
| `--dur-fast` | `.15s` |
| `--dur-base` | `.22s` |
| `--dur-slow` | `.35s` |
