"""
🍅 番茄钟 - Pomodoro Timer Desktop App
A simple, elegant pomodoro timer with circular progress visualization.
"""

import json
import os
import winsound
import tkinter as tk
from tkinter import ttk, messagebox

# ── Configuration ──────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "work_duration": 25 * 60,
    "short_break": 5 * 60,
    "long_break": 15 * 60,
    "long_break_interval": 4,
}

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_config.json")

COLORS = {
    "bg": "#f0f0f0",
    "text": "#2c3e50",
    "work": "#e74c3c",
    "break": "#27ae60",
    "inactive": "#d5dbdb",
}

# ── Pomodoro Application ──────────────────────────────────────────────────────


class PomodoroTimer:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(" 番茄钟")
        self.root.geometry("320x440")
        self.root.resizable(False, False)
        self.root.configure(bg=COLORS["bg"])
        self._center_window()

        self.config = self._load_config()

        # Timer state
        self.state = "idle"  # idle | running | paused
        self.phase = "work"  # work | short_break | long_break
        self.time_left = self.config["work_duration"]
        self.pomodoro_count = 0
        self._after_id = None

        self._setup_ui()
        self._bind_shortcuts()
        self._refresh()

    # ── Window helpers ────────────────────────────────────────────────────────

    def _center_window(self):
        self.root.update_idletasks()
        w, h = 320, 440
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    # ── Config ────────────────────────────────────────────────────────────────

    def _load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, encoding="utf-8") as f:
                    return {**DEFAULT_CONFIG, **json.load(f)}
            except Exception:
                pass
        return dict(DEFAULT_CONFIG)

    def save_config(self):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    # ── UI ────────────────────────────────────────────────────────────────────

    def _setup_ui(self):
        # Canvas for circular progress
        self.canvas = tk.Canvas(
            self.root, width=240, height=240, bg=COLORS["bg"],
            highlightthickness=0,
        )
        self.canvas.pack(pady=(24, 0))

        # Outer static ring
        self.canvas.create_oval(
            20, 20, 220, 220, outline=COLORS["inactive"], width=8,
        )

        # Timer text
        self._timer_text_id = self.canvas.create_text(
            120, 108, text="25:00",
            font=("Segoe UI", 44, "bold"), fill=COLORS["text"],
        )
        self._phase_text_id = self.canvas.create_text(
            120, 152, text="准备专注",
            font=("Segoe UI", 12), fill="#7f8c8d",
        )

        # ── Controls ──────────────────────────────────────────────────────────

        ctrl = ttk.Frame(self.root)
        ctrl.pack(pady=14)

        self.btn_start = ttk.Button(ctrl, text="开始", width=8, command=self._toggle)
        self.btn_start.grid(row=0, column=0, padx=4)

        self.btn_pause = ttk.Button(ctrl, text="暂停", width=8, command=self._pause)
        self.btn_pause.grid(row=0, column=1, padx=4)

        self.btn_reset = ttk.Button(ctrl, text="重置", width=8, command=self._reset)
        self.btn_reset.grid(row=0, column=2, padx=4)

        # ── Tomato counter ────────────────────────────────────────────────────

        self.lbl_count = ttk.Label(self.root, text="", font=("Segoe UI", 11))
        self.lbl_count.pack(pady=(4, 0))

        # ── Settings ──────────────────────────────────────────────────────────

        ttk.Button(self.root, text="⚙️ 设置", command=self._open_settings).pack(pady=(8, 0))

    def _bind_shortcuts(self):
        self.root.bind("<space>", lambda e: self._toggle())
        self.root.bind("<Escape>", lambda e: self._reset())
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Display update ────────────────────────────────────────────────────────

    def _refresh(self):
        """Update timer text, phase label, and progress arc."""
        mins, secs = divmod(self.time_left, 60)
        self.canvas.itemconfig(self._timer_text_id, text=f"{mins:02d}:{secs:02d}")

        # Phase label
        labels = {
            ("idle", "work"): "准备专注",
            ("idle", "short_break"): "准备休息",
            ("idle", "long_break"): "准备长休",
            ("running", "work"): "专注进行中...",
            ("running", "short_break"): "休息中...",
            ("running", "long_break"): "长休中...",
            ("paused", "work"): "已暂停",
            ("paused", "short_break"): "已暂停",
            ("paused", "long_break"): "已暂停",
        }
        self.canvas.itemconfig(
            self._phase_text_id,
            text=labels.get((self.state, self.phase), "准备专注"),
        )

        # Progress arc
        self.canvas.delete("progress")
        total = self._phase_max()
        if total > 0:
            ratio = self.time_left / total  # 1 = full, 0 = empty
            if ratio > 0:
                color = COLORS["work"] if self.phase == "work" else COLORS["break"]
                extent = -360 * ratio
                self.canvas.create_arc(
                    20, 20, 220, 220, start=90, extent=extent,
                    outline=color, width=8, style="arc", tags="progress",
                )

    def _phase_max(self):
        key = "work_duration" if self.phase == "work" else self.phase
        return self.config[key]

    def _update_counter(self):
        interval = self.config["long_break_interval"]
        done = self.pomodoro_count % interval
        filled = "⬛" * done
        empty = "⬜" * (interval - done)
        self.lbl_count.config(text=f"{filled}{empty}  已完成 {self.pomodoro_count} 个番茄")

    # ── Timer control ─────────────────────────────────────────────────────────

    def _toggle(self):
        if self.state == "running":
            self._pause()
        else:
            self._start()

    def _start(self):
        if self.state in ("idle", "paused"):
            self.state = "running"
            self.btn_start.config(text="开始")
            self._tick()

    def _pause(self):
        if self.state == "running":
            self.state = "paused"
            if self._after_id:
                self.root.after_cancel(self._after_id)
                self._after_id = None
            self._refresh()

    def _reset(self):
        if self._after_id:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self.state = "idle"
        self.time_left = self._phase_max()
        self._refresh()
        self.btn_start.config(text="开始")

    def _tick(self):
        if self.state != "running":
            return
        if self.time_left > 0:
            self.time_left -= 1
            self._refresh()
            self._after_id = self.root.after(1000, self._tick)
        else:
            self._time_up()

    def _time_up(self):
        # Sound alert
        winsound.Beep(880, 300)
        self.root.after(350, lambda: winsound.Beep(660, 300))

        # Flash window
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))

        # Build message
        if self.phase == "work":
            msg = "专注时间结束！\n该休息一下，放松眼睛和身体。"
            self.pomodoro_count += 1
        else:
            msg = "休息时间结束！\n准备开始新的专注吧。"

        messagebox.showinfo("\U0001f345 时间到！", msg)

        # Transition to next phase
        self._next_phase()
        self.state = "idle"
        self._refresh()
        self._update_counter()
        self.btn_start.config(text="开始")

    def _next_phase(self):
        if self.phase == "work":
            if self.pomodoro_count % self.config["long_break_interval"] == 0:
                self.phase = "long_break"
            else:
                self.phase = "short_break"
        else:
            self.phase = "work"
        self.time_left = self._phase_max()

    # ── Settings dialog ───────────────────────────────────────────────────────

    def _open_settings(self):
        SettingsDialog(self.root, self)

    def apply_config(self, new: dict):
        self.config.update(new)
        if self.state == "idle":
            self.time_left = self._phase_max()
            self._refresh()
        self._update_counter()

    # ── Close handler ─────────────────────────────────────────────────────────

    def _on_close(self):
        if self.state == "running":
            self._pause()
        self.root.destroy()


