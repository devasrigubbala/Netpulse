
const socket = io();

const chart = new Chart(
    document.getElementById("trafficChart"),
    {
        type: "line",
        data: {
            labels: [],
            datasets: [
                {
                    label: "Download KB/s",
                    data: [],
                    borderColor: "#3476ed",
                    tension: 0.35
                },
                {
                    label: "Upload KB/s",
                    data: [],
                    borderColor: "#8655e9",
                    tension: 0.35
                }
            ]
        },
        options: {
            responsive: true,
            animation: false,
            scales: { y: { beginAtZero: true } }
        }
    }
);

socket.on("connect", () => {
    document.getElementById("stateText").textContent = "Connected";
});

socket.on("disconnect", () => {
    document.getElementById("stateText").textContent = "Disconnected";
});

socket.on("network_update", data => {
    document.getElementById("download").textContent =
        Number(data.download_kbps || 0).toFixed(2);

    document.getElementById("upload").textContent =
        Number(data.upload_kbps || 0).toFixed(2);

    document.getElementById("received").textContent =
        Number(data.received_mb || 0).toFixed(2);

    document.getElementById("sent").textContent =
        Number(data.sent_mb || 0).toFixed(2);

    document.getElementById("updatedAt").textContent =
        data.timestamp || new Date().toLocaleTimeString();

    document.getElementById("interfaceName").textContent =
        data.interface || "Unknown";

    chart.data.labels.push(new Date().toLocaleTimeString());
    chart.data.datasets[0].data.push(Number(data.download_kbps || 0));
    chart.data.datasets[1].data.push(Number(data.upload_kbps || 0));

    if (chart.data.labels.length > 60) {
        chart.data.labels.shift();
        chart.data.datasets.forEach(d => d.data.shift());
    }

    chart.update();
});

async function monitoringAction(action) {
    const response = await fetch(`/api/monitoring/${action}`, {
        method: "POST"
    });
    const result = await response.json();

    document.getElementById("stateText").textContent =
        result.monitoring ? "Monitoring Active" : "Monitoring Stopped";
}

document.getElementById("startBtn").onclick =
    () => monitoringAction("start");

document.getElementById("stopBtn").onclick =
    () => monitoringAction("stop");

document.getElementById("refreshHistory").onclick = async () => {
    const response = await fetch("/api/history");
    const data = await response.json();

    const body = document.getElementById("historyBody");
    body.innerHTML = "";

    data.forEach(item => {
        const row = document.createElement("tr");

        [
            item.timestamp,
            item.interface,
            item.download_kbps,
            item.upload_kbps,
            item.received_mb,
            item.sent_mb
        ].forEach(value => {
            const cell = document.createElement("td");
            cell.textContent = value ?? "-";
            row.appendChild(cell);
        });

        body.appendChild(row);
    });

    if (!data.length) {
        body.innerHTML =
            '<tr><td colspan="6" class="empty">No measurements yet</td></tr>';
    }
};

socket.on("network_alert", data => {
    const list = document.getElementById("alertList");
    const item = document.createElement("div");
    item.className = "alert-item";
    item.textContent = `${data.timestamp}: ${data.message}`;
    list.prepend(item);
});

// Load previously saved alerts
async function loadSavedAlerts() {
    try {
        const response = await fetch("/api/alerts");
        const alerts = await response.json();

        const list = document.getElementById("alertList");
        list.innerHTML = "";

        alerts.forEach(data => {
            const item = document.createElement("div");
            item.className = "alert-item";
            item.textContent = data.timestamp + " - " + data.message;
            list.appendChild(item);
        });
    } catch (error) {
        console.error("Could not load alerts:", error);
    }
}

// Receive new alerts in real time
socket.on("network_alert", data => {
    const list = document.getElementById("alertList");
    const item = document.createElement("div");
    item.className = "alert-item";
    item.textContent = data.timestamp + " - " + data.message;
    list.prepend(item);
});

// Load saved alerts when page opens
loadSavedAlerts();
async function checkBrowserConnection() {
    try {
        const response = await fetch("/api/ping");
        const data = await response.json();

        if (data.status === "success") {
            console.log("NetPulse browser connection is active");
        }
    } catch (error) {
        console.error("Browser connection failed:", error);
    }
}

checkBrowserConnection();
async function runBrowserSpeedTest() {
    const startTime = performance.now();

    try {
        const response = await fetch(
            "/api/speed-test?t=" + Date.now(),
            { cache: "no-store" }
        );

        if (!response.ok) {
            throw new Error("Speed test failed");
        }

        const data = await response.arrayBuffer();
        const endTime = performance.now();

        const seconds = (endTime - startTime) / 1000;
        const mb = data.byteLength / (1024 * 1024);
        const speed = (mb * 8) / seconds;

        document.getElementById("browserSpeed").textContent =
    speed.toFixed(2);
document.getElementById("stateText").textContent =
    "Browser speed test completed";
    } catch (error) {
        console.error("Speed test error:", error);
    }
}

runBrowserSpeedTest();
