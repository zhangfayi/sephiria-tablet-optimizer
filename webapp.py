from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from tablet_catalog import TABLETS
from tablet_solver import evaluate, placements_from_payload, solution_to_dict, solve_tablets


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "webui"
IMAGE_DIR = BASE_DIR / "tablets_images_cn"


def tablet_payload() -> list[dict[str, object]]:
    return [
        {
            "name": tablet.chinese_name,
            "korean_name": tablet.korean_name,
            "tier": tablet.tier,
            "turnable": tablet.turnable,
            "constraint": tablet.constraint,
            "image_url": f"/images/{tablet.image_path.name}",
            "directions": list(tablet.directions),
        }
        for tablet in TABLETS
    ]


class AppHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        parsed = unquote(urlparse(path).path)
        if parsed.startswith("/images/"):
            return str(IMAGE_DIR / parsed.removeprefix("/images/"))
        if parsed == "/":
            return str(STATIC_DIR / "index.html")
        if parsed.startswith("/static/"):
            return str(STATIC_DIR / parsed.removeprefix("/static/"))
        return str(STATIC_DIR / parsed.lstrip("/"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/tablets":
            self.send_json({"tablets": tablet_payload()})
            return
        if parsed.path == "/api/health":
            self.send_json({"ok": True})
            return
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length) if length else b"{}"
        data = json.loads(raw_body.decode("utf-8"))

        if parsed.path == "/api/solve":
            counts = {str(k): int(v) for k, v in data.get("counts", {}).items()}
            solution = solve_tablets(
                counts,
                seed=int(data.get("seed", 42)),
                restarts=int(data.get("restarts", 24)),
                local_search_seconds=float(data.get("seconds", 0.15)),
                max_cell_score_limit=int(data.get("max_cell", 7)),
                tie_break_mode=str(data.get("tie_break", "default")),
                slot_count=int(data.get("slot_count", 36)),
            )
            self.send_json(solution_to_dict(solution))
            return

        if parsed.path == "/api/evaluate":
            placements = placements_from_payload(data.get("placements", []))
            solution = evaluate(
                placements,
                max_cell_score_limit=int(data.get("max_cell", 7)),
                slot_count=int(data.get("slot_count", 36)),
            )
            self.send_json(solution_to_dict(solution))
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Unknown API endpoint")

    def send_json(self, payload: dict[str, object], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


def run(host: str = "0.0.0.0", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), AppHandler)
    print(f"Open http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sephiria 石板编排台 Web 服务")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址，默认 0.0.0.0")
    parser.add_argument("--port", type=int, default=8000, help="监听端口，默认 8000")
    args = parser.parse_args()
    run(host=args.host, port=args.port)
