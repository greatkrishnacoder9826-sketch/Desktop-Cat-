"""Desktop Cat Pet — Transparent Windows overlay cat that chases your cursor and climbs windows."""

from __future__ import annotations

from pathlib import Path
import time
import tkinter as tk
from PIL import Image, ImageOps, ImageTk
import win32con
import win32gui

from cat_engine import CatBrain, CatState, PlantProp
from generate_sprites import generate_all
from win32_tracker import (
    enable_dpi_awareness,
    get_cursor_pos,
    get_visible_windows,
    get_work_area_for_point,
)

TRANSPARENT_KEY = "#010203"
SPRITE_SIZE = 96
ASSET_DIR = Path(__file__).parent / "assets"


def _get_toplevel_hwnd(widget: tk.Misc) -> int:
    """Return the outer Win32 top-level HWND for a Tk/Toplevel window."""
    frame = widget.wm_frame()
    if frame and frame != "0x0":
        return int(frame, 16)
    hwnd = widget.winfo_id()
    parent = win32gui.GetParent(hwnd)
    return parent or hwnd


def _make_non_intrusive_overlay(hwnd: int) -> None:
    """Hide window from Alt+Tab / Taskbar and avoid stealing focus."""
    ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
    ex_style |= win32con.WS_EX_TOOLWINDOW | win32con.WS_EX_NOACTIVATE
    ex_style &= ~win32con.WS_EX_APPWINDOW
    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, ex_style)


