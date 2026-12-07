"""Serve the phone tilt page and receive orientation data over WebSocket."""

import argparse
import json
import shutil
import socket
import ssl
import subprocess
from pathlib import Path

from aiohttp import WSMsgType, web

BASE_DIR = Path(__file__).resolve().parent
CERT_DIR = BASE_DIR / "certs"
CERT_FILE = CERT_DIR / "cert.pem"
KEY_FILE = CERT_DIR / "key.pem"


def get_lan_ip() -> str:
    """Returns the local network IP used to reach this computer."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def ensure_certificate(ip: str, regenerate: bool = False) -> tuple[Path, Path]:
    """Creates a self-signed certificate for the local IP if needed."""
    if CERT_FILE.exists() and KEY_FILE.exists() and not regenerate:
        return CERT_FILE, KEY_FILE
    if shutil.which("openssl") is None:
        raise RuntimeError("openssl is required to create the HTTPS certificate.")

    CERT_DIR.mkdir(parents=True, exist_ok=True)
    subject_alt_names = f"DNS:localhost,IP:127.0.0.1,IP:{ip}"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(KEY_FILE),
            "-out",
            str(CERT_FILE),
            "-days",
            "365",
            "-subj",
            f"/CN={ip}",
            "-addext",
            f"subjectAltName={subject_alt_names}",
        ],
        check=True,
        capture_output=True,
    )
    return CERT_FILE, KEY_FILE


def parse_tilt(message: str) -> dict | None:
    """Parses and validates a tilt message from the phone."""
    try:
        payload = json.loads(message)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    return payload


async def index(_request: web.Request) -> web.FileResponse:
    """Serves the mobile tilt page."""
    return web.FileResponse(BASE_DIR / "tilt.html")


async def websocket_handler(request: web.Request) -> web.WebSocketResponse:
    """Receives steering updates and prints direction changes."""
    ws = web.WebSocketResponse(heartbeat=30)
    await ws.prepare(request)
    print(f"Phone connected: {request.remote}", flush=True)
    last_direction = None

    async for message in ws:
        if message.type != WSMsgType.TEXT:
            continue
        payload = parse_tilt(message.data)
        if payload is None:
            continue
        direction = payload.get("direction")
        steering_angle = payload.get("steering_angle")
        if direction != last_direction:
            if isinstance(steering_angle, (int, float)):
                print(
                    f"Steering: {direction} (angle={steering_angle:.1f}°)",
                    flush=True,
                )
            else:
                print(f"Steering: {direction}", flush=True)
            last_direction = direction

    print(f"Phone disconnected: {request.remote}", flush=True)
    return ws


def build_app() -> web.Application:
    """Builds the HTTP application."""
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/ws", websocket_handler)
    return app


def main() -> None:
    """Starts the tilt server."""
    parser = argparse.ArgumentParser(description="Receive phone tilt over the local network.")
    parser.add_argument("--host", default="0.0.0.0", help="Address to bind (default: 0.0.0.0).")
    parser.add_argument("--port", type=int, default=8443, help="Port to bind (default: 8443).")
    parser.add_argument("--http", action="store_true", help="Use HTTP instead of HTTPS. Phone sensors will not work.")
    parser.add_argument("--regenerate-cert", action="store_true", help="Recreate the self-signed certificate.")
    args = parser.parse_args()

    ip = get_lan_ip()
    scheme = "http"
    ssl_context = None

    if not args.http:
        cert_file, key_file = ensure_certificate(ip, regenerate=args.regenerate_cert)
        ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ssl_context.load_cert_chain(cert_file, key_file)
        scheme = "https"

    print("Phone tilt server", flush=True)
    print(f"Open on your phone: {scheme}://{ip}:{args.port}", flush=True)
    if not args.http:
        print("Accept the self-signed certificate warning on the phone.", flush=True)
    print("Keep the phone and this computer on the same Wi-Fi network.", flush=True)

    web.run_app(build_app(), host=args.host, port=args.port, ssl_context=ssl_context)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Could not start the tilt server: {exc}") from exc
    except KeyboardInterrupt:
        print("\nStopped.")
