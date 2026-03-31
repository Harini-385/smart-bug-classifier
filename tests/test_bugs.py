"""Tests for /api/v1/bugs/* endpoints."""
import pytest
from tests.conftest import make_bug, make_user, auth_headers
from app.models.bug import UserRole, Severity, Category


class TestListBugs:
    def test_list_unauthenticated(self, client):
        res = client.get("/api/v1/bugs/")
        assert res.status_code == 401

    def test_list_empty(self, client, dev_headers):
        res = client.get("/api/v1/bugs/", headers=dev_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 0
        assert data["items"] == []

    def test_list_with_bugs(self, client, db, developer_user, dev_headers):
        make_bug(db, reporter_id=developer_user.id, title="Bug one")
        make_bug(db, reporter_id=developer_user.id, title="Bug two")
        res = client.get("/api/v1/bugs/", headers=dev_headers)
        assert res.status_code == 200
        assert res.json()["total"] == 2

    def test_list_pagination(self, client, db, developer_user, dev_headers):
        for i in range(5):
            make_bug(db, reporter_id=developer_user.id, title=f"Bug {i}", description=f"Description {i}")
        res = client.get("/api/v1/bugs/?page=1&page_size=2", headers=dev_headers)
        assert res.status_code == 200
        data = res.json()
        assert len(data["items"]) == 2
        assert data["page"] == 1
        assert data["page_size"] == 2

    def test_list_filter_by_severity(self, client, db, developer_user, dev_headers):
        b = make_bug(db, reporter_id=developer_user.id)
        b.severity = Severity.CRITICAL
        db.commit()
        res = client.get("/api/v1/bugs/?severity=critical", headers=dev_headers)
        assert res.status_code == 200
        for item in res.json()["items"]:
            assert item["severity"] == "critical"

    def test_list_search(self, client, db, developer_user, dev_headers):
        make_bug(db, reporter_id=developer_user.id, title="Unique XYZ title", description="some desc")
        res = client.get("/api/v1/bugs/?search=XYZ", headers=dev_headers)
        assert res.status_code == 200
        assert res.json()["total"] >= 1


class TestCreateBug:
    VALID_PAYLOAD = {
        "title": "Login button crashes app",
        "description": "Clicking login causes a 500 server error every time",
        "steps_to_reproduce": "1. Go to login page\n2. Click Login",
        "tags": ["auth", "crash"],
    }

    def test_create_success(self, client, dev_headers):
        res = client.post("/api/v1/bugs/", json=self.VALID_PAYLOAD, headers=dev_headers)
        assert res.status_code == 201
        data = res.json()
        assert data["title"] == self.VALID_PAYLOAD["title"]
        assert data["is_resolved"] is False
        assert data["severity"] == "unclassified"

    def test_create_viewer_forbidden(self, client, viewer_headers):
        res = client.post("/api/v1/bugs/", json=self.VALID_PAYLOAD, headers=viewer_headers)
        assert res.status_code == 403

    def test_create_unauthenticated(self, client):
        res = client.post("/api/v1/bugs/", json=self.VALID_PAYLOAD)
        assert res.status_code == 401

    def test_create_short_title(self, client, dev_headers):
        res = client.post("/api/v1/bugs/", json={**self.VALID_PAYLOAD, "title": "Bug"}, headers=dev_headers)
        assert res.status_code == 422

    def test_create_missing_description(self, client, dev_headers):
        res = client.post("/api/v1/bugs/", json={"title": "Valid title here"}, headers=dev_headers)
        assert res.status_code == 422


class TestGetBug:
    def test_get_existing(self, client, sample_bug, dev_headers):
        res = client.get(f"/api/v1/bugs/{sample_bug.id}", headers=dev_headers)
        assert res.status_code == 200
        assert res.json()["id"] == sample_bug.id

    def test_get_not_found(self, client, dev_headers):
        res = client.get("/api/v1/bugs/99999", headers=dev_headers)
        assert res.status_code == 404

    def test_get_unauthenticated(self, client, sample_bug):
        res = client.get(f"/api/v1/bugs/{sample_bug.id}")
        assert res.status_code == 401


class TestUpdateBug:
    def test_update_own_bug(self, client, db, developer_user, dev_headers):
        bug = make_bug(db, reporter_id=developer_user.id)
        res = client.patch(
            f"/api/v1/bugs/{bug.id}",
            json={"title": "Updated title here", "is_resolved": True},
            headers=dev_headers,
        )
        assert res.status_code == 200
        assert res.json()["title"] == "Updated title here"
        assert res.json()["is_resolved"] is True

    def test_update_others_bug_forbidden(self, client, db, developer_user, dev_headers):
        other = make_user(db, username="other2", email="other2@test.com")
        bug = make_bug(db, reporter_id=other.id)
        res = client.patch(
            f"/api/v1/bugs/{bug.id}",
            json={"title": "I should not be able to do this"},
            headers=dev_headers,
        )
        assert res.status_code == 403

    def test_admin_can_update_any(self, client, db, developer_user, admin_headers):
        bug = make_bug(db, reporter_id=developer_user.id)
        res = client.patch(
            f"/api/v1/bugs/{bug.id}",
            json={"is_resolved": True},
            headers=admin_headers,
        )
        assert res.status_code == 200
        assert res.json()["is_resolved"] is True

    def test_update_not_found(self, client, admin_headers):
        res = client.patch("/api/v1/bugs/99999", json={"is_resolved": True}, headers=admin_headers)
        assert res.status_code == 404


class TestDeleteBug:
    def test_delete_as_admin(self, client, sample_bug, admin_headers):
        res = client.delete(f"/api/v1/bugs/{sample_bug.id}", headers=admin_headers)
        assert res.status_code == 204

    def test_delete_as_developer_forbidden(self, client, sample_bug, dev_headers):
        res = client.delete(f"/api/v1/bugs/{sample_bug.id}", headers=dev_headers)
        assert res.status_code == 403

    def test_delete_not_found(self, client, admin_headers):
        res = client.delete("/api/v1/bugs/99999", headers=admin_headers)
        assert res.status_code == 404
