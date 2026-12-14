from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import parse_allowed_origins
from app.main import configure_cors


def _create_cors_test_app(origins_env: str) -> FastAPI:
    test_app = FastAPI()
    configure_cors(test_app, parse_allowed_origins(origins_env))

    @test_app.get("/health")
    def health():
        return {"status": "ok"}

    @test_app.post("/api/process")
    def process():
        return {"ok": True}

    return test_app


def test_cors_preflight_allowed_and_disallowed_origins():
    test_app = _create_cors_test_app("https://librereq.vercel.app, http://localhost:4173/")
    client = TestClient(test_app)

    # Allowed origin preflight
    res_allowed = client.options(
        "/api/process",
        headers={
            "Origin": "https://librereq.vercel.app",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert res_allowed.status_code == 200
    assert res_allowed.headers.get("access-control-allow-origin") == "https://librereq.vercel.app"
    assert res_allowed.headers.get("access-control-allow-credentials") != "true"
    allowed_methods = res_allowed.headers.get("access-control-allow-methods", "")
    for m in ("GET", "POST", "OPTIONS"):
        assert m in allowed_methods

    # Allowed origin with trailing slash normalized
    res_local = client.get("/health", headers={"Origin": "http://localhost:4173"})
    assert res_local.status_code == 200
    assert res_local.headers.get("access-control-allow-origin") == "http://localhost:4173"
    assert "Content-Disposition" in res_local.headers.get("access-control-expose-headers", "")

    # Disallowed origin preflight
    res_disallowed = client.options(
        "/api/process",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in res_disallowed.headers
