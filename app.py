import os, time, sqlite3, threading, socket
from datetime import datetime
import psutil
from flask import Flask, render_template, jsonify
from flask_socketio import SocketIO

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "network_monitor.db")
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-for-local-use")
socketio = SocketIO(app, cors_allowed_origins=[], async_mode="threading")

monitoring = True
monitor_lock = threading.Lock()
previous = None
latest = {"download_kbps": 0.0, "upload_kbps": 0.0, "received_mb": 0.0,
          "sent_mb": 0.0, "interface": "Loading", "timestamp": ""}
ALERT_DOWNLOAD_KBPS = 5000.0
ALERT_UPLOAD_KBPS = 3000.0

def db():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS samples (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            interface TEXT NOT NULL,
            download_kbps REAL NOT NULL,
            upload_kbps REAL NOT NULL,
            received_mb REAL NOT NULL,
            sent_mb REAL NOT NULL
        )""")

        con.execute("""CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )""")


def choose_interface():
    stats = psutil.net_if_stats()
    counters = psutil.net_io_counters(pernic=True)
    candidates = [name for name in counters if name in stats and stats[name].isup]
    # Prefer a non-loopback interface; fall back to any active interface.
    non_loopback = [n for n in candidates if n.lower() not in ("lo", "loopback")]
    return (non_loopback or candidates or list(counters.keys()) or [None])[0]

def sample_network():
    global previous, latest
    interface = choose_interface()
    all_counters = psutil.net_io_counters(pernic=True)
    counter = all_counters.get(interface) if interface else psutil.net_io_counters()
    now = time.time()
    if counter is None:
        return None
    if previous is None or previous["interface"] != interface:
        down = up = 0.0
    else:
        elapsed = max(now - previous["time"], 0.001)
        down = max(counter.bytes_recv - previous["recv"], 0) / elapsed / 1024
        up = max(counter.bytes_sent - previous["sent"], 0) / elapsed / 1024
    previous = {"time": now, "recv": counter.bytes_recv, "sent": counter.bytes_sent, "interface": interface}
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    latest = {
        "download_kbps": round(down, 2), "upload_kbps": round(up, 2),
        "received_mb": round(counter.bytes_recv / (1024 ** 2), 2),
        "sent_mb": round(counter.bytes_sent / (1024 ** 2), 2),
        "interface": interface or "Unknown", "timestamp": timestamp
    }
    with db() as con:
        con.execute("""INSERT INTO samples(timestamp, interface, download_kbps, upload_kbps, received_mb, sent_mb)
                       VALUES(?,?,?,?,?,?)""",
                    (timestamp, latest["interface"], down, up, latest["received_mb"], latest["sent_mb"]))
    return latest

def monitor_loop():
    global monitoring
    while True:
        with monitor_lock:
            active = monitoring
        if active:
            data = sample_network()
            if data:
                socketio.emit("network_update", data)
                alerts = []
                if data["download_kbps"] > ALERT_DOWNLOAD_KBPS:
                    alerts.append("Download traffic is above the configured threshold.")
                if data["upload_kbps"] > ALERT_UPLOAD_KBPS:
                    alerts.append("Upload traffic is above the configured threshold.")
                for message in alerts:
                    with db() as con:
                        con.execute(
                            "INSERT INTO alerts (message, timestamp) VALUES (?, ?)",
                            (message, data["timestamp"])
                        )
                    socketio.emit(
                        "network_alert",
                        {"message": message, "timestamp": data["timestamp"]}
                    )
        socketio.sleep(1)
@app.get("/api/ping")
@app.get("/api/speed-test")
def speed_test():
    from flask import Response

    size = 1024 * 1024  # 1 MB test data
    return Response(
        b"0" * size,
        mimetype="application/octet-stream",
        headers={"Cache-Control": "no-store"}
    )
def ping():
    return jsonify({
        "status": "success",
        "message": "NetPulse browser connection is active"
    })
@app.route("/")
@app.get("/api/speed-test")
def speed_test():
    from flask import Response

    size = 1024 * 1024  # 1 MB test data
    return Response(
        b"0" * size,
        mimetype="application/octet-stream",
        headers={"Cache-Control": "no-store"}
    )
def index():
    return render_template("index.html")

@app.get("/api/status")
def status():
    with monitor_lock:
        active = monitoring
    return jsonify({"monitoring": active, "latest": latest,
                    "hostname": socket.gethostname(),
                    "download_threshold_kbps": ALERT_DOWNLOAD_KBPS,
                    "upload_threshold_kbps": ALERT_UPLOAD_KBPS})

@app.get("/api/history")
def history():
    with db() as con:
        rows = con.execute("SELECT * FROM samples ORDER BY id DESC LIMIT 60").fetchall()
    return jsonify([dict(r) for r in reversed(rows)])

@app.get("/api/alerts")
def get_alerts():
    with db() as con:
        rows = con.execute(
            "SELECT * FROM alerts ORDER BY id DESC LIMIT 50"
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.post("/api/monitoring/<action>")
def set_monitoring(action):
    global monitoring, previous
    if action not in ("start", "stop"):
        return jsonify({"error": "Use start or stop"}), 400
    with monitor_lock:
        monitoring = action == "start"
        previous = None
    return jsonify({"monitoring": monitoring})

@socketio.on("connect")
def on_connect():
    socketio.emit("network_update", latest)

if __name__ == "__main__":
    init_db()
    socketio.start_background_task(monitor_loop)
    print("Open http://127.0.0.1:5000 in your browser")
    socketio.run(app, host="127.0.0.1", port=5000, debug=False, allow_unsafe_werkzeug=True)
