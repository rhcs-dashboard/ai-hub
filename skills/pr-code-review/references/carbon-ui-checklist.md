# Carbon / SCSS / Angular UI Review Checklist

Scope: frontend changes under `src/pybind/mgr/dashboard/frontend/`. Applies only
to lines the diff adds or changes; do not ask for churn on untouched code.
Complements `../../ceph-dashboard-standards/SKILL.md` (which wins on conflict)
and `ceph-review-checklist.md` §5. Sources: files in [`carbon/`](carbon/README.md)
and the link-only references listed there.

## 1. SCSS: minimal, component-scoped, Carbon-first

**Principle: achieve the look with Carbon components, grid, tokens and utilities;
write SCSS only for what Carbon cannot express, scoped to the one component.**

- New/changed `.scss` is small and lives in the component's own stylesheet
  (`<name>.component.scss`). Global styles (`frontend/src/styles*`) are not edited
  for a single component's needs.
- Before accepting any custom rule, ask: does a Carbon component input, the grid,
  a spacing/type token, a layout token or a `utilities/*` mixin already do this?
  If yes → `Architecture`.
- Flag in added SCSS:
  - hard-coded colors (`#hex`, `rgb()`), px font sizes, px spacing, magic
    z-indexes, hand-written shadows, transitions or focus rings;
  - Bootstrap classes/variables or overriding Bootstrap (legacy, being removed);
  - `@import` (use the Sass module system: `@use`), `!important`, deep
    `::ng-deep`/descendant overrides of Carbon internals, ID selectors,
    over-nested selectors, duplicated rules already present elsewhere;
  - re-implementing buttons, tables, modals, tabs, tags, notifications, grid or
    form layout in CSS.
- Use tokens/helpers, not literals (`carbon/carbon_styles_docs_sass.md`):

| Need | Use |
| --- | --- |
| Colors | `@use '@carbon/styles/scss/theme'` → `theme.$background`, `theme.$text-primary`, … (CSS custom props, theme-aware); palette swatches via `scss/colors` only when no theme token fits |
| Spacing | `@use '@carbon/styles/scss/spacing'` → `spacing.$spacing-05`, … |
| Typography | `@use '@carbon/styles/scss/type'` → `@include type.type-style('body-01')` |
| Breakpoints | `@use '@carbon/styles/scss/breakpoint'` → `breakpoint.up('md')` etc. |
| Motion | `@use '@carbon/styles/scss/motion'` → duration tokens + `motion(standard, productive)` |
| Px → rem | `utilities/convert` |
| Focus ring, visually hidden, truncate, z-index, skeleton, reset | `utilities/focus-outline`, `visually-hidden`, `text-truncate`/`text-overflow`, `z-index`, `skeleton`, `button-reset` |
| Size / density that follows context | layout tokens `--cds-layout-size-height`, `--cds-layout-density-padding-inline` (with a default fallback) |

- Target Carbon selectors with `$prefix` (`.#{$prefix}--…`), never a literal that
  would break if the prefix changes.
- `@use '@carbon/styles'` (whole library) appears only in the single app
  entrypoint; component stylesheets `@use` only the specific modules they need
  (modules compile independently). Config (`with (...)`) happens once, first.
- Layout: Carbon CSS Grid (`cds--css-grid`, `cds--col-span-*`, or `cdsGrid`/
  `cdsRow`/`cdsCol`) is the default; flexbox grid is opt-in via
  `$use-flexbox-grid` and should not be introduced casually. No hand-rolled
  float/flex page grids.
- Theming via `cdsLayer` (and `styles.theme(...)` at the root), never a per-
  component `theme` input (deprecated) or manual dark/light color switching.

## 2. carbon-components-angular usage (`carbon/cca_*`)

- Prefix is `cds`: `<cds-*>`, `cdsButton`, `cdsIcon`. Flag `ibm-*` / `ibmIcon`
  (deprecated, removal planned before v6).
- Sizes are `sm | md | lg` (`xl` no longer valid on form components).
- Prefer the matching Carbon component over raw HTML + CSS; check
  `carbon-components-angular/src/<component>` (link in `carbon/README.md`) for
  the supported inputs/outputs before approving custom markup.
- Icons come from `@carbon/icons` via the shared icon component/`Icons` enum.

## 3. Angular style (`carbon/angular_style-guide.md`)

- `inject()` over constructor parameter injection.
- Template-only members are `protected`; Angular-initialised members
  (`input`, `model`, `output`, queries) are `readonly`.
- `[class.x]` / `[style.x]` bindings, not `ngClass` / `ngStyle`.
- Event handlers named for what they do (`saveUserData()`), not the event
  (`handleClick()`), unless dispatching a complex keydown.
- Lifecycle hooks stay thin (call well-named methods); implement the lifecycle
  interface (`implements OnInit`).
- Group injected deps, inputs, outputs, queries before methods.
- Complex template logic moves to TS (`computed`); components stay presentation-
  focused (validation/transform logic in separate functions/services).
- File names: hyphenated, match the primary class, component `.ts/.html/.scss/
  .spec.ts` share one basename; no generic `helpers.ts`/`utils.ts`/`common.ts`;
  directive selectors use the app prefix + camelCase attribute.
- Dashboard-specific choices (standalone, signals, `OnPush`, `cd-` selector) are
  enforced via `ceph-dashboard-standards`.

## 4. Accessibility (`carbon/angular_a11y.md`, ARIA APG link)

- Use native `<button>`/`<a>` (attribute-selector components on native elements),
  not clickable `<div>`/`<span>`.
- Custom widgets follow the matching WAI-ARIA APG pattern (roles, states,
  keyboard interaction, focus management); prefer the Carbon component that
  already implements it.
- Dynamic announcements via `LiveAnnouncer`/`aria-live`; modal focus trapping via
  Carbon's modal (or `cdkTrapFocus`), not custom code.
- Routing: focus moves to main content after navigation; active nav links set
  `ariaCurrentWhenActive="page"`.
- `@defer` content that appears later must be announced to assistive tech.
- No information by color alone; focus remains visible (use the Carbon
  `focus-outline` utility rather than `outline: none`).

## 5. Severity

- `Architecture`: custom SCSS that duplicates Carbon capability; hard-coded
  color/px/shadow; Bootstrap added; `@import`; `::ng-deep` into Carbon internals;
  `ibm-` components; clickable non-interactive elements; theme input instead of
  `cdsLayer`.
- `Nit`: SCSS slightly larger than needed, literal `cds--` instead of `$prefix`,
  `ngClass`/`ngStyle`, constructor injection, handler/file naming, missing
  `protected`/`readonly`.
- `Blocker`: keyboard-inaccessible interactive control, or removal of focus
  visibility.
