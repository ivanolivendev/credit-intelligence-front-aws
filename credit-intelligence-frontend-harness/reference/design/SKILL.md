---
description: Design and implement the Crédito Inteligente Angular
  interface using its AI-native fintech visual system. Use for
  dashboards, credit analysis, risk assessment, AI insights, navigation,
  shared components, styling, and visual refinements.
name: credito-inteligente-ai-visual
---

# Crédito Inteligente --- AI Financial Intelligence Visual Skill

## Purpose

Build a polished, credible, AI-native financial intelligence
product---not a generic admin dashboard, a crypto trading screen, or a
neon-heavy AI demo.

The visual identity is **AI Intelligence**: dark graphite surfaces,
restrained violet for AI capabilities, cyan for data and analytical
signals, precise typography, and clear financial information hierarchy.

The product should feel suitable for a serious fintech, bank-facing
demonstration, and investor presentation.

## Core visual principles

1.  **Clarity before decoration.** Financial values, risk explanations,
    decisions, and evidence must be easy to scan.
2.  **Dark-first interface.** Use a graphite/near-black foundation. If
    light mode is requested, preserve the same semantic colors and
    hierarchy.
3.  **Violet means intelligence.** Reserve violet for AI-generated
    insights, intelligent actions, model-related features, and AI
    status.
4.  **Cyan means data.** Use cyan for analytical highlights, charts,
    data points, selected metrics, and informational emphasis.
5.  **Risk colors are semantic.** Green, amber, and red communicate
    outcome/risk states only---not decoration.
6.  **Subtle depth.** Prefer restrained borders, layered surfaces, and
    soft shadows over strong glassmorphism, glowing outlines, or
    gradients everywhere.
7.  **Consistent iconography.** Use Lucide Angular throughout. Do not
    mix icon families.
8.  **Accessible by default.** Maintain readable contrast, visible focus
    states, keyboard support, and non-color status indicators.

## Design tokens

Use CSS custom properties as the source of truth. Keep tokens
centralized and avoid scattering raw hex values through component
styles.

``` scss
:root {
  color-scheme: dark;

  /* Foundations */
  --ci-bg: #11131B;
  --ci-surface-1: #171A24;
  --ci-surface-2: #1B1E2B;
  --ci-surface-3: #242838;
  --ci-border: #303548;
  --ci-border-subtle: #272C3C;

  /* Text */
  --ci-text-primary: #F1F3F9;
  --ci-text-secondary: #A7AEC0;
  --ci-text-muted: #747D92;
  --ci-text-inverse: #11131B;

  /* Brand and data */
  --ci-violet: #8B5CF6;
  --ci-violet-hover: #A78BFA;
  --ci-violet-soft: rgba(139, 92, 246, 0.14);
  --ci-cyan: #22D3EE;
  --ci-cyan-hover: #67E8F9;
  --ci-cyan-soft: rgba(34, 211, 238, 0.12);

  /* Semantic status */
  --ci-success: #34D399;
  --ci-success-soft: rgba(52, 211, 153, 0.12);
  --ci-warning: #FBBF24;
  --ci-warning-soft: rgba(251, 191, 36, 0.12);
  --ci-danger: #F87171;
  --ci-danger-soft: rgba(248, 113, 113, 0.12);
  --ci-info: #60A5FA;
  --ci-info-soft: rgba(96, 165, 250, 0.12);

  /* Shape and depth */
  --ci-radius-sm: 8px;
  --ci-radius-md: 12px;
  --ci-radius-lg: 16px;
  --ci-radius-xl: 20px;
  --ci-shadow-card: 0 8px 28px rgba(0, 0, 0, 0.18);

  /* Spacing scale (4px base) */
  --ci-space-1: 4px;
  --ci-space-2: 8px;
  --ci-space-3: 12px;
  --ci-space-4: 16px;
  --ci-space-5: 20px;
  --ci-space-6: 24px;
  --ci-space-8: 32px;
  --ci-space-10: 40px;
  --ci-space-12: 48px;

  /* Typography */
  --ci-font-ui: "Inter", sans-serif;
  --ci-font-display: "Manrope", sans-serif;
}
```

Do not use the example tokens as a reason to hardcode colors in
individual components. Reference the variables.

## Typography

-   **Manrope:** page titles, section headings, prominent numeric
    highlights, and brand moments.
-   **Inter:** body copy, labels, forms, tables, helper text, and dense
    data.
