"""QuickLyft — Application Entry Point"""
import os
from app import create_app, socketio

config_name = os.environ.get("FLASK_ENV", "development")
app = create_app(config_name)

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 5000))
    debug = config_name == "development"
    print(f"🚀 QuickLyft starting on http://{host}:{port} [{config_name}]")
    socketio.run(app, host=host, port=port, debug=debug)
