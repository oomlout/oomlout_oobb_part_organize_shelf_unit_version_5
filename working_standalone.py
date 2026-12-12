"""Assemble a single offline HTML file using only the checked-in web assets."""
from base64 import b64encode
import json
from pathlib import Path
import re

from working_layout import normalise
from working_oomp_populate import read_units

ASSETS = Path(__file__).resolve().parent / "webserver/static/shelf"


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    assets = Path(kwargs.get("assets", ASSETS))
    output = root/"output/shelf_planner.html"
    output.parent.mkdir(parents=True, exist_ok=True)

    def text(path):
        return (assets/path).read_text(encoding="utf-8-sig")

    def script(source, kind=""):
        source = source.replace("</script", "<\\/script")
        return f"<script{kind}>\n{source}\n</script>"

    # Only include the starter geometry, never a library of personal contents.
    source = read_units(root=root)[0]
    starter = normalise(unit=source)
    starter.update(id="my_shelf", name="My shelf", items=[])
    ddict_start = []
    ddict_start.append(starter)
    settings = "window.starterUnits=" + json.dumps(ddict_start) + ";"
    # Carry the configured clips into the offline preview without embedding shelf contents.
    import yaml
    from working_brackets import preview_geometry
    manifest=root/"parts/shelf_ids.yaml"
    clips={}
    if manifest.is_file():
        for key in yaml.safe_load(manifest.read_bytes()):
            if key.startswith("oobb_part_organize_shelf_bracket_"):
                p=yaml.safe_load((root/"parts"/key/"working.yaml").read_bytes())["bracket"]
                tag=f'{p["stock_mm"]:g}/{int(p["long_clamps"])}/{p["kind"]}'
                clips[tag]=preview_geometry(p["kind"],p["stock_mm"],p["long_clamps"],p["edge_radius_mm"])
    settings+="window.clipMeshes="+json.dumps(clips,separators=(",",":"))+";"
    html = text("index.html").replace('<link rel="stylesheet" href="/assets/style.css">',
                                      "<style>"+text("style.css")+"</style>")
    yaml_lib = text("vendor/js-yaml.min.js").split("//# sourceMappingURL")[0]
    html = html.replace('<script src="/assets/vendor/js-yaml.min.js"></script>',
                        script(yaml_lib)+script(settings)+script(text("offline.js")))
    # Inline the same ES modules via a local import map. No HTTP fetches, node
    # installation, build services or network access are needed at either end.
    modules = {}
    for file in ("vendor/three.module.min.js", "scene.js", "views.js"):
        code = text(file).replace('from "./', 'from "shelf/')
        modules["shelf/"+file] = "data:text/javascript;base64,"+b64encode(code.encode()).decode("ascii")
    imports = script(json.dumps({"imports": modules}), ' type="importmap"')
    planner = text("planner.js").replace('from "./', 'from "shelf/')
    html = html.replace('<script type="module" src="/assets/planner.js"></script>',
                        imports+script(planner, ' type="module"'))
    licences = text("vendor/three.LICENSE")+"\n"+text("vendor/js-yaml.LICENSE")
    html = html.replace("</body>", "<!--\n"+licences+"\n-->\n</body>")
    if re.search(r'<(?:script|link) [^>]*(?:src|href)="(?:https?:|/assets/)', html):
        raise ValueError("Standalone planner still references an external asset.")
    output.write_text(html, encoding="utf-8")
    return output


if __name__ == "__main__":
    main()

