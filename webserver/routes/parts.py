from __future__ import annotations

import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import yaml
from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, send_file, url_for

from webserver.presentation import build_manual_form_values, part_image_url, positive_int_arg
from webserver.runtime import reload_part_source_config, reload_ui_config
from webserver.services import file_actions, file_previews, generation_runner, image_derivatives, parts_repository, print_client, source_writer, svg_print_runner
from webserver.services.request_security import valid_csrf

parts_blueprint = Blueprint("parts", __name__)

_PRINT_CODES = {action_id: code for code, action_id in file_actions.PRINT_SHORTCUTS.items()}

_HEX_COLOUR_RE = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

_NAMED_COLOURS = {
    "red", "orange", "yellow", "green", "blue", "purple", "pink",
    "brown", "grey", "gray", "white", "black", "cyan", "magenta",
    "lime", "navy", "olive", "teal", "maroon", "silver", "coral",
    "salmon", "tan", "beige", "ivory", "lavender", "violet", "indigo",
    "turquoise", "gold", "khaki", "crimson", "amber", "aqua",
}


def _is_colour_value(value: str) -> bool:
    return bool(_HEX_COLOUR_RE.match(value)) or value.lower() in _NAMED_COLOURS


def _humanize_tag(tag: str) -> str:
    if tag == "id":
        return "ID"
    return tag.replace("_", " ").strip().title()


def _build_quick_summary_items(part: dict, tags: list[str]) -> list[dict]:
    items = []
    data = part.get("data", {})
    for tag in tags:
        if tag == "id":
            value = part.get("id", "")
        else:
            value = data.get(tag, "")
        if value is None or str(value).strip() == "":
            continue
        str_value = str(value).strip()
        items.append({"label": _humanize_tag(tag), "value": str_value, "is_colour": _is_colour_value(str_value)})
    return items


def _build_taxonomy_breadcrumb_links(part: dict[str, object]) -> list[dict[str, object]]:
    breadcrumb_links: list[dict[str, object]] = []
    params: dict[str, str] = {}
    for pair in part.get("taxonomy_pairs", []):
        if not isinstance(pair, dict):
            continue
        key = str(pair.get("key", "")).strip()
        value = str(pair.get("value", "")).strip()
        if not key or not value:
            continue
        params[key] = value
        breadcrumb_links.append(
            {
                **pair,
                "url": url_for("explore.explore", **params),
                "breadcrumb_text": value,
            }
        )
    return breadcrumb_links


def _build_file_inventory_tree(files: list[dict[str, object]]) -> dict[str, object]:
    root: dict[str, Any] = {
        "name": "",
        "path": "",
        "directories": {},
        "files": [],
    }

    for file_record in files:
        relative_path = str(file_record.get("relative_path", "")).strip()
        if not relative_path:
            continue
        path_parts = [segment for segment in Path(relative_path).as_posix().split("/") if segment]
        if not path_parts:
            continue
        current = root
        for segment in path_parts[:-1]:
            directories = current["directories"]
            if segment not in directories:
                parent_path = current["path"]
                node_path = f"{parent_path}/{segment}" if parent_path else segment
                directories[segment] = {
                    "name": segment,
                    "path": node_path,
                    "directories": {},
                    "files": [],
                }
            current = directories[segment]
        current["files"].append(file_record)

    def finalize(node: dict[str, Any]) -> dict[str, object]:
        directories = [
            finalize(child)
            for _, child in sorted(
                node["directories"].items(),
                key=lambda item: str(item[0]).lower(),
            )
        ]
        files_for_node = sorted(
            node["files"],
            key=lambda item: str(item.get("relative_path", "")).lower(),
        )
        return {
            "name": node["name"],
            "path": node["path"],
            "directories": directories,
            "files": files_for_node,
        }

    return finalize(root)


