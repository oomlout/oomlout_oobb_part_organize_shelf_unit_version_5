"""Optional Chromium test of the whole offline → YAML → server workflow."""
from pathlib import Path
from threading import Thread
import pytest
import yaml
from werkzeug.serving import make_server

from working_standalone import main as offline_build
from working_web import create_app


def test_transfer(tmp_path):
    browser_api = pytest.importorskip("playwright.sync_api")
    root = tmp_path/"project"
    (root/"config").mkdir(parents=True)
    original = root/"config/shelves.yaml"
    original.write_text("units:\n  - {id: demo, name: Demo, width_mm: 300, height_mm: 250, depth_mm: 150}\n")
    before = original.read_bytes()
    html = offline_build(root=root)
    app = create_app(root=root)
    server = make_server("127.0.0.1",0,app,threaded=True)
    thread = Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        with browser_api.sync_playwright() as pw:
            if not Path(pw.chromium.executable_path).is_file():
                pytest.skip("Chromium is not installed")
            browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
            errors = []
            local = browser.new_page(offline=True)
            local.on("pageerror",lambda e:errors.append(str(e)))
            local.goto(html.as_uri())
            local.click("#new")
            local.fill("input[name=name]","Stationery")
            local.click("#confirm")
            local.click("#addShelf")
            local.click("#addDivider")
            local.click("#plyMode")
            local.click("#long_clamps")
            local.fill("#plywood_thickness_mm","13")
            local.locator("#plywood_thickness_mm").blur()
            local.click("#addItem")
            local.fill("input[name=name]","Blue box")
            local.select_option("#shape","cube")
            local.click("#confirm")
            local.click('[data-view="front"]')
            assert local.locator("#count").inner_text()=="1 of 1 placed"
            source = tmp_path/"transfer.yaml"
            with local.expect_download() as download:
                local.click("#yaml")
            download.value.save_as(source)
            unit = yaml.safe_load(source.read_text())["units"][0]
            assert unit["plywood_only"] and unit["plywood_thickness_mm"]==13
            assert unit["long_clamps"]
            assert unit["items"][0]["width_mm"]==50
            assert unit["full_height_dividers_mm"]==[150]
            assert not errors
            local.close()
            page = browser.new_page()
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.click("#library")
            page.click("#upload")
            page.set_input_files("#file",source)
            with page.expect_response("**/api/upload",timeout=90000) as done:
                page.click("#importFile")
            assert done.value.ok,done.value.text()
            page.wait_for_selector("#browser",state="hidden")
            assert page.locator("#units option:checked").inner_text()=="Stationery"
            assert "9 pieces" in page.locator("#bracketInfo").inner_text()
            assert page.locator("#long_clamps").is_checked()
            assert "30 mm" in page.locator("#gripInfo").inner_text()
            assert original.read_bytes()==before
            assert (root/"config/shelf_unit_stationery.yaml").is_file()
            with page.expect_download() as download:
                page.click("#download")
            assert download.value.suggested_filename.endswith("plywood.dxf")
            with page.expect_download() as download:
                page.get_by_text("Bambu Studio · working.3mf").click()
            assert download.value.suggested_filename.endswith("working.3mf")
            page.click("#library")
            assert page.locator("#gallery button").count()==2
            assert all(img.evaluate("e=>e.naturalWidth") for img in page.locator("#gallery img").all())
            assert not errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

