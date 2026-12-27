from app import app, socketio, init_db, monitor_loop

init_db()

@app.before_request
def start_monitoring():
    global monitoring_started
    if not getattr(app, "monitoring_started", False):
        app.monitoring_started = True
        socketio.start_background_task(monitor_loop)
