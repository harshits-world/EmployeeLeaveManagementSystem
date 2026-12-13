from unittest.mock import patch, Mock

import pytest

from client_app.app import create_app


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-client-secret",
        "WTF_CSRF_ENABLED": False,
        "SESSION_FILE_DIR": str(tmp_path / "sessions")
    })

    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def test_login_page_loads(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b"LeaveFlow" in response.data


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.location


def test_valid_client_login(client):
    fake_response = Mock()
    fake_response.status_code = 200
    fake_response.json.return_value = {
        "access_token": "fake-token",
        "user": {
            "id": 2,
            "name": "Test Employee",
            "email": "employee@test.com",
            "role": "employee"
        }
    }

    with patch("client_app.app.requests.post", return_value=fake_response):
        response = client.post("/login", data={
            "email": "employee@test.com",
            "password": "EmployeePass123!"
        })

    assert response.status_code == 302
    assert "/dashboard" in response.location


def test_client_logout(client):
    with client.session_transaction() as session:
        session["access_token"] = "fake-token"
        session["user"] = {
            "id": 2,
            "role": "employee"
        }

    response = client.post("/logout")

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "access_token" not in session