class DesktopCatApp:
    """Tkinter transparent overlay host for the desktop cat and potted plant prop."""

    def __init__(self) -> None:
        enable_dpi_awareness()
        if not (ASSET_DIR / "cat_walk_0.png").exists():
            generate_all(ASSET_DIR)

        self.root = tk.Tk()
        self.root.title("Desktop Cat")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", TRANSPARENT_KEY)
        self.root.configure(bg=TRANSPARENT_KEY)

        self.canvas = tk.Canvas(
            self.root,
            width=SPRITE_SIZE,
            height=SPRITE_SIZE,
            bg=TRANSPARENT_KEY,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack()

        # Load sprite frames (right-facing and mirrored left-facing)
        self.frames_right: dict[str, list[ImageTk.PhotoImage]] = {}
        self.frames_left: dict[str, list[ImageTk.PhotoImage]] = {}
        self._load_sprites()

        self.sprite_item = self.canvas.create_image(
            SPRITE_SIZE // 2, SPRITE_SIZE // 2, image=self.frames_right["sit"][0]
        )
        self.heart_item: int | None = None
        self.heart_timer: float = 0.0

        # Place cat on the taskbar at start
        cx, cy = get_cursor_pos()
        work = get_work_area_for_point(cx, cy)
        start_x = (work[0] + work[2]) * 0.5
        start_y = float(work[3])
        self.brain = CatBrain(start_x=start_x, start_y=start_y)

        self.root.geometry(
            f"{SPRITE_SIZE}x{SPRITE_SIZE}+{int(start_x - SPRITE_SIZE // 2)}+{int(start_y - SPRITE_SIZE)}"
        )
        self.root.update_idletasks()
        self.cat_hwnd = _get_toplevel_hwnd(self.root)
        _make_non_intrusive_overlay(self.cat_hwnd)

        # Optional potted plant prop window
        self.plant: PlantProp | None = None
        self.plant_win: tk.Toplevel | None = None
        self.plant_hwnd: int | None = None
        self.plant_photo = ImageTk.PhotoImage(Image.open(ASSET_DIR / "prop_plant.png"))

        # Drag state
        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._last_drag_pos = (0, 0)
        self._drag_vel = (0.0, 0.0)

        # Context menu
        self.chase_var = tk.BooleanVar(value=True)
        self.climb_var = tk.BooleanVar(value=True)
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_checkbutton(
            label="Follow Mouse Pointer",
            variable=self.chase_var,
            command=self._toggle_chase,
        )
        self.menu.add_checkbutton(
            label="Jump & Climb Windows",
            variable=self.climb_var,
            command=self._toggle_climb,
        )
        self.menu.add_separator()
        self.menu.add_command(label="Spawn Potted Plant", command=self.spawn_plant)
        self.menu.add_command(label="Pet / Groom", command=self._trigger_groom)
        self.menu.add_command(label="Sleep", command=self._trigger_sleep)
        self.menu.add_separator()
        self.menu.add_command(label="Quit Cat", command=self.quit)

        # Bind cat mouse interactions
        self.canvas.bind("<ButtonPress-1>", self._on_cat_press)
        self.canvas.bind("<B1-Motion>", self._on_cat_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_cat_release)
        self.canvas.bind("<Double-Button-1>", self._on_cat_pet)
        self.canvas.bind("<ButtonRelease-3>", self._show_menu)

        # Cached windows list (refreshed every ~120ms to keep CPU ultra-low)
        self._cached_windows = []
        self._last_win_scan = 0.0
        self._last_tick = time.perf_counter()

        # Spawn a potted plant after 1.5s if a window is open (just like the video!)
        self.root.after(1500, self.spawn_plant)
        self.root.after(16, self._tick)

    def _load_sprites(self) -> None:
        state_counts = {
            "walk": 4,
            "run": 4,
            "sit": 4,
            "groom": 4,
            "jump": 2,
            "fall": 2,
            "climb": 4,
            "sleep": 2,
        }
        for state, count in state_counts.items():
            r_list: list[ImageTk.PhotoImage] = []
            l_list: list[ImageTk.PhotoImage] = []
            for idx in range(count):
                img = Image.open(ASSET_DIR / f"cat_{state}_{idx}.png").convert("RGBA")
                r_list.append(ImageTk.PhotoImage(img))
                l_list.append(ImageTk.PhotoImage(ImageOps.mirror(img)))
            self.frames_right[state] = r_list
            self.frames_left[state] = l_list

    def _toggle_chase(self) -> None:
        self.brain.chase_cursor = bool(self.chase_var.get())

    def _toggle_climb(self) -> None:
        self.brain.climb_windows = bool(self.climb_var.get())

    def _trigger_groom(self) -> None:
        self.brain.set_state(CatState.GROOM)

    def _trigger_sleep(self) -> None:
        self.brain.set_state(CatState.SLEEP)

    def _show_menu(self, event: tk.Event) -> None:
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def _on_cat_press(self, event: tk.Event) -> None:
        self._drag_offset_x = event.x_root - int(self.brain.x)
        self._drag_offset_y = event.y_root - int(self.brain.y)
        self._last_drag_pos = (event.x_root, event.y_root)
        self._drag_vel = (0.0, 0.0)
        self.brain.start_drag()

    def _on_cat_drag(self, event: tk.Event) -> None:
        vx = (event.x_root - self._last_drag_pos[0]) * 30.0
        vy = (event.y_root - self._last_drag_pos[1]) * 30.0
        self._drag_vel = (vx, vy)
        self._last_drag_pos = (event.x_root, event.y_root)
        self.brain.x = float(event.x_root - self._drag_offset_x)
        self.brain.y = float(event.y_root - self._drag_offset_y)

    def _on_cat_release(self, _: tk.Event) -> None:
        self.brain.end_drag(self._drag_vel[0], self._drag_vel[1])

    def _on_cat_pet(self, _: tk.Event) -> None:
        self.brain.set_state(CatState.GROOM)
        self.heart_timer = 1.4
        if self.heart_item is None:
            self.heart_item = self.canvas.create_text(
                SPRITE_SIZE // 2,
                14,
                text="♥",
                fill="#FF4F81",
                font=("Segoe UI", 14, "bold"),
            )

    def spawn_plant(self) -> None:
        """Spawn or relocate the terracotta potted plant onto an open window or taskbar."""
        excludes = {self.cat_hwnd}
        if self.plant_hwnd is not None:
            excludes.add(self.plant_hwnd)
        wins = get_visible_windows(excludes)
        cx, cy = get_cursor_pos()
        work = get_work_area_for_point(cx, cy)

        # Pick a visible window top edge if available, otherwise drop near the cat
        target_x = self.brain.x + (75 if self.brain.x + 100 < work[2] else -75)
        target_y = float(work[3] - 120)
        for win in wins:
            if win.top > 70 and win.width > 180:
                target_x = float(win.right - 65)
                target_y = float(win.top)
                break

        self.plant = PlantProp(x=target_x, y=target_y)
        if self.plant_win is None:
            self.plant_win = tk.Toplevel(self.root)
            self.plant_win.overrideredirect(True)
            self.plant_win.attributes("-topmost", True)
            self.plant_win.attributes("-transparentcolor", TRANSPARENT_KEY)
            self.plant_win.configure(bg=TRANSPARENT_KEY)
            lbl = tk.Label(
                self.plant_win,
                image=self.plant_photo,
                bg=TRANSPARENT_KEY,
                bd=0,
            )
            lbl.pack()
            lbl.bind("<ButtonPress-1>", self._on_plant_press)
            lbl.bind("<B1-Motion>", self._on_plant_drag)
            lbl.bind("<ButtonRelease-1>", self._on_plant_release)
            self.plant_win.update_idletasks()
            self.plant_hwnd = _get_toplevel_hwnd(self.plant_win)
            _make_non_intrusive_overlay(self.plant_hwnd)

        self._render_plant()

    def _on_plant_press(self, event: tk.Event) -> None:
        if self.plant is not None:
            self.plant.dragged = True
            self.plant.vx = 0.0
            self.plant.vy = 0.0
            self._plant_drag_dx = event.x_root - int(self.plant.x)
            self._plant_drag_dy = event.y_root - int(self.plant.y)

    def _on_plant_drag(self, event: tk.Event) -> None:
        if self.plant is not None:
            self.plant.x = float(event.x_root - self._plant_drag_dx)
            self.plant.y = float(event.y_root - self._plant_drag_dy)

    def _on_plant_release(self, _: tk.Event) -> None:
        if self.plant is not None:
            self.plant.dragged = False

    def _render_plant(self) -> None:
        if self.plant is not None and self.plant_win is not None:
            px = int(self.plant.x - self.plant.width // 2)
            py = int(self.plant.y - self.plant.height)
            self.plant_win.geometry(f"{self.plant.width}x{self.plant.height}+{px}+{py}")

    def _tick(self) -> None:
        now = time.perf_counter()
        dt = now - self._last_tick
        self._last_tick = now

        if now - self._last_win_scan >= 0.12:
            excludes = {self.cat_hwnd}
            if self.plant_hwnd is not None:
                excludes.add(self.plant_hwnd)
            self._cached_windows = get_visible_windows(excludes)
            self._last_win_scan = now

        cursor = get_cursor_pos()
        work_area = get_work_area_for_point(int(self.brain.x), int(self.brain.y))

        if self.plant is not None:
            self.plant.update(dt, self._cached_windows, work_area)
            self._render_plant()

        self.brain.update(
            dt=dt,
            cursor_pos=cursor,
            windows=self._cached_windows,
            work_area=work_area,
            plant=self.plant,
        )

        # Render cat sprite & move overlay window
        state_key = self.brain.state.value
        bank = self.frames_right if self.brain.facing_right else self.frames_left
        frames = bank.get(state_key, bank["sit"])
        photo = frames[self.brain.anim_frame % len(frames)]
        self.canvas.itemconfigure(self.sprite_item, image=photo)

        if self.heart_item is not None:
            self.heart_timer -= dt
            if self.heart_timer <= 0:
                self.canvas.delete(self.heart_item)
                self.heart_item = None
            else:
                self.canvas.move(self.heart_item, 0, -18 * dt)

        win_x = int(self.brain.x - SPRITE_SIZE // 2)
        win_y = int(self.brain.y - SPRITE_SIZE)
        self.root.geometry(f"{SPRITE_SIZE}x{SPRITE_SIZE}+{win_x}+{win_y}")

        self.root.after(16, self._tick)

    def quit(self) -> None:
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    DesktopCatApp().run()
