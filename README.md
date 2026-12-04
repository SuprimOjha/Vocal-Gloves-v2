# Vocal Gloves V2 — PC Gaming Bridge

A PC-side Python application that turns continuous motion telemetry from the Vocal Gloves into an Xbox 360 virtual controller for games such as Forza Horizon.

> **Hardware integration status:** this repository was empty when this starter implementation was added. The Python bridge is implemented against the JSON-lines serial protocol below. The existing gesture-only firmware from the original Vocal-Gloves repository does **not** emit this telemetry yet. The receiver firmware must be updated to forward continuous left/right MPU6050 angles before the bridge can control a game.

## What it does

- Reads motion telemetry from the receiver Arduino over USB serial.
- Calibrates each glove's neutral wrist position at startup.
- Maps right-wrist roll to analog steering.
- Maps left-wrist pitch to accelerator and brake.
- Maps a configurable left-wrist roll threshold to the handbrake.
- Smooths sensor noise and applies a steering dead zone.
- Releases all controller inputs if serial telemetry stops arriving.
- Provides monitor-only mode to verify the serial stream before connecting a game.

## Hardware data path

```text
Left MPU6050 ─┐
              ├─ nRF24L01 wireless ─ Receiver Arduino ─ USB serial ─ Python bridge
Right MPU6050 ┘                                                        │
                                                                       ▼
                                                         Virtual Xbox 360 controller
                                                                       │
                                                                       ▼
                                                                Forza Horizon
```

The gloves should transmit **continuous orientation values**, not only one-shot gesture IDs. A target of 50–100 telemetry frames per second is a reasonable starting point.

## Serial protocol required by the Python bridge

The receiver must print one JSON object per line at 115200 baud (configurable). Angles are in degrees and should be relative to each glove's calibrated neutral orientation.

Example:

```json
{"type":"motion","left":{"roll":0.8,"pitch":-3.2},"right":{"roll":12.5,"pitch":1.1}}
```

Required fields:

| Field | Meaning |
|---|---|
| `type` | Must be `motion` |
| `left.roll` | Left glove roll angle, degrees |
| `left.pitch` | Left glove pitch angle, degrees |
| `right.roll` | Right glove roll angle, degrees |
| `right.pitch` | Right glove pitch angle, degrees |

Send one complete JSON object followed by a newline for every frame. Do not print debug messages to the same serial stream; send diagnostics to a separate debug serial port or remove them while gaming.

A minimal receiver-side output line looks like:

```cpp
Serial.print("{\"type\":\"motion\",\"left\":{\"roll\":");
Serial.print(leftRoll, 2);
Serial.print(",\"pitch\":");
Serial.print(leftPitch, 2);
Serial.print("},\"right\":{\"roll\":");
Serial.print(rightRoll, 2);
Serial.print(",\"pitch\":");
Serial.print(rightPitch, 2);
Serial.println("}}");
```

This snippet illustrates the wire format only; it must be integrated with the actual V2 receiver and its nRF24 packet format.

## Controls

Default mapping (adjustable through command-line options):

| Glove movement | Virtual Xbox input |
|---|---|
| Right wrist roll left/right | Left stick steering |
| Left wrist pitch forward | Right trigger (accelerator) |
| Left wrist pitch backward | Left trigger (brake) |
| Left wrist roll beyond threshold | A button (handbrake) |
| No movement / neutral | Release corresponding input |

The exact positive/negative direction depends on how each MPU6050 is mounted. Use the inversion flags if a control moves in the wrong direction.

## Installation (Windows)

1. Install Python 3.10 or newer.
2. Install the [ViGEmBus driver](https://github.com/nefarius/ViGEmBus/releases). It provides the virtual Xbox 360 controller used by `vgamepad`.
3. Clone this repository and open a terminal in the project folder.
4. Install Python dependencies:

```powershell
py -m pip install -r requirements.txt
```

5. Connect the receiver Arduino by USB and identify its COM port in Device Manager.

## Run

First verify telemetry without sending gamepad inputs:

```powershell
py vocal_gloves_game.py --port COM5 --monitor-only
```

Then enable the virtual controller:

```powershell
py vocal_gloves_game.py --port COM5
```

Replace `COM5` with the receiver's actual port. Close Arduino Serial Monitor or any other program using that port before starting the bridge.

At startup, keep both gloves still in a comfortable neutral position during calibration. The app collects samples for two seconds by default.

Useful options:

```powershell
py vocal_gloves_game.py --help
py vocal_gloves_game.py --port COM5 --steer-invert
py vocal_gloves_game.py --port COM5 --throttle-invert
py vocal_gloves_game.py --port COM5 --baud 115200 --deadzone 0.06
```

Press **Ctrl+C** to stop. The bridge releases all virtual controller inputs when it exits.

## Forza Horizon setup

1. Start the bridge and confirm that Windows detects an Xbox 360 controller (for example, with `joy.cpl`).
2. In Forza Horizon, open the controller settings and select the Xbox controller if needed.
3. Set steering, acceleration and braking to the corresponding gamepad axes/triggers.
4. Begin with low steering sensitivity and test in a safe, low-speed area.
5. Tune the wrist range and inversion flags before attempting high-speed driving.

## Safety and limitations

- This is an experimental motion controller, not a certified driving controller.
- Never use it to control a real vehicle.
- The app has a telemetry timeout failsafe: if no valid motion frame arrives for 200 ms (configurable), it releases steering, throttle, brake and handbrake.
- The current MPU6050-only hardware measures wrist orientation; it cannot independently sense finger flex or guarantee precise analog pedal pressure.
- Accuracy and latency must be measured on the assembled gloves. No 100% accuracy claim is made.
- The Python bridge cannot work with the original gesture-ID-only receiver firmware until that firmware emits the JSON telemetry protocol above.

## Project files

- `vocal_gloves_game.py` — serial reader, calibration, filtering and virtual controller output.
- `requirements.txt` — Python dependencies.
- `config.example.json` — example tuning values.
- `protocol/example_motion.jsonl` — sample receiver telemetry.

## Troubleshooting

**No serial data / timeout:** check the COM port, baud rate, USB cable and receiver firmware. Close Arduino IDE Serial Monitor.

**Invalid JSON lines:** the serial stream must contain only one JSON object per line. Remove startup banners and debug prints from the same port.

**No virtual controller:** install ViGEmBus, reinstall requirements, and run on Windows.

**Steering or pedals reversed:** use `--steer-invert` or `--throttle-invert`, or adjust glove mounting and calibration.

**Controls remain neutral:** confirm that both glove objects and all four angle fields are present in each telemetry frame. Try `--monitor-only` first.

## License

No license has been selected for this repository yet. Add a license file before distributing or reusing the project.
