from __future__ import annotations

from datetime import date
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import Any

import yaml


MANUAL_VALUE_LIMIT = 4096
_part_manual_lock = Lock()


class ValidationError(ValueError):
    pass


def _parse_number(value: str) -> int | float:
    numeric = float(value)
    if numeric.is_integer():
        return int(numeric)
    return numeric


def _parse_value(raw_value: str, input_type: str) -> Any:
    value = raw_value.strip()
    if value == "":
        return ""
    if input_type == "number":
        return _parse_number(value)
    return value


def build_form_response(form_data: dict[str, str], family_config: dict[str, Any]) -> dict[str, Any]:
    values: dict[str, Any] = dict(family_config.get("defaults", {}))

    for field in family_config.get("fields", []):
        field_name = field["name"]
        raw_value = form_data.get(field_name, "")
        parsed_value = _parse_value(raw_value, field.get("input_type", "text"))

        if field.get("required") and parsed_value in ("", None):
            raise ValidationError(f"{field['label']} is required.")

        values[field_name] = parsed_value

    return values


def _normalize_manual_option(entry: Any) -> dict[str, Any] | None:
    if not isinstance(entry, dict):
        return None

    values = entry.get("values")
    if isinstance(values, dict):
        entry = values

    normalized = dict(entry)
    if "type_name" not in normalized and "item_type" in normalized:
        normalized["type_name"] = normalized.pop("item_type")
    return normalized


def _load_manual_document(manual_path: Path) -> dict[str, Any]:
    if not manual_path.exists():
        return {"options": []}

    with manual_path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}

    if isinstance(loaded, list):
        return {
            "options": [
                option
                for option in (_normalize_manual_option(entry) for entry in loaded)
                if option is not None
            ]
        }
    if isinstance(loaded, dict):
        options = loaded.get("options")
        if isinstance(options, list):
            normalized_options = [
                option
                for option in (_normalize_manual_option(entry) for entry in options)
                if option is not None
            ]
            entries = loaded.get("entries")
            if isinstance(entries, list):
                normalized_options.extend(
                    option
                    for option in (_normalize_manual_option(entry) for entry in entries)
                    if option is not None
                )
                loaded = {
                    key: value
                    for key, value in loaded.items()
                    if key != "entries"
                }
            loaded["options"] = normalized_options
            return loaded

        entries = loaded.get("entries")
        if isinstance(entries, list):
            migrated = {
                key: value
                for key, value in loaded.items()
                if key != "entries"
            }
            migrated["options"] = [
                option
                for option in (_normalize_manual_option(entry) for entry in entries)
                if option is not None
            ]
            return migrated

        loaded["options"] = []
        return loaded

    raise ValidationError(f"{manual_path} is not a valid manual entry file.")


def load_manual_options(manual_path: Path) -> list[dict[str, Any]]:
    """Read durable Add item options, including older entry formats."""
    return _load_manual_document(manual_path)["options"]


def _write_yaml_atomically(path: Path, document: dict[str, Any]) -> None:
    temporary_path = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary_path = Path(handle.name)
            yaml.safe_dump(document, handle, allow_unicode=False, sort_keys=False)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def load_yaml_mapping(document_path: Path) -> dict[str, Any]:
    path = Path(document_path)
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle)

    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise ValidationError(f"{path} must contain a YAML mapping.")

    return dict(loaded)


def build_single_line_field_values(
    document: dict[str, Any],
    field_names: list[str],
) -> dict[str, str]:
    values: dict[str, str] = {}
    for field_name in field_names:
        raw_value = document.get(field_name, "")
        if isinstance(raw_value, list):
            parts = [str(item).strip() for item in raw_value if str(item).strip()]
            values[field_name] = " | ".join(parts)
            continue
        if raw_value in (None, ""):
            values[field_name] = ""
            continue
        values[field_name] = str(raw_value).strip()
    return values


def parse_part_manual_value(raw_value: Any, field: dict[str, Any]) -> Any:
    label = field["label"]
    control = field.get("input_type", "text")
    if control == "boolean" and type(raw_value) is bool:
        return raw_value
    if not isinstance(raw_value, str) or len(raw_value) > MANUAL_VALUE_LIMIT:
        raise ValidationError(f"{label} must be at most {MANUAL_VALUE_LIMIT} characters.")

    allowed_whitespace = ("\r", "\n", "\t") if control == "textarea" else ()
    if any(ord(char) < 32 and char not in allowed_whitespace for char in raw_value):
        raise ValidationError(f"{label} contains an invalid character.")
    value = raw_value.strip()
    if not value:
        if field.get("required"):
            raise ValidationError(f"{label} is required.")
        return ""
    if control == "boolean":
        if value.lower() in {"true", "false"}:
            return value.lower() == "true"
        raise ValidationError(f"Choose On or Off for {label}.")
    if control == "number":
        try:
            number = float(value)
            if isfinite(number):
                return _parse_number(value)
        except ValueError:
            pass
        raise ValidationError(f"Enter a valid number for {label}.")
    if control == "date":
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() == value:
                return value
        except ValueError:
            pass
        raise ValidationError(f"Enter a valid date for {label}.")
    if control == "select" and value not in field.get("choices", {}):
        raise ValidationError(f"Choose a listed option for {label}.")
    return value


def write_part_manual_fields(document_path: Path, changes: dict[str, Any]) -> dict[str, Any]:
    path = Path(document_path)
    with _part_manual_lock:
        if path.is_symlink():
            raise ValidationError("The manual attributes file is a symbolic link.")
        document = load_yaml_mapping(path)
        for name, value in changes.items():
            if value == "":
                document.pop(name, None)
            else:
                document[name] = value

        if document:
            _write_yaml_atomically(path, document)
        else:
            path.unlink(missing_ok=True)

    return {"document": document, "file_exists": bool(document)}


def write_manual_entry(
    manual_path: Path,
    form_data: dict[str, str],
    family_config: dict[str, Any],
) -> dict[str, Any]:
    values = build_form_response(form_data, family_config)
    manual_path = Path(manual_path)
    with _part_manual_lock:
        document = _load_manual_document(manual_path)
        options = document["options"]
        options.append(values)
        manual_path.parent.mkdir(parents=True, exist_ok=True)
        _write_yaml_atomically(manual_path, document)

    return {
        "target_file": manual_path,
        "entry": values,
        "entry_count": len(options),
    }