def _annotate_file_actions(part: dict[str, object]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    numbered_actions: list[dict[str, object]] = []
    legend_by_key: dict[str, dict[str, object]] = {}

    for file_record in part.get("files", []):
        if not isinstance(file_record, dict):
            continue
        file_actions = []
        for action in file_record.get("actions", []):
            if not isinstance(action, dict):
                file_actions.append(action)
                continue

            annotated_action = dict(action)
            icon_name = str(annotated_action.get("icon", "")).strip()
            if icon_name:
                annotated_action["action_number"] = None
                annotated_action["is_numbered"] = False
                file_actions.append(annotated_action)
                continue

            legend_key = str(annotated_action.get("legend_group") or annotated_action.get("id", "")).strip()
            if legend_key not in legend_by_key:
                number = len(numbered_actions) + 1
                legend_entry = {
                    "id": legend_key,
                    "label": str(annotated_action.get("label", "")).strip(),
                    "action_number": number,
                    "button_label": _PRINT_CODES.get(legend_key, str(number)),
                }
                legend_by_key[legend_key] = legend_entry
                numbered_actions.append(legend_entry)

            annotated_action["button_label"] = legend_by_key[legend_key]["button_label"]
            annotated_action["action_number"] = legend_by_key[legend_key]["action_number"]
            annotated_action["is_numbered"] = True
            file_actions.append(annotated_action)

        file_record["actions"] = file_actions

    total_slots = len(numbered_actions)
    for file_record in part.get("files", []):
        if not isinstance(file_record, dict):
            continue
        slots: list[dict[str, object] | None] = [None] * total_slots
        for action in file_record.get("actions", []):
            if isinstance(action, dict) and action.get("is_numbered"):
                idx = int(action["action_number"]) - 1
                if 0 <= idx < total_slots:
                    slots[idx] = action
        file_record["numbered_slots"] = slots

    return part.get("files", []), numbered_actions


def _resolve_part_file_path(part: dict[str, object], relative_path: str) -> Path | None:
    part_dir = Path(str(part["part_dir"])).resolve()
    requested = (part_dir / relative_path).resolve()
    if part_dir not in requested.parents and requested != part_dir:
        return None
    if not requested.exists() or not requested.is_file():
        return None
    return requested


def _load_part_or_404(part_id: str) -> dict[str, object]:
    part = current_app.config["PARTS_CACHE"].get_part(part_id)
    if part is None:
        abort(404)
    return part


def _load_part_with_assets_or_404(part_id: str) -> dict[str, object]:
    part = _load_part_or_404(part_id)
    return parts_repository.populate_part_assets(
        part,
        current_app.config["CONFIG_UI"]["preview_priority"],
    )


def _build_part_viewer_payload(part: dict[str, object]) -> dict[str, object]:
    items: list[dict[str, object]] = []
    part_dir = Path(str(part["part_dir"])).resolve(strict=False)
    for index, item in enumerate(part.get("preview_items", [])):
        relative_path = str(item["relative_path"])
        payload_item = {
            "index": index,
            "kind": item["kind"],
            "name": item["name"],
            "relativePath": relative_path,
            "originalUrl": url_for("parts.part_file", part_id=part["id"], relative_path=relative_path),
        }
        if item["kind"] == "image":
            payload_item["modalUrl"] = part_image_url(str(part["id"]), relative_path, preset="modal")
            payload_item["thumbUrl"] = part_image_url(str(part["id"]), relative_path, preset="explore_thumb")
            payload_item["width"] = item.get("width")
            payload_item["height"] = item.get("height")
        elif item["kind"] == "stl":
            pass  # originalUrl is sufficient; Three.js fetches the file client-side
        else:
            source_path = part_dir / relative_path
            preview = file_previews.build_modal_preview(source_path, relative_path)
            payload_item["language"] = preview["language"]
            payload_item["languageLabel"] = preview["language_label"]
            payload_item["content"] = preview["content"]
            payload_item["truncated"] = preview["truncated"]
        items.append(payload_item)
    return {
        "partId": part["id"],
        "partName": part["name"],
        "items": items,
    }


def _can_edit_manual_attributes(part: dict) -> bool:
    allowed = current_app.config["PART_MANUAL_EDIT_ALLOWED"]
    if not current_app.config["PART_MANUAL_EDIT_ENABLED"] or (allowed is not None and not allowed(part)):
        return False
    part_dir = Path(part["part_dir"]).resolve()
    parts_dir = Path(part["source_parts_dir"]).resolve()
    return parts_dir in part_dir.parents and not (part_dir / "working_manual.yaml").is_symlink()


def _manual_yaml(document: dict) -> str:
    return yaml.safe_dump(document, allow_unicode=False, sort_keys=False) if document else ""


@parts_blueprint.get("/parts/<part_id>")
def part_detail(part_id: str):
    part = _load_part_with_assets_or_404(part_id)
    breadcrumb_links = _build_taxonomy_breadcrumb_links(part)
    _, action_legend = _annotate_file_actions(part)
    file_inventory_tree = _build_file_inventory_tree(part.get("files", []))
    manual_fields = current_app.config["CONFIG_UI"]["manual_fields"]
    previewable = part.get("preview_file")
    working_yaml_text = yaml.safe_dump(
        part["working_yaml"],
        allow_unicode=False,
        sort_keys=False,
    )
    quick_summary_tags = current_app.config["CONFIG_QUICK_SUMMARY"]["tags"]
    quick_summary_items = _build_quick_summary_items(part, quick_summary_tags)
    return render_template(
        "part_detail.html",
        part=part,
        file_inventory_tree=file_inventory_tree,
        breadcrumb_links=breadcrumb_links,
        action_legend=action_legend,
        manual_fields=manual_fields,
        manual_form_values=build_manual_form_values(part["working_manual"], manual_fields),
        previewable=previewable,
        working_manual_text=_manual_yaml(part["working_manual"]),
        can_edit_manual_attributes=_can_edit_manual_attributes(part) and not part["working_manual_error"],
        manual_value_limit=source_writer.MANUAL_VALUE_LIMIT,
        working_yaml_text=working_yaml_text,
        quick_summary_items=quick_summary_items,
        image_viewer_enabled=True,
    )


@parts_blueprint.post("/parts/<part_id>/manual")
@parts_blueprint.patch("/parts/<part_id>/manual")
def update_part_manual(part_id: str):
    part = _load_part_or_404(part_id)
    inline = request.method == "PATCH"
    if not _can_edit_manual_attributes(part):
        return _manual_error(part_id, inline, "You do not have permission to edit this part.", 403)
    if not valid_csrf():
        return _manual_error(part_id, inline, "Reload this page and try again.", 403)

    fields = {field["name"]: field for field in current_app.config["CONFIG_UI"]["manual_fields"]}
    manual_path = Path(part["part_dir"]) / "working_manual.yaml"
    try:
        if inline:
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict) or not isinstance(payload.get("field"), str) or "value" not in payload:
                return _manual_error(part_id, inline, "Send a field and its value.", 422)
            name = payload["field"]
            if name not in fields:
                return _manual_error(part_id, inline, "This attribute cannot be edited.", 422)
            changes = {name: source_writer.parse_part_manual_value(payload["value"], fields[name])}
        else:
            changes = {
                name: source_writer.parse_part_manual_value(request.form.get(name, ""), field)
                for name, field in fields.items()
            }
        result = source_writer.write_part_manual_fields(manual_path, changes)
    except source_writer.ValidationError as exc:
        return _manual_error(part_id, inline, str(exc), 422)
    except yaml.YAMLError:
        return _manual_error(part_id, inline, "Fix the manual YAML file before editing its attributes.", 409)
    except OSError:
        current_app.logger.exception("Could not write manual attributes")
        return _manual_error(part_id, inline, "The manual attributes could not be saved.", 500)

    try:
        current_app.config["PARTS_CACHE"].reload_part(part_id)
    except (OSError, ValueError, yaml.YAMLError):
        current_app.logger.exception("Manual attributes were saved but the part cache could not be refreshed")
    if inline:
        value = build_manual_form_values(result["document"], [fields[name]])[name]
        return jsonify(value=value, manual_yaml=_manual_yaml(result["document"]))
    status = "Saved" if result["file_exists"] else "Cleared"
    flash(f"{status} working_manual.yaml for {part['name']}.", "success")
    return redirect(url_for("parts.part_detail", part_id=part_id))


