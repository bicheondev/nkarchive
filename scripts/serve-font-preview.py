import argparse
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
FONT_BUCKET = "https://pub-a12b2bbd25db44479f7ca23251a65bef.r2.dev"
ASSET_PREFIX = "/local-font-assets/"
FONT_DIRECTORIES = {"fonts", "webfonts", "webfonts-preview"}
CONTENT_TYPES = {
    ".json": "application/json",
    ".otf": "font/otf",
    ".ttf": "font/ttf",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
}


class FontPreviewHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if not path.startswith(ASSET_PREFIX):
            return super().do_GET()

        key = unquote(path.removeprefix(ASSET_PREFIX))
        parts = key.split("/")
        content_type = CONTENT_TYPES.get(Path(key).suffix.lower())
        if (parts[0] not in FONT_DIRECTORIES or not content_type
                or any(part in {"", ".", ".."} for part in parts)):
            return self.send_error(404)

        try:
            asset = subprocess.run(
                ["curl", "--fail", "--silent", "--show-error", "--max-time", "15",
                 f"{FONT_BUCKET}/{quote(key)}"],
                capture_output=True,
                check=True,
            ).stdout
        except (subprocess.CalledProcessError, OSError):
            return self.send_error(502, "Font storage unavailable")

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(asset)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(asset)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Serve nkarchive with same-origin font previews.")
    parser.add_argument("--port", type=int, default=4189)
    args = parser.parse_args()
    handler = partial(FontPreviewHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
        print(f"http://127.0.0.1:{args.port}/font/", flush=True)
        server.serve_forever()
