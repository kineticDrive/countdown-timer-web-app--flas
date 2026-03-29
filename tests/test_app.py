import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index_returns_200(client):
    response = client.get("/")
    assert response.status_code == 200


def test_index_returns_html(client):
    response = client.get("/")
    assert "text/html" in response.content_type


def test_index_contains_timer_display(client):
    response = client.get("/")
    html = response.data.decode()
    assert 'id="timer-display"' in html


def test_index_contains_inputs(client):
    response = client.get("/")
    html = response.data.decode()
    assert 'id="input-minutes"' in html
    assert 'id="input-seconds"' in html


def test_index_contains_buttons(client):
    response = client.get("/")
    html = response.data.decode()
    assert 'id="btn-start"' in html
    assert 'id="btn-pause"' in html
    assert 'id="btn-reset"' in html


def test_index_contains_default_time(client):
    response = client.get("/")
    html = response.data.decode()
    assert "00:00" in html


def test_security_headers(client):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
