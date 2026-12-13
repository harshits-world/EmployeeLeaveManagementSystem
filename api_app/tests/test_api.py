from datetime import date, timedelta

import pytest
from flask_jwt_extended import create_access_token

from api_app.app import create_app, cache
from api_app.app.models import db, Employee, LeaveRequest


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "test-jwt-secret",
        "SECRET_KEY": "test-secret",
        "CACHE_TYPE": "SimpleCache"
    })

    with app.app_context():
        db.create_all()

        admin = Employee(
            name="Test Admin",
            email="admin@test.com",
            role="admin"
        )
        admin.set_password("AdminPass123!")

        employee = Employee(
            name="Test Employee",
            email="employee@test.com",
            role="employee"
        )
        employee.set_password("EmployeePass123!")

        other = Employee(
            name="Other Employee",
            email="other@test.com",
            role="employee"
        )
        other.set_password("OtherPass123!")

        db.session.add_all([admin, employee, other])
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()
        cache.clear()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def tokens(app):
    with app.app_context():
        return {
            "admin": create_access_token(identity="1"),
            "employee": create_access_token(identity="2"),
            "other": create_access_token(identity="3")
        }


def headers(token):
    return {"Authorization": "Bearer " + token}


def leave_payload():
    start = date.today() + timedelta(days=10)

    return {
        "leave_type": "casual",
        "start_date": start.isoformat(),
        "end_date": (start + timedelta(days=2)).isoformat(),
        "reason": "Family event"
    }


def create_leave(client, token):
    return client.post(
        "/api/leaves",
        json=leave_payload(),
        headers=headers(token)
    )


# AUTHENTICATION TESTS

def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200


def test_valid_login(client):
    response = client.post("/api/auth/login", json={
        "email": "employee@test.com",
        "password": "EmployeePass123!"
    })

    assert response.status_code == 200
    assert "access_token" in response.json


def test_invalid_login(client):
    response = client.post("/api/auth/login", json={
        "email": "employee@test.com",
        "password": "wrongpassword"
    })

    assert response.status_code == 401


def test_protected_endpoint_without_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_current_user(client, tokens):
    response = client.get(
        "/api/auth/me",
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 200
    assert response.json["user"]["role"] == "employee"


# CRUD TESTS

def test_create_leave(client, tokens):
    response = create_leave(client, tokens["employee"])

    assert response.status_code == 201
    assert response.json["leave"]["status"] == "pending"


def test_list_own_leaves(client, tokens):
    create_leave(client, tokens["employee"])

    response = client.get(
        "/api/leaves",
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 200
    assert response.json["count"] == 1


def test_get_leave(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    response = client.get(
        "/api/leaves/{}".format(leave_id),
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 200


def test_update_pending_leave(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    payload = leave_payload()
    payload["reason"] = "Updated family event"

    response = client.put(
        "/api/leaves/{}".format(leave_id),
        json=payload,
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 200
    assert response.json["leave"]["reason"] == "Updated family event"


def test_cancel_pending_leave(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    response = client.delete(
        "/api/leaves/{}".format(leave_id),
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 200
    assert response.json["leave"]["status"] == "cancelled"


def test_invalid_date_range(client, tokens):
    payload = leave_payload()
    payload["end_date"] = (
        date.today() + timedelta(days=1)
    ).isoformat()

    response = client.post(
        "/api/leaves",
        json=payload,
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 400


def test_invalid_leave_type(client, tokens):
    payload = leave_payload()
    payload["leave_type"] = "holiday"

    response = client.post(
        "/api/leaves",
        json=payload,
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 400


# ROLE-BASED SECURITY TESTS

def test_admin_cannot_apply_for_leave(client, tokens):
    response = create_leave(client, tokens["admin"])
    assert response.status_code == 403


def test_employee_cannot_approve(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    response = client.patch(
        "/api/leaves/{}/decision".format(leave_id),
        json={"status": "approved"},
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 403


def test_other_employee_cannot_view_leave(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    response = client.get(
        "/api/leaves/{}".format(leave_id),
        headers=headers(tokens["other"])
    )

    assert response.status_code == 403


def test_other_employee_cannot_edit_leave(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    response = client.put(
        "/api/leaves/{}".format(leave_id),
        json=leave_payload(),
        headers=headers(tokens["other"])
    )

    assert response.status_code == 403


def test_other_employee_cannot_cancel_leave(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    response = client.delete(
        "/api/leaves/{}".format(leave_id),
        headers=headers(tokens["other"])
    )

    assert response.status_code == 403


def test_admin_approves_leave(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    response = client.patch(
        "/api/leaves/{}/decision".format(leave_id),
        json={
            "status": "approved",
            "admin_comment": "Approved"
        },
        headers=headers(tokens["admin"])
    )

    assert response.status_code == 200
    assert response.json["leave"]["status"] == "approved"


def test_approved_leave_cannot_be_edited(client, tokens):
    created = create_leave(client, tokens["employee"])
    leave_id = created.json["leave"]["id"]

    client.patch(
        "/api/leaves/{}/decision".format(leave_id),
        json={"status": "approved"},
        headers=headers(tokens["admin"])
    )

    response = client.put(
        "/api/leaves/{}".format(leave_id),
        json=leave_payload(),
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 400


# CACHING TESTS

def test_statistics(client, tokens):
    create_leave(client, tokens["employee"])

    response = client.get(
        "/api/leaves/statistics",
        headers=headers(tokens["employee"])
    )

    assert response.status_code == 200
    assert response.json["total"] == 1


def test_statistics_cache_invalidation(client, tokens):
    first = client.get(
        "/api/leaves/statistics",
        headers=headers(tokens["employee"])
    )

    assert first.json["total"] == 0

    create_leave(client, tokens["employee"])

    second = client.get(
        "/api/leaves/statistics",
        headers=headers(tokens["employee"])
    )

    assert second.json["total"] == 1
