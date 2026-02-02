import threading
import tkinter as tk
from tkinter import ttk, messagebox

from sync_service import (
    preview_project_sync,
    apply_project_sync,
)


class ProjectReconcileGUI(tk.Toplevel):
    def __init__(self, master, projects):
        super().__init__(master)

        self.projects = projects
        self.current_project = None
        self.preview_data = {}

        self.title("Noko → Project Reconciliation")
        self.geometry("920x580")

        self._build_ui()

        if self.projects:
            self.project_listbox.selection_set(0)
            self._on_project_select()

    # ================= UI =================

    def _build_ui(self):
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True, padx=12, pady=12)

        container.columnconfigure(1, weight=1)
        container.rowconfigure(0, weight=1)

        # ---- Project list (LEFT) ----
        left = ttk.Frame(container)
        left.grid(row=0, column=0, sticky="ns")

        ttk.Label(
            left,
            text="Active Projects",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        self.project_listbox = tk.Listbox(
            left,
            height=18,
            exportselection=False,
        )
        self.project_listbox.pack(fill="y")
        self.project_listbox.bind("<<ListboxSelect>>", lambda _: self._on_project_select())

        for p in self.projects:
            self.project_listbox.insert("end", p["name"])

        # ---- Main panel (RIGHT) ----
        right = ttk.Frame(container)
        right.grid(row=0, column=1, sticky="nsew", padx=(16, 0))

        ttk.Label(
            right,
            text="Project Tracker – Reconcile Hours",
            font=("Segoe UI", 16, "bold"),
        ).pack(pady=(0, 6))

        self.project_label = ttk.Label(
            right,
            text="Project:",
            font=("Segoe UI", 12),
        )
        self.project_label.pack()

        self.update_btn = ttk.Button(
            right,
            text="Preview Project Hours",
            command=self.run_preview,
            state="disabled",
        )
        self.update_btn.pack(pady=8)

        # ---- Status ----
        self.status_var = tk.StringVar(value="Select a project")
        ttk.Label(
            right,
            textvariable=self.status_var,
            foreground="gray",
        ).pack(pady=(4, 0))

        self.progress = ttk.Progressbar(
            right,
            mode="determinate",
            length=320,
            maximum=100,
        )
        self.progress.pack(pady=(4, 10))

        # ---- Table ----
        self.tree = ttk.Treeview(
            right,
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
        self.tree.pack(fill="x", pady=10)

        self.confirm_btn = ttk.Button(
            right,
            text="Apply Updates",
            command=self.apply_updates,
            state="disabled",
        )
        self.confirm_btn.pack(pady=10)

    # ================= PROJECT SELECTION =================

    def _on_project_select(self):
        sel = self.project_listbox.curselection()
        if not sel:
            return

        self.current_project = self.projects[sel[0]]

        self.project_label.config(
            text=f"Project: {self.current_project['name']}"
        )

        self.tree.delete(*self.tree.get_children())
        self.preview_data.clear()

        self.update_btn.config(state="normal")
        self.confirm_btn.config(state="disabled")
        self.progress["value"] = 0
        self.status_var.set("Ready")

    # ================= PREVIEW =================

    def run_preview(self):
        if not self.current_project:
            return

        self.tree.delete(*self.tree.get_children())
        self.preview_data.clear()

        self.update_btn.config(state="disabled")
        self.confirm_btn.config(state="disabled")

        self._start_loading("Fetching Excel & Noko data…")

        threading.Thread(
            target=self._run_preview_worker,
            daemon=True,
        ).start()

    def _run_preview_worker(self):
        try:
            preview = preview_project_sync(
                self.current_project,
                progress_cb=self._noko_progress_cb,
            )

            rows = []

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

        self.update_btn.config(state="normal")
        self.confirm_btn.config(state="normal")
        self.status_var.set("Preview ready")

    # ================= APPLY =================

    def apply_updates(self):
        if not self.preview_data or not self.current_project:
            return

        if not messagebox.askyesno(
            "Confirm Update",
            f"This will overwrite project hours in Excel for:\n\n"
            f"{self.current_project['name']}\n\nContinue?",
        ):
            return

        self.update_btn.config(state="disabled")
        self.confirm_btn.config(state="disabled")
        self._start_loading("Updating Excel…")

        threading.Thread(
            target=self._apply_updates_worker,
            daemon=True,
        ).start()

    def _apply_updates_worker(self):
        try:
            apply_project_sync(self.current_project, self.preview_data)
            self.after(
                0,
                lambda: messagebox.showinfo(
                    "Success",
                    f"Project hours updated:\n\n{self.current_project['name']}",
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

    def _noko_progress_cb(self, done, total):
        percent = int((done / total) * 100)
        self.after(0, lambda: self.progress.config(value=percent))
        self.after(
            0,
            lambda: self.status_var.set(
                f"Fetching Noko data… page {done} of {total}"
            )
        )
