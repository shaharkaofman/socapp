# SOC IOC Automation — Flask version

This package replaces the original PowerShell web server (`Start-Web.ps1`) with Flask
and keeps the existing HTML/CSS/JavaScript interface and the Python IOC parser.

## Expected project structure

```text
socapp/
├── app.py
├── ioc_parser.py          # Keep the Python parser you already tested
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .gitignore
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```

## Run locally on Ubuntu

```bash
sudo apt update
sudo apt install python3-venv -y
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:8080`.

## Run with Docker

```bash
docker build -t socapp .
docker run --rm -p 8080:8080 socapp
```

Open `http://127.0.0.1:8080`.

## API

- `GET /` — serves the web interface.
- `POST /api/process` — receives CSV text as `text/plain` and returns the parser result as JSON.
- Maximum upload size: 2 MB.

The parser is imported as `from ioc_parser import parse_ioc_csv`; keep `ioc_parser.py`
in the project root.

## Important data note

The parser intentionally preserves the original PowerShell behavior and reads IP
indicators from the `ip` CSV column only. It does not automatically read `ipPort`.
Review that column mapping separately before changing the parser logic.

Do not commit real customer feeds, internal indicators, secrets, or sensitive SOC data.
