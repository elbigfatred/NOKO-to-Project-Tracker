import requests
import msal
import base64
import json
import os

# ================== CONFIG ==================

CLIENT_ID = "b1a865f1-14d1-47fb-8987-5b57136e8480"
TENANT_ID = "8ba38030-49b5-46b5-a306-05c75f62fc1f"

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPES = [
    "User.Read",
    "Files.Read",
    "Files.ReadWrite",
]

GRAPH_BASE = "https://graph.microsoft.com/v1.0"

SHARING_URL = (
    "https://theacre-my.sharepoint.com/:x:/g/personal/"
    "tom_theacre_ca/IQCAKBe2F_a4Ra1cR46JkzbSAVD4YyuAR2Q_3m1EzqBIOZY"
)

# ================== EXCEL LABEL CONFIG ==================

NOKO_ROW_LABELS = {
    "JTD Hours spent from last timesheet (from Noko)",
    "JTD Hours spent from last timesheet (Noko)",
}
LABEL_COLUMN = "B"
LABEL_SCAN_MAX_ROWS = 200

_NOKO_ROW_CACHE = {}

# ================== MSAL SETUP ==================

TOKEN_CACHE_FILE = "msal_token_cache.bin"

token_cache = msal.SerializableTokenCache()

if os.path.exists(TOKEN_CACHE_FILE):
    token_cache.deserialize(open(TOKEN_CACHE_FILE, "r").read())

msal_app = msal.PublicClientApplication(
    client_id=CLIENT_ID,
    authority=AUTHORITY,
    token_cache=token_cache,
)

def authenticate():
    accounts = msal_app.get_accounts()

    if accounts:
        result = msal_app.acquire_token_silent(
            SCOPES,
            account=accounts[0],
        )
        if result and "access_token" in result:
            return result["access_token"]

    result = msal_app.acquire_token_interactive(
        scopes=SCOPES,
        prompt="select_account",
    )

    if "access_token" not in result:
        raise RuntimeError(f"Authentication failed: {result}")

    with open(TOKEN_CACHE_FILE, "w") as f:
        f.write(token_cache.serialize())

    return result["access_token"]

# ================== GRAPH HELPERS ==================

def encode_sharing_url(url: str) -> str:
    encoded = base64.b64encode(url.encode("utf-8")).decode("utf-8")
    encoded = encoded.rstrip("=")
    encoded = encoded.replace("/", "_").replace("+", "-")
    return f"u!{encoded}"

def resolve_shared_workbook(token):
    encoded_url = encode_sharing_url(SHARING_URL)

    url = f"{GRAPH_BASE}/shares/{encoded_url}/driveItem"
    headers = {"Authorization": f"Bearer {token}"}

    r = requests.get(url, headers=headers)
    r.raise_for_status()
    return r.json()

# ================== PHASE CONFIG ==================

with open("phases.json", encoding="utf-8") as f:
    PHASES = json.load(f)

# ================== ROW DISCOVERY ==================

def find_noko_row(token, drive_id, item_id, sheet_name):
    """
    Find the row where column B contains the NOKO_ROW_LABEL.
    Result is cached per workbook+sheet.
    """
    cache_key = (item_id, sheet_name)
    if cache_key in _NOKO_ROW_CACHE:
        return _NOKO_ROW_CACHE[cache_key]

    address = f"{LABEL_COLUMN}1:{LABEL_COLUMN}{LABEL_SCAN_MAX_ROWS}"

    url = (
        f"{GRAPH_BASE}/drives/{drive_id}"
        f"/items/{item_id}"
        f"/workbook/worksheets('{sheet_name}')"
        f"/range(address='{address}')"
    )

    r = requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
    )
    r.raise_for_status()

    values = r.json().get("values", [])

    for idx, row in enumerate(values, start=1):
        cell = row[0] if row else None
        if isinstance(cell, str) and cell.strip() in NOKO_ROW_LABELS:
            _NOKO_ROW_CACHE[cache_key] = idx
            return idx

    raise RuntimeError(
        f"Could not find row labeled '{NOKO_ROW_LABEL}' "
        f"in column {LABEL_COLUMN} on sheet '{sheet_name}'"
    )

# ================== EXCEL READ (BATCH) ==================

def get_excel_phase_hours(sheet_name):
    token = authenticate()
    item = resolve_shared_workbook(token)

    drive_id = item["parentReference"]["driveId"]
    item_id = item["id"]

    noko_row = find_noko_row(token, drive_id, item_id, sheet_name)

    start_col = PHASES[0]["excel"]["columns"][0]
    end_col = PHASES[-1]["excel"]["columns"][-1]

    address = f"{start_col}{noko_row}:{end_col}{noko_row}"

    url = (
        f"{GRAPH_BASE}/drives/{drive_id}"
        f"/items/{item_id}"
        f"/workbook/worksheets('{sheet_name}')"
        f"/range(address='{address}')"
    )

    r = requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
    )
    r.raise_for_status()

    values = r.json()["values"][0]

    results = {}
    idx = 0

    for phase in PHASES:
        width = len(phase["excel"]["columns"])
        results[phase["name"]] = float(values[idx] or 0)
        idx += width

    return results

# ================== EXCEL WRITE (BATCH) ==================

def write_excel_phase_hours(sheet_name, phase_hours):
    token = authenticate()
    item = resolve_shared_workbook(token)

    drive_id = item["parentReference"]["driveId"]
    item_id = item["id"]

    noko_row = find_noko_row(token, drive_id, item_id, sheet_name)

    start_col = PHASES[0]["excel"]["columns"][0]
    end_col = PHASES[-1]["excel"]["columns"][-1]

    address = f"{start_col}{noko_row}:{end_col}{noko_row}"

    values_row = []

    for phase in PHASES:
        value = phase_hours.get(phase["name"], 0)
        values_row.extend([value] * len(phase["excel"]["columns"]))

    payload = {
        "values": [values_row]
    }

    url = (
        f"{GRAPH_BASE}/drives/{drive_id}"
        f"/items/{item_id}"
        f"/workbook/worksheets('{sheet_name}')"
        f"/range(address='{address}')"
    )

    r = requests.patch(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=payload,
    )
    r.raise_for_status()
