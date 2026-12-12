# Webserver

Flask app for browsing generated parts from `parts/` and recording new manual entries into `working_manual.yaml`.

## Run

From the repo root:

```bash
python -m webserver.app
```

Then open `http://<host>:<port>/explore`.
The default host is `127.0.0.1`, and both host and port are configurable through `config_port.yaml`.
Part source directories are configurable through `config_part_source.yaml`.
Restart the server after changing Python code or templates so both load together.

## LAN hostnames

Open the app at its root using an HTTP URL such as `http://oomp.bv/`. Other DNS names pointing at that server work in the same way. If the app uses a port other than 80, include it in the URL. Navigation, forms and asset links follow the hostname in the browser.

Create the name-to-IP record in the DNS service used by the visiting devices. In `config_port.yaml`, `host` is the listening interface (`0.0.0.0` for LAN access). DNS aliases do not require entries in this file or changes to the project folder.

## Main Behaviors

- `/` redirects to `/explore`
- explore view loads from an in-memory cache built at startup
- explore results are shown as dense horizontal rows for faster scanning
- explore now supports sort selection in addition to taxonomy and text filtering
- `/short_names` lists cached parts by `md5_6` and `bip_39` short names with live narrowing
- `/id/<extra>` resolves unique part ids, `md5_6`, `bip_39_2_word_*`, or `bip_39_3_word_*` matches
- `Reload Fast` only refreshes new or changed part folders
- `Reload Fast` promotes itself to a full rebuild if `config_ui.yaml` changes
- `Reload All` rebuilds the cache from disk
- `Run Generation` launches `action_make_all.py` in a separate visible Windows `cmd` window
- `/add` records a new manual entry into `working_manual.yaml` at the repo root
- preview image selection is driven by `config_ui.yaml`
- image previews are served through a derived-image route when possible instead of always using full-size originals
- clicking preview images opens an in-page popup viewer with previous and next controls
- image viewer data is loaded on demand per part instead of being embedded for every explore result up front
- startup host and port are driven by `config_port.yaml`
- part source directories are driven by `config_part_source.yaml`
- part detail pages load full file inventory and image metadata on demand instead of storing it eagerly in the explore cache

## Printing

Print actions upload a PDF to the print server's `POST /api/v1/jobs` endpoint and show the job's queue, progress and result beside the file. SVG actions use Inkscape to convert into a temporary PDF. Use **Convert to PDF** when you want a PDF saved beside the SVG.

`PRINT_SERVER_URL` sets the print server origin and defaults to `http://192.168.1.230:5678`. The apps use the configured printer IDs for postcard, A4 and the label formats. Set `PRINT_SERVER_LABEL_3_2_ID` if the 3 × 2 label printer uses a different ID from `label_3_2_739154`. An app factory caller can override the full `PRINT_SERVER_PRINTER_IDS` mapping.

Explore offers the following print shortcuts on parts with OOMP artwork.

| Button | Printer | Artwork |
| --- | --- | --- |
| PP | Postcard | OOMP postcard if present, otherwise the OOMP label |
| L21 | 2 × 1 label | OOMP label |
| L32 | 3 × 2 label | OOMP label |
| L64 | 6 × 4 label | OOMP label |
| A4 | A4 | OOMP label |

Both `postcard_oomp` / `oomp_postcard` and `label_oomp` / `oomp_label` are recognized, with PDF and SVG support. The server checks the part folder at submission, preferring the shallowest matching file and then PDF at the same depth. Unavailable designs have no shortcut. File inventory buttons and their legend use the same printer codes. Each file action prints the file in its row.

## Inline editing

Manual Attributes on each part page save one field at a time to `working_manual.yaml`. Enter saves, Escape cancels, and Shift+Enter adds a new line in Content. The Add Item page remains a form for creating a record.

Set `input_type` on entries under `manual_fields` in `config_ui.yaml` to choose `text`, `textarea`, `number`, `date`, `select` or `boolean`. A select field accepts `choices` as a list of values or as a mapping of values to visible labels. Set `required: true` when a field must have a value.

The default deployment uses a trusted local network. Set `PART_MANUAL_EDIT_ENABLED=0` for read-only attributes, or pass a `PART_MANUAL_EDIT_ALLOWED` callable to the app factory to combine per-part permission with the deployment's authentication. Saves use a session CSRF token. Set `WEBSERVER_SECRET_KEY` to a persistent secret if sessions need to survive server restarts.

## Styling Structure

- The [oomlout digital house style](DESIGN.md) defines the palette, typography, component geometry and inline editing standard. Fonts and Lucide icons are served locally.
- Design tokens live in `static/style.css` under `:root`
- Shared layout and component classes are defined in `style.css`
- The reusable Jinja editor lives in `templates/components/inline_edit.html` and is driven by `static/inline_edit.js`
- Shared page chrome and toolbar controls live in `templates/base.html`
- Page-specific behaviors are in `static/explore.js`, `static/short_names.js`, and `static/add_item.js`
- Popup viewer behavior lives in `static/image_viewer.js`

## Application Structure

- `app.py` creates the Flask app, initializes runtime config/cache state, and registers blueprints
- `routes/explore.py` owns the explore/index pages
- `routes/short_names.py` owns short-name search and `/id/<extra>` resolution
- `routes/parts.py` owns part detail, file/image serving, and on-demand viewer data
- `routes/manual.py` owns the add-item flow
- `routes/actions.py` owns reload and generation actions
- `runtime.py` owns config reload and cache setup helpers
- `presentation.py` owns shared view-layer helpers such as sort/search normalization and URL helpers

## UI Config

- `config_ui.yaml` currently exposes `preview_priority`
- `config_ui.yaml` also exposes `image_serving`
- The list is evaluated from top to bottom
- Exact filenames are matched before wildcard fallbacks
- `Reload All` always applies config changes
- `Reload Fast` also applies config changes and will rebuild the cache if the UI config changed

## Image Serving

- raster images are resized and cached for explore thumbnails, file popovers, detail previews, and popup viewing
- the default machine-local cache path resolves under `%LOCALAPPDATA%\project_base\webserver_image_cache`
- an explicit absolute cache path can be set with `image_serving.cache_dir`
- SVG files currently fall back to the original asset instead of being rasterized
- the original full-size file remains available through the popup viewer's `Open Original` action

## Part Source Config

- `config_part_source.yaml` exposes an ordered `directories` list
- each entry may point either to a `parts` directory or to a parent directory that contains `parts`
- duplicate part ids use the first matching directory in the list
- `Reload Fast` and `Reload All` both pick up part source config changes
- full cache loads print a `[████░░░░] 50% 250/500  ETA 14s` progress bar that updates per part

## Form Config

- `config_form_base.yaml` is the default add-form config
- `config_form.yaml` overrides it whenever that file exists
- The default generic family exposes `taxonomy_1` through `taxonomy_15`
- Add item saves each submission under `options` in the project-root `working_manual.yaml`. The population stage reads this list on every run alongside the built-in parts.
- Entries with explicit taxonomy use that path. The hole-cover form derives a part ID from the diameter, depth and top-hole diameter. Other entries without taxonomy use their position in the manual list.
- Run generation, then reload Explore to see new parts. The × beside a selected taxonomy level returns to its parent and keeps the applied search and sort.
