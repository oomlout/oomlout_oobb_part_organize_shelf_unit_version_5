from __future__ import annotations

import json
import os
import re
from itertools import chain
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from werkzeug.utils import secure_filename


_JOB_ID = re.compile(r"[0-9a-f]{32}")
_JOB_STATES = {"queued", "printing", "completed", "failed"}


class PrintServerError(RuntimeError):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def _receipt(request: Request, expected_status: int) -> dict:
    try:
        with urlopen(request, timeout=15) as response:
            if response.status != expected_status:
                raise PrintServerError("The print server returned an unexpected response.")
            receipt = json.load(response)
    except HTTPError as exc:
        if exc.code == 422 or (exc.code == 404 and expected_status == 200):
            try:
                error = json.loads(exc.read(4096)).get("error")
            except (ValueError, AttributeError):
                error = None
            message = "This print job has expired." if exc.code == 404 else "The print server rejected the job."
            raise PrintServerError(str(error or message), exc.code) from exc
        raise PrintServerError(f"The print server returned HTTP {exc.code}.") from exc
    except (URLError, OSError) as exc:
        raise PrintServerError("The print server could not be reached.", 503) from exc
    except ValueError as exc:
        raise PrintServerError("The print server returned an unreadable response.") from exc

    if (
        not isinstance(receipt, dict)
        or not _JOB_ID.fullmatch(str(receipt.get("id", "")))
        or type(receipt.get("number")) is not int
        or str(receipt.get("state")) not in _JOB_STATES
    ):
        raise PrintServerError("The print server returned an invalid job receipt.")
    return receipt


def submit_pdf(base_url: str, path: Path, printer: str) -> dict:
    boundary = uuid4().hex
    filename = (secure_filename(path.stem) or "document") + ".pdf"
    opening = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"printer\"\r\n\r\n{printer}\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
        "Content-Type: application/pdf\r\n\r\n"
    ).encode("utf-8")
    closing = f"\r\n--{boundary}--\r\n".encode("ascii")
    with path.open("rb") as document:
        body = chain((opening,), iter(lambda: document.read(64 * 1024), b""), (closing,))
        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(opening) + os.fstat(document.fileno()).st_size + len(closing)),
            "X-Print-Client": "agent",
            "Accept": "application/json",
        }
        request = Request(f"{base_url.rstrip('/')}/api/v1/jobs", data=body, headers=headers, method="POST")
        return _receipt(request, 202)


def read_job(base_url: str, job_id: str) -> dict:
    if not _JOB_ID.fullmatch(job_id):
        raise PrintServerError("Unknown print job.", 404)
    request = Request(f"{base_url.rstrip('/')}/api/v1/jobs/{job_id}", headers={"Accept": "application/json"})
    receipt = _receipt(request, 200)
    if receipt["id"] != job_id:
        raise PrintServerError("The print server returned the wrong job receipt.")
    return receipt
