# Carbon / Angular UI reference snapshots

Used by [`../carbon-ui-checklist.md`](../carbon-ui-checklist.md). Prefer that
checklist; open these only to confirm a rule, reading just the relevant section.
Do not edit the snapshots.

Snapshot date: 2026-12-22.

## Vendored (verbatim)

| Local file | Source | Use for |
| --- | --- | --- |
| `carbon_docs_guides_sass.md` | <https://github.com/carbon-design-system/carbon/blob/main/docs/guides/sass.md> | `@use` module system, config vars, optimizing builds, `$prefix` |
| `carbon_styles_docs_sass.md` | <https://github.com/carbon-design-system/carbon/blob/main/packages/styles/docs/sass.md> | public Sass entrypoints: theme, spacing, type, breakpoint, motion, grid, utilities, layout tokens |
| `cca_README.md` | <https://github.com/carbon-design-system/carbon-components-angular> (README) | app setup, global style entrypoint |
| `cca_wiki_v4-to-v5-upgrade-guide.md` | <https://github.com/carbon-design-system/carbon-components-angular/wiki/v4-to-v5-upgrade-guide> | `ibm`→`cds` prefix, size `xl`→`lg`, `theme` prop → `cdsLayer` |
| `angular_style-guide.md` | <https://angular.dev/style-guide> | naming, DI, component/directive conventions |
| `angular_a11y.md` | <https://angular.dev/best-practices/a11y> | Angular accessibility, routing focus, `aria-current` |

`carbon_styles_docs_sass.md` line index: Files 56 · Colors 87 · Grid 139 ·
Motion 208 · Spacing 233 · Themes 239 · Theme 259 · Type 317 · Components 336 ·
Utilities 538 · Layout tokens 564 · Compatibility 903.

## Link-only (large / dynamic — open on demand)

| Resource | Use for |
| --- | --- |
| <https://angular.carbondesignsystem.com/> and <https://angular.carbondesignsystem.com/documentation/> | live component docs, inputs/outputs, examples (storybook) |
| <https://github.com/carbon-design-system/carbon-components-angular/tree/master/src> | authoritative component source: `src/<component>/` for supported inputs, templates, styles |
| <https://www.w3.org/WAI/ARIA/apg/> | WAI-ARIA Authoring Practices: patterns (roles, states, keyboard, focus) for custom widgets |

## Refreshing

```bash
curl -sL https://raw.githubusercontent.com/carbon-design-system/carbon/main/docs/guides/sass.md -o carbon_docs_guides_sass.md
curl -sL https://raw.githubusercontent.com/carbon-design-system/carbon/main/packages/styles/docs/sass.md -o carbon_styles_docs_sass.md
curl -sL https://raw.githubusercontent.com/carbon-design-system/carbon-components-angular/master/README.md -o cca_README.md
curl -sL https://raw.githubusercontent.com/wiki/carbon-design-system/carbon-components-angular/v4-to-v5-upgrade-guide.md -o cca_wiki_v4-to-v5-upgrade-guide.md
curl -sL https://raw.githubusercontent.com/angular/angular/main/adev/src/content/best-practices/style-guide.md -o angular_style-guide.md
curl -sL https://raw.githubusercontent.com/angular/angular/main/adev/src/content/best-practices/a11y.md -o angular_a11y.md
```
Then update the date above and bump the skill version per `AGENTS.md`.
