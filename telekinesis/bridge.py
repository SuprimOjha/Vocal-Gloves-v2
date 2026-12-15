#!/usr/bin/env python3
"""Vocal Gloves V2 serial-to-WebSocket bridge for the telekinesis demo."""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
import uvicorn

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    serial = None
    list_ports = None

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"


def finite_number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("sensor angle must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("sensor angle must be finite")
    return result


def parse_motion_line(line: str) -> dict[str, float]:
    """Parse the receiver's existing JSON Lines frame into four angles."""
    data = json.loads(line)
    if not isinstance(data, dict) or data.get("type") != "motion":
        raise ValueError("expected type=motion frame")
    left = data.get("left")
    right = data.get("right")
    if not isinstance(left, dict) or not isinstance(right, dict):
        raise ValueError("frame must contain left and right objects")
    return {
        "left_roll": finite_number(left["roll"]),
        "left_pitch": finite_number(left["pitch"]),
        "right_roll": finite_number(right["roll"]),
        "right_pitch": finite_number(right["pitch"]),
    }


class MotionState:
    def __init__(self, calibration_seconds: float = 2.0) -> None:
        self.calibration_seconds = calibration_seconds
        self.samples: deque[dict[str, float]] = deque(maxlen=500)
        self.baseline: dict[str, float] | None = None
        self.latest: dict[str, Any] = {
            "connected": False,
            "calibrated": False,
            "left_roll": 0.0,
            "left_pitch": 0.0,
            "right_roll": 0.0,
            "right_pitch": 0.0,
            "age_ms": None,
            "source": "serial",
        }
        self.last_frame = 0.0
        self.lock = threading.Lock()

    def ingest(self, angles: dict[str, float]) -> None:
        now = time.monotonic()
        with self.lock:
            if self.baseline is None:
                self.samples.append(angles)
                if len(self.samples) >= 20:
                    self.baseline = {
                        key: sum(sample[key] for sample in self.samples) / len(self.samples)
                        for key in angles
                    }
            if self.baseline is None:
                relative = {key: 0.0 for key in angles}
            else:
                relative = {key: angles[key] - self.baseline[key] for key in angles}
            self.latest.update(relative)
            self.latest["connected"] = True
            self.latest["calibrated"] = self.baseline is not None
            self.latest["age_ms"] = 0
            self.last_frame = now

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            result = dict(self.latest)
            if self.last_frame:
                age = (time.monotonic() - self.last_frame) * 1000.0
                result["age_ms"] = round(age)
                if age > 500:
                    result["connected"] = False
            return result


def serial_reader(state: MotionState, port_name: str, baud: int, stop: threading.Event) -> None:
    if serial is None:
        raise RuntimeError("pyserial is missing; install requirements.txt")
    while not stop.is_set():
        try:
            with serial.Serial(port_name, baud, timeout=0.2) as port:
                time.sleep(2.0)
                port.reset_input_buffer()
                while not stop.is_set():
                    raw = port.readline()
                    if not raw:
                        continue
                    try:
                        state.ingest(parse_motion_line(raw.decode("utf-8").strip()))
                    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
                        continue
        except Exception as exc:
            with state.lock:
                state.latest["connected"] = False
                state.latest["serial_error"] = str(exc)
            stop.wait(1.0)


def demo_reader(state: MotionState, stop: threading.Event) -> None:
    start = time.monotonic()
    while not stop.is_set():
        t = time.monotonic() - start
        state.ingest({
            "right_roll": 22.0 * math.sin(t * 0.65),
            "right_pitch": 18.0 * math.sin(t * 0.43),
            "left_pitch": 24.0 * math.sin(t * 0.31 + 0.8),
            "left_roll": 35.0 * math.sin(t * 0.22),
        })
        stop.wait(0.02)


def create_app(state: MotionState) -> FastAPI:
    app = FastAPI(title="Vocal Gloves Telekinesis")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(INDEX)

    # Serve the standalone glove-controlled racing game.
    # Keep aliases so both trailing-slash and short game URLs work.
    @app.get("/racing")
    @app.get("/racing/")
    @app.get("/game")
    async def racing() -> FileResponse:
        racing_page = ROOT / "racing.html"
        if not racing_page.is_file():
            from fastapi import HTTPException
            raise HTTPException(
                status_code=404,
                detail="racing.html is missing from the telekinesis folder",
            )
        return FileResponse(racing_page, media_type="text/html")

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return state.snapshot()

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        try:
            while True:
                await websocket.send_json(state.snapshot())
                await asyncio.sleep(0.02)
        except WebSocketDisconnect:
            return

    return app


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Vocal Gloves telekinesis interface")
    parser.add_argument("--port", help="Arduino receiver serial port, e.g. COM5")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--http-port", type=int, default=8765)
    parser.add_argument("--demo", action="store_true", help="Use simulated motion; no hardware required")
    parser.add_argument("--list-ports", action="store_true")
    args = parser.parse_args()

    if args.list_ports:
        if list_ports is None:
            print("Install pyserial first: py -m pip install -r requirements.txt")
            return 2
        ports = list(list_ports.comports())
        print("\n".join(f"{p.device}: {p.description}" for p in ports) or "No serial ports found")
        return 0
    if not args.demo and not args.port:
        parser.error("provide --port COMx for the receiver or --demo for simulated input")

    state = MotionState()
    stop = threading.Event()
    worker = threading.Thread(
        target=demo_reader if args.demo else serial_reader,
        args=(state, stop) if args.demo else (state, args.port, args.baud, stop),
        daemon=True,
    )
    worker.start()
    print(f"Telekinesis interface: http://127.0.0.1:{args.http_port}")
    print("Press Ctrl+C to stop.")
    try:
        uvicorn.run(create_app(state), host="127.0.0.1", port=args.http_port, log_level="warning")
    finally:
        stop.set()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
