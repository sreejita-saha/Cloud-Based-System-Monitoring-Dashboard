import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from threading import Lock
from dataclasses import dataclass, asdict
from uuid import uuid4

from flask import Flask, jsonify, request

from lib_config.config_loader import load_config
from lib_utils.logging_setup import setup_logging
from lib_blocktimer import BlockTimer
from lib_metrics_datamodel.metrics_datamodel import Device, DataSnapshot
from database import SessionLocal
from models import People, Device, Snapshot, Metric

# Resolve config path relative to this file so it works when cwd is not the project root (e.g. on PythonAnywhere)
_APP_DIR = Path(__file__).resolve().parent
config = load_config(_APP_DIR / "config.json")

CACHE_TTL_SECONDS = int(
    config.get("metrics", {}).get("cache_ttl_seconds", 30)
)

app = Flask(__name__)

# Ensure tables exist
# In a production app, use Flask-Migrate (Alembic) instead
with app.app_context():
    from database import engine
    from models import Base
    Base.metadata.create_all(engine)


_cached_snapshot: DataSnapshot | None = None
_cached_snapshot_ts: datetime | None = None
_cache_lock = Lock()


def get_cached_snapshot(
    logger: logging.Logger,
) -> tuple[DataSnapshot, bool, datetime | None, datetime | None]:
    """
    Return a cached metrics snapshot if it is fresh enough, otherwise refresh it.

    Returns:
        snapshot: The DataSnapshot instance
        used_cache: True if cache was valid and reused (cache HIT), False if refreshed (cache MISS)
        cache_created_at: When the current cached snapshot was created
        cache_expires_at: When the current cached snapshot becomes invalid
    """
    global _cached_snapshot, _cached_snapshot_ts, CACHE_TTL_SECONDS

    now = datetime.now(timezone.utc)

    with _cache_lock:
        if _cached_snapshot is not None and _cached_snapshot_ts is not None:
            age = (now - _cached_snapshot_ts).total_seconds()
            if age < CACHE_TTL_SECONDS:
                expires_at = _cached_snapshot_ts + timedelta(seconds=CACHE_TTL_SECONDS)
                logger.info(
                    "Cache HIT: using cached metrics snapshot (age=%.1fs, expires_at=%s)",
                    age,
                    expires_at.isoformat(),
                )
                return _cached_snapshot, True, _cached_snapshot_ts, expires_at

            logger.info(
                "Cache MISS: cached metrics snapshot expired (age=%.1fs), refreshing",
                age,
            )

        logger.info("Cache MISS: no valid snapshot, reading fresh metrics")
        snapshot = Device.read_PC_metrics()
        _cached_snapshot = snapshot
        _cached_snapshot_ts = now
        expires_at = now + timedelta(seconds=CACHE_TTL_SECONDS)
        return snapshot, False, _cached_snapshot_ts, expires_at


class HelloHandler:
    """
    Simple example of using self.logger inside a class.
    """

    def __init__(self) -> None:
        # Each instance gets its own logger
        self.logger = logging.getLogger(self.__class__.__name__)

    def handle(self):
        self.logger.info("Handling request to '/hello'")
        return jsonify({"message": "Hello, World!"})


hello_handler = HelloHandler()


@app.route("/hello")
def hello():
    return hello_handler.handle()


