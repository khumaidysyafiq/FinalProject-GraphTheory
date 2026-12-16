"""
Zero-dependency local server for Cafe Matchmaker (Graph Theory Dating Game) & Character Studio.
Run with: python app.py
"""

import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from engine.cafe_engine import (
    CAFE_STANDARD_GOAL,
    apply_date_choice,
    create_initial_state,
    evaluate_cafe_graph,
    get_date_choices,
)
from engine.characters import SPECIAL_CHARACTERS, load_all_waves

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

print("Loading Columbia Speed Dating dataset...")
WAVES = load_all_waves()
print(f"Ready! Loaded {len(WAVES)} waves.")


class GameHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/cafe/choices":
            try:
                body = self._read_json()
                state = body.get("state", {})
                actor_id = body.get("actor_id")
                partner_id = body.get("partner_id")
                by_id = {c["id"]: c for c in state.get("characters", [])}
                if actor_id not in by_id or partner_id not in by_id:
                    return self._send_json({"error": "Unknown character id"}, status=400)
                raw_choices = get_date_choices(by_id[actor_id], by_id[partner_id])
                safe_choices = [
                    {"id": c["id"], "title": c["title"], "desc": c["desc"]}
                    for c in raw_choices
                ]
                return self._send_json({"choices": safe_choices})
            except Exception as exc:
                return self._send_json({"error": str(exc)}, status=400)

        if parsed.path == "/api/cafe/date":
            try:
                body = self._read_json()
                state = body.get("state", {})
                actor_id = body.get("actor_id")
                partner_id = body.get("partner_id")
                choice_id = body.get("choice_id")
                result = apply_date_choice(state, actor_id, partner_id, choice_id)
                return self._send_json(result)
            except Exception as exc:
                return self._send_json({"error": str(exc)}, status=400)

        if parsed.path == "/api/cafe/evaluate":
            try:
                body = self._read_json()
                chars = body.get("characters", [])
                return self._send_json({"analysis": evaluate_cafe_graph(chars)})
            except Exception as exc:
                return self._send_json({"error": str(exc)}, status=400)

        return self._send_json({"error": "Not found"}, status=404)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/api/cafe/new":
            mode = qs.get("mode", ["random"])[0]
            if mode not in ("random", "classic", "reverse", "chaos"):
                mode = "random"
            wave_param = qs.get("wave", [None])[0]
            wave_num = None
            if wave_param is not None:
                try:
                    wave_num = int(wave_param)
                except ValueError:
                    wave_num = None
            state = create_initial_state(mode=mode, waves=WAVES, wave_num=wave_num)
            state["standard_goal"] = CAFE_STANDARD_GOAL
            return self._send_json(state)

        if path == "/api/specials":
            return self._send_json(SPECIAL_CHARACTERS)

        if path == "/api/waves":
            summary = []
            for w in sorted(WAVES.keys()):
                chars = WAVES[w]
                summary.append({
                    "wave": w,
                    "men": sum(1 for c in chars if c.gender == "M"),
                    "women": sum(1 for c in chars if c.gender == "F"),
                    "stars": sum(1 for c in chars if c.is_star),
                })
            return self._send_json(summary)

        if path.startswith("/api/wave/"):
            try:
                wave_num = int(path.split("/api/wave/")[1])
            except ValueError:
                return self._send_json({"error": "Invalid wave number"}, status=400)
            if wave_num not in WAVES:
                return self._send_json({"error": "Wave not found"}, status=404)
            return self._send_json({
                "wave": wave_num,
                "characters": [c.to_dict(include_outgoing=True) for c in WAVES[wave_num]],
            })

        if path.startswith("/static/"):
            self.path = path[len("/static"):]
        elif path == "/animations":
            self.path = "/animations.html"
        elif path == "/roster":
            self.path = "/index.html"
        elif path in ("/", "/play"):
            self.path = "/cafe_game.html"

        return super().do_GET()


if __name__ == "__main__":
    host, port = "127.0.0.1", 8000
    server = ThreadingHTTPServer((host, port), GameHandler)
    print(f"Cafe Matchmaker running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        server.server_close()