-   Recommended weights: 400, 500, 600, 700.
-   Use tabular numerals for currency, percentages, dates, scores, and
    other values that need column alignment.
-   Avoid oversized headings that push useful financial content below
    the fold.
-   Keep secondary text legible; muted text must not become low-contrast
    microcopy.

Suggested hierarchy: - Page title: 24--30px, Manrope 650/700. - Section
title: 16--20px, Inter 600. - Card metric: 26--34px, Manrope 650/700. -
Body: 14--16px, Inter 400. - Label: 12--13px, Inter 500. - Dense table:
13--14px, Inter 400/500.

Load fonts from a reliable local or hosted source and provide sensible
fallbacks. Avoid loading unnecessary font weights.

## Icon system

Use **Lucide Angular** consistently.

Install:

``` bash
npm install lucide-angular
```

Use the package's Angular component/API according to the installed
version and project conventions. Keep icon size and stroke weight
consistent. Typical sizes: - Sidebar/navigation: 18--20px. - Inline
actions: 16--18px. - Empty states or feature illustrations: 28--36px.

Suggested icon vocabulary: - Dashboard: `layout-dashboard` - Customers:
`users` - Credit analysis: `chart-no-axes-combined` - Credit score:
`gauge` - Risk: `shield-alert` - AI insights: `brain-circuit` -
Documents: `file-text` - History: `history` - Settings: `settings` -
Approval: `badge-check` - Search: `search` - Filters:
`sliders-horizontal` - Export: `download` - Notifications: `bell` -
Help: `circle-help`

Use icons to reinforce labels, not replace essential text. Do not invent
icon names if the installed Lucide version differs; verify the package's
supported icon exports.

## Layout and navigation

### App shell

-   Persistent left sidebar on desktop, approximately 240--264px wide.
-   Sidebar background: `--ci-surface-1` or `--ci-bg`.
-   Main content background: `--ci-bg`.
-   Header should be quiet and functional: breadcrumbs/page context,
    search if useful, notifications, and user menu.
-   Main content should have a comfortable max-width where appropriate
    and responsive horizontal padding.
-   On smaller screens, collapse navigation into a drawer or compact
    navigation pattern.

### Sidebar

-   Brand mark and product name at the top.
-   Group navigation by task, not by technical implementation.
-   Active item: subtle violet-tinted surface and clear text/icon
    emphasis.
-   Hover: restrained surface change.
-   Avoid bright full-width gradients and excessive separators.

Suggested navigation: - Visão geral - Clientes - Análise de crédito -
Avaliação de risco - Insights da IA - Relatórios - Histórico -
Configurações

Only include sections that exist in the product. Do not create fake
navigation destinations.

## Component recipes

### KPI cards

-   Use `--ci-surface-2`, subtle border, and 12--16px radius.
-   Label first, value second, comparison/context third.
-   Use tabular numerals.
-   Use semantic color only when the trend has a clear meaning.
-   Do not use a different saturated color for every card.

### Credit score

-   Make the score prominent and easy to interpret.
-   Pair the number with a text classification and explanation.
-   A circular gauge may be used, but never rely on color alone.
-   State the scale and explain what higher/lower values mean.
-   Avoid implying that a model score is a guaranteed lending decision.

### Risk assessment

-   Present risk category, key drivers, evidence, and uncertainty
    separately.
-   Use amber/red only for actual warning or risk states.
-   Explain why a classification was produced; do not show an
    unexplained score alone.
-   Distinguish observed facts from model-generated inferences.

### AI insights panel

-   Use a subtle violet accent, such as a left border, small icon badge,
    or soft violet surface.
-   Clearly label generated content as AI-generated.
-   Separate recommendation, rationale, supporting evidence, and
    confidence/limitations when available.
-   Never fabricate confidence values, citations, explanations, or model
    outputs.
-   Provide a clear path to inspect source data where the product
    supports it.

### Charts and analytics

-   Use cyan as the primary data highlight and violet for AI-related
    series or overlays.
-   Keep gridlines quiet and labels legible.
-   Provide legends, units, date ranges, and accessible summaries.
-   Do not encode risk solely by color.
-   Avoid 3D charts, decorative gauges, and unnecessary animation.

### Tables

-   Use compact but breathable rows.
-   Align numeric values consistently; right-align currency and
    quantitative columns.
