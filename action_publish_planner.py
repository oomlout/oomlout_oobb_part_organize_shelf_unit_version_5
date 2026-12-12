"""Explicitly publish only the generated planner to the project's GitHub Pages branch."""
import base64
import json
from pathlib import Path
import subprocess

REPO = "oomlout/oomlout_oobb_part_organize_shelf_unit_version_5"
ROOT = Path(__file__).resolve().parent


def api(path, **data):
    cmd = ["gh", "api", f"repos/{REPO}/{path}"]
    if data:
        cmd.extend(["--input", "-"])
    payload = json.dumps(data).encode() if data else None
    return json.loads(subprocess.check_output(cmd, input=payload, cwd=ROOT))


def main(**kwargs):
    branch = "gh-pages"
    html = (ROOT / "output/shelf_planner.html").read_bytes()
    if b"window.starterUnits=" not in html or b"window.offlinePlan" not in html:
        raise ValueError("Regenerate the standalone planner before publishing.")
    refs = api(f"git/matching-refs/heads/{branch}")
    previous = next((r["object"]["sha"] for r in refs if r["ref"] == f"refs/heads/{branch}"), None)
    if previous:
        files = api(f"git/trees/{previous}")["tree"]
        if {f["path"] for f in files} != {"index.html", ".nojekyll"}:
            raise ValueError("Unexpected content on the Pages branch. Check it before publishing.")
    blob = api("git/blobs", content=base64.b64encode(html).decode(), encoding="base64")
    if previous and any(f["path"]=="index.html" and f["sha"]==blob["sha"] for f in files):
        print("Planner is already current.")
        return
    ddict_tree = []
    ddict_tree.append(dict(path="index.html", mode="100644", type="blob", sha=blob["sha"]))
    ddict_tree.append(dict(path=".nojekyll", mode="100644", type="blob", content=""))
    tree = api("git/trees", tree=ddict_tree)
    commit = api("git/commits", message="Publish the standalone OOBB shelf planner",
                 tree=tree["sha"], parents=[previous] if previous else [])
    if previous:
        subprocess.run(["gh","api","--method","PATCH",f"repos/{REPO}/git/refs/heads/{branch}",
                        "-f","sha="+commit["sha"]],cwd=ROOT,check=True)
    else:
        api("git/refs", ref=f"refs/heads/{branch}", sha=commit["sha"])
    print("Published planner commit",commit["sha"])


if __name__ == "__main__":
    main()