def _manual_error(part_id: str, inline: bool, message: str, status: int):
    if inline:
        return jsonify(error=message), status
    flash(message, "error")
    return redirect(url_for("parts.part_detail", part_id=part_id))


@parts_blueprint.post("/parts/<part_id>/reload")
def reload_part_detail(part_id: str):
    part = _load_part_or_404(part_id)
    _, ui_changed = reload_ui_config(current_app)
    _, part_source_changed = reload_part_source_config(current_app)
    if ui_changed or part_source_changed:
        summary = current_app.config["PARTS_CACHE"].load_all()
        flash("Reloaded part details after applying config changes.", "success")
    else:
        summary = current_app.config["PARTS_CACHE"].reload_changed()
        flash(f"Reloaded part details for {part['name']} from disk.", "success")

    for error in summary.errors:
        flash(error, "error")
    if current_app.config["PARTS_CACHE"].get_part(part_id) is None:
        flash("That part is no longer available in the configured sources.", "error")
        return redirect(url_for("explore.explore"))
    return redirect(url_for("parts.part_detail", part_id=part_id))


@parts_blueprint.post("/parts/<part_id>/<path:relative_path>/actions/<action_id>")
def run_part_file_action(part_id: str, relative_path: str, action_id: str):
    part = _load_part_or_404(part_id)
    source_path = _resolve_part_file_path(part, relative_path)
    if source_path is None:
        abort(404)

    action = file_actions.get_file_action(action_id)
    if action is None or not action.applies_to(source_path):
        abort(404)

    invocation = action.build_invocation(source_path)
    if invocation.mode in {"print", "svg-print"}:
        if not valid_csrf():
            return _print_response(part_id, {"error": "Reload this page and try again."}, 403)
        return _submit_print(part_id, source_path, invocation)

    if invocation.mode == "launch":
        generation_runner.launch_detached_command(invocation.command or [], cwd=invocation.cwd)
        for extra_command in invocation.additional_commands:
            generation_runner.launch_detached_command(extra_command, cwd=invocation.cwd)
        target_name = invocation.target_path.name if invocation.target_path else source_path.name
        flash(
            f"Launched {action.label} for {relative_path}. Reload later to see {target_name}.",
            "success",
        )
        return redirect(url_for("parts.part_detail", part_id=part_id))

    if invocation.mode == "delete":
        source_path.unlink()
        summary = current_app.config["PARTS_CACHE"].reload_changed()
        for error in summary.errors:
            flash(error, "error")

        if current_app.config["PARTS_CACHE"].get_part(part_id) is None:
            flash(f"Deleted {relative_path}. That part is no longer available.", "success")
            return redirect(url_for("explore.explore"))

        flash(f"Deleted {relative_path}.", "success")
        return redirect(url_for("parts.part_detail", part_id=part_id))

    abort(400)


