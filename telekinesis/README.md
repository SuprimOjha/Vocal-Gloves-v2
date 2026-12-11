# Vocal Gloves V2 — Telekinesis Lab

A local Three.js object-manipulation demo for the existing Vocal Gloves V2 hardware.

## Important: no npm installation is required

This project is a single static `index.html` page. Three.js is loaded from jsDelivr, and the Python FastAPI server serves the page and its WebSocket telemetry. There is intentionally no `package.json`, Vite project, or `npm run dev` command in this repository.

## Controls — one right glove

| Input | Action |
|---|---|
| Right wrist roll | Move the control field left / right (X) |
| Right wrist pitch | Move the control field up / down (Y) |
| Keyboard `Q` / `E` | Move the control field backward / forward (Z) |
| Keyboard `M` or Magnetic Field button | Capture / release the nearest object |

The left glove is not used by this 3D demo. The Z axis is a keyboard adjustment because the right glove provides only roll and pitch signals. The magnetic toggle replaces a pinch gesture; this hardware does not measure finger bending.

## Windows setup

Open PowerShell in the repository root (the folder containing `vocal_gloves_game.py`), then run:

```powershell
py -m pip install -r telekinesis/requirements.txt
py telekinesis/bridge.py --demo
```

Open **http://127.0.0.1:8765** in your browser. The demo mode simulates glove movement and does not require the receiver to be connected.

## Run with the real glove

1. Upload `firmware/right_glove/right_glove_v2.ino` to the right-hand Nano.
2. Upload `firmware/receiver/receiver_v2.ino` to the receiver Nano.
3. Close Arduino Serial Monitor and any other program using the receiver COM port.
4. From the repository root, list available ports:

```powershell
py telekinesis/bridge.py --list-ports
```

5. Start the bridge using the receiver's port (replace `COM5`):

```powershell
py telekinesis/bridge.py --port COM5
```

6. Open **http://127.0.0.1:8765**.

The existing receiver firmware only outputs a motion frame after it has recent data from both transmitters and the left-hand master switch is enabled. Therefore, for the current receiver firmware, the left glove must also be powered and transmitting even though the 3D controls use only the right glove. This is a receiver-firmware requirement, not a control mapping requirement.

Keep the right glove still during its firmware startup calibration. Keep it still again while the Python bridge gathers its neutral baseline.

## Telemetry protocol

The receiver emits one JSON object per line at 115200 baud:

```json
{"type":"motion","left":{"roll":0.8,"pitch":-3.2},"right":{"roll":12.5,"pitch":1.1}}
```

The bridge subtracts a neutral baseline and sends the four relative angles to the browser over a local WebSocket. It binds to `127.0.0.1` only.

## Troubleshooting

- **No page / connection refused:** make sure `py telekinesis/bridge.py --demo` is still running and open the exact URL above.
- **No COM port:** reconnect the receiver and check Windows Device Manager.
- **Port busy:** close Arduino Serial Monitor and stop any other program reading the receiver.
- **No live motion:** check that the receiver is outputting valid JSON Lines at 115200 baud and that both glove transmitters are active.
- **Three.js does not load:** the page needs an internet connection to download Three.js from jsDelivr.

This is an experimental interaction demo, not physical XYZ tracking. Test with gentle wrist movements and keep the magnetic toggle off when you do not want to hold an object.