@app.route("/metrics")
def metrics():
    """
    Metrics endpoint.

    Query parameter:
      - conversion_method: 1, 2, or 3 (see below). Defaults to 0 (recommended = 3).
    """
    logger = app.logger
    conversion_method = request.args.get("conversion_method", default=0, type=int)

    logger.info("Metrics route called with conversion method %s", conversion_method)

    try:
        start_read_dt = datetime.now(timezone.utc)
        start_read_ts = start_read_dt.isoformat()

        with BlockTimer("read_metrics", logger):
            snapshot, used_cache, cache_created_at, cache_expires_at = get_cached_snapshot(
                logger
            )

            if conversion_method == 1:
                # RAW JSON string
                rest_ready = snapshot.to_json()
            elif conversion_method == 2:
                # Object => JSON String => dict
                json_string = snapshot.to_json()
                import json as _json

                rest_ready = _json.loads(json_string)
            else:
                # Object direct to dict()
                rest_ready = snapshot.to_dict()

        respond_dt = datetime.now(timezone.utc)
        respond_ts = respond_dt.isoformat()

        response_payload = {
            "status": "success",
            "data": rest_ready,
            "cache": {
                "used_cache": used_cache,
                "ttl_seconds": CACHE_TTL_SECONDS,
                "snapshot_created_at": cache_created_at.isoformat()
                if cache_created_at
                else None,
                "snapshot_expires_at": cache_expires_at.isoformat()
                if cache_expires_at
                else None,
            },
            "timestamps": {
                "start_read": start_read_ts,
                "respond": respond_ts,
            },
        }

        # Let Flask handle JSON encoding (works with datetime etc.)
        return jsonify(response_payload), 200
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Error in /metrics route: %s", exc)
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/metrics_view")
def metrics_view():
    """
    Simple HTML view for metrics, useful if JSON appears as white-on-white.
    """
    logger = app.logger
    conversion_method = request.args.get("conversion_method", default=0, type=int)

    logger.info("Metrics view called with conversion method %s", conversion_method)

    try:
        start_read_dt = datetime.now(timezone.utc)
        start_read_ts = start_read_dt.isoformat()

        with BlockTimer("read_metrics_view", logger):
            snapshot, used_cache, cache_created_at, cache_expires_at = get_cached_snapshot(
                logger
            )

            if conversion_method == 1:
                rest_ready = snapshot.to_json()
            elif conversion_method == 2:
                json_string = snapshot.to_json()
                import json as _json

                rest_ready = _json.loads(json_string)
            else:
                rest_ready = snapshot.to_dict()

        respond_dt = datetime.now(timezone.utc)
        respond_ts = respond_dt.isoformat()

        import json as _json

        payload = {
            "status": "success",
            "data": rest_ready,
            "cache": {
                "used_cache": used_cache,
                "ttl_seconds": CACHE_TTL_SECONDS,
                "snapshot_created_at": cache_created_at.isoformat()
                if cache_created_at
                else None,
                "snapshot_expires_at": cache_expires_at.isoformat()
                if cache_expires_at
                else None,
            },
            "timestamps": {
                "start_read": start_read_ts,
                "respond": respond_ts,
            },
        }
        pretty = _json.dumps(payload, indent=2)

        # High-contrast HTML page so text is always visible.
        html = f"""
<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <title>System Metrics</title>
    <style>
      body {{
        background-color: #111;
        color: #f5f5f5;
        font-family: monospace;
        white-space: pre;
        padding: 16px;
      }}
      h1 {{
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        margin-top: 0;
        margin-bottom: 16px;
      }}
      .content {{
        border: 1px solid #444;
        border-radius: 8px;
        padding: 12px;
        background-color: #000;
        overflow-x: auto;
      }}
    </style>
  </head>
  <body>
    <h1>System Metrics Snapshot</h1>
    <div class="content">{pretty}</div>
  </body>
</html>
"""
        return html, 200
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Error in /metrics_view route: %s", exc)
        return (
            "<h1>Error loading metrics view</h1>"
            f"<pre>{exc}</pre>",
            500,
            {"Content-Type": "text/html"},
        )


# -----------------------------
# In-memory "DB" for People
# -----------------------------

# @dataclass
# class Person:
#     id: str
#     name: str
#     dob: str  # keep as string like "2004-01-31" for simplicity


# _people_db: dict[str, Person] = {}
# _people_lock = Lock()


def _validate_person_payload(payload: dict, allow_partial: bool = False):
    """
    Validate request JSON body.
    If allow_partial=True (for PUT), name/dob can be optional.
    """
    if payload is None:
        return False, "Missing JSON body"

    if not isinstance(payload, dict):
        return False, "JSON body must be an object"

    if not allow_partial:
        if "name" not in payload or "dob" not in payload:
            return False, "Required fields: name, dob"

    if "name" in payload and (not isinstance(payload["name"], str) or not payload["name"].strip()):
        return False, "Field 'name' must be a non-empty string"

    if "dob" in payload and (not isinstance(payload["dob"], str) or not payload["dob"].strip()):
        return False, "Field 'dob' must be a non-empty string (example: 2004-01-31)"

    return True, None


# -----------------------------
# CRUD Endpoints
# -----------------------------

@app.route("/people", methods=["POST"])
def create_person():
    payload = request.get_json(silent=True)
    ok, err = _validate_person_payload(payload, allow_partial=False)
    if not ok:
        return jsonify({"status": "error", "message": err}), 400

    db = SessionLocal()
    try:
        person = People(
            id=str(uuid4()),
            name=payload["name"].strip(),
            dob=payload["dob"].strip(),
        )
        db.add(person)
        db.commit()
        db.refresh(person)

        return jsonify({
            "status": "success",
            "data": {
                "id": person.id,
                "name": person.name,
                "dob": person.dob,
            },
        }), 201
    finally:
        db.close()



@app.route("/people", methods=["GET"])
def get_all_people():
    db = SessionLocal()
    try:
        people = db.query(People).all()
        result = [
            {"id": p.id, "name": p.name, "dob": p.dob}
            for p in people
        ]
        return jsonify({
            "status": "success",
            "count": len(result),
            "data": result,
        }), 200
    finally:
        db.close()



@app.route("/people/<person_id>", methods=["GET"])
def get_one_person(person_id: str):
    db = SessionLocal()
    try:
        person = db.query(People).filter(People.id == person_id).first()
        if person is None:
            return jsonify({"status": "error", "message": "Person not found"}), 404

        return jsonify({
            "status": "success",
            "data": {
                "id": person.id,
                "name": person.name,
                "dob": person.dob,
            },
        }), 200
    finally:
        db.close()



