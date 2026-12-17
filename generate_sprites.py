"""Generates cute, high-detail chibi ginger tabby cat sprites and potted plant prop."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

# Warm, soft kawaii ginger-tabby palette
OUTLINE = (62, 34, 22, 255)       # Warm dark espresso outline (softer than black)
ORANGE = (249, 152, 56, 255)      # Warm sunny ginger
ORANGE_HI = (255, 189, 102, 255)  # Soft apricot highlight
STRIPE = (212, 100, 28, 255)      # Tabby stripe
STRIPE_DK = (176, 74, 18, 255)    # Deeper stripe accent
CREAM = (255, 249, 240, 255)      # Fluffy cream white
CREAM_SH = (239, 224, 206, 255)   # Soft cream shadow
PINK = (255, 158, 181, 255)       # Cute inner ear & nose
BLUSH = (255, 175, 175, 255)      # Rosy cheek blush
EYE_GREEN = (98, 194, 112, 255)   # Bright emerald eye rim
EYE_DARK = (32, 22, 20, 255)      # Big glossy pupil
WHITE = (255, 255, 255, 255)      # Sparkle catchlights
WHISKER = (138, 86, 56, 255)      # Soft whisker tone

# Plant palette
POT = (214, 112, 58, 255)
POT_SH = (170, 80, 36, 255)
POT_HI = (236, 146, 90, 255)
LEAF = (86, 186, 92, 255)
LEAF_DK = (52, 138, 62, 255)
LEAF_HI = (134, 220, 120, 255)
SOIL = (104, 72, 58, 255)


def _add_pixel_outline(base: Image.Image, outline_color: tuple[int, int, int, int] = OUTLINE) -> Image.Image:
    """Add a clean 1px crisp pixel-art outline around opaque pixels."""
    w, h = base.size
    out = base.copy()
    src = base.load()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 0:
                        dst[x, y] = outline_color
                        break
    return out


def _draw_tail(
    d: ImageDraw.ImageDraw,
    pts: list[tuple[int, int]],
    thickness: int = 4,
) -> None:
    """Draw a plush, rounded striped tail with a cream tip."""
    n = len(pts)
    for i in range(n - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if i >= n - 2:
            col = CREAM
        elif i % 2 == 1:
            col = STRIPE
        else:
            col = ORANGE
        d.line([x0, y0, x1, y1], fill=col, width=thickness)
        r = thickness // 2
        d.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=col)
        d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=col)


def _draw_kawaii_head(
    img: Image.Image,
    d: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    eye_mode: str = "open",   # "open", "blink", "happy", "wide"
    look_dx: int = 0,
    look_dy: int = 0,
    blush: bool = True,
    head_tilt: int = 0,
) -> None:
    """Draw a super cute rounded chibi cat head centered around (cx, cy)."""
    # Fluffy triangular ears
    ear_l = [(cx - 9, cy - 5), (cx - 10, cy - 13), (cx - 3, cy - 8)]
    ear_r = [(cx + 9, cy - 5), (cx + 10, cy - 13), (cx + 3, cy - 8)]
    d.polygon(ear_l, fill=ORANGE)
    d.polygon(ear_r, fill=ORANGE)
    # Ear tips darker ginger
    d.point((cx - 10, cy - 13), fill=STRIPE)
    d.point((cx - 9, cy - 12), fill=STRIPE)
    d.point((cx + 10, cy - 13), fill=STRIPE)
    d.point((cx + 9, cy - 12), fill=STRIPE)
    # Pink inner ears
    d.polygon([(cx - 8, cy - 6), (cx - 9, cy - 11), (cx - 4, cy - 8)], fill=PINK)
    d.polygon([(cx + 8, cy - 6), (cx + 9, cy - 11), (cx + 4, cy - 8)], fill=PINK)

    # Rounded chubby face (19x15)
    d.ellipse([cx - 10, cy - 8, cx + 10, cy + 7], fill=ORANGE)
    # Fluffy cheek tufts
    d.ellipse([cx - 11, cy - 2, cx - 7, cy + 5], fill=ORANGE)
    d.ellipse([cx + 7, cy - 2, cx + 11, cy + 5], fill=ORANGE)
    # Soft apricot highlight on crown
    d.arc([cx - 7, cy - 7, cx + 7, cy], start=200, end=340, fill=ORANGE_HI, width=2)

    # Tabby "M" forehead markings
    d.line([cx, cy - 7, cx, cy - 4], fill=STRIPE, width=1)
    d.line([cx - 2, cy - 7, cx - 2, cy - 5], fill=STRIPE, width=1)
    d.line([cx + 2, cy - 7, cx + 2, cy - 5], fill=STRIPE, width=1)
    # Cheek tabby stripes
    d.line([cx - 10, cy + 1, cx - 8, cy + 1], fill=STRIPE, width=1)
    d.line([cx - 10, cy + 3, cx - 8, cy + 3], fill=STRIPE, width=1)
    d.line([cx + 8, cy + 1, cx + 10, cy + 1], fill=STRIPE, width=1)
    d.line([cx + 8, cy + 3, cx + 10, cy + 3], fill=STRIPE, width=1)

    # Fluffy cream muzzle & lower cheeks
    d.ellipse([cx - 6, cy + 1, cx + 6, cy + 7], fill=CREAM)
    d.ellipse([cx - 8, cy + 2, cx - 2, cy + 6], fill=CREAM)
    d.ellipse([cx + 2, cy + 2, cx + 8, cy + 6], fill=CREAM)

    # Rosy blush
    if blush:
        d.line([cx - 8, cy + 2, cx - 6, cy + 2], fill=BLUSH, width=1)
        d.line([cx + 6, cy + 2, cx + 8, cy + 2], fill=BLUSH, width=1)

    # Eyes
    lx = cx - 5 + look_dx
    rx = cx + 5 + look_dx
    ey = cy - 1 + look_dy + head_tilt
    if eye_mode == "blink":
        d.line([lx - 2, ey + 1, lx + 1, ey + 1], fill=EYE_DARK, width=1)
        d.line([rx - 1, ey + 1, rx + 2, ey + 1], fill=EYE_DARK, width=1)
    elif eye_mode == "happy":
        # Cute ^ ^ happy arcs
        d.arc([lx - 2, ey - 1, lx + 2, ey + 3], start=190, end=350, fill=EYE_DARK, width=1)
        d.arc([rx - 2, ey - 1, rx + 2, ey + 3], start=190, end=350, fill=EYE_DARK, width=1)
    else:
        # Big glossy kawaii eyes (4x4) with emerald rim + double white sparkle
        for ex in (lx, rx):
            d.ellipse([ex - 2, ey - 2, ex + 2, ey + 2], fill=EYE_GREEN)
            d.ellipse([ex - 1, ey - 2, ex + 2, ey + 2], fill=EYE_DARK)
            img.putpixel((ex - 1, ey - 1), WHITE)  # Top-left bright catchlight
            if eye_mode == "wide":
                img.putpixel((ex + 1, ey + 1), WHITE)  # Bottom-right mini sparkle
            else:
                img.putpixel((ex + 1, ey + 1), CREAM_SH)

    # Cute tiny pink nose
    ny = cy + 2 + head_tilt
    d.line([cx - 1, ny, cx + 1, ny], fill=PINK, width=1)
    img.putpixel((cx, ny + 1), PINK)

    # Cute ":3" kitty mouth
    img.putpixel((cx - 2, ny + 2), STRIPE_DK)
    img.putpixel((cx - 1, ny + 3), STRIPE_DK)
    img.putpixel((cx, ny + 2), STRIPE_DK)
    img.putpixel((cx + 1, ny + 3), STRIPE_DK)
    img.putpixel((cx + 2, ny + 2), STRIPE_DK)

    # Tiny delicate whiskers
    d.line([cx - 12, cy + 1, cx - 10, cy + 1], fill=WHISKER, width=1)
    d.line([cx - 12, cy + 3, cx - 10, cy + 3], fill=WHISKER, width=1)
    d.line([cx + 10, cy + 1, cx + 12, cy + 1], fill=WHISKER, width=1)
    d.line([cx + 10, cy + 3, cx + 12, cy + 3], fill=WHISKER, width=1)


def _draw_paw(d: ImageDraw.ImageDraw, x: int, y: int, w: int = 3, h: int = 4) -> None:
    """Draw a cute white-socked paw."""
    d.rectangle([x, y, x + w - 1, y + h - 2], fill=ORANGE)
    d.ellipse([x - 1, y + h - 2, x + w, y + h], fill=CREAM)


def draw_pixel_cat_frame(
    pose: str,
    frame_idx: int,
    scale: int = 2,
    canvas_size: int = 96,
) -> Image.Image:
    """Draw a cute 48x48 chibi pixel-art ginger cat frame and scale cleanly."""
    w, h = 48, 48
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if pose in ("walk", "run"):
        bob = -1 if frame_idx % 2 == 1 else 0
        # Swooshing plush tail
        sway = [0, 2, 1, -1][frame_idx % 4]
        _draw_tail(
            d,
            [(14, 34 + bob), (10, 31 + bob), (8, 25 + bob), (9 + sway, 19 + bob), (12 + sway, 15 + bob)],
            thickness=4,
        )
        # Plump little body facing right
        bx, by = 13, 30 + bob
        d.ellipse([bx, by, bx + 20, by + 11], fill=ORANGE)
        d.arc([bx + 3, by + 1, bx + 17, by + 6], start=190, end=350, fill=ORANGE_HI, width=2)
        # Tabby back stripes
        d.line([bx + 5, by + 1, bx + 6, by + 4], fill=STRIPE, width=2)
        d.line([bx + 10, by + 1, bx + 11, by + 4], fill=STRIPE, width=2)
        # Fluffy cream belly & chest
        d.ellipse([bx + 4, by + 7, bx + 18, by + 11], fill=CREAM)
        d.ellipse([bx + 15, by + 2, bx + 21, by + 9], fill=CREAM)

        # Animated 4 paws
        if pose == "walk":
            leg_dx = [(0, 2, 2, 0), (1, 1, 1, 1), (2, 0, 0, 2), (1, 1, 1, 1)][frame_idx % 4]
        else:
            leg_dx = [(-2, -1, 3, 2), (1, 0, 0, 1), (3, 2, -2, -1), (0, 1, 1, 0)][frame_idx % 4]

        _draw_paw(d, bx + 2 + leg_dx[0], by + 9, w=3, h=5)
        _draw_paw(d, bx + 6 + leg_dx[1], by + 9, w=3, h=5)
        _draw_paw(d, bx + 13 + leg_dx[2], by + 9, w=3, h=5)
        _draw_paw(d, bx + 17 + leg_dx[3], by + 9, w=3, h=5)

        _draw_kawaii_head(img, d, cx=31, cy=22 + bob, eye_mode="open", look_dx=1)

    elif pose == "sit":
        # Curled plush tail around side
        sway = [0, 1, 2, 1][frame_idx % 4]
        _draw_tail(
            d,
            [(18, 41), (13, 41 - sway // 2), (9, 38 - sway), (10, 34 - sway)],
            thickness=4,
        )
        # Plump pear-shaped sitting body
        d.ellipse([16, 27, 32, 44], fill=ORANGE)
        d.line([18, 32, 20, 33], fill=STRIPE, width=2)
        d.line([18, 36, 20, 37], fill=STRIPE, width=2)
        # Fluffy cream chest bib
        d.ellipse([21, 28, 31, 42], fill=CREAM)
        # Cute front paws sitting neatly together
        d.ellipse([20, 41, 25, 45], fill=CREAM)
        d.ellipse([26, 41, 31, 45], fill=CREAM)
        d.line([25, 42, 25, 44], fill=CREAM_SH, width=1)

        blink_mode = "blink" if frame_idx % 4 == 3 else "wide"
        _draw_kawaii_head(img, d, cx=25, cy=20, eye_mode=blink_mode)

    elif pose == "groom":
        # Cozy belly loaf + licking cute raised paw (0:10-0:13 in video)
        sway = [0, 2, 3, 1][frame_idx % 4]
        _draw_tail(
            d,
            [(14, 41), (9, 39 - sway), (6, 35 - sway)],
            thickness=4,
        )
        # Loaf body
        d.ellipse([13, 31, 35, 45], fill=ORANGE)
        d.line([18, 32, 19, 35], fill=STRIPE, width=2)
        d.line([23, 32, 24, 35], fill=STRIPE, width=2)
        # Cream tummy & tucked paw
        d.ellipse([22, 39, 34, 45], fill=CREAM)

        paw_up = frame_idx % 2 == 1
        if paw_up:
            # Cute paw lifted right up to the mouth!
            d.ellipse([30, 27, 35, 34], fill=CREAM)
            d.point((32, 29), fill=PINK)  # tiny toe bean!
            d.point((33, 29), fill=PINK)
            eye_mode = "happy"
            dy = 1
        else:
            d.ellipse([31, 39, 36, 44], fill=CREAM)
            eye_mode = "open"
            dy = 0

        _draw_kawaii_head(img, d, cx=28, cy=23 + dy, eye_mode=eye_mode, look_dy=1)

    elif pose == "jump":
        # Dynamic stretched leap!
        _draw_tail(d, [(13, 29), (8, 28), (4, 25)], thickness=4)
        d.ellipse([12, 24, 33, 34], fill=ORANGE)
        d.line([17, 25, 18, 28], fill=STRIPE, width=2)
        d.line([23, 25, 24, 28], fill=STRIPE, width=2)
        d.ellipse([17, 30, 31, 35], fill=CREAM)
        # Back legs kicked out
        d.ellipse([7, 30, 14, 35], fill=ORANGE)
        d.ellipse([5, 31, 9, 35], fill=CREAM)
        # Front paws reaching forward
        d.ellipse([31, 27, 38, 32], fill=CREAM)
        _draw_kawaii_head(img, d, cx=33, cy=18, eye_mode="wide", look_dx=1, look_dy=-1)

    elif pose == "fall":
        # Cute dangling/splayed kitty with wide surprised eyes!
        sway = -1 if frame_idx % 2 == 0 else 1
        _draw_tail(d, [(15, 31), (9, 28), (6 + sway, 22)], thickness=4)
        d.ellipse([15, 24, 33, 37], fill=ORANGE)
        d.line([19, 25, 20, 28], fill=STRIPE, width=2)
        d.line([27, 25, 28, 28], fill=STRIPE, width=2)
        d.ellipse([19, 28, 29, 38], fill=CREAM)
        # 4 splayed little paws
        d.ellipse([11, 34, 17, 39], fill=CREAM)
        d.ellipse([31, 34, 37, 39], fill=CREAM)
        d.ellipse([16, 37, 21, 42], fill=CREAM)
        d.ellipse([27, 37, 32, 42], fill=CREAM)
        _draw_kawaii_head(img, d, cx=24, cy=17, eye_mode="wide", look_dy=1)

    elif pose == "climb":
        # Cute kitty clinging onto a vertical window edge on the right!
        step = 2 if frame_idx % 2 == 0 else -2
        _draw_tail(d, [(19, 37), (14, 41), (11, 44)], thickness=4)
        # Vertical body
        d.ellipse([18, 23, 30, 39], fill=ORANGE)
        d.line([19, 29, 22, 29], fill=STRIPE, width=2)
        d.line([19, 34, 22, 34], fill=STRIPE, width=2)
        d.ellipse([24, 24, 30, 37], fill=CREAM)
        # Clinging paws grabbing the window edge
        d.ellipse([28, 22 + step, 34, 27 + step], fill=CREAM)
        d.ellipse([28, 33 - step, 34, 38 - step], fill=CREAM)
        d.ellipse([24, 38, 30, 44], fill=CREAM)
        _draw_kawaii_head(img, d, cx=24, cy=15, eye_mode="open", look_dx=1, look_dy=-1)

    elif pose == "sleep":
        # Cozy curled sleeping ball with happy closed eyes & floating Zzz
        _draw_tail(d, [(13, 39), (19, 43), (27, 43)], thickness=4)
        d.ellipse([12, 30, 36, 44], fill=ORANGE)
        d.line([17, 31, 18, 34], fill=STRIPE, width=2)
        d.line([22, 31, 23, 34], fill=STRIPE, width=2)
        d.ellipse([15, 39, 31, 44], fill=CREAM)
        _draw_kawaii_head(img, d, cx=29, cy=32, eye_mode="blink", blush=True)

        # Cute floating Z
        zx = 36 + (frame_idx % 2)
        zy = 18 - (frame_idx % 2) * 2
        d.line([zx, zy, zx + 4, zy], fill=STRIPE, width=1)
        d.line([zx + 4, zy, zx, zy + 4], fill=STRIPE, width=1)
        d.line([zx, zy + 4, zx + 4, zy + 4], fill=STRIPE, width=1)

    outlined = _add_pixel_outline(img)
    if scale > 1:
        outlined = outlined.resize((w * scale, h * scale), Image.Resampling.NEAREST)
    if outlined.size != (canvas_size, canvas_size):
        canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
        x = (canvas_size - outlined.width) // 2
        y = canvas_size - outlined.height
        canvas.paste(outlined, (x, y), outlined)
        return canvas
    return outlined


def draw_plant_prop(scale: int = 2) -> Image.Image:
    """Create a cute rounded terracotta potted plant prop."""
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Cute leafy succulent leaves
    d.ellipse([8, 2, 15, 11], fill=LEAF)
    d.ellipse([4, 5, 11, 12], fill=LEAF_DK)
    d.ellipse([12, 5, 19, 12], fill=LEAF)
    d.ellipse([10, 3, 13, 8], fill=LEAF_HI)
    d.ellipse([6, 6, 9, 10], fill=LEAF)
    # Soil
    d.rectangle([6, 11, 17, 13], fill=SOIL)
    # Terracotta pot rim & body
    d.rectangle([4, 12, 19, 14], fill=POT)
    d.line([5, 12, 18, 12], fill=POT_HI, width=1)
    d.polygon([(6, 15), (17, 15), (15, 22), (8, 22)], fill=POT)
    d.line([(15, 15), (14, 22)], fill=POT_SH, width=2)

    outlined = _add_pixel_outline(img)
    return outlined.resize((w * scale, h * scale), Image.Resampling.NEAREST)


def generate_all(output_dir: Path) -> dict[str, list[Path]]:
    """Generate all sprite PNGs into output_dir and return state -> file paths."""
    output_dir.mkdir(parents=True, exist_ok=True)
    animations = {
        "walk": 4,
        "run": 4,
        "sit": 4,
        "groom": 4,
        "jump": 2,
        "fall": 2,
        "climb": 4,
        "sleep": 2,
    }
    manifest: dict[str, list[Path]] = {}
    for state, count in animations.items():
        paths: list[Path] = []
        for idx in range(count):
            frame = draw_pixel_cat_frame(state, idx, scale=2, canvas_size=96)
            path = output_dir / f"cat_{state}_{idx}.png"
            frame.save(path)
            paths.append(path)
        manifest[state] = paths

    plant_path = output_dir / "prop_plant.png"
    draw_plant_prop(scale=2).save(plant_path)
    manifest["prop_plant"] = [plant_path]

    cols = 4
    rows = len(animations)
    sheet = Image.new("RGBA", (cols * 96, rows * 96), (35, 39, 46, 255))
    for r_idx, state in enumerate(animations.keys()):
        for c_idx, p in enumerate(manifest[state]):
            with Image.open(p) as f:
                sheet.paste(f, (c_idx * 96, r_idx * 96), f)
    sheet.save(output_dir / "_preview_sheet.png")
    return manifest


if __name__ == "__main__":
    out = Path(__file__).parent / "assets"
    generate_all(out)
    print(f"Generated cute sprites in {out}")
