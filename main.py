"""BlackManager Lite entry point with a Render-compatible health server."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from threading import Event, Thread

from blackmanager.core import bot, database

# Importing these modules registers every vkbottle handler on the shared bot.
from blackmanager import events as _events  # noqa: F401,E402
from blackmanager import chat_handler as _chat_handler  # noqa: F401,E402
from blackmanager import private_handler as _private_handler  # noqa: F401,E402

APPLICATION_READY = Event()


class HealthHandler(BaseHTTPRequestHandler):
    """Minimal HTTP endpoint; Render terminates external HTTPS for us."""

    server_version = "BlackManagerHealth/1.0"

    def _respond(self, include_body: bool = True) -> None:
        if self.path in {"/", "/health", "/healthz"}:
            status = 200 if APPLICATION_READY.is_set() else 503
            payload = {
                "status": "ok" if APPLICATION_READY.is_set() else "starting",
                "service": "blackmanager-lite",
            }
        else:
            status = 404
            payload = {"status": "not_found"}

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if include_body:
            self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        self._respond()

    def do_HEAD(self) -> None:  # noqa: N802
        self._respond(include_body=False)

    def log_message(self, format: str, *args) -> None:
        # Monitoring requests should not flood the Render log.
        return None


def start_health_server() -> ThreadingHTTPServer:
    port = int(os.getenv("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
    thread = Thread(
        target=server.serve_forever,
        name="health-server",
        daemon=True,
    )
    thread.start()
    print(f"Health server listening on 0.0.0.0:{port}")
    return server


async def prepare_database() -> None:
    """Fail startup early when the Railway MySQL connection is invalid."""
    await database.get_pool()
    APPLICATION_READY.set()
    print("MySQL connection pool is ready")


if __name__ == "__main__":
    start_health_server()
    bot.on_startup.append(prepare_database())
    bot.on_shutdown.append(database.close())
    bot.run()
