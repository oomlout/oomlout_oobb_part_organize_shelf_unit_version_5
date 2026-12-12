# Cosmetic screw hardware

The three production meshes, Bambu P1S profile in ../print_profiles and standalone print tools in ../../components/print_profiles come from the [OOBB cosmetic nut and screw adapter project](https://github.com/oomlout/oomlout_oobb_part_cosmetic_nut_screw_adapter_version_5/tree/a0496896ebda6a2dbbd020133e179c3aa012e6b3). Filenames preserve the source OOMP IDs. The cap files for flat and M6 mounting are byte-identical. One cap mesh serves both seats.

The shelf generator uses the 3.5 mm wood-screw family. The front plate is 4 mm thick and takes a 3 mm locating sleeve. A flat seat bears on the 1.5 mm outer wall. On a long L or T, leave the front bore in line with the edge fixing open.

Run `python action_make_all.py` to rebuild every configured shelf. Each plywood shelf includes its own editable `working.3mf`, individually named parts, plate previews and a source inventory in `plates.yaml`. Test the fit on physical samples. Run `python working_3mf.py --slice` with Bambu Studio installed to verify the generated plates.
