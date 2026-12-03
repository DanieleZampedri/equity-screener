"""Tkinter interface on top of the shared pipeline."""

import argparse
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Optional

from . import jobs, pipeline

BG, SURFACE, TEXT, MUTED = "#0f1117", "#1a1d27", "#e8eaf0", "#8b93a3"
GREEN, RED = "#00c896", "#ff5c5c"
POLL_MS = 80


class App(tk.Tk):
    def __init__(self, job: jobs.Job) -> None:
        super().__init__()
        self.title("Equity Screener")
        self.configure(bg=BG, padx=24, pady=20)
        self.resizable(False, False)

        self._job = job
        self._events: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._counts = pipeline.count_tickers(job.workbook)
        self._selected = {name: tk.BooleanVar(value=True) for name in self._counts}
        self._build()
        self._poll()

    def _build(self) -> None:
        tk.Label(self, text="Sheets to update", bg=BG, fg=TEXT,
                 font=("TkDefaultFont", 13, "bold")).pack(anchor="w")

        grid = tk.Frame(self, bg=SURFACE, padx=12, pady=10)
        grid.pack(fill="x", pady=(8, 12))
        for index, (name, variable) in enumerate(self._selected.items()):
            tk.Checkbutton(
                grid, text=f"{name} ({self._counts[name]})", variable=variable,
                bg=SURFACE, fg=TEXT, selectcolor=BG, highlightthickness=0,
                activebackground=SURFACE, activeforeground=TEXT,
            ).grid(row=index // 2, column=index % 2, sticky="w", padx=(0, 16))

        self._progress = ttk.Progressbar(self, length=420, mode="determinate")
        self._progress.pack(fill="x")
        self._status = tk.Label(self, text="Ready", bg=BG, fg=MUTED)
        self._status.pack(anchor="w", pady=6)

        self._log = tk.Text(self, width=56, height=9, bg=SURFACE, fg=TEXT,
                            relief="flat", state="disabled", padx=10, pady=8, highlightthickness=0)
        self._log.pack()
        self._log.tag_config("ok", foreground=GREEN)
        self._log.tag_config("error", foreground=RED)

        buttons = tk.Frame(self, bg=BG)
        buttons.pack(fill="x", pady=(12, 0))
        self._start_button = ttk.Button(buttons, text="Start", command=self._start)
        self._start_button.pack(side="left", expand=True, fill="x", padx=(0, 6))
        self._stop_button = ttk.Button(buttons, text="Stop", command=self._stop.set,
                                       state="disabled")
        self._stop_button.pack(side="left", expand=True, fill="x")

    def _start(self) -> None:
        sheets = [name for name, var in self._selected.items() if var.get()]
        if not sheets:
            messagebox.showwarning("Equity Screener", "Select at least one sheet.")
            return
        self._stop.clear()
        self._progress.configure(value=0, maximum=sum(self._counts[s] for s in sheets))
        self._start_button.configure(state="disabled")
        self._stop_button.configure(state="normal")
        self._status.configure(text="Running...")
        threading.Thread(target=self._work, args=(sheets,), daemon=True).start()

    def _work(self, sheets: list[str]) -> None:
        """Runs in a background thread: talks to the UI only through the queue."""
        try:
            summary = pipeline.run(
                self._job.workbook, self._job.provider, self._job.converter,
                sheets=sheets, pacing=self._job.pacing, stop=self._stop,
                on_ticker=lambda t, ok: self._events.put(("ticker", t, ok)),
            )
            self._events.put(("done", summary))
        except Exception as exc:
            self._events.put(("error", str(exc)))

    def _poll(self) -> None:
        while not self._events.empty():
            kind, *payload = self._events.get()
            if kind == "ticker":
                ticker, ok = payload
                self._progress["value"] += 1
                self._append(f"{'OK  ' if ok else 'FAIL'} {ticker}", "ok" if ok else "error")
            elif kind == "done":
                summary = payload[0]
                state = "Interrupted" if summary.interrupted else "Completed"
                self._finish(f"{state}: {summary.processed} processed, {summary.failed} failed")
            else:
                self._append(payload[0], "error")
                self._finish("Error")
        self.after(POLL_MS, self._poll)

    def _finish(self, message: str) -> None:
        self._status.configure(text=message)
        self._start_button.configure(state="normal")
        self._stop_button.configure(state="disabled")

    def _append(self, line: str, tag: str) -> None:
        self._log.configure(state="normal")
        self._log.insert("end", line + "\n", tag)
        self._log.see("end")
        self._log.configure(state="disabled")


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        prog="equity-screener-gui", description="Desktop interface for the screener."
    )
    parser.parse_args(argv)
    try:
        job = jobs.demo_job()
    except FileNotFoundError as exc:
        parser.error(str(exc))
    App(job).mainloop()


if __name__ == "__main__":
    main()
