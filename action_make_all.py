"""Regenerate every laser-cut unit from config/shelves.yaml."""
from pathlib import Path

def main(**kwargs):
    kwargs.setdefault("root", Path(__file__).resolve().parent)
    kwargs.setdefault("run_shelf", True)
    kwargs["run_oomp_populate"] = True

    kwargs["run_oomp"] = True

    kwargs["run_action"] = True
    #kwargs["run_action"] = False

    kwargs["run_scad"] = True
    # True: native recipe; False: off; "working_scad": share SCAD definitions.
    kwargs.setdefault("run_solidcraft", "working_scad")

    kwargs["run_svg"] = True

    kwargs["generate_stl"] = True

    # Rebuild native CAD and all selected exports from the recipe every run.
    kwargs["export_extras"] = kwargs.get("export_extras", True)  # STEP and PNG previews.
    kwargs["export_stl"] = kwargs.get("export_stl", True)
    kwargs["verify_solidcraft"] = kwargs.get("verify_solidcraft", False)

    import working
    return working.run(**kwargs)

if __name__ == '__main__':
    kwargs = {}
    main(**kwargs)
