# oomlout — Digital Design House Style v1.0

## Design philosophy

All websites and applications should share a recognisable, consistent oomlout visual identity.

Act as a contemporary creative director and digital product designer, rather than a software developer applying a generic interface theme.

The established aesthetic is **Playful Industrial Modernism**: a combination of precision engineering, maker culture, modular construction systems, contemporary editorial design, industrial product design and approachable playfulness.

The experience should feel engineered but friendly, technically capable but approachable, colourful but disciplined, and modern without relying on short-lived visual gimmicks.

Every application should feel like another product from the same design studio.

## Brand source of truth

The visual identity is derived from the OOBB version 5 project:

https://github.com/oomlout/oomlout_oobb_version_5

Reference its RENDER_STYLE.md for the original material colours and colour hierarchy.

Do not generate alternative colour schemes, randomly select design movements, or reinvent the brand for each project.

Creativity should come from composition, typography, illustration, layout, interaction and the application of the established colours, not from introducing new colours.

## Fixed colour palette

Use the following exact sRGB colours:

| Token | HEX | Purpose |
|---|---|---|
| Brand teal | #00B1B7 | Primary identity colour |
| Brand black | #000000 | Typography, outlines and structure |
| Sunflower yellow | #FEC601 | Small, purposeful highlights |
| Deep teal | #00676B | Accessible links and active states |
| Pale teal | #E0F4F3 | Tinted secondary surfaces |
| Soft black | #121212 | Dark navigation and structural surfaces |
| Warm paper | #F6F5F0 | Default page background |
| White | #FFFFFF | Content surfaces and forms |
| Muted ink | #586462 | Secondary text |
| Border | #CBD9D7 | Subtle boundaries and dividers |

The three core brand colours correspond to Bambu Lab PLA Basic Turquoise 10605, Black 10101 and Sunflower Yellow 10402.

Do not substitute a framework's default teal, cyan, yellow or slate colours.

## Colour proportions

For branded graphics and compositions using the three main colours, target approximately:

- 70% teal
- 25% black
- 5% sunflower yellow

For a typical light-mode website or application, target approximately:

- 50% warm paper, white and other approved light surfaces
- 35% teal and its approved supporting shades
- 12% black and dark structural surfaces
- 3% sunflower yellow

These proportions are visual guidelines, not exact pixel quotas. Exclude photographs, technical illustrations and third-party content from the calculation.

Teal must be immediately recognisable as the dominant chromatic colour. Use it confidently on meaningful surfaces, navigation selections, feature panels, large headings, controls and information blocks.

Black provides visual structure, contrast and definition.

Yellow is a spot colour. Use it to attract attention to a particular action, annotation, indicator, selected feature or important detail. Do not use yellow as a dominant page background or colour every button yellow.

Use additional colours only when functionally necessary, such as error states, safety information or distinguishable data series.

## Default application anatomy

Use a consistent visual structure across applications:

- Compact black navigation or header with teal branding.
- Warm-paper main workspace.
- Teal feature areas, selected navigation items and key information panels.
- White or pale-teal content surfaces.
- Strong black typography.
- Small sunflower-yellow highlights.
- Clear, predictable placement of navigation, search, actions and settings.

Public-facing websites can use larger teal hero areas and more expressive compositions. Internal applications should prioritise information density and usability while retaining the same visual identity.

Do not add unnecessary marketing hero sections to practical utilities.

## Typography

Use a fixed, repeatable typographic system:

- Space Grotesk, weights 500–700, for headings, display typography and prominent numbers.
- Inter, weights 400–600, for interface text, labels and general content.
- IBM Plex Mono for technical identifiers, measurements, file names, codes and numerical data where appropriate.

Use system font fallbacks when the preferred fonts are unavailable.

Headings should be confident, compact and contemporary. Use sentence case. Avoid excessively thin typography and unnecessary uppercase text.

Use monospaced or tabular numerals for technical information.

## Geometry and visual language

Take inspiration from the physical OOBB construction system: modular plates, regular grids, circular mounting holes, repeatable components, mechanical assemblies and interchangeable parts.

Use:

