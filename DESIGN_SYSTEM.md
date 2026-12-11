# CementIQ Design System

CementIQ is an independent industrial intelligence product for cement manufacturing. Its visual language takes cues from plant controls, engineering instruments, and premium operations software; it does not use Adani branding, logos, or proprietary artwork.

## Principles

- Make operational state, equipment identity, units, and next actions easy to scan.
- Prefer compact, structured layouts and restrained surfaces over generic rounded dashboard cards.
- Use amber for focus and attention, green for normal operation, and red for critical conditions.
- Keep operational data API-backed and label simulated telemetry and prototype predictions clearly.
- Use Lucide icons and application-authored interface elements rather than unrelated stock photography.

## Color tokens

The app uses CSS custom properties defined in `frontend/src/index.css` and mapped into Tailwind in `frontend/tailwind.config.js`. Components should use the semantic Tailwind colors, not introduce page-specific hex values.

| Token | Dark value | Purpose |
|---|---|---|
| `charcoal-950` | `#101418` | Main canvas |
| `charcoal-900` | `#1A2026` | Sidebar and secondary surface |
| `charcoal-850` | `#20272E` | Panels and controls |
| `charcoal-700` | `#36414A` | Dividers and borders |
| `cement` | `#737B83` | Supporting labels |
| `limestone` | `#E8E2D6` | Primary text |
| `gold-500` | `#D9A441` | Industrial amber / primary action |
| `gold-400` | `#E3BD69` | Warm gold / emphasis |
| `operational-400` | `#2DBB78` | Normal state |
| `warning-400` | `#F0B443` | Warning state |
| `critical-400` | `#E45D5D` | Critical state |

Light mode remaps these semantic surfaces and text colors to a limestone canvas with graphite text and darker, legible status colors. Chart gridlines, labels, tooltips, and series use the same theme variables.

## Typography and geometry

- Interface text uses Inter with system fallbacks; headings use a condensed industrial display stack with system fallbacks.
- Technical identifiers and measurement values use the monospace stack.
- Panels use compact borders and a 10 px radius; controls and navigation use smaller radii.
- Motion is limited to short state transitions; data loading uses skeleton placeholders.

## Navigation and page patterns

- The sidebar contains Overview, Plant Operations, Equipment Registry, Predictive Maintenance, Sensor Monitoring, Energy & Production, Maintenance Management, Alerts & Incidents, Reports & Analytics, and Settings.
- The compact header contains plant-line selection, a simulated-data indicator, global equipment search, notifications, theme control, and the authenticated profile menu.
- Breadcrumbs identify the current area and equipment detail context.
- Operational pages use a consistent hierarchy: page title and context, filters/actions, API-backed metrics, then charts or tables.
- Equipment detail shows equipment status, health, failure risk, temperature, vibration, RPM, power, 14-day energy, operating hours, sensor history, and maintenance history.
- Empty, loading, and API error states are distinct; retryable errors provide an explicit retry action.

## Theme and identity behavior

- Dark industrial mode is the default. The `cementiq_theme` browser preference supports `dark` and `light` modes and is applied before the app renders to avoid a theme flash.
- The user name and role are sourced from the authenticated `/api/v1/auth/me` profile; presentation components do not substitute a hardcoded administrator name.
- API data remains the source for dashboard, equipment, maintenance, alert, prediction, sensor, and energy values.

## Design-file status

No Figma integration or project design file was available in this environment, so no Figma file was generated. This document and the implemented CSS/Tailwind tokens are the source of truth for the current design system.
