import os
from pathlib import Path
import tempfile
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.core.config import BACKEND_DIR
from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import get_db
from app.main import app


@pytest.fixture()
def temp_db():
    with tempfile.TemporaryDirectory(prefix="varsha_test_db_", ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test_varsha.db"
        db_url = f"sqlite:///{db_path.as_posix()}"

        # Run Alembic migration on isolated temp DB
        alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
        alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
        alembic_cfg.set_main_option("sqlalchemy.url", db_url)
        command.upgrade(alembic_cfg, "head")

        engine = create_engine(db_url, connect_args={"check_same_thread": False}, future=True)
        TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

        try:
            with TestingSession() as db:
                first_seed = seed_database(db)
                second_seed = seed_database(db)

            yield {
                "engine": engine,
                "session_factory": TestingSession,
                "first_seed": first_seed,
                "second_seed": second_seed,
            }
        finally:
            engine.dispose()


@pytest_asyncio.fixture()
async def client(temp_db):
    TestingSession = temp_db["session_factory"]

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


def test_migration_and_idempotent_seeding(temp_db):
    inspector = inspect(temp_db["engine"])
    tables = set(inspector.get_table_names())
    assert {"aoi_presets", "settlements", "activity_events", "alembic_version"}.issubset(tables)
    assert temp_db["first_seed"] == {"aois": 4, "settlements": 11, "activity": 5}
    assert temp_db["second_seed"] == {"aois": 0, "settlements": 0, "activity": 0}


@pytest.mark.asyncio
async def test_health_and_openapi_docs(client: AsyncClient):
    res = await client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"
    assert body["aoi_count"] == 4
    assert body["settlement_count"] == 11

    docs = await client.get("/docs")
    assert docs.status_code == 200


@pytest.mark.asyncio
async def test_aoi_endpoints(client: AsyncClient):
    res = await client.get("/api/v1/aois")
    assert res.status_code == 200
    aois = res.json()
    assert len(aois) == 4
    assert {a["id"] for a in aois} == {"teesta_full", "teesta_upper", "teesta_middle", "teesta_lower"}

    single = await client.get("/api/v1/aois/teesta_middle")
    assert single.status_code == 200
    assert single.json()["shortName"] == "Middle Gorge"

    missing = await client.get("/api/v1/aois/nonexistent_aoi")
    assert missing.status_code == 404

    invalid = await client.get("/api/v1/aois/INVALID-ID!")
    assert invalid.status_code == 422


@pytest.mark.asyncio
async def test_settlement_endpoints_and_filtering(client: AsyncClient):
    res = await client.get("/api/v1/settlements")
    assert res.status_code == 200
    all_items = res.json()
    assert len(all_items) == 11

    full_filtered = await client.get("/api/v1/settlements?aoi=teesta_full")
    assert full_filtered.status_code == 200
    assert len(full_filtered.json()) == 11

    mid = await client.get("/api/v1/settlements?aoi=teesta_middle")
    assert mid.status_code == 200
    assert {s["id"] for s in mid.json()} == {"singtam", "rangpo", "teesta_bazar", "sevoke", "kalimpong", "gangtok"}

    one = await client.get("/api/v1/settlements/singtam")
    assert one.status_code == 200
    assert one.json()["population"] == 14850
    assert one.json()["nearestHLZId"] == "hlz_gangtok"

    missing_s = await client.get("/api/v1/settlements/unknown_village")
    assert missing_s.status_code == 404

    missing_aoi = await client.get("/api/v1/settlements?aoi=unknown_aoi")
    assert missing_aoi.status_code == 404


@pytest.mark.asyncio
async def test_activity_endpoint(client: AsyncClient):
    res = await client.get("/api/v1/activity")
    assert res.status_code == 200
    assert len(res.json()) == 5


@pytest.mark.asyncio
async def test_cors_and_db_error_handling(client: AsyncClient):
    cors_res = await client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert cors_res.status_code == 200
    assert cors_res.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked_cors = await client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://untrusted.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert blocked_cors.headers.get("access-control-allow-origin") is None

    # Simulate DB failure in /health without leaking tracebacks
    class BrokenSession:
        def execute(self, *_args, **_kwargs):
            raise RuntimeError("secret internal path /var/db/secret")

    def broken_db():
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_db
    err_res = await client.get("/api/v1/health")
    assert err_res.status_code == 503
    assert "secret internal path" not in err_res.text
    assert err_res.json()["detail"] == "Database unavailable"