@parts_blueprint.post("/parts/<part_id>/quick-print/<code>")
def quick_print(part_id: str, code: str):
    part = _load_part_or_404(part_id)
    action_id = file_actions.PRINT_SHORTCUTS.get(code)
    if not action_id:
        abort(404)
    if not valid_csrf():
        return _print_response(part_id, {"error": "Reload this page and try again."}, 403)

    # Files can be regenerated while Explore is open. Resolve at submission.
    part_dir = Path(part["part_dir"])
    designs = file_actions.oomp_print_designs(part_dir, part_dir.rglob("*"))
    relative = file_actions.shortcut_design(designs, code)
    source = _resolve_part_file_path(part, relative) if relative else None
    if source is None:
        message = "No OOMP postcard or label is available." if code == "PP" else "No OOMP label is available."
        return _print_response(part_id, {"error": message}, 404)
    if source.suffix.lower() == ".svg":
        action_id = "svg-" + action_id
    action = file_actions.get_file_action(action_id)
    return _submit_print(part_id, source, action.build_invocation(source))


def _submit_print(part_id: str, source_path: Path, invocation: file_actions.FileActionInvocation):
    try:
        base_url = current_app.config["PRINT_SERVER_URL"]
        printer = invocation.print_server_printer_name
        printer = current_app.config["PRINT_SERVER_PRINTER_IDS"].get(printer, printer)
        if invocation.mode == "svg-print":
            # Keep the PDF scoped to this print job. The standalone conversion action
            # still writes a PDF into the part's file inventory.
            with TemporaryDirectory(prefix="parts-print-") as folder:
                pdf_path = Path(folder) / source_path.with_suffix(".pdf").name
                command = [*invocation.command[:-1], f"--export-filename={pdf_path}"]
                svg_print_runner.convert_svg_to_pdf(command, pdf_path, invocation.cwd)
                receipt = print_client.submit_pdf(base_url, pdf_path, printer)
        else:
            receipt = print_client.submit_pdf(base_url, source_path, printer)
    except print_client.PrintServerError as exc:
        return _print_response(part_id, {"error": str(exc)}, exc.status)
    except (OSError, subprocess.SubprocessError):
        current_app.logger.exception("Could not prepare the document for printing")
        return _print_response(part_id, {"error": "Could not prepare the PDF for printing."}, 500)

    receipt["source_name"] = source_path.name
    receipt["status_url"] = url_for("parts.print_job_status", job_id=receipt["id"])
    return _print_response(part_id, receipt, 202)


