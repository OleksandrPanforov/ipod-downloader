import os
import sys
from datetime import datetime
from tkinter import filedialog

import customtkinter as ctk

from .config import default_dest, load_last_dest, save_last_dest
from .downloader import Downloader
from .queuefile import parse_queue

ctk.set_appearance_mode("system")
ctk.set_default_color_theme("blue")

FORMATS = {"m4a (AAC 256k)": "m4a", "mp3 (320k)": "mp3"}
MODES = ["Single link", "Download a queue"]
STATUS_COLORS = {
    "queued": "gray60",
    "downloading": "#3b8ed0",
    "done": "#2e9e44",
    "partial": "#e0a030",
    "fail": "#d64545",
    "cancelled": "gray60",
}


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


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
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

        top = ctk.CTkFrame(self)
        top.pack(fill="x", padx=12, pady=(12, 6))

        self.url_entry = ctk.CTkEntry(
            top, placeholder_text="YouTube link — track, playlist or channel"
        )
        self.url_entry.pack(fill="x", padx=8, pady=(8, 4))
        self.url_entry.bind("<Return>", lambda _e: self.on_download())

        self.queue_hint = ctk.CTkLabel(
            top,
            text="Paste queue text: sections '=== F:\\path\\Genre ===', one link per line",
            text_color="gray60",
        )
        self.queue_text = ctk.CTkTextbox(top, height=110)

        self.dest_row = ctk.CTkFrame(top, fg_color="transparent")
        self.dest_row.pack(fill="x", padx=8, pady=4)
        self.dest_entry = ctk.CTkEntry(self.dest_row, placeholder_text="Download destination")
        self.dest_entry.insert(0, load_last_dest() or default_dest())
        self.dest_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(self.dest_row, text="Browse…", width=90, command=self.on_browse).pack(
            side="left"
        )

        opts_row = ctk.CTkFrame(top, fg_color="transparent")
        opts_row.pack(fill="x", padx=8, pady=(4, 8))
        self.advanced_switch = ctk.CTkSwitch(
            opts_row, text="Advanced", command=self.on_advanced_toggle
        )
        self.advanced_switch.pack(side="right")
        self.mode_menu = ctk.CTkOptionMenu(
            opts_row, values=MODES, command=lambda _v: self._safe(self.on_mode_change)
        )
        self.mode_menu.set(MODES[0])
        self.format_menu = ctk.CTkOptionMenu(opts_row, values=list(FORMATS))
        self.format_menu.set("m4a (AAC 256k)")
        self.download_btn = ctk.CTkButton(opts_row, text="Download", command=self.on_download)
        self.stop_btn = ctk.CTkButton(
            opts_row, text="Stop", fg_color="#b33a3a", hover_color="#8f2d2d",
            command=self.downloader.stop,
        )
        self.logs_btn = ctk.CTkButton(opts_row, text="Logs", command=self.on_toggle_logs)
        self.save_logs_btn = ctk.CTkButton(
            opts_row, text="Save logs…", command=self.on_save_logs
        )
        self._pack_controls(advanced=False)

        self.progress = ctk.CTkProgressBar(self)
        self.progress.set(0)
        self.progress.pack(fill="x", padx=12, pady=(6, 2))
        self.status_label = ctk.CTkLabel(self, text="Idle")
        self.status_label.pack(padx=12, pady=(0, 0), anchor="w")
        self.detail_label = ctk.CTkLabel(self, text="", text_color="gray60")
        self.detail_label.pack(padx=12, pady=(0, 6), anchor="w")

        self.queue_frame = ctk.CTkScrollableFrame(self, label_text="Queue")
        self.queue_frame.pack(fill="both", expand=True, padx=12, pady=6)

        self.log_box = ctk.CTkTextbox(self, height=160)
        log_text = getattr(self.log_box, "_textbox", self.log_box)
        log_text.tag_configure("err", foreground="#d64545")
        log_text.tag_configure("warn", foreground="#e0a030")
        log_text.tag_configure("info", foreground="#9a9a9a")

        self.after(100, self._poll_events)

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

    def _safe(self, fn):
        try:
            fn()
        except Exception as exc:
            try:
                self.log_box.insert("end", f"error: {exc}\n", "err")
            except Exception:
                pass

    def on_advanced_toggle(self):
        self._safe(self._apply_advanced_toggle)

    def _apply_advanced_toggle(self):
        advanced = bool(self.advanced_switch.get())
        if not advanced:
            self.mode_menu.set(MODES[0])
            self.format_menu.set("m4a (AAC 256k)")
            if self._log_visible:
                self.on_toggle_logs()
        self._pack_controls(advanced)
        self.on_mode_change()

    def on_mode_change(self):
        try:
            queue_mode = self.mode_menu.get() == MODES[1]
            for w in (self.url_entry, self.queue_hint, self.queue_text, self.dest_row):
                w.pack_forget()
            if queue_mode:
                self.queue_hint.pack(fill="x", padx=8, pady=(8, 2))
                self.queue_text.pack(fill="x", padx=8, pady=(0, 4))
            else:
                self.url_entry.pack(fill="x", padx=8, pady=(8, 4))
                self.dest_row.pack(fill="x", padx=8, pady=4)
        except Exception as exc:
            self.log_box.insert("end", f"error: {exc}\n", "err")

    def on_browse(self):
        path = filedialog.askdirectory(title="Choose download destination")
        if path:
            self.dest_entry.delete(0, "end")
            self.dest_entry.insert(0, path)

    def _add_row(self, url):
        row = ctk.CTkFrame(self.queue_frame, fg_color="transparent")
        row.pack(fill="x", pady=2)
        name = ctk.CTkLabel(row, text=url, anchor="w")
        name.pack(side="left", fill="x", expand=True)
        status = ctk.CTkLabel(
            row, text="queued", width=90, anchor="e", text_color=STATUS_COLORS["queued"]
        )
        status.pack(side="right")
        self._items[url] = {"name": name, "status": status}

    def on_download(self):
        dest = self.dest_entry.get().strip() or default_dest()
        codec = FORMATS[self.format_menu.get()]
        if self.mode_menu.get() == MODES[1]:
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
            self.log_box.pack(fill="x", padx=12, pady=(0, 12))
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
                self.progress.set(p["pct"] / 100)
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
                    row["name"].configure(text=f"{p['title']}\n{p['url']}")
            elif kind == "status":
                _, url, state = event
                color = STATUS_COLORS.get(state, "gray60")
                row = self._items.get(url)
                if row is not None:
                    row["status"].configure(text=state, text_color=color)
                self.status_label.configure(text=f"{state}: {url}", text_color=color)
                if state == "downloading":
                    self.detail_label.configure(text="")
                if state in ("done", "partial", "fail", "cancelled"):
                    self.progress.set(1 if state == "done" else 0)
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
