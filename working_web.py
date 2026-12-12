"""Local shelf planner. Preview in memory, publish through action_make_all."""
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.parse import urlsplit

from flask import Flask, abort, jsonify, request, send_from_directory
import yaml

from action_make_all import main as make_all
from working_dxf import arrange
from working_layout import laser_only
from working_oomp_populate import config_files, parse_units, read_units, revision as config_revision
from working_panels import design
import working_plywood

ROOT = Path(__file__).resolve().parent


def create_app(**kwargs):
    root = Path(kwargs.get("root", ROOT))
    config = root/"config"
    static = ROOT/"webserver/static/shelf"
    app = Flask(__name__, static_folder=str(static), static_url_path="/assets")
    app.config.update(MAX_CONTENT_LENGTH=512_000)
    lock = Lock()

    def revision():
        return config_revision(root=root)

    def index():
        path = root/"output/units.json"
        builds = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        active = []
        current = revision()
        for build in builds:
            if build.get("revision") == current:
                active.append(build)
        return active

    @app.before_request
    def local_only():
        if request.host.split(":")[0] not in ("localhost", "127.0.0.1"):
            abort(403)
        if request.method == "POST":
            origin = request.headers.get("Origin")
            if not request.is_json or (origin and urlsplit(origin).netloc != request.host):
                abort(403)
            if not isinstance(request.json, dict):
                abort(400)

    @app.errorhandler(ValueError)
    def invalid(error):
        return jsonify(error=str(error)), 400

    @app.get("/")
    def home():
        return send_from_directory(static, "index.html")

    @app.get("/api/units")
    def units():
        with lock:
            return jsonify(units=read_units(root=root), revision=revision(), builds=index())

    @app.get("/standalone")
    def standalone():
        return send_from_directory(root/"output", "shelf_planner.html", as_attachment=True)

    @app.get("/cutting/<file>")
    def cutting(file):
        if file=="assembly.pdf" and index():
            return send_from_directory(root/"output/pdf",file)
        blanks = next((b["cutting"] for b in index() if b.get("cutting") is not None), None)
        if blanks is None:
            abort(404)
        if file in ("cutting.pdf","labels.pdf"):
            return send_from_directory(root/"output/pdf",file)
        if file not in ("store.csv","pieces.csv","cnc.csv","plan.json") and file not in [
                name+".dxf" for name in blanks]:
            abort(404)
        return send_from_directory(root/"output/cutting",file,as_attachment=True)

    @app.post("/api/preview")
    def preview():
        plan = design(unit=request.json.get("unit"))
        if not laser_only(plan["unit"]):
            try:
                ply = working_plywood.design(unit=plan["unit"])
                if plan["unit"]["plywood_only"]:
                    plan = ply
            except ValueError as error:
                if plan["unit"]["plywood_only"]:
                    raise
                plan["plywood_error"] = str(error)
        positions = arrange(panels=plan["panels"])
        for pos in positions:
            pos["panel"]["flat"] = [pos["x"], pos["y"]]
        return jsonify(plan)

    @app.post("/api/save")
    @app.post("/api/upload")
    def save():
        data = request.json
        importing = request.path == "/api/upload"
        if importing:
            if not isinstance(data.get("yaml"), str):
                raise ValueError("Choose a YAML file.")
            incoming = parse_units(data["yaml"])
            if len(incoming) != 1:
                raise ValueError("Upload a single shelf per file.")
            unit = design(unit=incoming[0])["unit"]
        else:
            unit = design(unit=data.get("unit"))["unit"]
        with lock:
            if data.get("revision") != revision():
                return jsonify(error="The YAML changed. Reload before saving."), 409
            existing = {v["id"] for v in read_units(root=root)}
            original = unit["id"]
            if importing and original in existing:
                count = 2
                while f"{original[:22]}_{count}" in existing:
                    count += 1
                unit["id"] = f"{original[:22]}_{count}"
                unit["name"] = f"{unit['name'][:50]} ({count})"
            if data.get("new") and unit["id"] in existing:
                raise ValueError("That ID already exists. Choose another name.")
            target = config/f"shelf_{unit['id']}.yaml"
            ddict_file = []
            for path in config_files(root=root):
                records = parse_units(path.read_text(encoding="utf-8-sig"))
                for i, previous in enumerate(records):
                    if previous["id"] == unit["id"]:
                        target = path
                        records[i] = unit
                        ddict_file = records
            if not ddict_file:
                if target.exists():
                    raise ValueError("A different YAML file uses this filename. Choose another ID.")
                ddict_file.append(unit)
            # Complete the same build in isolation before updating the live catalogue.
            with TemporaryDirectory(dir=root) as temp:
                stage = Path(temp)
                (stage/"config").mkdir()
                for path in config_files(root=root):
                    shutil.copyfile(path, stage/"config"/path.name)
                for category in ("brackets","cutting"):
                    stock = config/category/"stock.yaml"
                    if stock.exists():
                        (stage/"config"/category).mkdir()
                        shutil.copyfile(stock,stage/"config"/category/"stock.yaml")
                for name in ("config/presentation/cover.yaml","source_file/image_main/working.jpg",
                             "source_file/image_main/working.sha256","README.md","GUIDE.md"):
                    if (root/name).is_file():
                        (stage/name).parent.mkdir(parents=True,exist_ok=True)
                        shutil.copyfile(root/name,stage/name)
                # Carry any notes outside the generated documentation block.
                for page in (root/"parts").glob("oobb_part_organize_shelf_*/README.md"):
                    target_page=stage/page.relative_to(root)
                    target_page.parent.mkdir(exist_ok=True,parents=True)
                    shutil.copyfile(page,target_page)
                source = stage/"config"/target.name
                source.write_text(yaml.safe_dump(dict(units=ddict_file), sort_keys=False,
                                                 allow_unicode=True), encoding="utf-8")
                builds = make_all(root=stage)
                if data["revision"] != revision():
                    return jsonify(error="The YAML changed during the build. Reload before saving."), 409
                for directory in ("parts_source", "parts", "output", "presentation", "navigation_oobb", "source_file"):
                    for file in (stage/directory).rglob("*"):
                        if file.is_file():
                            destination = root/file.relative_to(stage)
                            destination.parent.mkdir(parents=True, exist_ok=True)
                            file.replace(destination)
                (stage/"README.md").replace(root/"README.md")
                source.replace(target)
            return jsonify(revision=revision(), builds=builds, units=read_units(root=root), selected=unit["id"])

    @app.get("/files/<part>/<file>")
    def download(part, file):
        allowed = set()
        for build in index():
            allowed.update([build["folder"], *build["panels"]])
            ply = build.get("plywood")
            if ply:
                allowed.update([ply["folder"], *ply["panels"], *ply["bracket_ids"]])
        if part not in allowed:
            abort(404)
        if file in ("assembly_instructions.pdf","assembly_instructions.html"):
            return send_from_directory(root/"parts"/part/"assembly",file)
        if file=="3dpr.stl" and not any(b["folder"]==part and b.get("plywood") for b in index()) and "_plywood_" not in part and "_bracket_" not in part:
            abort(404)
        if file not in ("laser_flat.dxf", "laser_flat.svg", "assembly.scad", "laser_flat.scad",
                        "3dpr.stl","plywood.dxf","plywood.svg","brackets.csv",
                        "cut_list.csv", "packing.json", "image.png", "working.yaml", "shelf.yaml"):
            abort(404)
        return send_from_directory(root/"parts"/part, file, as_attachment=True,
                                   download_name=f"{part}_{file}")

    return app


def launch_browser(**kwargs):
    from http.client import HTTPConnection
    import webbrowser
    from werkzeug.serving import make_server

    port = kwargs["port"]
    host = "127.0.0.1"
    url = f"http://{host}:{port}/"
    connection = HTTPConnection(host, port, timeout=3)
    try:
        connection.request("GET", "/")
        response = connection.getresponse()
        if response.status != 200 or b"<title>Shelf planner" not in response.read(1024):
            raise SystemExit(f"Another application is using {url}")
        webbrowser.open(url)
        return
    except ConnectionRefusedError:
        pass
    finally:
        connection.close()

    # Bind the listening socket before sending the browser to the planner.
    with make_server(host, port, create_app(), threaded=True) as server:
        print(f"Shelf planner at {url}\nKeep this window open. Press Ctrl+C to stop.")
        webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run the local OOBB shelf planner.")
    parser.add_argument("--open-browser", action="store_true")
    port = yaml.safe_load((ROOT/"config_port.yaml").read_text())["port"]
    if parser.parse_args().open_browser:
        launch_browser(port=port)
    else:
        create_app().run(host="127.0.0.1", port=port, debug=False)

