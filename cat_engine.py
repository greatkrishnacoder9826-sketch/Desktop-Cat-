"""Physics, window collision, AI state machine, and interactive props for the desktop cat."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
import random

from win32_tracker import WindowRect


class CatState(str, Enum):
    SIT = "sit"
    WALK = "walk"
    RUN = "run"
    JUMP = "jump"
    FALL = "fall"
    CLIMB = "climb"
    GROOM = "groom"
    SLEEP = "sleep"
    DRAG = "fall"  # Reuses dangling fall pose while dragged


@dataclass
class PlantProp:
    """Interactive terracotta potted plant that sits on windows and can be knocked off."""

    x: float  # center x
    y: float  # bottom y
    vx: float = 0.0
    vy: float = 0.0
    width: int = 48
    height: int = 45
    on_ground: bool = False
    dragged: bool = False

    def update(
        self,
        dt: float,
        windows: list[WindowRect],
        work_area: tuple[int, int, int, int],
    ) -> None:
        if self.dragged:
            return

        left_bound, _, right_bound, floor_y = work_area
        gravity = 1400.0
        self.vy += gravity * dt
        prev_y = self.y
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= max(0.0, 1.0 - 4.5 * dt)

        # Keep inside horizontal screen bounds
        half_w = self.width * 0.5
        if self.x - half_w < left_bound:
            self.x = left_bound + half_w
            self.vx = abs(self.vx) * 0.4
        elif self.x + half_w > right_bound:
            self.x = right_bound - half_w
            self.vx = -abs(self.vx) * 0.4

        self.on_ground = False
        # Check landing on visible window top edges
        if self.vy >= 0:
            for win in windows:
                if win.top <= 40:
                    continue
                if win.left + 8 <= self.x <= win.right - 8:
                    if prev_y <= win.top + 8 <= self.y + 4 and not _point_occluded_above(
                        self.x, win.top, win, windows
                    ):
                        self.y = float(win.top)
                        if self.vy > 220:
                            self.vy = -self.vy * 0.25
                        else:
                            self.vy = 0.0
                            self.on_ground = True
                        break

        # Global taskbar floor
        if self.y >= floor_y:
            self.y = float(floor_y)
            if self.vy > 260:
                self.vy = -self.vy * 0.25
            else:
                self.vy = 0.0
                self.on_ground = True


def _point_occluded_above(
    x: float, y: float, target_win: WindowRect, windows: list[WindowRect]
) -> bool:
    """Return True if another window higher in Z-order covers (x, y)."""
    for other in windows:
        if other.z_order >= target_win.z_order:
            break
        if other.left <= x <= other.right and other.top <= y <= other.bottom:
            return True
    return False


class CatBrain:
    """Drives the desktop cat's movement, animations, window climbing, and cursor chasing."""

    def __init__(self, start_x: float, start_y: float) -> None:
        self.x: float = start_x
        self.y: float = start_y
        self.vx: float = 0.0
        self.vy: float = 0.0
        self.facing_right: bool = True

        self.state: CatState = CatState.SIT
        self.state_timer: float = 0.0
        self.anim_timer: float = 0.0
        self.anim_frame: int = 0

        self.chase_cursor: bool = True
        self.climb_windows: bool = True
        self.dragged: bool = False

        self.on_ground: bool = False
        self.surface_window: WindowRect | None = None
        self.climb_window: WindowRect | None = None
        self.climb_side: str = "right"  # "left" or "right"
        self.climb_target_y: float = start_y

        self._last_cursor: tuple[int, int] = (int(start_x), int(start_y))
        self._cursor_idle_time: float = 0.0
        self._jump_cooldown: float = 0.0
        self._wander_target_x: float | None = None

    def set_state(self, new_state: CatState) -> None:
        if self.state != new_state:
            self.state = new_state
            self.state_timer = 0.0
            self.anim_timer = 0.0
            self.anim_frame = 0

    def start_drag(self) -> None:
        self.dragged = True
        self.climb_window = None
        self.surface_window = None
        self.vx = 0.0
        self.vy = 0.0
        self.set_state(CatState.DRAG)

    def end_drag(self, throw_vx: float = 0.0, throw_vy: float = 0.0) -> None:
        self.dragged = False
        self.vx = max(-600.0, min(600.0, throw_vx))
        self.vy = max(-500.0, min(400.0, throw_vy))
        self.set_state(CatState.FALL)

    def update(
        self,
        dt: float,
        cursor_pos: tuple[int, int],
        windows: list[WindowRect],
        work_area: tuple[int, int, int, int],
        plant: PlantProp | None = None,
    ) -> None:
        dt = min(dt, 0.05)
        self.state_timer += dt
        self._jump_cooldown = max(0.0, self._jump_cooldown - dt)

        # Track cursor movement
        cx, cy = cursor_pos
        if math.hypot(cx - self._last_cursor[0], cy - self._last_cursor[1]) > 4.0:
            self._cursor_idle_time = 0.0
            self._last_cursor = (cx, cy)
        else:
            self._cursor_idle_time += dt

        if self.dragged:
            self._advance_animation(dt)
            return

        left_bound, top_bound, right_bound, floor_y = work_area

        # Keep climb_window reference fresh
        if self.climb_window is not None:
            refreshed = next((w for w in windows if w.hwnd == self.climb_window.hwnd), None)
            if refreshed is None:
                self.climb_window = None
                self.set_state(CatState.FALL)
            else:
                self.climb_window = refreshed

        if self.state == CatState.CLIMB and self.climb_window is not None:
            self._update_climb(dt, cursor_pos, floor_y)
        else:
            self._update_ground_or_air(
                dt, cursor_pos, windows, left_bound, top_bound, right_bound, floor_y
            )

        # Interact with potted plant if close
        if plant is not None and not plant.dragged:
            dist = math.hypot(self.x - plant.x, self.y - plant.y)
            if dist < 34 and abs(self.vx) > 25:
                push_dir = 1.0 if self.facing_right else -1.0
                plant.vx = push_dir * random.uniform(140.0, 230.0)
                plant.vy = -120.0

        self._advance_animation(dt)

    def _update_climb(
        self, dt: float, cursor_pos: tuple[int, int], floor_y: int
    ) -> None:
        win = self.climb_window
        assert win is not None
        # Anchor x flush against the window edge
        self.x = float(win.left if self.climb_side == "left" else win.right)
        self.facing_right = self.climb_side == "left"

        climb_speed = 135.0
        dy = self.climb_target_y - self.y
        if abs(dy) <= 6.0 or self.state_timer > 5.0:
            # Reached top ledge? Hop onto the window top!
            if abs(self.y - win.top) <= 18 and win.top > 40:
                self.y = float(win.top)
                self.x += 18.0 if self.climb_side == "left" else -18.0
                self.climb_window = None
                self.on_ground = True
                self.surface_window = win
                self.set_state(CatState.SIT)
            else:
                # Let go / jump toward cursor
                self.climb_window = None
                self.vy = -260.0
                self.vx = (160.0 if cursor_pos[0] > self.x else -160.0)
                self.facing_right = self.vx >= 0
                self.set_state(CatState.JUMP)
            return

        self.y += math.copysign(min(abs(dy), climb_speed * dt), dy)
        if self.y >= floor_y:
            self.y = float(floor_y)
            self.climb_window = None
            self.on_ground = True
            self.set_state(CatState.SIT)

    def _update_ground_or_air(
        self,
        dt: float,
        cursor_pos: tuple[int, int],
        windows: list[WindowRect],
        left_bound: int,
        top_bound: int,
        right_bound: int,
        floor_y: int,
    ) -> None:
        cx, cy = cursor_pos
        gravity = 1350.0

        # If standing on a window, verify it still exists & we haven't walked off its edge
        if self.on_ground and self.surface_window is not None:
            w = next((win for win in windows if win.hwnd == self.surface_window.hwnd), None)
            if (
                w is None
                or not (w.left + 6 <= self.x <= w.right - 6)
                or _point_occluded_above(self.x, w.top, w, windows)
            ):
                self.on_ground = False
                self.surface_window = None
                self.set_state(CatState.FALL)
            else:
                self.surface_window = w
                self.y = float(w.top)

        # AI decisions when grounded
        if self.on_ground:
            self._decide_grounded_behavior(dt, cx, cy, windows, left_bound, right_bound)
        else:
            # Apply gravity in mid-air
            self.vy += gravity * dt
            if self.vy > 80 and self.state != CatState.FALL:
                self.set_state(CatState.FALL)

        prev_y = self.y
        self.x += self.vx * dt
        self.y += self.vy * dt

        # Clamp horizontally inside work area
        margin = 28
        if self.x < left_bound + margin:
            self.x = float(left_bound + margin)
            self.vx = 0.0
        elif self.x > right_bound - margin:
            self.x = float(right_bound - margin)
            self.vx = 0.0

        # Clamp ceiling
        if self.y < top_bound + 64:
            self.y = float(top_bound + 64)
            self.vy = max(0.0, self.vy)

        # Edge-grab check while falling/jumping near a window side border
        if not self.on_ground and self.climb_windows and self.vy > -120:
            for win in windows:
                if win.top + 16 <= self.y <= win.bottom - 12:
                    if abs(self.x - win.left) <= 14 and not _point_occluded_above(
                        win.left + 4, self.y, win, windows
                    ):
                        self._attach_climb(win, "left", cy)
                        return
                    if abs(self.x - win.right) <= 14 and not _point_occluded_above(
                        win.right - 4, self.y, win, windows
                    ):
                        self._attach_climb(win, "right", cy)
                        return

        # Landing on visible window top edges
        landed = False
        if self.vy >= 0:
            for win in windows:
                if win.top <= 48:
                    continue
                if win.left + 10 <= self.x <= win.right - 10:
                    if prev_y <= win.top + 10 <= self.y + 4 and not _point_occluded_above(
                        self.x, win.top, win, windows
                    ):
                        self.y = float(win.top)
                        self.vy = 0.0
                        self.vx = 0.0
                        self.on_ground = True
                        self.surface_window = win
                        landed = True
                        if self.state in (CatState.JUMP, CatState.FALL):
                            self.set_state(CatState.SIT)
                        break

        # Landing on global taskbar floor
        if not landed and self.y >= floor_y:
            self.y = float(floor_y)
            self.vy = 0.0
            self.on_ground = True
            self.surface_window = None
            if self.state in (CatState.JUMP, CatState.FALL):
                self.vx = 0.0
                self.set_state(CatState.SIT)

    def _attach_climb(self, win: WindowRect, side: str, cursor_y: int) -> None:
        self.climb_window = win
        self.climb_side = side
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.surface_window = None
        # Either climb to top edge of window or toward cursor y
        if cursor_y < win.top + 30 or random.random() < 0.65:
            self.climb_target_y = float(win.top)
        else:
            self.climb_target_y = float(max(win.top, min(win.bottom - 20, cursor_y)))
        self.set_state(CatState.CLIMB)

    def _decide_grounded_behavior(
        self,
        dt: float,
        cx: int,
        cy: int,
        windows: list[WindowRect],
        left_bound: int,
        right_bound: int,
    ) -> None:
        dx = cx - self.x
        dy = cy - self.y

        # Should we chase the mouse pointer?
        active_chase = self.chase_cursor and (
            abs(dx) > 52 or (self._cursor_idle_time < 0.35 and abs(dx) > 36)
        )

        # Jump up if cursor is significantly higher than the cat (e.g., onto a window)
        if (
            self.chase_cursor
            and self._jump_cooldown <= 0.0
            and dy < -75
            and abs(dx) < 260
            and self._cursor_idle_time < 1.2
        ):
            self._trigger_jump_toward(cx, cy)
            return

        if active_chase:
            self.facing_right = dx >= 0
            if abs(dx) > 220:
                speed = 270.0
                self.set_state(CatState.RUN)
            else:
                speed = 155.0
                self.set_state(CatState.WALK)
            self.vx = speed if self.facing_right else -speed

            # Opportunistic climb if walking right into a window side edge when cursor is above
            if self.climb_windows and dy < -50:
                for win in windows:
                    if win.top + 20 <= self.y <= win.bottom:
                        if abs(self.x - win.left) < 16 and self.facing_right:
                            self._attach_climb(win, "left", cy)
                            return
                        if abs(self.x - win.right) < 16 and not self.facing_right:
                            self._attach_climb(win, "right", cy)
                            return
            return

        # Cursor is close or idle: decelerate and perform cute idle/groom/sleep/wander cycle
        self.vx = 0.0
        if self.state in (CatState.WALK, CatState.RUN):
            if self._wander_target_x is not None:
                wdx = self._wander_target_x - self.x
                if abs(wdx) > 14:
                    self.facing_right = wdx >= 0
                    self.vx = 110.0 if self.facing_right else -110.0
                    return
                self._wander_target_x = None
            self.facing_right = dx >= 0
            self.set_state(CatState.SIT)
            return

        # State transitions while resting
        if self.state == CatState.SIT:
            if self.state_timer > 2.2:
                self.set_state(CatState.GROOM)
        elif self.state == CatState.GROOM:
            if self.state_timer > 4.5:
                if self._cursor_idle_time > 8.0 and random.random() < 0.55:
                    self.set_state(CatState.SLEEP)
                elif not self.chase_cursor or self._cursor_idle_time > 4.0:
                    # Occasional playful wander or jump onto nearby window
                    if self.climb_windows and windows and random.random() < 0.35:
                        target_win = random.choice(windows[:4])
                        if target_win.top > 60:
                            self._trigger_jump_toward(
                                (target_win.left + target_win.right) * 0.5, target_win.top
                            )
                            return
                    self._wander_target_x = random.uniform(
                        left_bound + 80, max(left_bound + 120, right_bound - 80)
                    )
                    self.facing_right = self._wander_target_x >= self.x
                    self.set_state(CatState.WALK)
                else:
                    self.set_state(CatState.SIT)
        elif self.state == CatState.SLEEP:
            if self.chase_cursor and self._cursor_idle_time < 0.25 and abs(dx) > 55:
                self.set_state(CatState.SIT)

    def _trigger_jump_toward(self, target_x: float, target_y: float) -> None:
        dx = target_x - self.x
        self.facing_right = dx >= 0
        self.on_ground = False
        self.surface_window = None
        # Compute jump impulse
        height_needed = max(90.0, min(380.0, (self.y - target_y) + 60.0))
        self.vy = -math.sqrt(2.0 * 1350.0 * height_needed)
        self.vx = max(-280.0, min(280.0, dx * 1.4))
        self._jump_cooldown = 1.2
        self.set_state(CatState.JUMP)

    def _advance_animation(self, dt: float) -> None:
        fps_map = {
            CatState.WALK: 8.0,
            CatState.RUN: 12.0,
            CatState.SIT: 2.0,
            CatState.GROOM: 4.0,
            CatState.JUMP: 6.0,
            CatState.FALL: 8.0,
            CatState.CLIMB: 7.0,
            CatState.SLEEP: 1.5,
        }
        fps = fps_map.get(self.state, 6.0)
        self.anim_timer += dt
        step = 1.0 / fps
        if self.anim_timer >= step:
            self.anim_timer -= step
            self.anim_frame += 1