@app.route("/people/<person_id>", methods=["PUT"])
def update_person(person_id: str):
    payload = request.get_json(silent=True)
    ok, err = _validate_person_payload(payload, allow_partial=True)
    if not ok:
        return jsonify({"status": "error", "message": err}), 400

    db = SessionLocal()
    try:
        person = db.query(People).filter(People.id == person_id).first()
        if person is None:
            return jsonify({"status": "error", "message": "Person not found"}), 404

        if "name" in payload:
            person.name = payload["name"].strip()
        if "dob" in payload:
            person.dob = payload["dob"].strip()

        db.commit()
        return jsonify({
            "status": "success",
            "data": {
                "id": person.id,
                "name": person.name,
                "dob": person.dob,
            },
        }), 200
    finally:
        db.close()



@app.route("/people/<person_id>", methods=["DELETE"])
def delete_person(person_id: str):
    db = SessionLocal()
    try:
        person = db.query(People).filter(People.id == person_id).first()
        if person is None:
            return jsonify({"status": "error", "message": "Person not found"}), 404

        db.delete(person)
        db.commit()
        return jsonify({"status": "success", "message": "Deleted"}), 200
    finally:
        db.close()


# -----------------------------
# Snapshot API
# -----------------------------

@app.route("/api/snapshot", methods=["POST"])
def create_snapshot():
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"status": "error", "message": "Missing JSON body"}), 400

    # Validate minimal payload
    # Expecting: { "device": { "name": "..." }, "timestamp": "...", "metrics": [ ... ] }
    if "device" not in payload or "name" not in payload["device"]:
        return jsonify({"status": "error", "message": "Missing device name"}), 400
    
    device_name = payload["device"]["name"]
    # Provide defaults if missing
    ts_str = payload.get("timestamp") # ISO string
    metrics_list = payload.get("metrics", [])

    db = SessionLocal()
    try:
        # 1. Find or Create Device
        device = db.query(Device).filter(Device.name == device_name).first()
        if not device:
            device = Device(name=device_name)
            db.add(device)
            db.commit()
            db.refresh(device)
        
        # Update last_seen
        device.last_seen = datetime.utcnow()
        
        # 2. Create Snapshot
        # Parse timestamp if provided, else default to now
        snapshot_ts = datetime.utcnow()
        if ts_str:
            try:
                # Naive parse for simplicity, ideally handle ISO8601 strictly
                snapshot_ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            except ValueError:
                pass # Fallback to now

        snapshot = Snapshot(device_id=device.id, timestamp=snapshot_ts)
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)

        # 3. Create Metrics
        new_metrics = []
        for m_data in metrics_list:
            if "name" in m_data and "value" in m_data:
                metric = Metric(
                    snapshot_id=snapshot.id,
                    name=m_data["name"],
                    value=float(m_data["value"])
                )
                new_metrics.append(metric)
        
        if new_metrics:
            db.add_all(new_metrics)
            db.commit()

        return jsonify({
            "status": "success", 
            "snapshot_id": snapshot.id,
            "device_id": device.id,
            "metrics_count": len(new_metrics)
        }), 201

    except Exception as e:
        db.rollback()
        app.logger.error(f"Error saving snapshot: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
    finally:
        db.close()


@app.route("/api/snapshots", methods=["GET"])
def get_snapshots():
    device_name = request.args.get("device_name")
    limit = request.args.get("limit", 10, type=int)

    db = SessionLocal()
    try:
        query = db.query(Snapshot).join(Device).order_by(Snapshot.timestamp.desc())

        if device_name:
            query = query.filter(Device.name == device_name)
        
        snapshots = query.limit(limit).all()

        results = []
        for s in snapshots:
            metrics_data = [
                {"name": m.name, "value": m.value} 
                for m in s.metrics
            ]
            results.append({
                "id": s.id,
                "device": s.device.name,
                "timestamp": s.timestamp.isoformat(),
                "metrics": metrics_data
            })
        
        return jsonify({"status": "success", "data": results}), 200
    finally:
        db.close()


@app.route("/api/devices", methods=["GET"])
def get_devices():
    db = SessionLocal()
    try:
        devices = db.query(Device).all()
        results = [
            {
                "id": d.id, 
                "name": d.name, 
                "first_seen": d.first_seen.isoformat() if d.first_seen else None,
                "last_seen": d.last_seen.isoformat() if d.last_seen else None
            } 
            for d in devices
        ]
        return jsonify({"status": "success", "data": results}), 200
    finally:
        db.close()


if __name__ == "__main__":
    # Set up logging and load config
    setup_logging()
    config = load_config(_APP_DIR / "config.json")

    flask_cfg = config.get("flask", {})
    host = flask_cfg.get("host", "127.0.0.1")
    port = int(flask_cfg.get("port", 8080))
    debug = bool(flask_cfg.get("debug", True))

    # Configure cache TTL from config (with a safe default)
    metrics_cfg = config.get("metrics", {})
    CACHE_TTL_SECONDS = int(metrics_cfg.get("cache_ttl_seconds", CACHE_TTL_SECONDS))

    logging.info(
        "Starting Flask app", extra={"host": host, "port": port, "debug": debug}
    )

    app.run(host=host, port=port, debug=debug)
    