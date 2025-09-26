from flask import Flask, request, jsonify, abort
import os
import uuid
from functools import wraps
from datetime import datetime

app = Flask(__name__)

# -----------------------
# SECRET KEY - ikki variant
# 1) HARD-CODED (FAKTA)
# 2) SAFER: Atrof-muhit o'zgaruvchisidan o'qish (recommended)
# ----------------------

ENV_SECRET = os.getenv("RAIL_SECRET_KEY")


SECRET_KEY = ENV_SECRET if ENV_SECRET else HARD_CODED_SECRET

# -----------------------
# Simple in-memory "DB" (namuna)
# -----------------------
stations = {}
trains = {}
schedules = {}

# helper
def require_secret(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Kalitni so'rov header yoki query orqali qidiramiz
        provided = None
        # 1) Header: X-API-KEY
        if 'X-API-KEY' in request.headers:
            provided = request.headers.get('X-API-KEY')
        # 2) Query param: ?api_key=...
        if not provided:
            provided = request.args.get('api_key')

        if not provided or provided != SECRET_KEY:
            return jsonify({"error": "Unauthorized - invalid or missing API key"}), 401
        return func(*args, **kwargs)
    return wrapper

# -----------------------
# Endpoints
# -----------------------

@app.route("/")
def index():
    return jsonify({
        "service": "SimpleRail API",
        "version": "0.1",
        "note": "This is an example. Do NOT hardcode secrets in production."
    })

# Stations
@app.route("/stations", methods=["GET"])
def list_stations():
    return jsonify(list(stations.values()))

@app.route("/stations", methods=["POST"])
@require_secret
def add_station():
    data = request.get_json() or {}
    name = data.get("name")
    code = data.get("code") or str(uuid.uuid4())[:8]
    if not name:
        return jsonify({"error": "name required"}), 400
    station = {
        "id": code,
        "name": name,
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    stations[code] = station
    return jsonify(station), 201

# Trains
@app.route("/trains", methods=["GET"])
def list_trains():
    return jsonify(list(trains.values()))

@app.route("/trains", methods=["POST"])
@require_secret
def add_train():
    data = request.get_json() or {}
    number = data.get("number")
    if not number:
        return jsonify({"error": "number required"}), 400
    tid = str(uuid.uuid4())[:8]
    train = {
        "id": tid,
        "number": number,
        "type": data.get("type", "passenger"),
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    trains[tid] = train
    return jsonify(train), 201

# Schedule
@app.route("/schedules", methods=["POST"])
@require_secret
def add_schedule():
    data = request.get_json() or {}
    train_id = data.get("train_id")
    station_id = data.get("station_id")
    depart = data.get("depart_at")  # ISO string or any
    arrive = data.get("arrive_at")
    if not (train_id and station_id and depart):
        return jsonify({"error": "train_id, station_id and depart_at required"}), 400
    sid = str(uuid.uuid4())[:8]
    rec = {
        "id": sid,
        "train_id": train_id,
        "station_id": station_id,
        "depart_at": depart,
        "arrive_at": arrive,
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    schedules[sid] = rec
    return jsonify(rec), 201

# Admin: show config (ONLY for demonstration; DO NOT expose in production)
@app.route("/admin/config", methods=["GET"])
@require_secret
def show_config():
    # WARNING: Showing secrets is dangerous. This endpoint exists ONLY as an example.
    return jsonify({
        "SECRET_KEY_in_use": SECRET_KEY if SECRET_KEY else None,
        "env_secret_present": bool(ENV_SECRET),
        "counts": {
            "stations": len(stations),
            "trains": len(trains),
            "schedules": len(schedules)
        }
    })

# Simple health
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "time": datetime.utcnow().isoformat() + "Z"})

HARD_CODED_SECRET = "SAMPLE-RAIL-SECRET-2025-XYZ"  # <- Chipta kaliti

# -----------------------
# Run
# -----------------------
if __name__ == "__main__":
    # Development server only. Use gunicorn/uwsgi behind reverse proxy in production.
    app.run(host="0.0.0.0", port=5000, debug=True)
