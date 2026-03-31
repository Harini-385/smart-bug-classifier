"""Tests for classifier service (unit) and /api/v1/classify/* endpoints."""
import json
import pytest
from unittest.mock import patch, MagicMock

from app.services.classifier import classify_rule_based, classify_with_ai
from app.models.bug import Severity, Category, ClassificationMethod
from tests.conftest import make_bug, make_user


# ── Unit tests: rule-based classifier ────────────────────────────────────────

class TestRuleBasedClassifier:
    def test_critical_security(self):
        result = classify_rule_based("SQL injection vulnerability", "Attacker can bypass auth and cause data loss")
        assert result.severity == Severity.CRITICAL
        assert result.category == Category.SECURITY
        assert result.method == ClassificationMethod.RULE_BASED
        assert 0 <= result.confidence <= 100

    def test_high_severity(self):
        result = classify_rule_based("Service unavailable - 500 error", "Users cannot login, server returns 500")
        assert result.severity in (Severity.HIGH, Severity.CRITICAL)

    def test_ui_category(self):
        result = classify_rule_based("Button layout broken", "The CSS layout is misaligned on mobile screen")
        assert result.category == Category.UI

    def test_performance_category(self):
        result = classify_rule_based("Slow response time", "Page load time and latency are very high with memory leak")
        assert result.category == Category.PERFORMANCE

    def test_low_severity_typo(self):
        result = classify_rule_based("Minor typo in footer", "There is a cosmetic typo in the footer text")
        assert result.severity == Severity.LOW

    def test_unrecognized_falls_back(self):
        result = classify_rule_based("Something odd", "Nothing familiar here at all")
        assert result.severity is not None
        assert result.category is not None
        assert result.confidence >= 0

    def test_returns_reasoning_string(self):
        result = classify_rule_based("Crash on startup", "App crashes immediately")
        assert isinstance(result.reasoning, str)
        assert len(result.reasoning) > 0


# ── Unit tests: AI classifier ─────────────────────────────────────────────────

class TestAIClassifier:
    def _make_openai_response(self, severity="high", category="backend", confidence=85):
        mock_resp = MagicMock()
        mock_resp.choices[0].message.content = json.dumps({
            "severity": severity,
            "category": category,
            "confidence": confidence,
            "reasoning": "Mocked AI reasoning sentence.",
        })
        return mock_resp

    @patch("app.services.classifier.OpenAI")
    @patch("app.services.classifier.settings")
    def test_ai_classify_success(self, mock_settings, mock_openai_cls):
        mock_settings.openai_api_key = "sk-fake"
        mock_settings.openai_model = "gpt-3.5-turbo"
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client
        mock_client.chat.completions.create.return_value = self._make_openai_response()

        result = classify_with_ai("Login broken", "Users get 500 on every login attempt")
        assert result.severity == Severity.HIGH
        assert result.category == Category.BACKEND
        assert result.method == ClassificationMethod.AI
        assert result.confidence == 85

    @patch("app.services.classifier.OpenAI")
    @patch("app.services.classifier.settings")
    def test_ai_fallback_on_error(self, mock_settings, mock_openai_cls):
        mock_settings.openai_api_key = "sk-fake"
        mock_settings.openai_model = "gpt-3.5-turbo"
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception("API timeout")

        result = classify_with_ai("Login broken", "Users get 500 on login")
        # Should fall back to rule-based
        assert result.method == ClassificationMethod.RULE_BASED
        assert "AI failed" in result.reasoning

    @patch("app.services.classifier.settings")
    def test_no_api_key_uses_rule_based(self, mock_settings):
        mock_settings.openai_api_key = ""
        result = classify_with_ai("Crash on startup", "App crashes every time immediately")
        assert result.method == ClassificationMethod.RULE_BASED


# ── Integration tests: classify endpoints ─────────────────────────────────────

class TestClassifyEndpoint:
    def test_classify_single_rule_based(self, client, db, developer_user, dev_headers):
        bug = make_bug(db, reporter_id=developer_user.id,
                       title="SQL injection in search", description="Security vulnerability allows auth bypass")
        res = client.post(f"/api/v1/classify/bugs/{bug.id}?use_ai=false", headers=dev_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["severity"] != "unclassified"
        assert data["classification_method"] == "rule_based"
        assert data["classification_confidence"] is not None

    def test_classify_not_found(self, client, dev_headers):
        res = client.post("/api/v1/classify/bugs/99999?use_ai=false", headers=dev_headers)
        assert res.status_code == 404

    def test_classify_viewer_forbidden(self, client, sample_bug, viewer_headers):
        res = client.post(f"/api/v1/classify/bugs/{sample_bug.id}?use_ai=false", headers=viewer_headers)
        assert res.status_code == 403

    @patch("app.routers.classify.classify_with_ai")
    def test_classify_with_ai_called(self, mock_ai, client, db, developer_user, dev_headers):
        from app.schemas.bug import ClassificationResult
        mock_ai.return_value = ClassificationResult(
            severity="high", category="backend",
            method="ai", confidence=90, reasoning="AI said so."
        )
        bug = make_bug(db, reporter_id=developer_user.id)
        res = client.post(f"/api/v1/classify/bugs/{bug.id}?use_ai=true", headers=dev_headers)
        assert res.status_code == 200
        assert res.json()["classification_method"] == "ai"
        mock_ai.assert_called_once()

    def test_batch_classify(self, client, db, developer_user, dev_headers):
        bug1 = make_bug(db, reporter_id=developer_user.id, title="Crash on startup", description="App crashes on launch immediately")
        bug2 = make_bug(db, reporter_id=developer_user.id, title="Typo in footer", description="Minor cosmetic typo low priority")
        res = client.post("/api/v1/classify/bugs/batch", json={
            "bug_ids": [bug1.id, bug2.id],
            "use_ai": False,
        }, headers=dev_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["processed"] == 2
        assert data["failed"] == 0

    def test_batch_classify_partial_failure(self, client, db, developer_user, dev_headers):
        bug = make_bug(db, reporter_id=developer_user.id)
        res = client.post("/api/v1/classify/bugs/batch", json={
            "bug_ids": [bug.id, 99999],
            "use_ai": False,
        }, headers=dev_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["processed"] == 1
        assert data["failed"] == 1
