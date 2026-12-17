# Desktop Cat Pet (Python)

A transparent, always-on-top Windows desktop cat inspired by viral Instagram desktop pets (like Purrsona / Shimeji).

## Features
- **Follows your mouse pointer**: Walks or runs toward your cursor, then sits and grooms/licks its paw when idle.
- **Jumps & climbs open windows**: Uses Windows DWM bounds (`win32_tracker.py`) so the cat lands on window title bars, walks across them, and climbs window side borders.
- **Interactive Potted Plant prop**: Spawns a terracotta potted plant on an open window that the cat can knock off onto your taskbar.
- **Drag, Toss & Pet**:
  - **Left-drag**: Pick up the cat (or plant) and toss/drop it anywhere.
  - **Double-click**: Pet the cat (`♥`).
  - **Right-click**: Toggle Follow Mouse / Window Climbing, spawn plant, sleep, or quit.

## How to Run
- Double-click `start_cat.bat` (runs silently without a console window), or run:
  ```powershell
  python main.py
  ```

## Project Files
- `main.py` — Transparent overlay UI, context menu, and 60 FPS loop
- `cat_engine.py` — Physics, gravity, window collision, AI state machine, and plant prop
- `win32_tracker.py` — DPI awareness, global cursor tracking, taskbar/work-area & open window detection
- `generate_sprites.py` — Pixel-art sprite generator (`assets/`)
- `test_cat.py` — Unit & smoke tests
