"""End-to-end browser tests for the 550W Studio at http://127.0.0.1:3246/.

Covers both render modes (realtime raster + path tracing), every existing control,
the Cycles gallery, PNG export, and (with --final) the single-page consolidation.

Run:  python checks/studio_e2e.py [--final]
Exit 0 only if every check passes. Artifacts: tmp/e2e/*.png + summary.json
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:3246/"
RTX = "--rtx" in sys.argv  # run on the RTX 5080 instead of the default (Intel iGPU) adapter
OUT = Path(__file__).resolve().parents[1] / "tmp" / ("e2e_rtx" if RTX else "e2e")
VIEWS = ["hero", "moss_macro", "controls", "rear", "top"]
MOODS = ["studio_hero", "ueg_lab", "mars_dust", "clean_lightbox"]
RESULTS: list[dict] = []


def record(name: str, ok: object, detail: str = "") -> None:
    RESULTS.append({"check": name, "ok": bool(ok), "detail": detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def pixel_stats(png: bytes) -> dict:
    im = np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(np.int16)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    return {
        "mean": round(float(im.mean()), 2),
        "std": round(float(im.std()), 2),
        "red": int(((r > 150) & (g < 90) & (b < 90)).sum()),
        "cyan": int(((g > 140) & (b > 150) & (r < 120)).sum()),
        "red_halo": int(((r > 40) & (r < 150) & (g < 70) & (b < 70) & (r - g > 25)).sum()),
        # Bloom spreads light from the emissives into dark areas; a summed luminance over dark pixels
        # is insensitive to accumulation noise (measured drift ~1%) unlike thresholded counts.
        "dark_lum": round(float(im.mean(axis=2)[im.mean(axis=2) < 80].sum()), 1),
    }


def not_blank(st: dict) -> bool:
    return st["mean"] > 4 and st["std"] > 10


# Path tracing renders internally at a reduced, upscaled resolution (measured 6.7 spp/s on the
# headless Intel iGPU at 480x300), so its saturated-pixel counts are legitimately lower.
GLOW = {"realtime": (150, 60), "pathtrace": (100, 20)}

# Steady state of the adaptive resolution: at least 24 samples accumulated and the GPU time of one tile
# inside the 2-30 ms band, unless the scale has reached a bound (100%, or the 15% minimum it never left).
SETTLED = (
    "(() => { const d = window.__getDiagnostics(); return d.ptSettled === true && d.sppIssued >= 24 "
    "&& d.ptTileMs >= 0.2 && d.ptTileMs <= 30 && (d.renderScale === 1 || d.renderScale === 0.15 || d.ptTileMs >= 2); })()"
)


def shows_glow(st: dict, mode: str) -> bool:
    """Hero-side views must show the crimson MOSS eye and the cyan OLED."""
    min_red, min_cyan = GLOW[mode]
    return not_blank(st) and st["red"] > min_red and st["cyan"] > min_cyan


def shot(page, name: str) -> dict:
    png = page.screenshot()
    (OUT / f"{name}.png").write_bytes(png)
    return pixel_stats(png)


def red_centroid(png: bytes):
    """Screen position of the crimson MOSS eye (None when it is not visible)."""
    im = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
    ys, xs = np.nonzero((im[..., 0] > 150) & (im[..., 1] < 90) & (im[..., 2] < 90))
    return (float(xs.mean()), float(ys.mean())) if xs.size else None


def wait_for(page, expression: str, timeout: int) -> bool:
    try:
        page.wait_for_function(expression, timeout=timeout)
        return True
    except PlaywrightTimeoutError:
        return False


def diag(page) -> dict:
    return page.evaluate("window.__getDiagnostics()")


def run(final: bool) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    failed: list[str] = []
    with sync_playwright() as p:
        if RTX:
            browser = p.chromium.launch(channel="chromium", headless=True, args=["--use-angle=d3d11", "--force_high_performance_gpu", "--ignore-gpu-blocklist"])
        else:
            browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--use-angle=d3d11", "--enable-webgl", "--ignore-gpu-blocklist"])
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
        page.on("requestfailed", lambda r: failed.append(f"{r.url} :: {r.failure}"))

        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("window.__studioReady === true", timeout=60000)
        page.wait_for_timeout(800)
        d = diag(page)
        record("page.ready", True, f"gpu={d.get('webglRenderer', '?')}")
        record(
            "realtime.default",
            d.get("mode") == "realtime" and d.get("meshCount") == 14 and d.get("triangleCount") == 321761,
            json.dumps({k: d.get(k) for k in ("mode", "meshCount", "triangleCount")}),
        )

        # --- Realtime regression: every view x mood renders a non-blank frame ---
        for mood in MOODS:
            for view in VIEWS:
                page.evaluate(f"window.__setMood('{mood}'); window.__setView('{view}', true)")
                page.wait_for_timeout(260)
                st = shot(page, f"rt_{mood}_{view}")
                if not not_blank(st):
                    record(f"realtime.frame.{mood}.{view}", False, json.dumps(st))
        page.evaluate("window.__setMood('studio_hero'); window.__setView('hero', true)")
        page.wait_for_timeout(400)
        base = shot(page, "rt_hero_base")
        record("realtime.hero_glow", shows_glow(base, "realtime"), json.dumps(base))

        # --- Realtime controls: exposure changes the image, toggles reach diagnostics ---
        page.eval_on_selector("#exposure", "e => { e.value = 1.5; e.dispatchEvent(new Event('input')) }")
        page.wait_for_timeout(400)
        bright = shot(page, "rt_hero_exposure")
        record("realtime.exposure_slider", bright["mean"] > base["mean"] + 1.0, f"{base['mean']} -> {bright['mean']}")
        page.eval_on_selector("#exposure", "e => { e.value = 1; e.dispatchEvent(new Event('input')) }")
        page.eval_on_selector("#bloom", "e => { e.value = 0.6; e.dispatchEvent(new Event('input')) }")
        page.click("#turntable")
        page.click("#pulse")
        page.wait_for_timeout(200)
        d = diag(page)
        record(
            "realtime.toggles",
            d.get("turntable") is True and d.get("pulse") is False and abs(d.get("bloomStrength", 0) - 0.6) < 0.05,
            json.dumps({k: d.get(k) for k in ("turntable", "pulse", "bloomStrength", "exposure")}),
        )
        page.click("#turntable")
        page.click("#pulse")

        # --- Path tracing: real accumulation, not a black frame ---
        page.evaluate("window.__setMode('pathtrace')")
        # First the ~20 s shader compile, then accumulation. An adaptive scale change restarts the
        # accumulation, so "active" is judged at the settled scale instead of after a fixed delay.
        settled = wait_for(page, SETTLED, 240000)
        d = diag(page)
        record(
            "pathtrace.active",
            d.get("mode") == "pathtrace" and d.get("sppIssued", 0) >= 8,
            json.dumps({k: d.get(k) for k in ("mode", "sppIssued", "ptFrameMs", "renderScale")}),
        )
        hero = shot(page, "pt_hero")
        record("pathtrace.hero_glow", shows_glow(hero, "pathtrace"), json.dumps(hero))

        # Adaptive resolution must rest on a real GPU timing of one tile (not the display-pinned frame
        # interval): at steady state a tile stays inside the 2-30 ms band unless the scale has hit a bound.
        record("pathtrace.tile_timing", settled, f"spp={d.get('sppIssued')} ptTileMs={d.get('ptTileMs')} renderScale={d.get('renderScale')}")

        # Each timing reading stalls the GPU queue, so once the scale is stable the probing must stop.
        # A real read-back counter has to stay flat for 9 s (three probe intervals): comparing the
        # smoothed tile time alone cannot tell "stopped" from "still probing inside the band".
        page.wait_for_timeout(9000)
        later = diag(page)
        record(
            "pathtrace.probing_stops",
            later.get("ptProbes") == d.get("ptProbes") and later.get("ptProbes", 0) > 0
            and later.get("renderScale") == d.get("renderScale") and later.get("ptFrameMs", 99) < 40,
            f"probes {d.get('ptProbes')} -> {later.get('ptProbes')}, scale={later.get('renderScale')}, frameMs={later.get('ptFrameMs')}",
        )

        # Path tracing must match the realtime exposure within 0.5x-2x (not a dark or blown-out frame).
        ratio = hero["mean"] / base["mean"]
        record("pathtrace.exposure_parity", 0.5 <= ratio <= 2.0, f"pt_mean={hero['mean']} rt_mean={base['mean']} ratio={ratio:.2f}")

        # Exposure and bloom must still act on the path-traced frame.
        page.eval_on_selector("#exposure", "e => { e.value = 1.5; e.dispatchEvent(new Event('input')) }")
        page.wait_for_timeout(800)
        pt_bright = shot(page, "pt_hero_exposure")
        record("pathtrace.exposure_slider", pt_bright["mean"] > hero["mean"] + 1.0, f"{hero['mean']} -> {pt_bright['mean']}")
        page.eval_on_selector("#exposure", "e => { e.value = 1; e.dispatchEvent(new Event('input')) }")
        # Bracketed comparison: bloom off / on / off on the same accumulating image.
        # Calibrated 2026-12-13: bloom 0 -> 0.9 raises this metric 4.9%-6.5%, drift ~1%.
        dark = []
        for value in (0, 0.9, 0):
            page.eval_on_selector("#bloom", f"e => {{ e.value = {value}; e.dispatchEvent(new Event('input')) }}")
            page.wait_for_timeout(800)
            dark.append(pixel_stats(page.screenshot())["dark_lum"])
        record("pathtrace.bloom_slider", dark[1] > 1.025 * max(dark[0], dark[2]), f"dark_lum off={dark[0]} on={dark[1]} off={dark[2]}")
        page.eval_on_selector("#bloom", "e => { e.value = 0.22; e.dispatchEvent(new Event('input')) }")

        # While the camera keeps moving the accumulation restarts every frame (spp stays 0); the library's
        # low-resolution motion preview must still be presented, so the frame has to follow the camera.
        # Measured before the fix: a frozen frame moved the MOSS eye by < 1 px over 3 s of turntable.
        still = red_centroid(page.screenshot())
        page.click("#turntable")
        page.wait_for_timeout(3000)
        page.screenshot(path=str(OUT / "pt_turntable.png"))
        moving = red_centroid((OUT / "pt_turntable.png").read_bytes())
        page.click("#turntable")
        page.wait_for_timeout(300)
        shift = float(np.hypot(*(np.asarray(moving) - np.asarray(still)))) if still and moving else 0.0
        record("pathtrace.turntable_live", shift > 8.0, f"moss_eye_shift={shift:.1f}px over ~10 deg of turntable")

        for mood in MOODS:
            for view in VIEWS:
                page.evaluate(f"window.__setMood('{mood}'); window.__setView('{view}', true)")
                page.wait_for_function("window.__getDiagnostics().sppIssued >= 4", timeout=120000)
                s1 = diag(page)["sppIssued"]
                page.wait_for_timeout(700)
                s2 = diag(page)["sppIssued"]
                st = shot(page, f"pt_{mood}_{view}")
                ok = not_blank(st) and s2 > s1
                if mood == "studio_hero" or not ok:
                    record(f"pathtrace.frame.{mood}.{view}", ok, json.dumps({**st, "spp": [s1, s2]}))

        # --- Back to realtime must restore the raster pipeline ---
        page.evaluate("window.__setMode('realtime'); window.__setMood('studio_hero'); window.__setView('hero', true)")
        page.wait_for_timeout(600)
        d = diag(page)
        st = shot(page, "rt_hero_restored")
        record("mode.roundtrip", d.get("mode") == "realtime" and shows_glow(st, "realtime"), json.dumps(st))

        # --- The real buttons must drive the same state as the test hooks ---
        page.click("#mode-pathtrace")
        page.wait_for_function("window.__getDiagnostics().mode === 'pathtrace'", timeout=10000)
        page.click("[data-view='rear']")
        page.click("[data-mood='ueg_lab']")
        page.wait_for_timeout(300)
        d = diag(page)
        record("ui.buttons", d.get("view") == "rear" and d.get("mood") == "ueg_lab", f"view={d.get('view')} mood={d.get('mood')}")
        page.click("#mode-realtime")
        page.wait_for_function("window.__getDiagnostics().mode === 'realtime'", timeout=10000)

        # --- PNG export in both modes ---
        for mode in ("realtime", "pathtrace"):
            page.evaluate(f"window.__setMode('{mode}')")
            if mode == "pathtrace":
                page.wait_for_function("window.__getDiagnostics().sppIssued >= 4", timeout=120000)
            with page.expect_download(timeout=60000) as info:
                page.click("#save")
            path = OUT / f"export_{mode}.png"
            info.value.save_as(str(path))
            with Image.open(path) as im:
                size = im.size
            record(f"export.{mode}", size == (2560, 1440), f"{size[0]}x{size[1]} {path.stat().st_size} bytes")

        # --- Cycles gallery inside the page ---
        page.click("#gallery-open")
        page.wait_for_selector("#gallery", state="visible", timeout=15000)
        page.wait_for_function(
            "[...document.querySelectorAll('#gallery img')].length === 3 && "
            "[...document.querySelectorAll('#gallery img')].every(i => i.complete && i.naturalWidth === 3840)",
            timeout=60000,
        )
        video = page.evaluate(
            "(() => { const v = document.querySelector('#gallery video'); "
            "return { ready: v.readyState, w: v.videoWidth, h: v.videoHeight }; })()"
        )
        shot(page, "gallery")
        record("gallery.content", video["ready"] >= 1 and video["w"] == 1920 and video["h"] == 1080, json.dumps(video))
        page.click("#gallery-close")

        browser.close()

    record("no_js_errors", not errors, "; ".join(errors[:5]))
    record("no_failed_requests", not failed, "; ".join(failed[:5]))

    if final:
        from urllib.error import HTTPError
        from urllib.request import urlopen

        try:
            with urlopen("http://127.0.0.1:3246/cinema.html", timeout=10) as r:
                code = r.status
        except HTTPError as e:
            code = e.code
        record("final.single_page", code == 404, f"cinema.html -> HTTP {code}")

    (OUT / "summary.json").write_text(json.dumps(RESULTS, indent=2), encoding="utf-8")
    bad = [r["check"] for r in RESULTS if not r["ok"]]
    print(f"\nTOTAL {len(RESULTS)} checks, FAILED {len(bad)}: {bad}", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run("--final" in sys.argv))