# ── Settings Dialog ────────────────────────────────────────────────────────────


class SettingsDialog:
    def __init__(self, parent: tk.Tk, app: PomodoroTimer):
        self.app = app
        cfg = app.config

        self.dlg = tk.Toplevel(parent)
        self.dlg.title("设置")
        self.dlg.geometry("300x260")
        self.dlg.resizable(False, False)
        self.dlg.grab_set()

        # Center on parent
        x = parent.winfo_x() + (parent.winfo_width() - 300) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 260) // 2
        self.dlg.geometry(f"+{x}+{y}")

        pad = {"padx": 12, "pady": (10, 2)}
        tk.Label(self.dlg, text="专注时间（分钟）:").pack(**pad)
        self.work_var = tk.IntVar(value=cfg["work_duration"] // 60)
        tk.Spinbox(self.dlg, from_=1, to=120, textvariable=self.work_var,
                   width=10, justify="center").pack()

        tk.Label(self.dlg, text="短休息（分钟）:").pack(padx=12, pady=(8, 2))
        self.short_var = tk.IntVar(value=cfg["short_break"] // 60)
        tk.Spinbox(self.dlg, from_=1, to=30, textvariable=self.short_var,
                   width=10, justify="center").pack()

        tk.Label(self.dlg, text="长休息（分钟）:").pack(padx=12, pady=(8, 2))
        self.long_var = tk.IntVar(value=cfg["long_break"] // 60)
        tk.Spinbox(self.dlg, from_=1, to=60, textvariable=self.long_var,
                   width=10, justify="center").pack()

        tk.Label(self.dlg, text="长休息间隔（番茄数）:").pack(padx=12, pady=(8, 2))
        self.int_var = tk.IntVar(value=cfg["long_break_interval"])
        tk.Spinbox(self.dlg, from_=1, to=10, textvariable=self.int_var,
                   width=10, justify="center").pack()

        btn_frame = ttk.Frame(self.dlg)
        btn_frame.pack(pady=(14, 0))
        ttk.Button(btn_frame, text="保存", command=self._save).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="取消", command=self.dlg.destroy).pack(side="left", padx=6)

    def _save(self):
        self.app.apply_config({
            "work_duration": self.work_var.get() * 60,
            "short_break": self.short_var.get() * 60,
            "long_break": self.long_var.get() * 60,
            "long_break_interval": self.int_var.get(),
        })
        self.app.save_config()
        self.dlg.destroy()


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    root = tk.Tk()
    PomodoroTimer(root)
    root.mainloop()
