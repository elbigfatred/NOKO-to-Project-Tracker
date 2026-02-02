from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

from update import get_noko_phase_hours_parallel
from sharepoint_excel import (
    get_excel_phase_hours,
    write_excel_phase_hours,
)


# -------------------------
# PREVIEW (no writes)
# -------------------------

def preview_project_sync(project, progress_cb=None):
    """
    Fetch Excel + Noko in parallel, return comparison data.

    progress_cb(done, total) → optional
    """

    timings = {}

    with ThreadPoolExecutor(max_workers=2) as executor:
        start = perf_counter()

        excel_future = executor.submit(
            get_excel_phase_hours,
            project["excel_sheet_name"],
        )

        noko_future = executor.submit(
            get_noko_phase_hours_parallel,
            project["noko_id"],
            progress_cb,
        )

        excel_data = excel_future.result()
        timings["excel_fetch"] = perf_counter() - start

        start = perf_counter()
        noko_data = noko_future.result()
        timings["noko_fetch"] = perf_counter() - start

    print(f"[TIMING] Excel fetch: {timings['excel_fetch']:.2f}s")
    print(f"[TIMING] Noko fetch: {timings['noko_fetch']:.2f}s")

    preview = {}

    for phase, noko_hours in noko_data.items():
        excel_hours = excel_data.get(phase, 0)
        preview[phase] = {
            "excel": excel_hours,
            "noko": noko_hours,
            "delta": round(noko_hours - excel_hours, 2),
        }

    return preview


# -------------------------
# APPLY (write)
# -------------------------

def apply_project_sync(project, phase_hours):
    """
    Write Noko values into Excel.
    """

    start = perf_counter()

    write_excel_phase_hours(
        project["excel_sheet_name"],
        phase_hours,
    )

    elapsed = perf_counter() - start
    print(f"[TIMING] Excel update: {elapsed:.2f}s")
