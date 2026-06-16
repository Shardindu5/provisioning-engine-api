# Provisioning Engine API

FastAPI backend for:
- catalog retrieval
- input validation
- request tracking
- GitHub Actions workflow dispatch

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows

pip install -r requirements.txt
cp .env.example .env

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000