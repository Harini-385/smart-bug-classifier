"""Tests for /api/v1/stats/summary endpoint."""
from tests.conftest import make_bug
from app.models.bug import Severity, Category


class TestStatsSummary:
    def test_stats_empty_db(self, client, dev_headers):
        res = client.get("/api/v1/stats/summary", headers=dev_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["total_bugs"] == 0
        assert data["resolved"] == 0
        assert data["unresolved"] == 0
        assert data["resolution_rate"] == 0.0

    def test_stats_with_data(self, client, db, developer_user, dev_headers):
        b1 = make_bug(db, reporter_id=developer_user.id, title="Bug alpha", description="Desc alpha critical issue")
        b2 = make_bug(db, reporter_id=developer_user.id, title="Bug beta", description="Desc beta minor issue")
        b3 = make_bug(db, reporter_id=developer_user.id, title="Bug gamma", description="Desc gamma another issue")

        b1.severity = Severity.CRITICAL
        b1.category = Category.SECURITY
        b2.severity = Severity.LOW
        b2.category = Category.UI
        b2.is_resolved = True
        b3.severity = Severity.MEDIUM
        b3.category = Category.BACKEND
        db.commit()

        res = client.get("/api/v1/stats/summary", headers=dev_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["total_bugs"] == 3
        assert data["resolved"] == 1
        assert data["unresolved"] == 2
        assert data["resolution_rate"] == round(1 / 3 * 100, 2)
        assert "critical" in data["by_severity"]
        assert "security" in data["by_category"]

    def test_stats_unauthenticated(self, client):
        res = client.get("/api/v1/stats/summary")
        assert res.status_code == 401

    def test_stats_viewer_can_access(self, client, viewer_headers):
        res = client.get("/api/v1/stats/summary", headers=viewer_headers)
        assert res.status_code == 200
