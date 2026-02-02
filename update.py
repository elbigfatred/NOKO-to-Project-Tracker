import json
import requests
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
import re
from time import perf_counter

# =========================
# CONFIG
# =========================

BASE_URL = "https://api.nokotime.com/v2"
HEADERS = {
    "X-NokoToken": "jd576zjarad5tu0ayztgyeawgkle284-rwwnlrfvq7pugi0m6p80fz2b29e57r5"
}

DEBUG = True   # flip to False when you're done tuning
MAX_WORKERS = 6
PARALLEL_THRESHOLD = 7  # pages

def log(msg):
    if DEBUG:
        print(msg)


# =========================
# LOAD PHASES
# =========================

with open("phases.json", encoding="utf-8") as f:
    PHASES = json.load(f)

PHASE_TAGS = {p["id"]: p["name"] for p in PHASES}

log(f"[INIT] Loaded {len(PHASE_TAGS)} phase tags")


# =========================
# LINK HEADER PARSING
# =========================

def extract_last_page(link_header: str) -> int:
    if not link_header:
        log("[PAGINATION] No Link header → assuming 1 page")
        return 1

    log(f"[PAGINATION] Raw Link header: {link_header}")

    match = re.search(
        r'page=(\d+)[^>]*>;\s*rel="last"',
        link_header
    )

    if match:
        last = int(match.group(1))
        log(f"[PAGINATION] Detected last page: {last}")
        return last

    log('[PAGINATION] No rel="last" found → assuming 1 page')
    return 1


# =========================
# PAGE FETCH
# =========================

def fetch_page(project_id: int, page: int):
    query = urlencode({
        "project_ids": str(project_id),
        "page": page,
    })

    url = f"{BASE_URL}/entries?{query}"

    log(f"[REQUEST] GET {url}")

    start = perf_counter()
    r = requests.get(url, headers=HEADERS)
    elapsed = perf_counter() - start

    log(f"[RESPONSE] Status {r.status_code} in {elapsed:.2f}s")

    r.raise_for_status()

    data = r.json()
    link = r.headers.get("Link", "")

    log(f"[DATA] Page {page}: {len(data)} entries")
    if link:
        log(f"[HEADERS] Link: {link}")

    return data, link


# =========================
# ENTRY FETCH (PARALLEL)
# =========================

def fetch_all_entries_parallel(project_id: int, progress_cb=None):
    log(f"\n[FETCH] Starting entry fetch for project {project_id}")

    entries = []

    # ---- Page 1 (always sequential) ----
    page1, link = fetch_page(project_id, 1)
    entries.extend(page1)

    last_page = extract_last_page(link)

    if progress_cb:
        progress_cb(1, last_page)

    # ---- Small projects → sequential ----
    if last_page < PARALLEL_THRESHOLD:
        log(f"[MODE] Sequential fetch ({last_page} pages total)")
        for page in range(2, last_page + 1):
            batch, _ = fetch_page(project_id, page)
            entries.extend(batch)
            if progress_cb:
                progress_cb(page, last_page)

        log(f"[FETCH COMPLETE] Total entries: {len(entries)}")
        return entries

    # ---- Large projects → parallel ----
    log(
        f"[MODE] Parallel fetch ({last_page} pages, "
        f"workers={MAX_WORKERS})"
    )

    pages = list(range(2, last_page + 1))
    completed = 1

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for batch, _ in executor.map(
            lambda p: fetch_page(project_id, p),
            pages,
        ):
            entries.extend(batch)
            completed += 1
            if progress_cb:
                progress_cb(completed, last_page)

    log(f"[FETCH COMPLETE] Total entries: {len(entries)}")
    return entries


# =========================
# PHASE AGGREGATION
# =========================

def get_noko_phase_hours_parallel(project_id: int, progress_cb=None):
    """
    Returns:
        { phase_name: hours }
    """

    start = perf_counter()
    entries = fetch_all_entries_parallel(
        project_id,
        progress_cb=progress_cb,
    )
    fetch_time = perf_counter() - start

    log(f"\n[AGGREGATION] Aggregating {len(entries)} entries")
    log(f"[TIMING] Total fetch time: {fetch_time:.2f}s")

    totals = {p["name"]: 0 for p in PHASES}
    unmatched_entries = 0

    for e in entries:
        minutes = e.get("minutes", 0)
        tag_ids = [t["id"] for t in e.get("tags", [])]

        matched = False
        for tag_id in tag_ids:
            if tag_id in PHASE_TAGS:
                totals[PHASE_TAGS[tag_id]] += minutes
                matched = True

        if not matched:
            unmatched_entries += 1

    log(f"[AGGREGATION] Entries with no phase tag: {unmatched_entries}")

    result = {
        phase: round(minutes / 60, 2)
        for phase, minutes in totals.items()
        if minutes > 0
    }

    log("[RESULT] Phase totals (hours):")
    for k, v in result.items():
        log(f"  - {k}: {v}")

    return result
