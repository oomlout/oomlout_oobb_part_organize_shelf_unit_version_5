from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path
from typing import Any

from flask import Flask

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from webserver.config_app import APP_TITLE
from webserver.presentation import part_image_url
from webserver.routes import register_blueprints
from webserver.runtime import initialize_runtime
from webserver.services.request_security import csrf_token


def _preferred_config_path(repo_root: Path, filename: str) -> Path:
    root_candidate = repo_root / filename
    if root_candidate.exists():
        return root_candidate
    return repo_root / "webserver" / filename


def create_app(config_overrides: dict[str, Any] | None = None) -> Flask:
    configured_repo_root = config_overrides.get("REPO_ROOT") if config_overrides else None
    repo_root = Path(configured_repo_root) if configured_repo_root is not None else Path(__file__).resolve().parents[1]
    app = Flask(__name__)
    app.config.update(
        APP_TITLE=APP_TITLE,
        SECRET_KEY=os.environ.get("WEBSERVER_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_SAMESITE="Lax",
        PART_MANUAL_EDIT_ENABLED=os.environ.get("PART_MANUAL_EDIT_ENABLED", "1") == "1",
        PART_MANUAL_EDIT_ALLOWED=None,
        PRINT_SERVER_URL=os.environ.get("PRINT_SERVER_URL", "http://192.168.1.230:5678"),
        PRINT_SERVER_PRINTER_IDS={
            "label_3_2": os.environ.get("PRINT_SERVER_LABEL_3_2_ID", "label_3_2_739154"),
        },
        REPO_ROOT=repo_root,
        PARTS_DIR=repo_root / "parts",
        PARTS_DIRS=[repo_root / "parts"],
        PARTS_SOURCE_DIR=repo_root / "parts_source",
        CONFIG_PART_SOURCE_PATH=_preferred_config_path(repo_root, "config_part_source.yaml"),
        CONFIG_UI_PATH=_preferred_config_path(repo_root, "config_ui.yaml"),
        CONFIG_FORM_BASE_PATH=_preferred_config_path(repo_root, "config_form_base.yaml"),
        CONFIG_FORM_PATH=_preferred_config_path(repo_root, "config_form.yaml"),
        CONFIG_PORT_PATH=_preferred_config_path(repo_root, "config_port.yaml"),
        CONFIG_QUICK_SUMMARY_PATH=_preferred_config_path(repo_root, "config_quick_summary.yaml"),
        MANUAL_QUEUE_PATH=repo_root / "working_manual.yaml",
    )
    if config_overrides:
        app.config.update(config_overrides)

    initialize_runtime(app, config_overrides)

    @app.context_processor
    def inject_globals() -> dict[str, Any]:
        return {
            "app_title": app.config["APP_TITLE"],
            "csrf_token": csrf_token,
            "ui_config": app.config["CONFIG_UI"],
            "part_image_url": part_image_url,
        }

    register_blueprints(app)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=False, host=app.config["HOST"], port=app.config["PORT"])
