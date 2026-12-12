# OOBB shelf planner guide

Plan storage in millimetres, fit boxes into compartments and regenerate laser-cut profiles or a plywood assembly with printed front joiners. The starter organiser measures 300 × 250 × 150 mm. The project uses the OOBB v5 15 mm pitch, project_base stages and the OOBB technical illustration palette.

This is an AI-generated coding project. The source can be difficult to read, so usable generated files are included. The scripts are published so builders can use their own tools, including AI tools, to understand, modify and regenerate the design.

AI-generated CAD images and instructions. Errors possible. The digital checks do not establish fit, load capacity or a successful physical build.

## Summary

[Open the hosted planner](https://oomlout.github.io/oomlout_oobb_part_organize_shelf_unit_version_5/) · [Browse all built designs](output/) · [Standalone planner](output/shelf_planner.html) · [Cutting book](output/pdf/cutting.pdf) · [Bracket library](output/brackets.md)

On Windows, double-click [action_run_server.bat](action_run_server.bat) to open the planner in your default browser. It reuses a running server or starts one locally. If a server window stays open, keep it open while working and press Ctrl+C to stop it.

Use Python 3.12 and run these commands from the project root.

```powershell
python -m pip install -r requirements.txt
python action_make_all.py
python working_web.py
```

Open [the local planner](http://127.0.0.1:5703/). Use **Library** for prebuilt designs and **New** to start a unit. Choose the construction mode, adjust the outside dimensions and edit the heights and divider positions. **Front** lets you drag boxes into cells. Click a box name to change its dimensions. **Auto-arrange** clears pinned cells. A red item has no placement.

**Download YAML** exports the current design without changing the library. **Library → Upload YAML** checks one unit, assigns a new ID on conflict and builds it. Alternatively put a YAML file with a unique ID directly in `config/` and rerun make-all. **Save & build** updates the active source file and regenerates the library. Saving rewrites the edited YAML file, including its formatting. New entries use their own files.

The single HTML file works offline in a modern browser. It includes its own scripts, a starter layout and no saved inventory. Its previews use simplified panels. Download the YAML before closing the page. The full server generates the precise joints and manufacturing files. Three.js and js-yaml are included with their licences under `webserver/static/shelf/vendor/`.

## Details

Edit the [laser starter](config/shelves.yaml), [desktop cubbies](config/desktop.yaml) or [full sheet cubbies](config/full_sheet.yaml). Top-level YAML files in `config/` contain a `units` list. IDs start with a lowercase letter and use up to 30 lowercase letters, digits or underscores.

| Field | Interpretation |
|---|---|
| `width_mm`, `height_mm`, `depth_mm` | Outside sheet envelope. Divide by 15 for OOBB units. Fractional units preserve exact dimensions. |
| `shelf_heights_mm` | Internal shelf centrelines from the bottom. Top and bottom boards span the full width and finish flush. |
| `full_height_dividers_mm` | Divider centres from the left. Laser-cut verticals have rear half-slots, preserving their front edges. |
| `dividers` | Each entry has `row` counted from 1 at the bottom and `x_mm` from the left. |
| `thickness_mm`, `clearance_mm` | Laser stock defaults to 3 mm. A 0.15 mm total fit allowance gives 3.15 × 6 mm slots with 5.85 mm long tabs. Apply kerf compensation separately in CAM. |
| `m6_t_slots` | Adds a central bolt hole at each internal shelf end and a matching T-slot. The 10.5 × 5.6 mm nut pocket and Ø6.6 mm clearance are design allowances to check against actual hardware. |
| `open_m6_holes` | Replaces enclosed tab slots with unpopulated Ø6.6 mm holes. Removes corresponding tabs. The corners become plain glued butt joints. Independent of the T-slot switch. |
| `plywood_only`, `plywood_thickness_mm` | A 3 mm laser design generates only the laser package. Selecting plywood explicitly uses the plywood thickness (12 mm by default, 9–18 mm supported), even if the inactive laser setting is 3 mm. Plywood mode and thicker laser designs build both packages where geometry permits. |
| `items` | A name and three dimensions, or `cube_mm` for cube edge length or `volume_mm3` for a cube by volume. An optional `cell` such as `"2.1"` pins the box to a row and column. |

Packing keeps boxes upright and front accessible, side by side with 2 mm between neighbours. It prioritises pins, then the fewest available cells and largest volume, and chooses the tightest fitting cell. The heuristic does not stack, rotate or guarantee an optimal packing. It reserves space for protruding nuts on thin laser stock and 15 mm of front depth for plywood guides.

## Parts

The active IDs are in [the parts manifest](parts/shelf_ids.yaml). Each ID has a source record and a materialised folder. Use the current catalogue to avoid stale files from earlier configurations.

1. `working_oomp_populate.py` reads the unit definitions and [common bracket sizes](config/brackets/stock.yaml). It declares the laser panels, plywood boards, assemblies and printable joiners in `parts_source/`.
2. `working_oomp.py` writes each full OOMP record in `parts/`. The vendored OOMP helper supports isolated build roots.
3. `working_dxf.py` emits millimetre DXF, SVG and SCAD. It reopens every DXF and checks units, closed loops, coordinates and circles. The earlier OpenSCAD export is an optional independent test. Its output can be unitless.
4. `working_preview.py`, `working_plywood.py` and `working_brackets.py` create the drawings, parts lists and printable sets. Each plywood assembly contains a flat `3dpr.stl` of all its joiners. Check the listed footprint against the print bed or use the individual meshes.
5. `working_cutting.py` and `working_cutting_pdf.py` create the cutting plans. `working_catalogue.py` and `working_standalone.py` publish the library and the offline editor. All stages run under `action_make_all.py` without network access or AI.

Run `python -m pytest tests -q` with pytest installed. The optional browser transfer test uses Playwright Chromium. The legacy comparison needs the sibling OOBB `opsc` module and OpenSCAD.

## Assembly

**Laser stock.** Check a tab and nut pocket on scrap first. Cut the inner contours and clearance holes before the outer profiles. Fit the short dividers between the intermediate shelves, slide the full-height dividers in from the front, then seat the sides and caps. Opposite rows use staggered 15 mm grid stations. Glue corner joints. If selected, add bolts with nuts at the internal shelves. The sheet envelope excludes projecting hardware.

**Plywood.** Use the rectangular board list. Keep the full-height uprights continuous between the top and bottom. The internal shelves run between upright faces. Print a single joiner face down before printing the set. Its square 4 mm face has a clearance hole on each arm, 15 mm from the joint. The 1.5 mm walls extend 15 mm over both sheet faces. The default channel has 0.2 mm total clearance. Check the actual stock and print fit. Allow 1.6 mm beyond each outside edge and 4 mm at the front, plus any screw heads. The edge fixing, rear restraint and load performance have not been tested.

**Stock plan.** The [PDF](output/pdf/cutting.pdf) and [panel register](output/cutting/pieces.csv) combine one of every eligible plywood unit, grouping like thicknesses. The `cutting/` subfolder of a plywood assembly provides its separate unit-only plan. Choose one scope to avoid double counting.

The 1218.5 × 1242.5 × 360 mm example uses 87.98% of one stock sheet for its seven finished boards. Adding the desktop cubbies brings the total to 94.66% for 16 boards. Both percentages exclude kerfs and reserves. Two 1218.5 mm boards and the 3 mm kerf fill the length exactly. Check usable length and kerf before using this layout. The 492 × 360 mm shelf is deliberately below the store minimum and stays on the CNC blank.

- Just after the cover, each sheet has a full-page diagram showing the finished layout. Match the green panel IDs to the inventory. Grey pieces are reserves. The complete store register is at the back.
- Confirm the [B&Q vertical panel saw service](https://www.diy.com/services/timber-cutting) and kerf with the store before ordering. The [stock settings](config/cutting/stock.yaml) use a 2440 × 1220 mm sheet with usable square factory edges and a 3 mm kerf. The planner deducts the kerf once per cut, beyond the kept dimension. Use the listed dimensions directly. Two 360 mm cuts leave 1220 − 360 − 3 − 360 − 3 = 494 mm. CNC outlines use the same spacing. Laser kerf compensation remains separate.
- Hand over only [store.csv](output/cutting/store.csv). Both inputs and outputs must fit the published 500 × 230 to 3300 × 2160 mm panel bounds and 80 mm maximum thickness. Store acceptance, process tolerances and safe workholding remain subject to the operator.
- Yellow R labels return to the saw. B identifies a whole blank transferred to CNC. C labels refer to regions within that blank. P identifies a finished part and K a reserve. The [CNC register](output/cutting/cnc.csv) and individual blank DXFs describe geometry. A machinist must confirm cutter width, allowances, workholding and toolpaths. Never use the CNC register as a store saw list.
- Complete the first pass across all sheets before returning strips for crosscuts. Each change of cutting direction starts a new pass. Within a pass, longer cuts come first. The yellow labels are numbered as they come off the saw. Follow the step printed beside each one or use `a_next_step` and `b_next_step` in the registers. Empty cells mean no further cuts. CNC steps follow all store cuts.
- The strip search compares sheet orientations, panel orientations and packing orders. It favours fewer sheets, then fewer divisions, then more cuts suitable for the store. Ties favour a longer opening cut, then shorter total travel. It assumes no grain direction. A global minimum is not guaranteed. A different kerf requires a rebuild. The [cut tree](output/cutting/plan.json) records every split and its two labelled outputs.

