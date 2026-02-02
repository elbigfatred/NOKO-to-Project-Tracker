import json
import tkinter as tk
from tkinter import ttk, messagebox

from gui_project_edit import ProjectEditorGUI
from gui_reconcile import ProjectReconcileGUI


PROJECTS_FILE = "projects.json"

REQUIRED_FIELDS = [
    "name",
    "noko_name",
    "noko_id",
    "excel_sheet_name",
]


class InitGUI(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Noko → Project Tracker")
        self.geometry("420x260")

        ttk.Label(
            self,
            text="Project Tracker",
            font=("Segoe UI", 16, "bold"),
        ).pack(pady=20)

        ttk.Button(
            self,
            text="Edit Projects",
            width=28,
            command=self.open_project_editor,
        ).pack(pady=8)

        ttk.Button(
            self,
            text="Reconcile Project Hours",
            width=28,
            command=self.open_reconcile,
        ).pack(pady=8)

    # ================= ACTIONS =================

    def open_project_editor(self):
        ProjectEditorGUI(self)

    def open_reconcile(self):
        projects = self._load_projects()

        valid_active_projects = [
            p for p in projects
            if p.get("active")
            and all(p.get(field) not in (None, "") for field in REQUIRED_FIELDS)
        ]

        invalid_active_projects = [
            p for p in projects
            if p.get("active")
            and not all(p.get(field) not in (None, "") for field in REQUIRED_FIELDS)
        ]

        if invalid_active_projects:
            messagebox.showwarning(
                "Skipped Projects",
                "Some active projects were skipped because they are missing "
                "required fields (e.g. Excel sheet name):\n\n"
                + "\n".join(p.get("name", "<unnamed>") for p in invalid_active_projects),
            )

        if not valid_active_projects:
            messagebox.showwarning(
                "No Valid Projects",
                "There are no fully configured active projects to reconcile.\n\n"
                "Please complete the project details and try again.",
            )
            return

        # Reconcile GUI expects the full project list
        ProjectReconcileGUI(self, valid_active_projects)

    # ================= HELPERS =================

    def _load_projects(self):
        with open(PROJECTS_FILE, encoding="utf-8") as f:
            return json.load(f)


if __name__ == "__main__":
    InitGUI().mainloop()
