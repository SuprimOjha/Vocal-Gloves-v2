# VOCAL GLOVES V2
### A Wireless Gesture-Controlled Human–Computer Interaction System

Vocal Gloves V2 is a wearable motion-based interaction project that translates hand movements into digital commands. It combines embedded electronics, wireless communication, Python, and a browser-based interface to demonstrate an alternative way of interacting with computers.

Our current demonstration is a glove-controlled car racing simulation in which the user steers a virtual car using movements of their right wrist.

> **Project status:** Working prototype — right-hand motion-controlled racing demonstration.

---

## 1. Project Overview

Traditional computer games depend on keyboards, mice, and physical controllers. Vocal Gloves explores another approach: using natural hand movements as an input method.

The system captures wrist movement using an MPU6050 motion sensor, processes the sensor readings through an Arduino Nano, and transmits the information wirelessly to a receiver. A Python application receives the data and forwards it to a browser-based application.

The racing simulation converts those movements into steering and speed-control commands.

### Main objectives

- Build a wearable gesture-based input device.
- Capture hand orientation and motion using an IMU sensor.
- Establish wireless communication between the glove and computer.
- Process real-time motion data using Python.
- Control an interactive racing simulation without a conventional game controller.
- Explore alternative human-computer interaction methods.

---

## 2. Hardware Components

| Component | Purpose |
|---|---|
| Arduino Nano | Microcontroller for reading and processing sensor data |
| MPU6050 | Six-axis accelerometer and gyroscope for motion sensing |
| nRF24L01 | Wireless communication between transmitter and receiver |
| Receiver Arduino Nano | Receives wireless motion data and forwards it to the computer |
| USB connection | Serial communication between receiver and computer |
| Glove | Wearable platform for the motion sensor and electronics |

### Motion sensor

The MPU6050 combines:
- Three-axis accelerometer.
- Three-axis gyroscope.

It provides motion and orientation-related measurements along three axes.

These measurements are used to determine how the user's wrist moves.

### Wireless communication

The nRF24L01 modules establish the wireless connection between the glove and the receiver. This removes the need for a direct cable between the wearable glove and the computer.

---

## 3. System Architecture

The project uses a hardware-to-software communication pipeline.

```text
        RIGHT-HAND GLOVE
              |
          MPU6050
              |
        Arduino Nano
              |
          nRF24L01
              |
       WIRELESS LINK
              |
          nRF24L01
              |
        Receiver Nano
              |
        USB Serial
              |
        PYTHON BRIDGE
              |
          FastAPI
              |
          WebSocket
              |
       BROWSER APPLICATION
              |
       RACING SIMULATION
```

### Data flow

1. The MPU6050 captures wrist motion.
2. The transmitter Arduino reads and processes the sensor information.
3. The nRF24L01 sends the motion data wirelessly.
4. The receiver Arduino receives the transmitted information.
5. The receiver sends the data to the computer through USB serial communication.
6. The Python bridge reads the serial data.
7. FastAPI and WebSockets make the latest motion state available to the browser.
8. The racing application uses the motion values to control the virtual car.

---

## 4. Software Technologies

| Technology | Role |
|---|---|
| C/C++ | Embedded programming for Arduino |
| Arduino | Microcontroller development |
| Python | Hardware-to-application communication bridge |
| FastAPI | Python web application framework |
| WebSockets | Real-time communication with the browser |
| HTML | Racing interface structure |
| CSS | Interface styling |
| JavaScript | Game logic and motion-based controls |
| Canvas | Browser-based game rendering |

---

## 5. Racing Simulation

The racing simulation is our first practical demonstration of the Vocal Gloves interaction system.

It is served as a standalone browser page through the Python application.

### Gesture controls

| Hand movement | Game response |
|---|---|
| Wrist movement to the left | Steer left |
| Wrist movement to the right | Steer right |
| Configured forward/backward wrist tilt | Speed response, including acceleration or braking |

The exact response depends on the motion mapping implemented in the game.

### Game features

- Real-time glove-based steering.
- Motion-based speed control.
- Keyboard controls as an alternative input method.
- Racing track and obstacles.
- Speed and distance information.
- Lap progression.
- Pause and restart functionality.

The racing simulation demonstrates how sensor measurements can be transformed into interactive digital actions.

---

## 6. Project Structure

The relevant project files include:

```text
Vocal-Gloves-v2/
│
├── firmware/
│   └── right_glove/
│       └── right_glove/
│           └── ...
│
├── telekinesis/
│   ├── bridge.py
│   ├── index.html
│   ├── racing.html
│   ├── requirements.txt
│   └── test_bridge.py
│
├── vocal_gloves_game.py
│
└── README.md
```