-   Keep headers visually distinct without heavy fills.
-   Provide clear sorting/filter states.
-   Support loading, empty, error, and pagination states.
-   On mobile, use responsive columns or a deliberate card
    transformation; do not simply shrink text.

### Buttons

-   Primary action: violet fill with accessible contrast.
-   Secondary action: surface fill or transparent with border.
-   Tertiary action: quiet text button.
-   Destructive action: semantic danger styling and confirmation when
    consequential.
-   Provide hover, focus-visible, active, disabled, and loading states.
-   Button labels should describe the action, e.g. "Analisar crédito",
    not vague labels like "Continuar" when context is unclear.

### Forms

-   Labels must remain visible; do not rely only on placeholders.
-   Explain required formats and validation errors.
-   Use clear focus rings.
-   Group related financial inputs.
-   Preserve entered values when validation fails.

### Status badges

-   Use small, restrained pills with both text and semantic color.
-   Examples: "Aprovado", "Em análise", "Atenção", "Reprovado".
-   Never use green/amber/red as decorative brand colors.

### Empty, loading, and error states

-   Empty state: explain what belongs here and provide a relevant next
    action.
-   Loading state: use skeletons for content regions; avoid full-screen
    spinners for routine requests.
-   Error state: explain what happened and how to retry or recover.
-   Do not fabricate sample customer records or financial results in
    production-facing views. Clearly mark mock/demo data.

## Motion and effects

-   Use short, purposeful transitions, typically 150--220ms.
-   Animate state changes, drawers, tooltips, and chart entry only when
    it improves comprehension.
-   Avoid pulsing neon, constant shimmer, animated backgrounds, and
    excessive parallax.
-   Respect `prefers-reduced-motion`.
-   Glass effects may be used sparingly for overlays, never as the
    default surface treatment.

## Angular implementation guidance

-   Keep design tokens centralized in global SCSS/CSS variables.
-   Prefer reusable, standalone components where consistent with the
    project's Angular version and architecture.
-   Build shared primitives for buttons, cards, badges, page headers,
    data tables, and AI insight panels.
-   Keep feature-specific business logic out of purely presentational
    components.
-   Use semantic HTML and Angular accessibility patterns.
-   Do not introduce Angular Material or another component framework
    automatically if the project already has a component system. If
    Angular Material is already in use, theme it to match this identity
    rather than leaving default Material styling.
-   Avoid mixing multiple icon packages.
-   Keep responsive behavior intentional at desktop, tablet, and mobile
    breakpoints.
-   Follow existing project conventions before changing architecture or
    dependencies.

## Suggested feature structure

Adapt to the existing repository; do not restructure a working project
unnecessarily.

``` text
src/app/
  core/
    layout/
    navigation/
    services/
  shared/
    components/
    icons/
    pipes/
  features/
    dashboard/
    customers/
    credit-analysis/
    risk-assessment/
    ai-insights/
    reports/
  styles/
    _tokens.scss
    _typography.scss
    _components.scss
    styles.scss
```

## Quality checklist

Before considering a screen complete, verify:

-   [ ] It clearly belongs to Crédito Inteligente's AI-native fintech
    identity.
-   [ ] Graphite surfaces, violet AI accents, and cyan data accents are
    used consistently.
-   [ ] Risk colors are semantic and not decorative.
-   [ ] Inter and Manrope have clear, consistent roles.
-   [ ] Lucide Angular is the only icon family.
-   [ ] Financial values use tabular numerals and clear units.
-   [ ] Scores and risk labels include explanatory context.
-   [ ] AI-generated content is identified and does not overstate
    certainty.
-   [ ] Loading, empty, error, hover, focus, and disabled states are
    considered.
-   [ ] Keyboard navigation and contrast are usable.
-   [ ] The layout works on desktop, tablet, and mobile.
-   [ ] No fake metrics, customers, claims, or destinations have been
    introduced.
-   [ ] Existing project architecture and conventions have been
    respected.

## Instructions to the coding agent

When asked to implement or refine a Crédito Inteligente screen:

1.  Inspect the existing Angular project, installed dependencies,
    routes, and styling conventions first.
2.  Reuse existing components and patterns where possible.
3.  Apply this visual system consistently; do not redesign unrelated
    features.
4.  Implement real responsive behavior and all relevant interaction
    states.
5.  Use realistic content only when supplied by the project or user.
    Mark placeholders and mock data explicitly.
6.  After implementation, summarize the files changed and any
    dependencies or assumptions.