def _print_response(part_id: str, payload: dict, status: int):
    if request.accept_mimetypes.best == "application/json":
        return jsonify(payload), status
    if "error" in payload:
        flash(payload["error"], "error")
    else:
        flash(f"Print job #{payload['number']} queued.", "success")
    return redirect(url_for("parts.part_detail", part_id=part_id), code=303)


@parts_blueprint.get("/print-jobs/<job_id>")
def print_job_status(job_id: str):
    try:
        receipt = print_client.read_job(current_app.config["PRINT_SERVER_URL"], job_id)
    except print_client.PrintServerError as exc:
        return jsonify(error=str(exc)), exc.status
    return jsonify(receipt), 200, {"Cache-Control": "no-store"}


@parts_blueprint.get("/parts/<part_id>/<path:relative_path>")
def part_file(part_id: str, relative_path: str):
    part = _load_part_or_404(part_id)
    requested = _resolve_part_file_path(part, relative_path)
    if requested is None:
        abort(404)
    return send_file(requested)


@parts_blueprint.get("/parts/<part_id>/image/<path:relative_path>")
def part_image(part_id: str, relative_path: str):
    part = _load_part_or_404(part_id)
    source_path = _resolve_part_file_path(part, relative_path)
    if source_path is None:
        abort(404)

    preset = request.args.get("preset", "").strip() or None
    width = positive_int_arg(request.args.get("w"))
    height = positive_int_arg(request.args.get("h"))
    fit = request.args.get("fit", "").strip() or None
    quality = positive_int_arg(request.args.get("q"))

    target_path = image_derivatives.get_served_image_path(
        source_path,
        current_app.config["CONFIG_UI"]["image_serving"],
        preset_name=preset,
        width=width,
        height=height,
        fit=fit,
        quality=quality,
    )
    return send_file(target_path, conditional=True)


@parts_blueprint.get("/parts/<part_id>/viewer-data")
def part_image_viewer_data(part_id: str):
    part = _load_part_with_assets_or_404(part_id)
    return jsonify(_build_part_viewer_payload(part))
