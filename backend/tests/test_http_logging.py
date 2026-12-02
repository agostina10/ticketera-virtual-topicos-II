import importlib
import logging
import re

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.http_logging import install_http_request_logging


def test_logs_request_details_without_query_headers_or_body(caplog):
    app = FastAPI()
    install_http_request_logging(app, "test-service")

    @app.post("/usuarios/{usuario_id}", status_code=201)
    def crear_usuario(usuario_id: int):
        return {"id": usuario_id}

    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        response = TestClient(app).post(
            "/usuarios/42?access_token=query-secret",
            headers={"Authorization": "Bearer header-secret"},
            json={"password": "body-secret"},
        )

    assert response.status_code == 201
    log_entry = next(
        record.getMessage()
        for record in caplog.records
        if record.name == "uvicorn.error"
        and "service=test-service" in record.getMessage()
    )
    assert "method=POST" in log_entry
    assert "route=/usuarios/{usuario_id}" in log_entry
    assert "status_code=201" in log_entry
    assert re.search(r"duration_ms=\d+\.\d{2}", log_entry)
    assert all(
        secret not in caplog.text
        for secret in ("query-secret", "header-secret", "body-secret")
    )


def test_logs_http_exception_response_code(caplog):
    app = FastAPI()
    install_http_request_logging(app, "test-service")

    @app.get("/protegido")
    def protegido():
        raise HTTPException(status_code=403, detail="Sin permisos")

    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        response = TestClient(app).get("/protegido")

    assert response.status_code == 403
    assert "status_code=403" in caplog.text


@pytest.mark.parametrize(
    ("module_name", "service_name"),
    [
        ("gateway.main", "gateway"),
        ("catalogo.main", "catalogo"),
        ("ventas.main", "ventas"),
    ],
)
def test_health_request_is_logged_for_each_service(
    monkeypatch,
    caplog,
    module_name,
    service_name,
):
    monkeypatch.setenv(
        "GATEWAY_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_gateway_test",
    )
    monkeypatch.setenv(
        "CATALOGO_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_catalogo_test",
    )
    monkeypatch.setenv(
        "VENTAS_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_ventas_test",
    )
    monkeypatch.setenv("JWT_SECRET_KEY", "local-test-secret")
    module = importlib.import_module(module_name)

    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        response = TestClient(module.app).get("/health")

    assert response.status_code == 200
    assert f"service={service_name}" in caplog.text
