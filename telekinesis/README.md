# Vocal Gloves V2 — Telekinesis Lab

A local 3D object-manipulation demo controlled by the existing two-glove MPU6050 + nRF24L01 system.

## Current control mapping

The receiver firmware already emits JSON Lines at 115200 baud:

```json
{"type":"motion","left":{"roll":0.8,"pitch":-3.2},"right":{"roll":12.5,"pitch":1.1}}
```

The bridge calibrates a neutral baseline, then maps relative wrist angles into a virtual 3D control point:

| Sensor signal | Virtual interaction |
|---|---|
| Right wrist roll | X: left / right |
| Right wrist pitch | Y: down / up |
| Left wrist pitch | Z: near / far |
| Left wrist roll | Rotation of the magnetic field / held object |
| Keyboard `M` or Magnetic Field button | Capture / release nearest object |

This is an intentional virtual mapping. MPU6050 roll/pitch are not absolute XYZ position, and this prototype does not infer finger opening or pinching. The magnetic-field toggle replaces a pinch gesture.

## Run without hardware

Python 3.10+ is recommended.

```powershell
cd telekinesis
py -m pip install -r requirements.txt
py bridge.py --demo
```

Open http://127.0.0.1:8765. Move the simulated control field and press `M` to capture/release objects.

## Run with the gloves

1. Upload the existing `firmware/left_glove/left_glove_v2.ino` to the left Nano.
2. Upload the existing `firmware/right_glove/right_glove_v2.ino` to the right Nano.
3. Upload the existing `firmware/receiver/receiver_v2.ino` to the receiver Nano.
4. Close Arduino Serial Monitor so it does not occupy the receiver COM port.
5. Run:

```powershell
py bridge.py --list-ports
py bridge.py --port COM5
```

Replace `COM5` with the receiver's port. Open http://127.0.0.1:8765.

Keep both gloves still during their firmware startup calibration. The Python bridge performs a second neutral baseline calibration after it receives at least 20 valid frames. Keep your wrists still until the UI says calibrated.

## Notes and limitations

- The first version uses the existing firmware unchanged; no new finger sensors are required.
- The right glove controls X/Y; the left glove controls virtual depth and rotation.
- The Z value is a designed interaction axis, not measured physical translation.
- The browser uses Three.js from jsDelivr, so an internet connection is needed to load the 3D library.
- The bridge binds only to `127.0.0.1`; it is not exposed to the local network.
- Magnetic capture currently selects the nearest object within a fixed interaction radius. If no object is close enough, move the field toward one and toggle magnetic mode again.