**Important files:**

- `firmware/`: Embedded firmware for the glove hardware.
- `telekinesis/bridge.py`: Python communication server and browser routes.
- `telekinesis/index.html`: Existing main interface.
- `telekinesis/racing.html`: Standalone racing simulation.
- `telekinesis/requirements.txt`: Python dependencies.
- `telekinesis/test_bridge.py`: Bridge-related testing.
- `vocal_gloves_game.py`: Additional game application code.

The racing simulation is separate from the existing main interface. The existing `index.html` is not required to be modified to run the racing game.

---

## 7. Installation and Setup

### Requirements

- Windows, Linux, or macOS computer.
- Python installed.
- Arduino IDE or PlatformIO for firmware development.
- Required Arduino hardware.
- USB data cable for the receiver.
- Browser with WebSocket support.

### Step 1 — Clone the repository

```bash
git clone https://github.com/SuprimOjha/Vocal-Gloves-v2.git
cd Vocal-Gloves-v2
```

### Step 2 — Create a Python virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
.venv\Scripts\Activate.ps1
```

### Step 3 — Install Python dependencies

```powershell
pip install -r telekinesis\requirements.txt
```

### Step 4 — Connect the hardware

1. Upload the appropriate firmware to the glove transmitter.
2. Upload the receiver firmware to the receiver Arduino.
3. Connect the receiver to the computer using USB.
4. Identify the receiver's serial port.

To list available PlatformIO devices:

```powershell
pio device list
```

Replace `COM7` in the next command with the actual receiver port on your computer.

### Step 5 — Start the Python bridge

```powershell
python telekinesis\bridge.py --port COM7
```

The server should display its local address:

```text
Telekinesis interface: http://127.0.0.1:8765
Press Ctrl+C to stop.
```

### Step 6 — Open the racing simulation

Open this address in your browser:

```text
http://127.0.0.1:8765/racing
```

The game should load and receive motion data through the bridge.

---

## 8. Motion Data Communication

The receiver communicates motion information to the Python application using serial data.

An example of the expected JSON message format is:

```json
{
  "type": "motion",
  "left": {
    "roll": 0.00,
    "pitch": 0.00
  },
  "right": {
    "roll": 12.50,
    "pitch": 8.20
  }
}
```

The Python bridge parses the incoming information and exposes the right-hand motion values to the browser.

The browser application uses the latest received values to update the game controls.

The bridge maintains a real-time communication connection using WebSockets, allowing the game to react to incoming sensor updates without repeatedly refreshing the page.

---

## 9. Why This Project Matters

Vocal Gloves explores a different approach to human-computer interaction.

Instead of relying exclusively on conventional input devices, it demonstrates how wearable sensors can translate physical movement into digital commands.

Potential application areas include:

- Gesture-controlled gaming.
- Interactive simulations.
- Robotics interfaces.
- Experimental virtual and augmented reality controls.
- Alternative computer input systems.
- Research into wearable human-computer interaction.

These are potential future applications, not claims that every application is already implemented.

---

## 10. Current Limitations

The current prototype is an early-stage gesture-control system.

Its limitations include:

- The current racing demonstration uses one hand.
- The system primarily relies on wrist orientation and motion.
- It does not currently provide full finger-level gesture recognition.
- Sensor calibration and drift can affect control consistency.
- Wireless communication and serial processing can introduce latency.
- The racing simulation is a demonstration environment rather than a complete commercial game.

---

## 11. Future Development

Our planned improvements include:

1. **Improved calibration:** More consistent control across different users and hand positions.
2. **Advanced gesture recognition:** Recognizing more complex hand movements.
3. **Machine learning:** Exploring trained models for classifying motion patterns.
4. **Dual-hand interaction:** Combining left- and right-hand inputs.
5. **Expanded applications:** Testing the system with additional simulations and robotic interfaces.
6. **Performance improvements:** Reducing communication latency and improving responsiveness.
7. **Hardware optimization:** Improving the wearable design, portability, and power management.

---

## 12. Project Philosophy

We believe computers should provide more natural ways for humans to interact with digital environments.

Vocal Gloves is our attempt to explore that idea through wearable electronics, wireless communication, and real-time software.

The racing simulation is our first working demonstration, but the underlying technology is designed to explore possibilities beyond gaming.

---

## 13. Authors and Contributors

**Project:** Vocal Gloves V2

**Repository:** [SuprimOjha/Vocal-Gloves-v2](https://github.com/SuprimOjha/Vocal-Gloves-v2)

Developed as a wearable gesture-based human-computer interaction prototype.

---

## License

Add your chosen open-source license here before distributing the project publicly.
