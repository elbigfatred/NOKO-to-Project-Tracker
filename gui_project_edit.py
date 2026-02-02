import json
import tkinter as tk
from tkinter import ttk, messagebox

PROJECTS_FILE = "projects.json"


class ProjectEditorGUI(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Edit Projects")
        self.geometry("720x420")

        self.projects = self._load_projects()
        self.current_index = None

        self._build_ui()

    def _load_projects(self):
        with open(PROJECTS_FILE, encoding="utf-8") as f:
            return json.load(f)

    def _save_projects(self):
        with open(PROJECTS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.projects, f, indent=2)

    def _build_ui(self):
        main = ttk.Frame(self)
        main.pack(fill="both", expand=True, padx=12, pady=12)

        main.columnconfigure(1, weight=1)

        # ---- Project list ----
        self.listbox = tk.Listbox(main, height=16)
        self.listbox.grid(row=0, column=0, sticky="ns")

        for p in self.projects:
            self.listbox.insert("end", p["name"])

        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        # ---- Detail form ----
        form = ttk.Frame(main)
        form.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        self.vars = {
            "name": tk.StringVar(),
            "noko_name": tk.StringVar(),
            "noko_id": tk.StringVar(),
            "excel_sheet_name": tk.StringVar(),
            "active": tk.BooleanVar(),
        }

        row = 0
        for label, key in [
            ("Name", "name"),
            ("Noko Name", "noko_name"),
            ("Noko ID", "noko_id"),
            ("Excel Sheet", "excel_sheet_name"),
        ]:
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w")
            ttk.Entry(form, textvariable=self.vars[key], width=50)\
                .grid(row=row, column=1, pady=4, sticky="ew")
            row += 1

        ttk.Checkbutton(
            form,
            text="Active",
            variable=self.vars["active"],
        ).grid(row=row, column=1, sticky="w", pady=6)

        ttk.Button(
            form,
            text="Save Project",
            command=self._save_current,
        ).grid(row=row + 1, column=1, sticky="e", pady=12)

    def _on_select(self, _):
        idx = self.listbox.curselection()
        if not idx:
            return

        self.current_index = idx[0]
        project = self.projects[self.current_index]

        for k, var in self.vars.items():
            var.set(project[k])

    def _save_current(self):
        if self.current_index is None:
            return

        p = self.projects[self.current_index]
        for k, var in self.vars.items():
            p[k] = var.get()

        self._save_projects()
        messagebox.showinfo("Saved", "Project updated successfully.")
