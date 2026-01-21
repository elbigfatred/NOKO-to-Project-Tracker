# sharepoint_excel.py

import requests
import msal
import base64

# ================== CONFIG ==================

CLIENT_ID = "b1a865f1-14d1-47fb-8987-5b57136e8480"
TENANT_ID = "8ba38030-49b5-46b5-a306-05c75f62fc1f"

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPES = [
    "Files.Read",
    "Files.ReadWrite",
    "Sites.Read.All",
]

GRAPH_BASE = "https://graph.microsoft.com/v1.0"

SHARING_URL = (
    "https://theacre-my.sharepoint.com/:x:/g/personal/"
    "tom_theacre_ca/IQCAKBe2F_a4Ra1cR46JkzbSAVD4YyuAR2Q_3m1EzqBIOZY"
)

# ============================================


def authenticate():
    app = msal.PublicClientApplication(
        client_id=CLIENT_ID,
        authority=AUTHORITY,
    )

    result = app.acquire_token_interactive(scopes=SCOPES)

    if "access_token" not in result:
        raise RuntimeError(f"Authentication failed: {result}")

    return result["access_token"]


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


def list_worksheets(token, drive_id, item_id):
    url = (
        f"{GRAPH_BASE}/drives/{drive_id}"
        f"/items/{item_id}/workbook/worksheets"
    )
    headers = {"Authorization": f"Bearer {token}"}

    r = requests.get(url, headers=headers)
    r.raise_for_status()

    return [ws["name"] for ws in r.json()["value"]]


def test_connection():
    token = authenticate()

    item = resolve_shared_workbook(token)
    drive_id = item["parentReference"]["driveId"]
    item_id = item["id"]
    file_name = item["name"]

    sheets = list_worksheets(token, drive_id, item_id)

    return {
        "file": file_name,
        "sheets": sheets,
    }
