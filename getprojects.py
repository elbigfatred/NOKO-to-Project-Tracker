import requests
import difflib

# === CONFIG ===
TOKEN = "jd576zjarad5tu0ayztgyeawgkle284-rwwnlrfvq7pugi0m6p80fz2b29e57r5"
BASE_URL = "https://api.nokotime.com/v2"
headers = {"X-NokoToken": TOKEN}

# === YOUR LOCAL PROJECT LIST ===
target_projects = [
    "25-402 OROMOCTO REC CENTRE",
    "22-276_RIVERVIEW RECREATION COMPLEX",
    "19-152_A UNB DEVELOPMENT - HEALTH & INNOVATION BUILDING",
    "22-287 VALLEY VIEW VILLA",
    "23-305 OROMOCTO NURSING HOME",
    "22-293_TIMBERLINE RESIDENCE",
    "23-311 NEW GLASGOW LTC",
    "22-274 RENOUS SEWAGE TREATMENT PLANT",
    "24-379 HAMMONDS PLAINS FIRE STATION RENOVATION",
    "24-352 HALIFAX CENTRAL LIBRARY CHILDREN'S AREA",
    "20-216 GSSC WWTP HEADWORKS FACILITY",
    "25-404 CANADA GAMES AQUATIC CENTRE - REFURBISHMENT",
    "24-388 ST. STEPHEN HIGH SCHOOL WASHROOM RENOVATION",
    "P-25-397 CANADA BASKETBALL MUSEUM",
    "P-25-419 BW5S25 H63 NH2 CHURCH OF ST. JOHN ST. STEPHEN HOME",
    "P-25-422 MEMRAMCOOK RECREATIONAL CENTRE",
    "P-25-421 CAP-ACADIE FIRE STATIONS",
    "25-416 NEW SOCIETY PRE-DESIGN - DEVELOPMENT W/ HOUSING",
    "24-332 764-A24 BW4156 NORTON ELEMENTARY SCHOOL",
    "25-393 RIVERCROSS CHURCH",
    "24-335 888-A24 BW4167 SAINT JOHN HIGH SCHOOL",
    "25-423 SUSSEX CHRISTIAN SCHOOL RENO",
    "TOP3X_25-106_CA-STANDARD TEMPLATES",
    "P-25-418 GRAND FALLS OPERATIONS BUILDING",
    "P-24-362 CHESTER FIRE STATION PHASE 2",
    "25-391 SHEDIAC RECREATION CENTRE FEASABILITY",
    "25-406 THE ROSE CHILD CARE CENTRE",
    "P-24-353 THE GOLDEN MILE",
    "24-337 SAINT JOHN ACRE OFFICE 2024",
    "TOP3X_25-104_REVIT UX",
]


# === PAGINATE THROUGH /projects ===
def fetch_all_projects():
    all_projects = []
    page = 1
    while True:
        r = requests.get(f"{BASE_URL}/projects?page={page}", headers=headers)
        if r.status_code != 200:
            raise SystemExit(f"❌ {r.status_code}: {r.text}")
        batch = r.json()
        if not batch:
            break
        all_projects.extend(batch)
        link = r.headers.get("Link", "")
        if 'rel="next"' not in link:
            break
        page += 1
    print(f"📥 Retrieved {len(all_projects)} total projects\n")
    return all_projects


# === MATCH FUNCTION (substring + fuzzy fallback) ===
def match_project(target, all_projects):
    target_lower = target.lower()
    for p in all_projects:
        if target_lower in p["name"].lower():
            return p
    names = [p["name"] for p in all_projects]
    close = difflib.get_close_matches(target, names, n=1, cutoff=0.6)
    if close:
        name = close[0]
        return next(p for p in all_projects if p["name"] == name)
    return None


# === MAIN ===
projects = fetch_all_projects()

matched, missing = [], []
for target in target_projects:
    p = match_project(target, projects)
    if p:
        matched.append((target, p["name"], p["id"]))
    else:
        missing.append(target)

# === EXCEL-FRIENDLY OUTPUT ===
print("Input Name\tOfficial Noko Name\tProject ID")
for t, official, pid in matched:
    print(f"{official},{pid}")

if missing:
    print("\n⚠️ No match found for:")
    for m in missing:
        print(f"- {m}")
