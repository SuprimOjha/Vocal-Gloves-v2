# Vocal Gloves V2 — Motion-Controlled Gaming

Vocal Gloves V2 adds a PC gaming mode to the two-glove MPU6050 + nRF24L01 hardware. The Arduino transmitters stream wrist orientation to a USB receiver, and the Python application maps those movements to a virtual Xbox 360 controller for games such as Forza Horizon.

This is an experimental controller. It has not yet been tested on your physical hardware; tune and validate it before relying on it in-game.

## System architecture

\`\`\`text
LEFT GLOVE                                  RIGHT GLOVE
Arduino Nano                               Arduino Nano
MPU6050                                    MPU6050
nRF24L01                                   nRF24L01
    \\                                          /
     \\----------- 2.4 GHz nRF24L01 ----------/
                         |
                         v
                  RECEIVER NANO
                  nRF24L01 module
                         |
                       USB
                         |
                         v
                Python game bridge
                         |
               Virtual Xbox controller
                         |
                         v
                    Forza Horizon
\`\`\`

## Repository structure

- \`firmware/left_glove/left_glove_v2.ino\` — left glove sensor, calibration and transmitter.
- \`firmware/right_glove/right_glove_v2.ino\` — right glove sensor, calibration and transmitter.
- \`firmware/receiver/receiver_v2.ino\` — USB receiver; emits JSON telemetry.
- \`vocal_gloves_game.py\` — Python serial-to-Xbox controller bridge.
- \`requirements.txt\` — Python dependencies.
- \`config.example.json\` — example tuning values.
- \`protocol/example_motion.jsonl\` — sample receiver data.

## Hardware and wiring

The firmware retains the original project's pin assignments.

### Each glove (Arduino Nano)

| Module | Module pin | Nano pin |
|---|---|---|
| MPU6050 | VCC | 5V only if your breakout board supports 5V; otherwise 3.3V |
| MPU6050 | GND | GND |
| MPU6050 | SDA | A4 |
| MPU6050 | SCL | A5 |
| nRF24L01 | VCC | **3.3V regulated supply** |
| nRF24L01 | GND | GND |
| nRF24L01 | CE | D9 |
| nRF24L01 | CSN/CS | D10 |
| nRF24L01 | SCK | D13 |
| nRF24L01 | MOSI | D11 |
| nRF24L01 | MISO | D12 |

Additional left glove controls:

| Component | Nano pin |
|---|---|
| Enable/disable button | D4 to GND (internal pull-up enabled) |
| Status LED | D3 |

The right glove's D4 button is retained as an input pin for hardware compatibility but is not used in gaming mode.

### Receiver (Arduino Nano)

| nRF24L01 pin | Nano pin |
|---|---|
| VCC | **3.3V regulated supply** |
| GND | GND |
| CE | D9 |
| CSN/CS | D10 |
| SCK | D13 |
| MOSI | D11 |
| MISO | D12 |

Connect the receiver Nano to the PC using USB. The receiver gaming firmware does not use the DFPlayer Mini or SD card.

**Power warning:** Never power an nRF24L01 directly from 5V. Use a stable 3.3V regulator with adequate peak current and a 10–47 µF capacitor close to the radio's VCC/GND pins. Keep wiring short. All grounds in each glove must be common. Check the voltage requirements of your specific MPU6050 breakout board before powering it.

## Arduino IDE setup and upload

1. Install the Arduino IDE.
2. In Library Manager, install **RF24 by TMRh20**.
3. Select the correct Nano board and processor/bootloader option for your particular Nano.
4. Connect only the left glove Nano by USB.
5. Open \`firmware/left_glove/left_glove_v2.ino\`, select its COM port and upload.
6. Connect the right glove Nano and upload \`firmware/right_glove/right_glove_v2.ino\`.
7. Connect the receiver Nano and upload \`firmware/receiver/receiver_v2.ino\`.
8. Power both gloves and receiver. Keep each glove still in its natural neutral position during its startup calibration.

Each glove calibrates independently. Avoid moving the glove for the short calibration period after powering it on.

## Radio protocol

The transmitters send a compact 7-byte binary packet:

| Field | Type | Description |
|---|---|---|
| type | uint8 | 1 = motion, 2 = left master state |
| handID | uint8 | 1 = left, 2 = right |
| sequence | uint8 | Per-transmitter packet counter |
| pitchCentiDeg | int16 | Pitch in hundredths of a degree |
| rollCentiDeg | int16 | Roll in hundredths of a degree |

The left and right transmitters use the same radio address, channel 100, 250 kbps data rate and RF24 library. Their nominal 50 Hz transmission schedules are staggered by 10 ms to reduce packet collisions. The receiver sends a new serial frame at up to 50 Hz when it has recent data from both gloves.

## USB serial protocol

The receiver emits one JSON object per line at 115200 baud:

\`\`\`json
{"type":"motion","left":{"roll":0.8,"pitch":-3.2},"right":{"roll":12.5,"pitch":1.1}}
\`\`\`

The angles are absolute orientation values in degrees. The Python bridge collects a neutral baseline at startup and subtracts it.

The receiver emits no startup banners or debug messages on USB serial, because the Python program expects JSON lines only. If either glove stops sending or the left master switch disables gaming, the receiver stops producing motion frames. The Python timeout then releases all virtual controller inputs.

## Python installation (Windows)

1. Install Python 3.10 or newer.
2. Install the ViGEmBus driver from [Nefarius ViGEmBus releases](https://github.com/nefarius/ViGEmBus/releases). \`vgamepad\` uses this driver to create an Xbox 360 virtual controller.
3. Clone the repository and open PowerShell in its folder.
4. Install dependencies:

\`\`\`powershell
py -m pip install -r requirements.txt
\`\`\`

5. Connect the receiver Nano to USB. Close Arduino Serial Monitor and any other program using the receiver COM port.

List serial ports:

\`\`\`powershell
py vocal_gloves_game.py --list-ports
\`\`\`

First test the data without gamepad output:

\`\`\`powershell
py vocal_gloves_game.py --port COM5 --monitor-only
\`\`\`

Replace \`COM5\` with your receiver's actual port. Once the monitor values respond correctly to hand movement, start the controller:

\`\`\`powershell
py vocal_gloves_game.py --port COM5
\`\`\`

Keep both gloves in the intended neutral driving pose during the two-second calibration at startup.

## Default game controls

| Movement | Virtual Xbox input |
|---|---|
| Right wrist roll left/right | Left stick steering |
| Left wrist pitch forward | Right trigger (accelerator) |
| Left wrist pitch backward | Left trigger (brake) |
| Left wrist roll past threshold | A button (handbrake) |

The exact direction depends on the sensor's orientation and how the gloves are worn. Use the inversion options if needed:

\`\`\`powershell
py vocal_gloves_game.py --port COM5 --steer-invert
py vocal_gloves_game.py --port COM5 --throttle-invert
py vocal_gloves_game.py --port COM5 --deadzone 0.06
\`\`\`

Press Ctrl+C to stop the bridge. It releases the virtual controller inputs on exit. The 200 ms telemetry timeout also releases inputs if data stops arriving.

## Troubleshooting

- **MPU6050 not detected:** check SDA=A4, SCL=A5, common ground and the breakout board's supply voltage.
- **nRF24L01 not detected / packets missing:** verify CE=D9, CSN=D10, SPI pins, 3.3V supply and local decoupling capacitor. Do not use 5V on the radio.
- **Receiver gets no frames:** check all radios use channel 100, 250 kbps, the same address and RF24 packet structure. Keep the radios away from USB 3.0 noise and test at short range first.
- **Python calibration fails:** both transmitters must be powered and the receiver must be receiving fresh packets from both gloves. Use \`--monitor-only\` to diagnose.
- **No Xbox controller appears:** confirm ViGEmBus is installed and restart Windows.
- **Wrong steering/pedal direction:** use the inversion options.
- **Unstable values:** secure the MPU6050 firmly, recalibrate while motionless, and adjust smoothing/deadzone in the Python options.

## Limitations and safety

- The MPU6050 measures wrist orientation, not finger bending or actual pedal force.
- Accelerometer readings can be affected by rapid linear acceleration; the complementary filter reduces some noise/drift but is not perfect.
- nRF24 packets can be lost due to interference, power instability or collisions. The receiver and Python timeout are designed to fail neutral rather than hold an input indefinitely.
- 100% accuracy cannot be guaranteed. Test steering response, packet loss, latency and neutral stability on your actual build.
- This is a game controller only. Never use it to control a real vehicle.

## License

No license has been selected yet. Add a license before redistributing this project.


## Telekinesis Lab (single right-glove control)

The `telekinesis/` folder is a standalone HTML + Python application. It does **not** contain a Node.js/Vite project or a `package.json`; do not run `npm install` or `npm run dev` there.

From the repository root in PowerShell:

```powershell
py -m pip install -r telekinesis/requirements.txt
py telekinesis/bridge.py --demo
```

Open http://127.0.0.1:8765. For real hardware, use `py telekinesis/bridge.py --list-ports`, then start it with `py telekinesis/bridge.py --port COM5` (replace COM5 with the receiver's port). See [telekinesis/README.md](telekinesis/README.md) for the complete instructions and controls.

The 3D scene uses right wrist roll and pitch; Q/E adjust depth and M toggles magnetic capture. The updated receiver firmware supports right-glove-only telemetry for this mode; the left glove remains available for two-glove racing.
