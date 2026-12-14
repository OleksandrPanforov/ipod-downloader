import os
import sys
from tkinter import filedialog

import customtkinter as ctk

from .config import default_dest, load_last_dest, save_last_dest
from .downloader import Downloader

ctk.set_appearance_mode("system")
ctk.set_default_color_theme("blue")

FORMATS = {"m4a (AAC 256k)": "m4a", "mp3 (320k)": "mp3"}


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
        self.geometry("680x580")
        self.minsize(560, 480)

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

        dest_row = ctk.CTkFrame(top, fg_color="transparent")
        dest_row.pack(fill="x", padx=8, pady=4)
        self.dest_entry = ctk.CTkEntry(dest_row, placeholder_text="Download destination")
        self.dest_entry.insert(0, load_last_dest() or default_dest())
        self.dest_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(dest_row, text="Browse…", width=90, command=self.on_browse).pack(
            side="left"
        )

        opts_row = ctk.CTkFrame(top, fg_color="transparent")
        opts_row.pack(fill="x", padx=8, pady=(4, 8))
        self.format_menu = ctk.CTkOptionMenu(opts_row, values=list(FORMATS))
        self.format_menu.set("m4a (AAC 256k)")
        self.format_menu.pack(side="left")
        ctk.CTkButton(opts_row, text="Download", command=self.on_download).pack(
            side="left", padx=(12, 6)
        )
        ctk.CTkButton(opts_row, text="Stop", fg_color="#b33a3a", hover_color="#8f2d2d",
                      command=self.downloader.stop).pack(side="left", padx=6)
        self.logs_btn = ctk.CTkButton(opts_row, text="Logs", command=self.on_toggle_logs)
        self.logs_btn.pack(side="left", padx=6)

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

        self.after(100, self._poll_events)

    def on_browse(self):
        path = filedialog.askdirectory(title="Choose download destination")
        if path:
            self.dest_entry.delete(0, "end")
            self.dest_entry.insert(0, path)

    def on_download(self):
        url = self.url_entry.get().strip()
        dest = self.dest_entry.get().strip() or default_dest()
        if not url:
            self.status_label.configure(text="Paste a YouTube link first.")
            return
        save_last_dest(dest)
        codec = FORMATS[self.format_menu.get()]
        self.downloader.submit(url, dest, codec=codec)
        row = ctk.CTkFrame(self.queue_frame, fg_color="transparent")
        row.pack(fill="x", pady=2)
        name = ctk.CTkLabel(row, text=url, anchor="w")
        name.pack(side="left", fill="x", expand=True)
        status = ctk.CTkLabel(row, text="queued", width=90, anchor="e")
        status.pack(side="right")
        self._items[url] = status

    def on_toggle_logs(self):
        self._log_visible = not self._log_visible
        if self._log_visible:
            self.log_box.pack(fill="x", padx=12, pady=(0, 12))
            self.logs_btn.configure(text="Hide logs")
        else:
            self.log_box.pack_forget()
            self.logs_btn.configure(text="Logs")

    def _poll_events(self):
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
            elif kind == "status":
                _, url, state = event
                label = self._items.get(url)
                if label is not None:
                    label.configure(text=state)
                self.status_label.configure(text=f"{state}: {url}")
                if state in ("done", "error", "cancelled"):
                    self.progress.set(0 if state != "done" else 1)
                    self.detail_label.configure(text="")
            elif kind == "log":
                self.log_box.insert("end", event[1] + "\n")
                self.log_box.see("end")
        self.after(100, self._poll_events)


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
