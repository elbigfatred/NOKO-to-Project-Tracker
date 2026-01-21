import requests, json, time
from urllib.parse import urlencode
import win32com.client as win32
from time import sleep

# === CONFIG ===
TOKEN = "jd576zjarad5tu0ayztgyeawgkle284-rwwnlrfvq7pugi0m6p80fz2b29e57r5"
BASE_URL = "https://api.nokotime.com/v2"
NOKO_HEADERS = {"X-NokoToken": TOKEN}

WORKBOOK_NAME = "Acre_Time_Tracking.xlsx"
SHEET_NAME = "Project Hours"

# === LOAD PROJECTS + PHASES ===
with open("projects.json", encoding="utf-8") as f:
    projects = json.load(f)

with open("phases.json", encoding="utf-8") as f:
    phase_data = json.load(f)

PHASE_TAGS = {p["id"]: p["name"] for p in phase_data}
ALL_PHASE_NAMES = list(PHASE_TAGS.values()) + ["Untagged", "⚠️ MULTIPLE"]

# === CONNECT TO OPEN EXCEL ===
excel = win32.Dispatch("Excel.Application")
excel.Visible = True
wb = excel.Workbooks(WORKBOOK_NAME)
ws = wb.Sheets(SHEET_NAME)

# === HELPER FUNCTIONS ===
def compute_incremental_totals(entries, totals):
    """Add a batch of entries to running totals."""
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

def write_totals_live(row, name, pid, totals):
    ws.Cells(row, 1).Value = name
    ws.Cells(row, 2).Value = pid
    for i, phase in enumerate(ALL_PHASE_NAMES, start=3):
        ws.Cells(row, i).Value = round(totals.get(phase, 0) / 60, 2)
    excel.Calculate()
    sleep(0.1)

# === WRITE HEADERS (once) ===
headers = ["Project Name", "Project ID"] + ALL_PHASE_NAMES
for col, header in enumerate(headers, start=1):
    ws.Cells(1, col).Value = header
ws.Rows(1).Font.Bold = True

# === MAIN LOOP ===
overall_start = time.time()
row = 2

for idx, project in enumerate(projects, start=1):
    name, pid = project["name"], project["id"]
    print(f"\n→ ({idx}/{len(projects)}) {name}")

    start = time.time()
    page = 1
    totals = {name: 0 for name in ALL_PHASE_NAMES}
    totals["Untagged"] = 0
    totals["⚠️ MULTIPLE"] = 0
    entry_count = 0

    while True:
        url = f"{BASE_URL}/entries?{urlencode({'project_ids': pid})}&page={page}"
        r = requests.get(url, headers=NOKO_HEADERS)
        if r.status_code == 429:
            print("   ⚠️ Rate limited — sleeping 5 s...")
            sleep(5)
            continue
        if r.status_code != 200:
            print(f"   ❌ {r.status_code} fetching page {page}")
            break

        batch = r.json()
        if not batch:
            break
        entry_count += len(batch)
        totals = compute_incremental_totals(batch, totals)

        # live write partial totals
        write_totals_live(row, name, pid, totals)
        print(f"   page {page}: {len(batch)} entries (running total {entry_count})")

        link = r.headers.get("Link", "")
        if 'rel="next"' not in link:
            break
        page += 1
        sleep(0.3)

    project_time = time.time() - start
    print(f"✓ {name} completed in {project_time:.2f}s ({entry_count} entries)")
    row += 1
    sleep(0.6)

total_time = time.time() - overall_start
ws.Columns.AutoFit()
print(f"\n✅ All {len(projects)} projects updated in {total_time/60:.2f} minutes.")
