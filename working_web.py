"""Local shelf planner. Preview in memory, publish through action_make_all."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.parse import urlsplit

from flask import Flask, abort, jsonify, request, send_from_directory
import yaml

from action_make_all import main as make_all
from working_dxf import arrange
from working_oomp_populate import read_units
from working_panels import design

ROOT = Path(__file__).resolve().parent


def create_app(**kwargs):
    root = Path(kwargs.get("root", ROOT))
    config = root/"config/shelves.yaml"
    static = ROOT/"webserver/static/shelf"
    app = Flask(__name__, static_folder=str(static), static_url_path="/assets")
    app.config.update(MAX_CONTENT_LENGTH=512_000)
    lock = Lock()

    def revision():
        return sha256(config.read_bytes()).hexdigest()

    def index():
        path = root/"output/units.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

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

    @app.post("/api/preview")
    def preview():
        plan = design(unit=request.json.get("unit"))
        positions = arrange(panels=plan["panels"])
        for pos in positions:
            pos["panel"]["flat"] = [pos["x"], pos["y"]]
        return jsonify(plan)

    @app.post("/api/save")
    def save():
        data = request.json
        unit = design(unit=data.get("unit"))["unit"]
        with lock:
            if data.get("revision") != revision():
                return jsonify(error="The YAML changed. Reload before saving."), 409
            units = read_units(root=root)
            for i, previous in enumerate(units):
                if previous["id"] == unit["id"]:
                    if data.get("new"):
                        raise ValueError("That ID already exists. Choose another name.")
                    units[i] = unit
                    break
            else:
                units.append(unit)
            # Complete the same build in isolation before updating the live catalogue.
            with TemporaryDirectory(dir=root) as temp:
                stage = Path(temp)
                (stage/"config").mkdir()
                source = stage/"config/shelves.yaml"
                source.write_text(yaml.safe_dump(dict(units=units), sort_keys=False,
                                                 allow_unicode=True), encoding="utf-8")
                builds = make_all(root=stage)
                for directory in ("parts_source", "parts", "output"):
                    for file in (stage/directory).rglob("*"):
                        if file.is_file():
                            destination = root/file.relative_to(stage)
                            destination.parent.mkdir(parents=True, exist_ok=True)
                            file.replace(destination)
                source.replace(config)
            return jsonify(revision=revision(), builds=builds, units=units)

    @app.get("/files/<part>/<file>")
    def download(part, file):
        if not any(part in (build["folder"], *build["panels"]) for build in index()):
            abort(404)
        if file not in ("laser_flat.dxf", "laser_flat.svg", "assembly.scad", "laser_flat.scad",
                        "cut_list.csv", "packing.json", "image.png", "working.yaml"):
            abort(404)
        return send_from_directory(root/"parts"/part, file, as_attachment=True,
                                   download_name=f"{part}_{file}")

    return app


if __name__ == "__main__":
    port = yaml.safe_load((ROOT/"config_port.yaml").read_text())["port"]
    create_app().run(host="127.0.0.1", port=port, debug=False)

