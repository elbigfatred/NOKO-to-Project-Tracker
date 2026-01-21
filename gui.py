import tkinter as tk
from tkinter import ttk
import threading
import time


class PhaseTrackerApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Acre – Phase Tracker")
        self.geometry("420x200")
        self.resizable(False, False)

        self._build_ui()

    def _build_ui(self):
        # --- Container ---
        container = ttk.Frame(self, padding=20)
        container.pack(fill="both", expand=True)

        # --- Title ---
        title = ttk.Label(
            container,
            text="Phase Tracker – Demo",
            font=("Segoe UI", 14, "bold")
        )
        title.pack(pady=(0, 20))

        # --- Status ---
        self.status_var = tk.StringVar(value="Status: Idle")
        status_label = ttk.Label(
            container,
            textvariable=self.status_var,
            font=("Segoe UI", 10)
        )
        status_label.pack(pady=(0, 20))

        # --- Start Button ---
        self.start_button = ttk.Button(
            container,
            text="START",
            command=self.on_start_clicked
        )
        self.start_button.pack()

    def on_start_clicked(self):
        # Disable button to prevent double-clicks
        self.start_button.config(state="disabled")
        self.status_var.set("Status: Running test...")

        # Run work in background thread
        thread = threading.Thread(target=self.run_test, daemon=True)
        thread.start()

    def run_test(self):
        """
        Placeholder for SharePoint / Graph test.
        This simulates work so we can prove:
        - UI remains responsive
        - Status updates correctly
        """
        try:
            time.sleep(1.5)  # simulate delay
            self._update_status("Status: Connected (mock)")
        except Exception as e:
            self._update_status(f"Status: Error – {e}")
        finally:
            self._enable_start()

    def _update_status(self, text):
        # Tkinter-safe UI update
        self.after(0, lambda: self.status_var.set(text))

    def _enable_start(self):
        self.after(0, lambda: self.start_button.config(state="normal"))


if __name__ == "__main__":
    app = PhaseTrackerApp()
    app.mainloop()
