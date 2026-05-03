"""
tochd-gui — Windows GUI for converting ISO/CUE/GDI disc images to CHD.

Copyright (c) 2026 AyeBathingApe
Licensed under the MIT License — see LICENSE.

This is an independent project. It uses MAME's `chdman.exe` (BSD-3-Clause) at
runtime to do the actual conversion. It does NOT include or invoke `tochd.py`
by Tuncay D. (https://github.com/thingsiplay/tochd) — that excellent Linux
command-line tool was the inspiration for this GUI; please give the original
a star if you find this useful.

Build a single-file Windows executable with:
    pip install pyinstaller
    pyinstaller --noconfirm --onefile --windowed --name tochd-gui tochd_gui.py
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from queue import Queue, Empty

import tkinter as tk
from tkinter import ttk, filedialog, messagebox


SUPPORTED_INPUT = [
    ("Disc images", "*.iso *.cue *.gdi"),
    ("ISO files", "*.iso"),
    ("CUE sheets", "*.cue"),
    ("GDI files", "*.gdi"),
    ("All files", "*.*"),
]

# chdman emits lines like:
#   "Compressing, 12.3% complete... (ratio=45.6%)"
PROGRESS_RE = re.compile(r"(\d{1,3}(?:\.\d+)?)\s*%")


def _app_dir() -> Path:
    """Directory containing the running script or frozen .exe."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def find_chdman() -> str:
    """Try to locate chdman next to the app, on PATH, or in common install locations."""
    app_dir = _app_dir()
    local_candidates = [
        app_dir / "chdman.exe",
        app_dir / "MAME" / "chdman.exe",
        app_dir / "mame" / "chdman.exe",
        app_dir.parent / "MAME" / "chdman.exe",
    ]
    for c in local_candidates:
        if c.is_file():
            return str(c)

    found = shutil.which("chdman") or shutil.which("chdman.exe")
    if found:
        return found

    candidates = [
        r"C:\Program Files\MAME\chdman.exe",
        r"C:\mame\chdman.exe",
        r"C:\Tools\mame\chdman.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return ""


class TochdGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("tochd-gui — ISO to CHD Converter")
        self.geometry("620x320")
        self.resizable(False, False)

        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.chdman_var = tk.StringVar(value=find_chdman())
        self.status_var = tk.StringVar(value="Ready.")
        self.progress_var = tk.DoubleVar(value=0.0)

        self._proc: subprocess.Popen | None = None
        self._worker: threading.Thread | None = None
        self._msg_queue: Queue[tuple[str, object]] = Queue()

        self._build_ui()
        self.after(100, self._drain_queue)

    # ---------- UI ----------
    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 6}
        frm = ttk.Frame(self)
        frm.pack(fill="both", expand=True, **pad)

        ttk.Label(frm, text="Input ISO / CUE / GDI:").grid(row=0, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.input_var, width=60).grid(
            row=1, column=0, columnspan=2, sticky="we", pady=(0, 6)
        )
        ttk.Button(frm, text="Browse…", command=self._browse_input).grid(
            row=1, column=2, sticky="e", padx=(6, 0)
        )

        ttk.Label(frm, text="Output folder for .chd:").grid(row=2, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.output_var, width=60).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(0, 6)
        )
        ttk.Button(frm, text="Browse…", command=self._browse_output).grid(
            row=3, column=2, sticky="e", padx=(6, 0)
        )

        ttk.Label(frm, text="chdman.exe (from MAME tools):").grid(
            row=4, column=0, sticky="w"
        )
        ttk.Entry(frm, textvariable=self.chdman_var, width=60).grid(
            row=5, column=0, columnspan=2, sticky="we", pady=(0, 6)
        )
        ttk.Button(frm, text="Browse…", command=self._browse_chdman).grid(
            row=5, column=2, sticky="e", padx=(6, 0)
        )

        self.progress = ttk.Progressbar(
            frm, variable=self.progress_var, maximum=100.0, length=540
        )
        self.progress.grid(row=6, column=0, columnspan=3, sticky="we", pady=(12, 4))

        ttk.Label(frm, textvariable=self.status_var, foreground="#444").grid(
            row=7, column=0, columnspan=3, sticky="w"
        )

        btns = ttk.Frame(frm)
        btns.grid(row=8, column=0, columnspan=3, sticky="e", pady=(12, 0))
        self.start_btn = ttk.Button(btns, text="Start", command=self._on_start)
        self.start_btn.pack(side="right", padx=(6, 0))
        self.cancel_btn = ttk.Button(
            btns, text="Cancel", command=self._on_cancel, state="disabled"
        )
        self.cancel_btn.pack(side="right")

        frm.columnconfigure(0, weight=1)
        frm.columnconfigure(1, weight=1)

    # ---------- Browse handlers ----------
    def _browse_input(self) -> None:
        path = filedialog.askopenfilename(
            title="Select ISO / CUE / GDI",
            filetypes=SUPPORTED_INPUT,
        )
        if path:
            self.input_var.set(path)
            if not self.output_var.get():
                self.output_var.set(str(Path(path).parent))

    def _browse_output(self) -> None:
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.output_var.set(path)

    def _browse_chdman(self) -> None:
        path = filedialog.askopenfilename(
            title="Locate chdman.exe",
            filetypes=[("chdman executable", "chdman.exe"), ("All files", "*.*")],
        )
        if path:
            self.chdman_var.set(path)

    # ---------- Start / Cancel ----------
    def _on_start(self) -> None:
        input_path = self.input_var.get().strip()
        output_dir = self.output_var.get().strip()
        chdman = self.chdman_var.get().strip()

        if not input_path or not os.path.isfile(input_path):
            messagebox.showerror("Missing input", "Please select a valid input file.")
            return
        if not output_dir or not os.path.isdir(output_dir):
            messagebox.showerror(
                "Missing output", "Please select a valid output folder."
            )
            return
        if not chdman or not os.path.isfile(chdman):
            messagebox.showerror(
                "chdman not found",
                "Please locate chdman.exe (part of MAME tools).",
            )
            return

        out_file = Path(output_dir) / (Path(input_path).stem + ".chd")
        if out_file.exists():
            if not messagebox.askyesno(
                "Overwrite?", f"{out_file.name} already exists. Overwrite?"
            ):
                return

        ext = Path(input_path).suffix.lower()
        subcmd = "createcd" if ext in (".cue", ".gdi") else "createcd"

        self._set_running(True)
        self.progress_var.set(0.0)
        self.status_var.set("Starting chdman…")

        self._worker = threading.Thread(
            target=self._run_chdman,
            args=(chdman, subcmd, input_path, str(out_file)),
            daemon=True,
        )
        self._worker.start()

    def _on_cancel(self) -> None:
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass
            self.status_var.set("Cancelling…")

    # ---------- Worker ----------
    def _run_chdman(
        self, chdman: str, subcmd: str, input_path: str, output_path: str
    ) -> None:
        attempts = [subcmd]
        if subcmd == "createcd":
            attempts.append("createdvd")

        last_err = ""
        for cmd_name in attempts:
            cmd = [chdman, cmd_name, "-i", input_path, "-o", output_path, "-f"]
            try:
                creationflags = 0
                if sys.platform == "win32":
                    creationflags = 0x08000000  # CREATE_NO_WINDOW

                self._proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=1,
                    universal_newlines=True,
                    creationflags=creationflags,
                )
            except FileNotFoundError as e:
                self._msg_queue.put(("error", f"Could not run chdman: {e}"))
                return

            buf = ""
            assert self._proc.stdout is not None
            while True:
                ch = self._proc.stdout.read(1)
                if not ch:
                    break
                if ch in ("\r", "\n"):
                    if buf:
                        self._handle_line(buf)
                        buf = ""
                else:
                    buf += ch
            if buf:
                self._handle_line(buf)

            rc = self._proc.wait()
            if rc == 0:
                self._msg_queue.put(("done", output_path))
                return
            else:
                last_err = f"chdman {cmd_name} exited with code {rc}"
                continue

        self._msg_queue.put(("error", last_err or "chdman failed."))

    def _handle_line(self, line: str) -> None:
        line = line.strip()
        if not line:
            return
        m = PROGRESS_RE.search(line)
        if m:
            try:
                pct = float(m.group(1))
                if 0.0 <= pct <= 100.0:
                    self._msg_queue.put(("progress", pct))
            except ValueError:
                pass
        self._msg_queue.put(("status", line[:120]))

    # ---------- Queue pump ----------
    def _drain_queue(self) -> None:
        try:
            while True:
                kind, payload = self._msg_queue.get_nowait()
                if kind == "progress":
                    self.progress_var.set(float(payload))  # type: ignore[arg-type]
                elif kind == "status":
                    self.status_var.set(str(payload))
                elif kind == "done":
                    self.progress_var.set(100.0)
                    self.status_var.set(f"Done: {payload}")
                    self._set_running(False)
                    messagebox.showinfo("Finished", f"Created:\n{payload}")
                elif kind == "error":
                    self._set_running(False)
                    self.status_var.set("Error.")
                    messagebox.showerror("chdman error", str(payload))
        except Empty:
            pass
        self.after(100, self._drain_queue)

    def _set_running(self, running: bool) -> None:
        self.start_btn.configure(state="disabled" if running else "normal")
        self.cancel_btn.configure(state="normal" if running else "disabled")


def main() -> None:
    app = TochdGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
