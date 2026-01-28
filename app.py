import logging
from datetime import datetime, timezone

from flask import Flask, jsonify, request

from lib_config.config_loader import load_config
from lib_utils.logging_setup import setup_logging
from lib_blocktimer import BlockTimer
from lib_metrics_datamodel.metrics_datamodel import Device

app = Flask(__name__)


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
        start_read_ts = datetime.now(timezone.utc).isoformat()

        with BlockTimer("read_metrics", logger):
            snapshot = Device.read_PC_metrics()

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

        respond_ts = datetime.now(timezone.utc).isoformat()

        response_payload = {
            "status": "success",
            "data": rest_ready,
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
        start_read_ts = datetime.now(timezone.utc).isoformat()

        with BlockTimer("read_metrics_view", logger):
            snapshot = Device.read_PC_metrics()

            if conversion_method == 1:
                rest_ready = snapshot.to_json()
            elif conversion_method == 2:
                json_string = snapshot.to_json()
                import json as _json

                rest_ready = _json.loads(json_string)
            else:
                rest_ready = snapshot.to_dict()

        respond_ts = datetime.now(timezone.utc).isoformat()

        import json as _json

        payload = {
            "status": "success",
            "data": rest_ready,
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


if __name__ == "__main__":
    # Set up logging and load config
    setup_logging()
    config = load_config()

    flask_cfg = config.get("flask", {})
    host = flask_cfg.get("host", "127.0.0.1")
    port = int(flask_cfg.get("port", 8080))
    debug = bool(flask_cfg.get("debug", True))

    logging.info(
        "Starting Flask app", extra={"host": host, "port": port, "debug": debug}
    )

    app.run(host=host, port=port, debug=debug)
    
