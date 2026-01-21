import requests
from urllib.parse import urlencode

# === CONFIG ===
TOKEN = "jd576zjarad5tu0ayztgyeawgkle284-rwwnlrfvq7pugi0m6p80fz2b29e57r5"
BASE_URL = "https://api.nokotime.com/v2"
PROJECT_ID = 706828  # Canada Games Aquatic Center
headers = {"X-NokoToken": TOKEN}

# === PHASE TAGS ===
PHASE_TAGS = {
    442709: "0-PROPOSAL",
    438692: "1-PRE-DESIGN-SERVICES",
    438678: "2-SCHEMATIC-DESIGN",
    445881: "3-DESIGN-DEVELOPMENT",
    442717: "4-CONSTRUCTION-DOCUMENTS",
    1102767: "5-TENDERING-NEGOTIATIONS",
    438672: "6-CONTRACT-ADMINISTRATION",
}

params = {"project_ids": PROJECT_ID}


# === PAGINATED FETCH ===
def fetch_all_entries(base_url, params, headers):
    all_entries = []
    page = 1
    while True:
        query = urlencode(params)
        url = f"{base_url}/entries?{query}&page={page}"
        r = requests.get(url, headers=headers)
        if r.status_code != 200:
            raise SystemExit(f"❌ {r.status_code}: {r.text}")

        batch = r.json()
        if not batch:
            break
        all_entries.extend(batch)
        print(f"✅ Page {page}: {len(batch)} entries")
        if 'rel="next"' not in r.headers.get("Link", ""):
            break
        page += 1

    print(f"\n📥 Total entries fetched: {len(all_entries)}\n")
    return all_entries


# === MAIN ===
entries = fetch_all_entries(BASE_URL, params, headers)

# === CLASSIFY ENTRIES BY PHASE ===
grouped = {v: [] for v in PHASE_TAGS.values()}
grouped["Untagged"] = []
grouped["⚠️ MULTIPLE"] = []
phase_totals = {v: 0 for v in PHASE_TAGS.values()}
phase_totals["Untagged"] = 0
phase_totals["⚠️ MULTIPLE"] = 0

for e in entries:
    entry_id = e["id"]
    date = e.get("date")
    user = e.get("user", {}).get("name", "Unknown")
    minutes = e.get("minutes", 0)
    desc = e.get("description", "").strip()
    tag_ids = [t["id"] for t in e.get("tags", [])]

    matched = [PHASE_TAGS[i] for i in tag_ids if i in PHASE_TAGS]
    if len(matched) == 0:
        phase = "Untagged"
    elif len(matched) == 1:
        phase = matched[0]
    else:
        phase = "⚠️ MULTIPLE"

    grouped[phase].append(
        f"[{entry_id}] {date} | {user:15} | {minutes:5.1f} min | {desc}"
    )
    phase_totals[phase] += minutes

# === SORT PHASES IN LOGICAL ORDER ===
sorted_phases = sorted(
    grouped.keys(),
    key=lambda k: (k[0] if k[0].isdigit() else "Z", k)
)

# === PRINT GROUPED OUTPUT ===
for phase in sorted_phases:
    entries_list = grouped[phase]
    if not entries_list:
        continue
    total_minutes = phase_totals[phase]
    total_hours = round(total_minutes / 60, 2)
    print(f"\n================= {phase} =================")
    for line in entries_list:
        print(line)
    print(f"---- Total entries in {phase}: {len(entries_list)} ({total_hours} hours) ----")

# === PRINT SUMMARY TABLE ===
print("\n================= SUMMARY =================")
for phase in sorted_phases:
    total_minutes = phase_totals[phase]
    if total_minutes > 0:
        total_hours = round(total_minutes / 60, 2)
        print(f"{phase:30} {total_hours:>8.2f} h")
print("===========================================")
