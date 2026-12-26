# NetPulse — Dynamic Data Streaming and Real-Time Monitoring System

## Overview
NetPulse is a local educational network-monitoring dashboard. It reads network byte counters from the computer running the application, calculates per-second upload/download throughput, streams updates to a browser using Socket.IO, and stores samples in SQLite.

## Features
- Live upload and download speed (KB/s)
- Total bytes received and sent (MB)
- Active network interface selection
- Live Chart.js bandwidth graph
- Threshold-based alerts
- SQLite history table
- Start/stop monitoring controls

## Requirements
- Python 3.10 or later
- Internet connection for the CDN-hosted Chart.js and Socket.IO browser libraries (or download those libraries locally for offline use)

## Setup (Windows)
1. Extract the project ZIP.
2. Open the extracted folder in VS Code or Command Prompt.
3. Create a virtual environment:
   `py -m venv venv`
4. Activate it:
   `venv\Scripts\activate`
5. Install packages:
   `py -m pip install -r requirements.txt`
6. Run:
   `py app.py`
7. Open `http://127.0.0.1:5000` in your browser.

## Setup (macOS / Linux)
1. `python3 -m venv venv`
2. `source venv/bin/activate`
3. `python -m pip install -r requirements.txt`
4. `python app.py`
5. Open `http://127.0.0.1:5000`.

## How it works
1. psutil reads operating-system network interface byte counters.
2. The backend calculates the difference between consecutive samples.
3. Flask-SocketIO emits a JSON update once per second.
4. JavaScript updates metric cards and the Chart.js graph.
5. Each sample is saved to `network_monitor.db` (created automatically).

## Configuration
Edit `ALERT_DOWNLOAD_KBPS` and `ALERT_UPLOAD_KBPS` near the top of `app.py` to change alert thresholds. Values are in KB/s.

## Project limitations and safety
- This version monitors only the computer on which the app runs; it does not scan other devices or inspect packet contents.
- Throughput is calculated from interface counters and can include background system traffic.
- The selected interface is the first active non-loopback interface reported by the operating system. If multiple adapters are active, verify the displayed interface.
- Use only on a computer/network you own or are authorized to monitor.
- For a classroom demo, open the dashboard and generate ordinary network activity (for example, load a website) to see the graph respond.

## Troubleshooting
- If `psutil` cannot identify an active interface, check that Wi-Fi/Ethernet is connected.
- If port 5000 is busy, change `port=5000` in `app.py` to another available port.
- If the page loads but the chart does not, check internet access for the CDN scripts.
- On Windows, run the terminal normally; administrator privileges are not required for these interface counters.

## Future enhancements
- User authentication and roles
- Export history to CSV
- Configurable alert thresholds in the UI
- Multiple authorized monitoring agents
- Deployment on a private server with authentication and HTTPS
