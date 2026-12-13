"""Generate print-resolution MOSS 550W display and industrial silkscreens."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets"
FONT_DIR = Path(r"C:\Windows\Fonts")
WHITE = (232, 242, 248, 255)
CYAN = (28, 232, 255, 255)
AMBER = (240, 165, 24, 255)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    names = ("consolab.ttf", "bahnschrift.ttf", "arialbd.ttf") if bold else (
        "consola.ttf", "bahnschrift.ttf", "arial.ttf")
    for name in names:
        path = FONT_DIR / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def centered(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str,
             face: ImageFont.FreeTypeFont | ImageFont.ImageFont, fill: tuple[int, ...]) -> None:
    draw.text(xy, text, font=face, fill=fill, anchor="mm")


def new_decal(size: tuple[int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def oled() -> None:
    w, h = 2048, 768
    im = Image.new("RGB", (w, h), (3, 11, 17))
    d = ImageDraw.Draw(im)
    for x in range(40, w, 64):
        d.line((x, 176, x, 586), fill=(12, 48, 58), width=1)
    for y in range(176, 587, 41):
        d.line((40, y, 2008, y), fill=(12, 48, 58), width=1)
    d.rectangle((22, 20, 2026, 746), outline=(25, 140, 158), width=3)
    d.text((58, 48), "UEG // 550W QUANTUM CORE", font=font(62, True), fill=CYAN)
    d.text((58, 126), "MOSS OS v5.50", font=font(31), fill=(126, 231, 244))
    d.text((1988, 64), "BEIJING // UEG-SC", font=font(38, True), fill=WHITE, anchor="ra")
    d.text((1988, 126), "QUANTUM TELEMETRY / LIVE", font=font(25), fill=(71, 175, 192), anchor="ra")
    points = []
    for x in range(48, 2001, 3):
        t = (x - 48) / 1953 * math.tau * 5
        envelope = 0.64 + 0.30 * math.sin(t * 0.19)
        y = 327 + math.sin(t) * 82 * envelope + math.sin(t * 2.73) * 19
        points.append((x, int(y)))
    d.line(points, fill=(10, 90, 105), width=10)
    d.line(points, fill=CYAN, width=3)
    d.text((54, 189), "COHERENCE / PHASE-LOCKED", font=font(22), fill=(88, 179, 194))
    base = 568
    for i in range(19):
        x = 66 + i * 102
        level = 42 + int(100 * abs(math.sin(i * 0.53 + 0.4)) + 25 * math.cos(i * 1.17))
        d.rectangle((x, base - level, x + 54, base), fill=(13, 88 + i * 3, 107 + i * 4))
        d.rectangle((x, base - level, x + 54, base - level + 5), fill=CYAN)
        d.text((x + 27, 590), f"{i + 1:02}", font=font(16), fill=(66, 145, 158), anchor="ma")
    d.line((54, 635, 1994, 635), fill=(24, 117, 135), width=2)
    d.text((62, 672), "TEMP 36.4 C   SYNC 99.98%   QUBITS 8192", font=font(42, True), fill=WHITE)
    d.text((1986, 687), "UEG-SC // NOMINAL", font=font(25), fill=AMBER, anchor="ra")
    scan = Image.new("RGB", (w, h))
    sd = ImageDraw.Draw(scan)
    for y in range(1, h, 4):
        sd.line((0, y, w, y), fill=(4, 8, 11), width=1)
    im = Image.blend(im, scan, 0.12)
    im.save(OUT / "oled_hud.png", dpi=(300, 300))


def front_top() -> None:
    im, d = new_decal((2048, 112))
    d.text((20, 17), "UEG // UNITED EARTH GOVERNMENT", font=font(47, True), fill=WHITE)
    d.text((2028, 20), "MODEL 550W // SN-2075-CN-04", font=font(38, True), fill=WHITE, anchor="ra")
    d.line((20, 89, 2028, 89), fill=(210, 225, 235, 230), width=2)
    for x in range(20, 2029, 48):
        height = 15 if (x - 20) % 240 == 0 else 8
        d.line((x, 89, x, 89 + height), fill=(210, 225, 235, 220), width=2)
    im.save(OUT / "decal_front_top.png", dpi=(300, 300))


def front_mid() -> None:
    im, d = new_decal((2048, 96))
    d.text((20, 20), "OPTICAL TURRET // CLASS-4 SENSOR", font=font(43, True), fill=WHITE)
    d.text((2028, 24), "THERMAL INTAKE — DO NOT OBSTRUCT", font=font(37, True), fill=AMBER, anchor="ra")
    im.save(OUT / "decal_front_mid.png", dpi=(300, 300))


def front_ctrl() -> None:
    im, d = new_decal((2048, 96))
    d.rounded_rectangle((0, 2, 2047, 93), radius=8, fill=(10, 14, 20, 225))
    for label, cad_x in (("GAIN", 16), ("FREQ", 30), ("SYS", 42.5), ("BUS", 51.5), ("ARM", 60.5)):
        u = (cad_x - 8.0) / 56.0
        centered(d, (u * 2048, 49), label, font(60, True), WHITE)
    im.save(OUT / "decal_front_ctrl.png", dpi=(300, 300))


def rear_top() -> None:
    im, d = new_decal((2048, 120))
    # Rear-plane local +X points toward CAD -X; width = 132 mm centered at X=0.
    fan_u = 0.5 - (-32.0 / 132.0)
    core_u = 0.5 - (37.0 / 132.0)
    centered(d, (fan_u * 2048, 54), "CAUTION: HIGH-RPM EXHAUST", font(46, True), AMBER)
    centered(d, (core_u * 2048, 54), "QUANTUM CORE BAY // 550W-CELL", font(42, True), WHITE)
    d.line((24, 96, 2024, 96), fill=(210, 225, 235, 210), width=2)
    im.save(OUT / "decal_rear_top.png", dpi=(300, 300))


def rear_io() -> None:
    im, d = new_decal((2048, 96))
    # Dark anodized silkscreen legend strip for razor contrast on brushed titanium I/O faceplate
    d.rounded_rectangle((16, 4, 2032, 92), radius=8, fill=(11, 15, 21, 225))
    for label, cad_x in (("GX16-PWR", -44), ("GX16-DAT", -22), ("Q-BUS 1", 4),
                         ("Q-BUS 2", 22), ("GND", 46)):
        u = 0.5 - cad_x / 120.0
        centered(d, (u * 2048, 49), label, font(54, True), WHITE)
    im.save(OUT / "decal_rear_io.png", dpi=(300, 300))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for build in (oled, front_top, front_mid, front_ctrl, rear_top, rear_io):
        build()
    for path in sorted(OUT.glob("*.png")):
        with Image.open(path) as im:
            print(f"{path.name}: {im.size[0]}x{im.size[1]} {im.mode} {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
