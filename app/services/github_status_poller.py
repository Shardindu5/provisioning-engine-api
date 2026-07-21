import threading
import time
import requests
from typing import Optional

from app.core.config import settings
from app.services.request_store import read_requests, update_request


POLL_INTERVAL_SECONDS = 15


def _fetch_workflow_runs():
    all_runs = []
    for workflow in (settings.github_workflow_file, "rbac-grant.yml"):
        url = (
            f"https://api.github.com/repos/"
            f"{settings.github_owner}/{settings.github_repo}/actions/workflows/"
            f"{workflow}/runs?per_page=50"
        )
        headers = {
            "Authorization": f"Bearer {settings.github_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        try:
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code == 200:
                all_runs.extend(r.json().get("workflow_runs", []))
        except Exception as ex:
            print(f"[POLLER] fetch error for {workflow}: {ex}")
    return all_runs

def _derive_request_id(display_title: str, name: str) -> Optional:
    """
    Our run-name looks like 'REQ-1002 • resource-group • dev'.
    Extract the REQ-XXXX portion.
    """
    for source in (display_title, name):
        if not source:
            continue
        source = source.strip()
        if source.startswith("REQ-"):
            # Split on ' • ' or first whitespace or dash
            for sep in [" • ", "•", " ", "|"]:
                if sep in source:
                    return source.split(sep)[0].strip()
            return source
    return None


def _map_status(status: str, conclusion: Optional[str]) -> str:
    """
    Map GitHub workflow_run status/conclusion → our status enum.
    """
    if status == "completed":
        if conclusion == "success":
            return "SUCCEEDED"
        if conclusion in ("failure", "cancelled", "timed_out"):
            return "FAILED"
        return "UNKNOWN"
    # queued, in_progress, waiting, requested → RUNNING
    return "RUNNING"


def _sync_once():
    """
    One pass: pull GitHub runs, find any matching our RUNNING requests,
    update statuses accordingly.
    """
    if not settings.is_github_configured:
        return

    requests_list = read_requests()
    running_ids = {
        r["request_id"]
        for r in requests_list
        if r.get("status") in ("RUNNING", "PENDING_APPROVAL")
    }
    if not running_ids:
        return

    runs = _fetch_workflow_runs()
    if not runs:
        return

    for run in runs:
        title = run.get("display_title") or ""
        name = run.get("name") or ""
        request_id = _derive_request_id(title, name)
        if not request_id or request_id not in running_ids:
            continue

        new_status = _map_status(run.get("status"), run.get("conclusion"))
        run_url = run.get("html_url")

        try:
            update_request(request_id, {
                "status": new_status,
                "run_url": run_url,
                "workflow_name": settings.github_workflow_file,
            })
            print(f"[POLLER] {request_id} → {new_status} ({run_url})")
        except Exception as ex:
            print(f"[POLLER] update failed for {request_id}: {ex}")


def _poller_loop():
    print(f"[POLLER] started, interval={POLL_INTERVAL_SECONDS}s")
    while True:
        try:
            _sync_once()
        except Exception as ex:
            print(f"[POLLER] loop error: {ex}")
        time.sleep(POLL_INTERVAL_SECONDS)


def start_poller_in_background():
    """
    Start the poller as a daemon thread so it dies with the API process.
    """
    t = threading.Thread(target=_poller_loop, name="gh-poller", daemon=True)
    t.start()
    return t