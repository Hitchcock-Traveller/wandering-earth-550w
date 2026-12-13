"""Offline development server for the MOSS PBR studio."""
from __future__ import annotations

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from os import PathLike
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent.resolve()
GLB_ROOT = (PROJECT_ROOT / "GLB").resolve()
RENDERS_ROOT = (PROJECT_ROOT / "renders").resolve()


MIME_TYPES = {
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".glb": "model/gltf-binary",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
}


class StudioHandler(SimpleHTTPRequestHandler):
    def guess_type(self, path: str | PathLike[str]) -> str:
        return MIME_TYPES.get(Path(path).suffix.lower(), super().guess_type(path))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def translate_path(self, path: str) -> str:
        route = unquote(urlsplit(path).path)

        def safe_child(base: Path, prefix: str) -> str | None:
            if not route.startswith(prefix):
                return None
            name = Path(route.removeprefix(prefix)).name
            candidate = (base / name).resolve()
            if candidate.parent != base:
                return str(ROOT / "__not_found__")
            return str(candidate)

        return (
            safe_child(GLB_ROOT, "/glb/")
            or safe_child(RENDERS_ROOT, "/renders/")
            or super().translate_path(path)
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=3246)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), StudioHandler)
    print(f"MOSS Studio: http://127.0.0.1:{args.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
