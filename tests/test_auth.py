"""Tests for /api/v1/auth/* endpoints."""
import pytest
from tests.conftest import make_user, auth_headers
from app.models.bug import UserRole


class TestRegister:
    def test_register_success(self, client):
        res = client.post("/api/v1/auth/register", json={
            "email": "new@test.com",
            "username": "newuser",
            "password": "strongpass123",
            "role": "developer",
        })
        assert res.status_code == 201
        data = res.json()
        assert data["email"] == "new@test.com"
        assert data["username"] == "newuser"
        assert data["role"] == "developer"
        assert "hashed_password" not in data

    def test_register_duplicate_email(self, client, developer_user):
        res = client.post("/api/v1/auth/register", json={
            "email": developer_user.email,
            "username": "other",
            "password": "strongpass123",
        })
        assert res.status_code == 400
        assert "Email already registered" in res.json()["detail"]

    def test_register_duplicate_username(self, client, developer_user):
        res = client.post("/api/v1/auth/register", json={
            "email": "unique@test.com",
            "username": developer_user.username,
            "password": "strongpass123",
        })
        assert res.status_code == 400
        assert "Username already taken" in res.json()["detail"]

    def test_register_invalid_email(self, client):
        res = client.post("/api/v1/auth/register", json={
            "email": "not-an-email",
            "username": "user",
            "password": "strongpass123",
        })
        assert res.status_code == 422

    def test_register_short_password(self, client):
        res = client.post("/api/v1/auth/register", json={
            "email": "x@test.com",
            "username": "xuser",
            "password": "short",
        })
        assert res.status_code == 422


class TestLogin:
    def test_login_success(self, client, developer_user):
        res = client.post("/api/v1/auth/login", json={
            "username": developer_user.username,
            "password": "password123",
        })
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == developer_user.username

    def test_login_wrong_password(self, client, developer_user):
        res = client.post("/api/v1/auth/login", json={
            "username": developer_user.username,
            "password": "wrongpassword",
        })
        assert res.status_code == 401

    def test_login_nonexistent_user(self, client):
        res = client.post("/api/v1/auth/login", json={
            "username": "ghost",
            "password": "password123",
        })
        assert res.status_code == 401

    def test_login_inactive_user(self, client, db):
        user = make_user(db, username="inactive", email="inactive@test.com")
        user.is_active = False
        db.commit()
        res = client.post("/api/v1/auth/login", json={
            "username": "inactive",
            "password": "password123",
        })
        assert res.status_code == 403


class TestRefreshToken:
    def test_refresh_success(self, client, developer_user):
        login_res = client.post("/api/v1/auth/login", json={
            "username": developer_user.username,
            "password": "password123",
        })
        refresh_token = login_res.json()["refresh_token"]

        res = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert res.status_code == 200
        assert "access_token" in res.json()

    def test_refresh_invalid_token(self, client):
        res = client.post("/api/v1/auth/refresh", json={"refresh_token": "bad.token.here"})
        assert res.status_code == 401


class TestGetMe:
    def test_get_me_success(self, client, developer_user, dev_headers):
        res = client.get("/api/v1/auth/me", headers=dev_headers)
        assert res.status_code == 200
        assert res.json()["username"] == developer_user.username

    def test_get_me_unauthenticated(self, client):
        res = client.get("/api/v1/auth/me")
        assert res.status_code == 401

    def test_get_me_invalid_token(self, client):
        res = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalidtoken"})
        assert res.status_code == 401
