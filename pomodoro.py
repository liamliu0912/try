# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import sys
from datetime import date

try:
    import winsound
    HAS_SOUND = True
except ImportError:
    HAS_SOUND = False

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_state.json")

MODE_WORK = "work"
MODE_SHORT = "short"
MODE_LONG = "long"

MODE_LABELS = {
    MODE_WORK: "专注",
    MODE_SHORT: "短休息",
    MODE_LONG: "长休息",
}

MODE_COLORS = {
    MODE_WORK: "#d95550",
    MODE_SHORT: "#4c9195",
    MODE_LONG: "#457ca3",
}


class Pomodoro:
    def __init__(self, root):
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("360x440")
        self.root.resizable(False, False)

        self.work_min = tk.IntVar(value=25)
        self.short_min = tk.IntVar(value=5)
        self.long_min = tk.IntVar(value=15)
        self.long_every = tk.IntVar(value=4)

        self.mode = MODE_WORK
        self.remaining = self.work_min.get() * 60
        self.running = False
        self.after_id = None
        self.completed_work = 0
        self.today_count = 0
        self.today_date = date.today().isoformat()

        self._load_state()
        self._build_ui()
        self._refresh_display()

    def _build_ui(self):
        self.bg_frame = tk.Frame(self.root, bg=MODE_COLORS[self.mode])
        self.bg_frame.pack(fill="both", expand=True)

        self.mode_label = tk.Label(
            self.bg_frame, text=MODE_LABELS[self.mode],
            font=("Microsoft YaHei", 18, "bold"),
            bg=MODE_COLORS[self.mode], fg="white",
        )
        self.mode_label.pack(pady=(24, 8))

        self.time_label = tk.Label(
            self.bg_frame, text="25:00",
            font=("Consolas", 64, "bold"),
            bg=MODE_COLORS[self.mode], fg="white",
        )
        self.time_label.pack(pady=4)

        self.round_label = tk.Label(
            self.bg_frame, text="",
            font=("Microsoft YaHei", 11),
            bg=MODE_COLORS[self.mode], fg="white",
        )
        self.round_label.pack(pady=(0, 12))

        btn_frame = tk.Frame(self.bg_frame, bg=MODE_COLORS[self.mode])
        btn_frame.pack(pady=4)

        self.start_btn = tk.Button(
            btn_frame, text="开始", width=8,
            font=("Microsoft YaHei", 11, "bold"),
            command=self.toggle, relief="flat",
            bg="white", fg=MODE_COLORS[self.mode], cursor="hand2",
        )
        self.start_btn.grid(row=0, column=0, padx=6)

        self.reset_btn = tk.Button(
            btn_frame, text="重置", width=8,
            font=("Microsoft YaHei", 11),
            command=self.reset, relief="flat",
            bg="white", fg="#333", cursor="hand2",
        )
        self.reset_btn.grid(row=0, column=1, padx=6)

        self.skip_btn = tk.Button(
            btn_frame, text="跳过", width=8,
            font=("Microsoft YaHei", 11),
            command=self.skip, relief="flat",
            bg="white", fg="#333", cursor="hand2",
        )
        self.skip_btn.grid(row=0, column=2, padx=6)

        self.today_label = tk.Label(
            self.bg_frame, text="",
            font=("Microsoft YaHei", 10),
            bg=MODE_COLORS[self.mode], fg="white",
        )
        self.today_label.pack(pady=(16, 4))

        settings = tk.LabelFrame(
            self.bg_frame, text=" 设置(分钟) ",
            font=("Microsoft YaHei", 9),
            bg=MODE_COLORS[self.mode], fg="white",
            labelanchor="n", bd=1,
        )
        settings.pack(pady=10, padx=20, fill="x")

        self._spin_row(settings, "专注", self.work_min, 1, 90, 0)
        self._spin_row(settings, "短休息", self.short_min, 1, 30, 1)
        self._spin_row(settings, "长休息", self.long_min, 1, 60, 2)
        self._spin_row(settings, "长休息间隔(轮)", self.long_every, 2, 10, 3)

    def _spin_row(self, parent, label, var, lo, hi, row):
        tk.Label(
            parent, text=label, bg=MODE_COLORS[self.mode],
            fg="white", font=("Microsoft YaHei", 9),
        ).grid(row=row, column=0, sticky="w", padx=6, pady=2)
        sb = tk.Spinbox(
            parent, from_=lo, to=hi, textvariable=var,
            width=6, font=("Microsoft YaHei", 9),
            command=self._on_settings_change,
        )
        sb.grid(row=row, column=1, padx=6, pady=2, sticky="e")
        parent.grid_columnconfigure(0, weight=1)

    def _on_settings_change(self):
        if not self.running:
            self.remaining = self._mode_seconds()
            self._refresh_display()
        self._save_state()

    def _mode_seconds(self):
        if self.mode == MODE_WORK:
            return self.work_min.get() * 60
        if self.mode == MODE_SHORT:
            return self.short_min.get() * 60
        return self.long_min.get() * 60

    def _apply_color(self):
        c = MODE_COLORS[self.mode]
        self.bg_frame.config(bg=c)
        for w in (self.mode_label, self.time_label, self.round_label, self.today_label):
            w.config(bg=c)
        self.start_btn.config(fg=c)
        for child in self.bg_frame.winfo_children():
            if isinstance(child, tk.LabelFrame):
                child.config(bg=c)
                for sub in child.winfo_children():
                    if isinstance(sub, tk.Label):
                        sub.config(bg=c)

    def _refresh_display(self):
        m, s = divmod(self.remaining, 60)
        self.time_label.config(text=f"{m:02d}:{s:02d}")
        self.mode_label.config(text=MODE_LABELS[self.mode])
        next_long_in = self.long_every.get() - (self.completed_work % self.long_every.get())
        self.round_label.config(
            text=f"已完成 {self.completed_work} 轮  ·  距下次长休息 {next_long_in} 轮"
        )
        self.today_label.config(text=f"今日番茄数:{self.today_count} 🍅")
        self.start_btn.config(text="暂停" if self.running else "开始")
        self._apply_color()
        try:
            self.root.title(f"{self.time_label.cget('text')} - {MODE_LABELS[self.mode]}")
        except tk.TclError:
            pass

    def toggle(self):
        if self.running:
            self.running = False
            if self.after_id:
                self.root.after_cancel(self.after_id)
                self.after_id = None
        else:
            self.running = True
            self._tick()
        self._refresh_display()

    def reset(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.running = False
        self.remaining = self._mode_seconds()
        self._refresh_display()
        self._save_state()

    def skip(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.running = False
        self._advance(notify=False)

    def _tick(self):
        if not self.running:
            return
        if self.remaining <= 0:
            self._advance(notify=True)
            return
        self.remaining -= 1
        self._refresh_display()
        self.after_id = self.root.after(1000, self._tick)

    def _advance(self, notify):
        finished_mode = self.mode
        if finished_mode == MODE_WORK:
            self.completed_work += 1
            self._roll_today_if_needed()
            self.today_count += 1
            if self.completed_work % self.long_every.get() == 0:
                self.mode = MODE_LONG
            else:
                self.mode = MODE_SHORT
        else:
            self.mode = MODE_WORK

        self.remaining = self._mode_seconds()
        self._save_state()

        if notify:
            self._beep()
            self._popup(finished_mode)
        self._refresh_display()

    def _beep(self):
        if HAS_SOUND:
            try:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass
        else:
            try:
                self.root.bell()
            except tk.TclError:
                pass

    def _popup(self, finished_mode):
        self.root.deiconify()
        self.root.lift()
        try:
            self.root.attributes("-topmost", True)
            self.root.after(800, lambda: self.root.attributes("-topmost", False))
        except tk.TclError:
            pass
        if finished_mode == MODE_WORK:
            msg = f"专注完成!休息一下 ☕\n下一个:{MODE_LABELS[self.mode]}"
        else:
            msg = f"休息结束,开始新的专注 💪"
        messagebox.showinfo("番茄钟", msg, parent=self.root)

    def _roll_today_if_needed(self):
        today = date.today().isoformat()
        if today != self.today_date:
            self.today_date = today
            self.today_count = 0

    def _load_state(self):
        if not os.path.exists(STATE_FILE):
            return
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return
        self.work_min.set(data.get("work_min", 25))
        self.short_min.set(data.get("short_min", 5))
        self.long_min.set(data.get("long_min", 15))
        self.long_every.set(data.get("long_every", 4))
        self.completed_work = data.get("completed_work", 0)
        saved_date = data.get("today_date", date.today().isoformat())
        if saved_date == date.today().isoformat():
            self.today_count = data.get("today_count", 0)
            self.today_date = saved_date
        else:
            self.today_date = date.today().isoformat()
            self.today_count = 0
        self.remaining = self.work_min.get() * 60

    def _save_state(self):
        data = {
            "work_min": self.work_min.get(),
            "short_min": self.short_min.get(),
            "long_min": self.long_min.get(),
            "long_every": self.long_every.get(),
            "completed_work": self.completed_work,
            "today_count": self.today_count,
            "today_date": self.today_date,
        }
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


def main():
    root = tk.Tk()
    app = Pomodoro(root)

    def on_close():
        app._save_state()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
