# Shelf documentation

[Project](../) · [Planner](https://oomlout.github.io/oomlout_oobb_part_organize_shelf_unit_version_5/) · [Browse the parts](../navigation_oobb/) · [Build guide](../GUIDE.md)

## Rebuild

Install the [Python dependencies](../requirements.txt) and run `python action_make_all.py` in the repository root. The pipeline reads the YAML files in `config/`, generates source and materialised OOMP records, and then creates the models, PDFs, standalone HTML, render and documentation. Network access is unnecessary. To regenerate documentation alone from already current models, use `python working_navigation.py`.

The [active catalogue](catalogue.json) maps each part to its taxonomy leaf. Terminal links go straight to the canonical part folder. Printable leaves carry the individual STL for a bracket or marking guide and the editable Bambu Studio 3MF for a plywood unit. Each canonical README and the root README have a generated block delimited by `oobb-presentation:start` and `oobb-presentation:end`. Keep hand-written notes outside that block. The navigation tree is generated.

## Cover

The Blender Cycles scene uses the [configured examples](../config/presentation/cover.yaml). It reads the plywood cut lists, places the printed STLs at their actual junctions and extrudes the laser profiles at the specified sheet thickness. The shelves share a common scale. The white plinth, supplies, screws and furnishings illustrate the intended use. They are separate from the production files.

Use Blender on PATH to regenerate the [original render](../source_file/image_main/working.jpg). Blender 5.2 was used for this edition. Run `python working_cover.py --preview` for a draft under `temporary/presentation/`, or `python working_cover.py --force` for the full render. Make-all reuses the original when its input fingerprint matches. It uses a representative CAD image when the staged examples are unavailable. Update the staging in [the scene script](scripts/render_shelves.py) if the shelf interiors change.

The [shared OOBB main image generator](scripts/working_image_main.py) makes the README, catalogue and thumbnail sizes. The project follows the [OOBB catalogue conventions](https://github.com/oomlout/oomlout_oobb_version_5/blob/main/presentation/CATALOGUE_REFRESH.md) and [render palette](https://github.com/oomlout/oomlout_oobb_version_5/blob/main/RENDER_STYLE.md).

## Printing and checking

[Assembly book](../output/pdf/assembly.pdf) · [Stock plan](../output/pdf/cutting.pdf) · [Labels](../output/pdf/labels.pdf)

Use A4 landscape for the book. Each individual viewer embeds its own PDF page images, opens on the cover and works offline. The per-shelf PDF and HTML guides live beside the panel files. The drawings accumulate boards, adapters and seated screws in assembly order. `working_fixings.py` checks each fixing centre against the boards and schedules the adapter at the first step when all of its boards are present. Each plywood guide includes a close-up of the screw sequence and a numbered clamp map. Use each shelf’s own labels with that shelf’s guide and the shared labels with the combined book. The label PDF uses 38.1 × 25.4 mm pages.

Run `python -m pytest tests -q` to test the generator and `python action_check_documentation.py` to check the active catalogue, local links and current label roll.

## Hosted planner

The standalone planner runs in the browser. It contains starter geometry and an empty item list. Export YAML to carry your work to the local build server. Regeneration is separate from publication. With publishing access to the original project, run `python action_publish_planner.py` only when you intend to update the public planner. The GitHub CLI must be signed in. It updates just the standalone file on the dedicated Pages branch and leaves the main branch alone.
