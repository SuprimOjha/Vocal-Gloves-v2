#!/usr/bin/env python3
"""Vocal Gloves V2 -> virtual Xbox 360 controller (Windows)."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import deque
from dataclasses import dataclass
from typing import Any

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("Missing dependency: pyserial. Run: py -m pip install -r requirements.txt", file=sys.stderr)
    raise SystemExit(2)

try:
    import vgamepad as vg
except ImportError:
    vg = None


@dataclass
class Motion:
    left_roll: float
    left_pitch: float
    right_roll: float
    right_pitch: float


def finite_number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("angle must be a number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("angle must be finite")
    return result


def parse_motion(line: str) -> Motion:
    data = json.loads(line)
    if not isinstance(data, dict) or data.get("type") != "motion":
        raise ValueError("expected a JSON object with type='motion'")
    left, right = data["left"], data["right"]
    return Motion(
        left_roll=finite_number(left["roll"]),
        left_pitch=finite_number(left["pitch"]),
        right_roll=finite_number(right["roll"]),
        right_pitch=finite_number(right["pitch"]),
    )


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def remap_signed(angle: float, maximum: float, deadzone: float) -> float:
    """Map calibrated degrees to -1..1, removing a small central deadzone."""
    if maximum <= 0:
        return 0.0
    value = clamp(angle / maximum, -1.0, 1.0)
    magnitude = abs(value)
    if magnitude <= deadzone:
        return 0.0
    magnitude = (magnitude - deadzone) / (1.0 - deadzone)
    return math.copysign(magnitude, value)


def remap_trigger(angle: float, maximum: float) -> float:
    """Map a positive calibrated angle to a 0..1 trigger value."""
    if maximum <= 0:
        return 0.0
    return clamp(angle / maximum, 0.0, 1.0)


class Smoother:
    def __init__(self, alpha: float) -> None:
        self.alpha = clamp(alpha, 0.01, 1.0)
        self.value: float | None = None

    def update(self, value: float) -> float:
        if self.value is None:
            self.value = value
        else:
            self.value += self.alpha * (value - self.value)
        return self.value

    def reset(self) -> None:
        self.value = None


def release_controller(gamepad: Any) -> None:
    if gamepad is None:
        return
    gamepad.left_joystick_float(0.0, 0.0)
    gamepad.right_trigger_float(0.0)
    gamepad.left_trigger_float(0.0)
    gamepad.release_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
    gamepad.update()


def list_serial_ports() -> None:
    ports = list(list_ports.comports())
    if not ports:
        print("No serial ports found.")
        return
    for port in ports:
        print(f"{port.device:8} {port.description}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Use Vocal Gloves V2 motion telemetry as a virtual Xbox controller."
    )
    parser.add_argument("--port", help="Receiver serial port, e.g. COM5")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--list-ports", action="store_true")
    parser.add_argument("--monitor-only", action="store_true",
                        help="Read and display telemetry without creating a gamepad.")
    parser.add_argument("--calibration-seconds", type=float, default=2.0)
    parser.add_argument("--timeout-ms", type=int, default=200,
                        help="Release all controls if telemetry is older than this.")
    parser.add_argument("--steer-range", type=float, default=35.0,
                        help="Right wrist roll degrees for full steering.")
    parser.add_argument("--pedal-range", type=float, default=35.0,
                        help="Left wrist pitch degrees for full throttle/brake.")
    parser.add_argument("--deadzone", type=float, default=0.06,
                        help="Steering deadzone as a fraction, 0..0.5.")
    parser.add_argument("--smoothing", type=float, default=0.35,
                        help="Exponential smoothing alpha, 0.01..1.0.")
    parser.add_argument("--handbrake-angle", type=float, default=30.0,
                        help="Absolute left wrist roll angle to activate handbrake.")
    parser.add_argument("--steer-invert", action="store_true")
    parser.add_argument("--throttle-invert", action="store_true",
                        help="Invert left pitch direction (use if your glove is mounted oppositely).")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.list_ports:
        list_serial_ports()
        return 0
    if not args.port:
        print("Choose a receiver port with --port COM5, or use --list-ports.", file=sys.stderr)
        return 2
    if args.baud <= 0 or args.calibration_seconds <= 0 or args.timeout_ms <= 0:
        print("Baud, calibration duration and timeout must be positive.", file=sys.stderr)
        return 2
    if not 0 <= args.deadzone < 0.5:
        print("--deadzone must be between 0 and 0.5.", file=sys.stderr)
        return 2
    if not args.monitor_only and vg is None:
        print("Missing dependency: vgamepad. Run: py -m pip install -r requirements.txt", file=sys.stderr)
        return 2

    gamepad = None
    if not args.monitor_only:
        try:
            gamepad = vg.VX360Gamepad()
        except Exception as exc:
            print(f"Could not create virtual Xbox controller: {exc}", file=sys.stderr)
            print("Install ViGEmBus and restart Windows.", file=sys.stderr)
            return 2

    steer_filter = Smoother(args.smoothing)
    throttle_filter = Smoother(args.smoothing)
    brake_filter = Smoother(args.smoothing)
    handbrake_down = False

    try:
        with serial.Serial(args.port, args.baud, timeout=0.05) as port:
            # Arduino boards may reset when the serial port opens.
            time.sleep(2.0)
            port.reset_input_buffer()
            print(f"Connected to {args.port} at {args.baud} baud.")
            print("Keep both gloves still in your natural driving-neutral position.")
            print(f"Calibrating for {args.calibration_seconds:.1f} seconds...")

            samples: deque[Motion] = deque()
            calibration_end = time.monotonic() + args.calibration_seconds
            while time.monotonic() < calibration_end:
                raw = port.readline()
                if not raw:
                    continue
                try:
                    samples.append(parse_motion(raw.decode("utf-8", errors="strict").strip()))
                except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
                    continue

            if len(samples) < 10:
                raise RuntimeError(
                    f"Only {len(samples)} valid motion frames received during calibration. "
                    "Check receiver JSON-lines telemetry and baud rate."
                )

            baseline = Motion(
                left_roll=sum(s.left_roll for s in samples) / len(samples),
                left_pitch=sum(s.left_pitch for s in samples) / len(samples),
                right_roll=sum(s.right_roll for s in samples) / len(samples),
                right_pitch=sum(s.right_pitch for s in samples) / len(samples),
            )
            print(f"Calibration complete ({len(samples)} frames).")
            print("Controls: right roll=steering | left pitch=throttle/brake | left roll=handbrake")
            print("Press Ctrl+C to stop.")

            last_valid = time.monotonic()
            last_display = 0.0
            frame_count = 0

            while True:
                raw = port.readline()
                now = time.monotonic()

                if raw:
                    try:
                        motion = parse_motion(raw.decode("utf-8", errors="strict").strip())
                    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
                        continue

                    last_valid = now
                    frame_count += 1

                    right_roll = motion.right_roll - baseline.right_roll
                    left_pitch = motion.left_pitch - baseline.left_pitch
                    left_roll = motion.left_roll - baseline.left_roll

                    if args.steer_invert:
                        right_roll *= -1.0
                    if args.throttle_invert:
                        left_pitch *= -1.0

                    steering = remap_signed(right_roll, args.steer_range, args.deadzone)
                    throttle = remap_trigger(left_pitch, args.pedal_range)
                    brake = remap_trigger(-left_pitch, args.pedal_range)

                    steering = steer_filter.update(steering)
                    throttle = throttle_filter.update(throttle)
                    brake = brake_filter.update(brake)
                    handbrake = abs(left_roll) >= args.handbrake_angle

                    if args.monitor_only:
                        if now - last_display >= 0.1:
                            print(
                                f"steer={steering:+.2f} throttle={throttle:.2f} "
                                f"brake={brake:.2f} handbrake={handbrake} "
                                f"frames={frame_count}",
                                end="\\r", flush=True
                            )
                            last_display = now
                    else:
                        gamepad.left_joystick_float(steering, 0.0)
                        gamepad.right_trigger_float(throttle)
                        gamepad.left_trigger_float(brake)
                        if handbrake and not handbrake_down:
                            gamepad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
                        elif not handbrake and handbrake_down:
                            gamepad.release_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
                        handbrake_down = handbrake
                        gamepad.update()

                if now - last_valid > args.timeout_ms / 1000.0:
                    if not args.monitor_only:
                        release_controller(gamepad)
                    steer_filter.reset()
                    throttle_filter.reset()
                    brake_filter.reset()
                    handbrake_down = False
                    if now - last_display > 1.0:
                        print("\\nTELEMETRY TIMEOUT: controller inputs released. Waiting for data...")
                        last_display = now
                    last_valid = now

    except KeyboardInterrupt:
        print("\\nStopping Vocal Gloves controller.")
    except serial.SerialException as exc:
        print(f"Serial error: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"Startup error: {exc}", file=sys.stderr)
        return 1
    finally:
        release_controller(gamepad)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
