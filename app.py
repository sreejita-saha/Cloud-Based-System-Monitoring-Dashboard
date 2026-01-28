import logging
from datetime import datetime, timezone

from flask import Flask, jsonify, request

from lib_config.config_loader import load_config
from lib_utils.logging_setup import setup_logging
from lib_utils.blocktimer import BlockTimer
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

        return (
            jsonify(
                {
                    "status": "success",
                    "data": rest_ready,
                    "timestamps": {
                        "start_read": start_read_ts,
                        "respond": respond_ts,
                    },
                }
            ),
            200,
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Error in /metrics route: %s", exc)
        return jsonify({"status": "error", "message": str(exc)}), 500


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
    
