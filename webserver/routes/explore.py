from __future__ import annotations

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from webserver.presentation import SORT_OPTIONS, selected_search_fields, selected_sort
from webserver.services import file_actions, parts_repository

explore_blueprint = Blueprint("explore", __name__)


@explore_blueprint.get("/")
def index():
    return redirect(url_for("explore.explore"))


@explore_blueprint.get("/explore")
def explore():
    cache = current_app.config["PARTS_CACHE"]
    current_ui_config = current_app.config["CONFIG_UI"]
    all_parts = cache.get_parts()
    taxonomy_filters = {
        key: request.args.get(key, "").strip()
        for key in [field for field in request.args.keys() if field.startswith("taxonomy_")]
    }
    query = request.args.get("q", "").strip()
    selected_fields = selected_search_fields(
        current_ui_config,
        request.args.getlist("search_fields"),
    )
    sort_name = selected_sort(request.args.get("sort"))
    filtered_parts = parts_repository.filter_parts(
        all_parts,
        taxonomy_filters,
        query,
        selected_fields,
        sort_name=sort_name,
    )
    navigation = parts_repository.build_taxonomy_navigation(all_parts, taxonomy_filters)
    path_params = {"search_fields": selected_fields, "sort": sort_name}
    if query:
        path_params["q"] = query
    for pair in navigation["selected"]:
        pair["remove_url"] = url_for("explore.explore", **path_params)
        path_params[pair["key"]] = pair["value"]
        pair["url"] = url_for("explore.explore", **path_params)
    for option in navigation["options"]:
        option["url"] = url_for("explore.explore", **path_params, **{option["key"]: option["value"]})
    return render_template(
        "explore.html",
        all_parts=all_parts,
        parts=filtered_parts,
        taxonomy_filters=taxonomy_filters,
        query=query,
        sort_name=sort_name,
        sort_options=SORT_OPTIONS,
        search_field_options=current_ui_config["search_fields"]["available"],
        selected_search_fields=selected_fields,
        navigation=navigation,
        cache_errors=cache.get_errors(),
        image_viewer_enabled=True,
        print_shortcuts=[
            (code, file_actions.get_file_action(action_id).label)
            for code, action_id in file_actions.PRINT_SHORTCUTS.items()
        ],
        shortcut_design=file_actions.shortcut_design,
    )
