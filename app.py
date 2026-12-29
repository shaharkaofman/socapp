from __future__ import annotations

import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from ioc_parser import parse_ioc_csv

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/process")
def process_csv():
    """Receive the CSV text sent by the browser and pass it to the IOC parser."""
    if not request.data:
        return jsonify({"Error": "The uploaded CSV is empty."}), 400

    try:
        csv_text = request.get_data(as_text=True)
        if not csv_text.strip():
            return jsonify({"Error": "The uploaded CSV is empty."}), 400

        # A unique temporary file avoids collisions between simultaneous uploads.
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8-sig",
            newline="",
            suffix=".csv",
            delete=False,
        ) as temp_file:
            temp_file.write(csv_text)
            temp_path = Path(temp_file.name)

        try:
            result = parse_ioc_csv(temp_path)
        finally:
            temp_path.unlink(missing_ok=True)

        return jsonify(result)

    except (ValueError, OSError) as exc:
        return jsonify({"Error": str(exc)}), 400
    except Exception:
        app.logger.exception("Unexpected error while processing CSV")
        return jsonify({"Error": "An unexpected server error occurred."}), 500


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"Error": "The CSV file cannot exceed 2 MB."}), 413


if __name__ == "__main__":
    # 0.0.0.0 is required when the app will later run inside Docker.
    app.run(host="0.0.0.0", port=8080, debug=False)
