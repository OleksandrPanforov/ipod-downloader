import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, ttk

from .config import default_dest, load_last_dest, save_last_dest
from .downloader import Downloader
from .queuefile import parse_queue

FORMATS = {"m4a (AAC 256k)": "m4a", "mp3 (320k)": "mp3"}
MODES = ["Single link", "Download a queue"]
STATUS_COLORS = {
    "queued": "#808080",
    "downloading": "#0000cc",
    "done": "#1a7a1a",
    "partial": "#b06000",
    "fail": "#cc0000",
    "cancelled": "#808080",
}

BG = "#c0c0c0"
FONT = ("Tahoma", 9)


def _resource_path(relative):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


def _fmt_bytes(n):
    n = float(n or 0)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or unit == "GiB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GiB"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.configure(bg=BG)
        try:
            self.iconbitmap(_resource_path(os.path.join("assets", "icon.ico")))
        except Exception:
            pass
        self.title("iPod Downloader")
        self.geometry("680x640")
        self.minsize(560, 520)

        self.downloader = Downloader()
        self._items = {}
        self._log_visible = False
        self._advanced_var = tk.BooleanVar(value=False)
        self._mode_var = tk.StringVar(value=MODES[0])
        self._format_var = tk.StringVar(value="m4a (AAC 256k)")

        top = tk.Frame(self, bg=BG, bd=2, relief="sunken")
        top.pack(fill="x", padx=10, pady=(10, 4))

        self.url_entry = tk.Entry(top, font=FONT)
        self.url_entry.pack(fill="x", padx=8, pady=(8, 4))
        self.url_entry.bind("<Return>", lambda _e: self._safe(self.on_download))

        self.queue_hint = tk.Label(
            top,
            text="Paste queue text: sections '=== F:\\path\\Genre ===', one link per line",
            bg=BG, fg="#606060", font=FONT,
        )
        self.queue_text = tk.Text(top, height=6, font=FONT, bg="white")

        self.dest_row = tk.Frame(top, bg=BG)
        self.dest_row.pack(fill="x", padx=8, pady=4)
        self.dest_entry = tk.Entry(self.dest_row, font=FONT)
        self.dest_entry.insert(0, load_last_dest() or default_dest())
        self.dest_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(self.dest_row, text="Browse...", font=FONT,
                  command=self._safe(self.on_browse)).pack(side="left")

        opts_row = tk.Frame(top, bg=BG)
        opts_row.pack(fill="x", padx=8, pady=(4, 8))
        tk.Checkbutton(opts_row, text="Advanced", variable=self._advanced_var,
                       command=self._safe(self._apply_advanced_toggle),
                       bg=BG, activebackground=BG, font=FONT).pack(side="right")
        self.mode_menu = tk.OptionMenu(
            opts_row, self._mode_var, *MODES,
            command=lambda _v: self._safe(self.on_mode_change),
        )
        self.format_menu = tk.OptionMenu(opts_row, self._format_var, *FORMATS)
        self.download_btn = tk.Button(opts_row, text="Download", font=FONT,
                                     command=self._safe(self.on_download))
        self.stop_btn = tk.Button(opts_row, text="Stop", font=FONT,
                                  bg="#b03030", fg="white", activebackground="#8f2d2d",
                                  command=self.downloader.stop)
        self.logs_btn = tk.Button(opts_row, text="Logs", font=FONT,
                                  command=self._safe(self.on_toggle_logs))
        self.save_logs_btn = tk.Button(opts_row, text="Save logs...", font=FONT,
                                       command=self._safe(self.on_save_logs))
        self._pack_controls(False)

        self.progress = ttk.Progressbar(self, mode="determinate", maximum=100)
        self.progress.pack(fill="x", padx=12, pady=(6, 2))
        self.status_label = tk.Label(self, text="Idle", bg=BG, fg="black", font=FONT, anchor="w")
        self.status_label.pack(fill="x", padx=12)
        self.detail_label = tk.Label(self, text="", bg=BG, fg="#606060", font=FONT, anchor="w")
        self.detail_label.pack(fill="x", padx=12, pady=(0, 4))

        qframe = tk.Frame(self, bg=BG, bd=2, relief="sunken")
        qframe.pack(fill="both", expand=True, padx=10, pady=4)
        tk.Label(qframe, text="Queue", bg=BG, font=FONT).pack(anchor="w", padx=4)
        self.queue_list = tk.Text(qframe, height=7, font=FONT, bg="white", state="disabled")
        for state, color in STATUS_COLORS.items():
            self.queue_list.tag_configure(state, foreground=color)
        self.queue_list.pack(fill="both", expand=True, padx=4, pady=(0, 4))

        self.log_box = tk.Text(self, height=8, font=FONT, bg="white")
        self.log_box.tag_configure("err", foreground="#cc0000")
        self.log_box.tag_configure("warn", foreground="#b06000")
        self.log_box.tag_configure("info", foreground="#606060")

        self.after(100, self._poll_events)

    def _safe(self, fn):
        try:
            fn()
        except Exception as exc:
            try:
                self.log_box.insert("end", f"error: {exc}\n", "err")
            except Exception:
                pass

    def _pack_controls(self, advanced):
        for w in (self.mode_menu, self.format_menu, self.download_btn,
                  self.stop_btn, self.logs_btn, self.save_logs_btn):
            w.pack_forget()
        if advanced:
            self.mode_menu.pack(side="left", padx=(0, 6))
            self.format_menu.pack(side="left")
            self.download_btn.pack(side="left", padx=(12, 6))
            self.stop_btn.pack(side="left", padx=6)
            self.logs_btn.pack(side="left", padx=6)
            self.save_logs_btn.pack(side="left", padx=6)
        else:
            self.download_btn.pack(side="left")
            self.stop_btn.pack(side="left", padx=6)

    def _apply_advanced_toggle(self):
        advanced = bool(self._advanced_var.get())
        if not advanced:
            self._mode_var.set(MODES[0])
            self._format_var.set("m4a (AAC 256k)")
            if self._log_visible:
                self.on_toggle_logs()
        self._pack_controls(advanced)
        self.on_mode_change()

    def on_mode_change(self):
        try:
            queue_mode = self._mode_var.get() == MODES[1]
            for w in (self.url_entry, self.queue_hint, self.queue_text, self.dest_row):
                w.pack_forget()
            if queue_mode:
                self.queue_hint.pack(fill="x", padx=8, pady=(8, 2))
                self.queue_text.pack(fill="x", padx=8, pady=(0, 4))
            else:
                self.url_entry.pack(fill="x", padx=8, pady=(8, 4))
                self.dest_row.pack(fill="x", padx=8, pady=4)
        except Exception as exc:
            self._safe(lambda: self.log_box.insert("end", f"error: {exc}\n", "err"))

    def on_browse(self):
        path = filedialog.askdirectory(title="Choose download destination")
        if path:
            self.dest_entry.delete(0, "end")
            self.dest_entry.insert(0, path)

    def _render_row(self, url):
        row = self._items.get(url)
        if not row:
            return
        text = f"{row['state']}  {row['title'] or url}"
        self.queue_list.configure(state="normal")
        self.queue_list.delete(f"{row['line']}.0", f"{row['line']}.end")
        self.queue_list.insert(f"{row['line']}.0", text + "\n", row["state"])
        self.queue_list.configure(state="disabled")

    def _add_row(self, url):
        self._items[url] = {"line": self.queue_list.index("end-1line").split(".")[0],
                           "title": "", "state": "queued"}
        self._render_row(url)
        self.queue_list.see("end")

    def on_download(self):
        dest = self.dest_entry.get().strip() or default_dest()
        codec = FORMATS[self._format_var.get()]
        if self._mode_var.get() == MODES[1]:
            items = parse_queue(self.queue_text.get("1.0", "end"))
            if not items:
                self.status_label.configure(text="No links found in the queue text.")
                return
            save_last_dest(dest)
            for item in items:
                self.downloader.submit(item["url"], item["dest"] or dest, codec=codec)
                self._add_row(item["url"])
            self.status_label.configure(text=f"Queued {len(items)} link(s).")
            return
        url = self.url_entry.get().strip()
        if not url:
            self.status_label.configure(text="Paste a YouTube link first.")
            return
        save_last_dest(dest)
        self.downloader.submit(url, dest, codec=codec)
        self._add_row(url)

    def on_save_logs(self):
        content = self.log_box.get("1.0", "end").strip()
        if not content:
            self.status_label.configure(text="Log is empty — nothing to save.")
            return
        initial = datetime.now().strftime("ipod-downloader-%Y%m%d-%H%M%S.txt")
        path = filedialog.asksaveasfilename(
            title="Save logs", defaultextension=".txt", initialfile=initial
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content + "\n")
        self.status_label.configure(text=f"Logs saved to {path}")

    def on_toggle_logs(self):
        self._log_visible = not self._log_visible
        if self._log_visible:
            self.log_box.pack(fill="x", padx=10, pady=(0, 10))
            self.logs_btn.configure(text="Hide logs")
        else:
            self.log_box.pack_forget()
            self.logs_btn.configure(text="Logs")

    def _poll_events(self):
        try:
            self._drain_events()
        except Exception as exc:
            try:
                self.log_box.insert("end", f"error: ui poll failed: {exc}\n", "err")
            except Exception:
                pass
        finally:
            self.after(100, self._poll_events)

    def _drain_events(self):
        events = self.downloader.events()
        while True:
            try:
                event = events.get_nowait()
            except Exception:
                break
            kind = event[0]
            if kind == "progress":
                _, p = event
                self.progress["value"] = p["pct"]
                if p.get("processing"):
                    text = "Processing (embedding metadata)…"
                else:
                    parts = [f"{p['pct']:.0f}%"]
                    if p.get("index") and p.get("count"):
                        parts.insert(0, f"Track {p['index']}/{p['count']}")
                    if p.get("total"):
                        parts.append(f"{_fmt_bytes(p['done'])} / {_fmt_bytes(p['total'])}")
                    if p.get("speed"):
                        parts.append(p["speed"])
                    if p.get("eta"):
                        parts.append(f"ETA {p['eta']}")
                    text = "  ·  ".join(parts)
                self.status_label.configure(text=text)
                self.detail_label.configure(text=p.get("title", ""))
                row = self._items.get(p.get("url", ""))
                if row and p.get("title"):
                    row["title"] = p["title"]
                    self._render_row(p["url"])
            elif kind == "status":
                _, url, state = event
                color = STATUS_COLORS.get(state, "#808080")
                row = self._items.get(url)
                if row is not None:
                    row["state"] = state
                    self._render_row(url)
                self.status_label.configure(text=f"{state}: {url}", fg=color)
                if state == "downloading":
                    self.detail_label.configure(text="")
                if state in ("done", "partial", "fail", "cancelled"):
                    self.progress["value"] = 100 if state == "done" else 0
                    self.detail_label.configure(text="")
            elif kind == "log":
                line = event[1]
                if line.startswith("error:"):
                    tag = "err"
                elif line.startswith("warning:"):
                    tag = "warn"
                else:
                    tag = "info"
                self.log_box.insert("end", line + "\n", tag)
                self.log_box.see("end")


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
