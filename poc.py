import requests
import json
from urllib.parse import urlencode
from time import sleep

# === CONFIG ===
TOKEN = "jd576zjarad5tu0ayztgyeawgkle284-rwwnlrfvq7pugi0m6p80fz2b29e57r5"
BASE_URL = "https://api.nokotime.com/v2"
headers = {"X-NokoToken": TOKEN}

# === LOAD PROJECTS + PHASE TAGS ===
with open("projects.json", encoding="utf-8") as f:
    projects = json.load(f)

with open("phases.json", encoding="utf-8") as f:
    phase_data = json.load(f)

PHASE_TAGS = {p["id"]: p["name"] for p in phase_data}

# === PAGINATED FETCH ===
def fetch_all_entries(project_id):
    """Fetch all entries for a given project ID (handles pagination)."""
    all_entries = []
    page = 1
    while True:
        query = urlencode({"project_ids": project_id})
        url = f"{BASE_URL}/entries?{query}&page={page}"
        r = requests.get(url, headers=headers)
        if r.status_code != 200:
            print(f"❌ Error fetching {project_id}: {r.status_code}")
            break
        batch = r.json()
        if not batch:
            break
        all_entries.extend(batch)
        link = r.headers.get("Link", "")
        if 'rel="next"' not in link:
            break
        page += 1
    return all_entries


# === CALCULATE HOURS BY PHASE ===
def compute_phase_totals(entries):
    totals = {v: 0 for v in PHASE_TAGS.values()}
    totals["Untagged"] = 0
    totals["⚠️ MULTIPLE"] = 0

    for e in entries:
        minutes = e.get("minutes", 0)
        tag_ids = [t["id"] for t in e.get("tags", [])]
        matched = [PHASE_TAGS[i] for i in tag_ids if i in PHASE_TAGS]
        if len(matched) == 0:
            phase = "Untagged"
        elif len(matched) == 1:
            phase = matched[0]
        else:
            phase = "⚠️ MULTIPLE"
        totals[phase] += minutes
    return totals


# === MAIN LOOP ===
for project in projects:
    project_name = project["noko_name"]
    project_id = project["noko_id"]
    print(f"\n==================== {project_name} ====================")
    entries = fetch_all_entries(project_id)
    print(f"📥 {len(entries)} entries fetched.")

    if not entries:
        print("⚠️ No entries found.\n")
        continue

    totals = compute_phase_totals(entries)

    # --- SUMMARY TABLE ---
    for phase, minutes in totals.items():
        if minutes > 0:
            hours = round(minutes / 60, 2)
            print(f"{phase:35} {hours:>8.2f} h")

    print("=========================================================")

    # Sleep briefly to avoid hammering the API
    sleep(0.5)
