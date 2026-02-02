import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from sync_service import (
    preview_project_sync,
    apply_project_sync,
)

# === LOAD PROJECT CONFIG ===
with open("projects.json", encoding="utf-8") as f:
    PROJECTS = json.load(f)

PROJECT = next(p for p in PROJECTS if p["name"] == "TIMBERLINE")


class ProjectTrackerGUI(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Noko → Project Tracker")
        self.geometry("720x560")

        self.preview_data = {}
        self._build_ui()

    # ================= UI =================

    def _build_ui(self):
        ttk.Label(
            self,
            text="Project Tracker – Prototype",
            font=("Segoe UI", 16, "bold"),
        ).pack(pady=10)

        ttk.Label(
            self,
            text=f"Project: {PROJECT['name']}",
            font=("Segoe UI", 12),
        ).pack(pady=5)

        self.update_btn = ttk.Button(
            self,
            text="Update Project Hours",
            command=self.run_preview,
        )
        self.update_btn.pack(pady=8)

        # ---- Status ----
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(
            self,
            textvariable=self.status_var,
            foreground="gray",
        ).pack(pady=(4, 0))

        self.progress = ttk.Progressbar(
            self,
            mode="determinate",
            length=320,
            maximum=100,
        )
        self.progress.pack(pady=(4, 10))

        # ---- Table ----
        self.tree = ttk.Treeview(
            self,
            columns=("phase", "excel", "noko", "delta"),
            show="headings",
            height=12,
        )

        for col, text, width in [
            ("phase", "Phase", 260),
            ("excel", "Excel Hours", 110),
            ("noko", "Noko Hours", 110),
            ("delta", "Change", 110),
        ]:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="center")

        self.tree.column("phase", anchor="w")
        self.tree.pack(padx=20, pady=10, fill="x")

        self.confirm_btn = ttk.Button(
            self,
            text="Apply Updates",
            command=self.apply_updates,
            state="disabled",
        )
        self.confirm_btn.pack(pady=10)

    # ================= PREVIEW =================

    def run_preview(self):
        self.tree.delete(*self.tree.get_children())
        self.confirm_btn.config(state="disabled")
        self.update_btn.config(state="disabled")

        self._start_loading("Fetching Excel & Noko data…")

        threading.Thread(
            target=self._run_preview_worker,
            daemon=True,
        ).start()

    def _run_preview_worker(self):
        try:
            preview = preview_project_sync(
                PROJECT,
                progress_cb=self._noko_progress_cb,
            )

            rows = []
            self.preview_data = {}

            for phase, data in preview.items():
                self.preview_data[phase] = data["noko"]
                rows.append(
                    (phase, data["excel"], data["noko"], data["delta"])
                )

            self.after(0, lambda r=rows: self._populate_preview(r))

        except Exception as e:
            self.after(
                0,
                lambda err=e: messagebox.showerror("Error", str(err))
            )
        finally:
            self.after(0, self._stop_loading)

    def _populate_preview(self, rows):
        for phase, excel, noko, delta in rows:
            self.tree.insert(
                "",
                "end",
                values=(
                    phase,
                    f"{excel:.2f}",
                    f"{noko:.2f}",
                    f"{delta:+.2f}",
                ),
            )

        self.confirm_btn.config(state="normal")
        self.update_btn.config(state="normal")
        self.status_var.set("Preview ready")

    # ================= APPLY =================

    def apply_updates(self):
        if not self.preview_data:
            return

        if not messagebox.askyesno(
            "Confirm Update",
            "This will overwrite project hours in Excel.\n\nContinue?",
        ):
            return

        self.confirm_btn.config(state="disabled")
        self.update_btn.config(state="disabled")
        self._start_loading("Updating Excel…")

        threading.Thread(
            target=self._apply_updates_worker,
            daemon=True,
        ).start()

    def _apply_updates_worker(self):
        try:
            apply_project_sync(PROJECT, self.preview_data)
            self.after(
                0,
                lambda: messagebox.showinfo(
                    "Success", "Project hours updated successfully."
                ),
            )
        except Exception as e:
            self.after(
                0,
                lambda err=e: messagebox.showerror("Update Failed", str(err))
            )
        finally:
            self.after(0, self._stop_loading)

    # ================= HELPERS =================

    def _start_loading(self, message):
        self.status_var.set(message)
        self.progress["value"] = 0

    def _stop_loading(self):
        self.progress["value"] = 100
        self.update_btn.config(state="normal")
        self.status_var.set("Ready")


    def _set_progress(self, value):
        self.after(0, lambda: self.progress.config(value=value))
    
    def _noko_progress_cb(self, done, total):
        percent = int((done / total) * 100)
        self.after(0, lambda: self.progress.config(value=percent))
        self.after(
            0,
            lambda: self.status_var.set(
                f"Fetching Noko data… page {done} of {total}"
            )
        )




if __name__ == "__main__":
    ProjectTrackerGUI().mainloop()
