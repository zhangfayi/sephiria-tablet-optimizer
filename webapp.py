from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Lock
from urllib.parse import unquote, urlparse

from tablet_catalog import TABLETS
from tablet_solver import SolveCancelled, SolveTimeout, evaluate, placements_from_payload, solution_to_dict, solve_tablets


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "webui"
IMAGE_DIR = BASE_DIR / "tablets_images_cn"
SOLVE_CANCEL_EVENTS: dict[str, Event] = {}
SOLVE_CANCEL_LOCK = Lock()


def register_solve(solve_id: str) -> Event:
    event = Event()
    with SOLVE_CANCEL_LOCK:
        SOLVE_CANCEL_EVENTS[solve_id] = event
    return event


def cancel_solve(solve_id: str) -> bool:
    with SOLVE_CANCEL_LOCK:
        event = SOLVE_CANCEL_EVENTS.get(solve_id)
    if event is None:
        return False
    event.set()
    return True


def unregister_solve(solve_id: str) -> None:
    with SOLVE_CANCEL_LOCK:
        SOLVE_CANCEL_EVENTS.pop(solve_id, None)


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

        if parsed.path == "/api/cancel":
            solve_id = str(data.get("solve_id", "")).strip()
            cancelled = cancel_solve(solve_id) if solve_id else False
            self.send_json({"ok": True, "cancelled": cancelled, "solve_id": solve_id})
            return

        if parsed.path == "/api/solve":
            counts = {str(k): int(v) for k, v in data.get("counts", {}).items()}
            solve_id = str(data.get("solve_id", "")).strip()
            target_rules = []
            cell_targets = []
            row_targets = []
            if data.get("target_filter_enabled"):
                for item in data.get("target_rules", []):
                    try:
                        score = int(item.get("score", 0))
                        count = int(item.get("count", 0))
                    except (TypeError, ValueError, AttributeError):
                        continue
                    if score > 0 and count >= 0:
                        target_rules.append((score, count))
            if data.get("cell_target_enabled"):
                for item in data.get("cell_targets", []):
                    try:
                        row = int(item.get("row", -1))
                        col = int(item.get("col", -1))
                        score = int(item.get("score", 0))
                    except (TypeError, ValueError, AttributeError):
                        continue
                    if row >= 0 and col >= 0 and score > 0:
                        cell_targets.append((row, col, score))
            if data.get("row_target_enabled"):
                for item in data.get("row_targets", []):
                    try:
                        row = int(item.get("row", -1))
                        score = int(item.get("score", 0))
                        count = int(item.get("count", 0))
                    except (TypeError, ValueError, AttributeError):
                        continue
                    if row >= 0 and score > 0 and count >= 0:
                        row_targets.append((row, score, count))
            cancel_event = register_solve(solve_id) if solve_id else Event()
            try:
                solution = solve_tablets(
                    counts,
                    seed=int(data.get("seed", 42)),
                    restarts=int(data.get("restarts", 24)),
                    local_search_seconds=float(data.get("seconds", 0.15)),
                    max_cell_score_limit=int(data.get("max_cell", 7)),
                    tie_break_mode=str(data.get("tie_break", "default")),
                    slot_count=int(data.get("slot_count", 30)),
                    cancel_event=cancel_event,
                    target_rules=target_rules or None,
                    max_total_seconds=180.0,
                    cell_targets=cell_targets or None,
                    row_targets=row_targets or None,
                )
            except SolveCancelled:
                self.send_json({"cancelled": True, "solve_id": solve_id})
                return
            except SolveTimeout:
                self.send_json({"timeout": True, "solve_id": solve_id, "message": "求解超过 3 分钟，已自动放弃"})
                return
            finally:
                if solve_id:
                    unregister_solve(solve_id)
            self.send_json(solution_to_dict(solution))
            return

        if parsed.path == "/api/evaluate":
            placements = placements_from_payload(data.get("placements", []))
            solution = evaluate(
                placements,
                max_cell_score_limit=int(data.get("max_cell", 7)),
                slot_count=int(data.get("slot_count", 30)),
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