- An 8 px spacing grid.
- Consistent spacing increments of 4, 8, 16, 24, 32 and 48 px.
- Standard corner radii of 4 px for small controls, 8 px for panels and 12 px for large feature surfaces.
- Crisp outlines and restrained shadows.
- Clear rectangular compositions.
- Geometric icons with consistent stroke widths.
- Modular grids and intentional alignment.
- Occasional circular motifs, perforated grid patterns and technical line drawings.

Rounded elements should feel like manufactured plastic components, not inflated bubbles.

Avoid making everything a pill, excessive card nesting, glassmorphism, random blobs, heavy gradients, oversized shadows and decorative elements without purpose.

## Personality and playfulness

The interface must not feel sterile or corporate.

Introduce personality through geometric illustrations, expressive typography, industrial-inspired patterns, miniature product diagrams, playful empty states, considered micro-interactions and occasional unexpected compositions.

Where suitable, use friendly chibi-style industrial objects or mascots that follow the existing brand palette.

Keep decorative elements subordinate to the application's purpose.

Aim for one or two distinctive visual moments per major screen rather than decorating everything.

Use short, purposeful transitions of approximately 120–200 ms. Respect reduced-motion preferences.

## Design research and inspiration

When designing a new application or substantially revising an existing interface, research contemporary references from:

- The Brand Identity — visual identity and graphic systems.
- BP&O — branding, packaging and industrial-inspired graphics.
- Awwwards — expressive contemporary digital layouts.
- Land-book and SiteInspire — composition and typography.
- Mobbin and Refero — effective functional interface patterns.
- Contemporary industrial design, Japanese stationery, modular construction toys and modern technical publications.

Use recent examples where available.

Research how these references use typography, modularity, layout, visual hierarchy, colour proportions and interaction.

Translate interesting ideas into the established oomlout house style.

Do not copy their colour palettes or replace the house style with a newly discovered aesthetic.

If browsing is unavailable, use the established design rules without inventing research references.

## Functional interface requirements

Prioritise clarity, speed and usability.

Use compact, consistent forms, tables, filters, search controls and navigation. Provide appropriate hover, focus, active, loading, empty, error and disabled states.

Do not replace useful information with decorative dashboard cards.

Use black text on bright teal and sunflower-yellow backgrounds. Use dark teal rather than bright teal for small text on light backgrounds.

Meet WCAG AA contrast requirements and support keyboard navigation, visible focus indicators and responsive layouts.

Never communicate important information through colour alone.

## Implementation

Implement the entire visual identity through a central, reusable stylesheet and semantic CSS custom properties.

Use shared tokens for colours, spacing, typography, borders, radii, shadows and motion.

Build reusable components for navigation, buttons, form fields, cards, tables, badges, alerts, dialogs and empty states.

Inspect existing project styles before adding new rules. Reuse existing components and tokens wherever possible.

Do not scatter arbitrary HEX values, inline styles or framework-default colours throughout the application.

New features must inherit the established house style automatically.

## Final visual review

Before completing any website or interface:

1. Render and inspect representative desktop and mobile screens.
2. Confirm that the established brand colours and approximate visual proportions are present.
3. Check that teal is dominant among the brand colours and yellow remains a small highlight.
4. Check typography, spacing, alignment, contrast and component consistency.
5. Remove generic framework styling and unnecessary decoration.
6. Compare the result against other oomlout applications, when available.
7. Correct anything that looks like an unmodified generic AI-generated dashboard.

The objective is not to make every website identical. It is to make every website recognisably related.

Be inventive within the system, never arbitrary outside it.
## Inline editing

Show existing editable properties as readable values beside a small Lucide pencil. Clicking the value or pencil opens a focused control in place. Use a text input, numeric input, date picker, select, switch or textarea according to the field. Reserve a stable area for the control, a green checkmark, a cancel icon and feedback.

Enter saves one field asynchronously and Escape cancels. Shift+Enter inserts a newline in a description. Display saving, saved and error messages accessibly. A failed save keeps the draft available for correction or retry. A successful save shows the stored value.

Use the shared Jinja editor and Fetch client for existing records. The Flask endpoint checks edit permission, validates the CSRF token and validates the configured field and value on every update. Use traditional forms for creation and operations that require several values to be committed together.
