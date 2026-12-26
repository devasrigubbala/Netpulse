
from app import app, socketio, init_db, monitor_loop

init_db()
socketio.start_background_task(monitor_loop)
