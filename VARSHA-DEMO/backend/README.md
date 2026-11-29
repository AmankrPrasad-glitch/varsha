# VARSHA Backend Foundation

FastAPI + SQLAlchemy 2.0 + Alembic + SQLite backend foundation for `VARSHA-DEMO`.

## Setup & Startup

```powershell
cd E:\project\VARSHA\VARSHA-DEMO\backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- **OpenAPI Docs:** `http://127.0.0.1:8000/docs`
- **Health Endpoint:** `http://127.0.0.1:8000/api/v1/health`

## Run Tests (Isolated Temporary SQLite DB)

```powershell
cd E:\project\VARSHA\VARSHA-DEMO\backend
python -m pytest tests/ -v
```
