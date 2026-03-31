"""
Classifier service with two strategies:
  1. Rule-based  – fast keyword matching, no external calls
  2. AI-based    – calls OpenAI GPT to reason about the bug report
"""
import json
import re
from typing import Optional

from openai import OpenAI
from app.config import get_settings
from app.models.bug import Severity, Category, ClassificationMethod
from app.schemas.bug import ClassificationResult

settings = get_settings()

# ── Rule tables ───────────────────────────────────────────────────────────────

SEVERITY_RULES: list[tuple[Severity, list[str]]] = [
    (Severity.CRITICAL, [
        r"\bdata loss\b", r"\bsecurity breach\b", r"\bsql injection\b",
        r"\bremote code execution\b", r"\bcrash\b", r"\bproduction down\b",
        r"\bcritical\b", r"\bdata corruption\b", r"\bauth bypass\b",
    ]),
    (Severity.HIGH, [
        r"\bcannot login\b", r"\bpayment fail\b", r"\bbreaking\b",
        r"\bblocking\b", r"\bhigh\b", r"\bmajor\b", r"\bperformance degraded\b",
        r"\btimeout\b", r"\b500 error\b", r"\bservice unavailable\b",
    ]),
    (Severity.MEDIUM, [
        r"\bincorrect\b", r"\bwrong result\b", r"\bui broken\b",
        r"\bmedium\b", r"\bbug\b", r"\bfails sometimes\b", r"\bintermittent\b",
    ]),
    (Severity.LOW, [
        r"\btypo\b", r"\bcosmetic\b", r"\bminor\b", r"\blow\b",
        r"\benhancement\b", r"\bsuggestion\b", r"\bnit\b",
    ]),
]

CATEGORY_RULES: list[tuple[Category, list[str]]] = [
    (Category.SECURITY, [
        r"\bsql injection\b", r"\bxss\b", r"\bcsrf\b", r"\bauth\b",
        r"\bpassword\b", r"\btoken\b", r"\bpermission\b", r"\bvulnerability\b",
        r"\bencryption\b", r"\bsecurity\b",
    ]),
    (Category.PERFORMANCE, [
        r"\bslow\b", r"\blatency\b", r"\btimeout\b", r"\bmemory leak\b",
        r"\bcpu\b", r"\bperformance\b", r"\bload time\b", r"\bbottleneck\b",
    ]),
    (Category.UI, [
        r"\bbutton\b", r"\bui\b", r"\bcss\b", r"\blayout\b",
        r"\brendering\b", r"\bstyle\b", r"\bfont\b", r"\bresponsive\b",
        r"\bmodal\b", r"\bpage\b", r"\bscreen\b",
    ]),
    (Category.DATA, [
        r"\bdatabase\b", r"\bdata\b", r"\bquery\b", r"\bmigration\b",
        r"\bcorruption\b", r"\bduplication\b", r"\brecord\b",
    ]),
    (Category.NETWORK, [
        r"\bapi\b", r"\bhttp\b", r"\bnetwork\b", r"\bconnection\b",
        r"\bwebsocket\b", r"\brequest\b", r"\bresponse\b", r"\bendpoint\b",
    ]),
    (Category.BACKEND, [
        r"\bserver\b", r"\bbackend\b", r"\bservice\b", r"\bfunction\b",
        r"\bexception\b", r"\berror\b", r"\bstack trace\b", r"\blog\b",
    ]),
]


def _match_rules(text: str, rules: list[tuple]) -> tuple[Optional[any], int]:
    """Return the first matched enum value and a rough confidence score."""
    text_lower = text.lower()
    for value, patterns in rules:
        hits = sum(1 for p in patterns if re.search(p, text_lower))
        if hits > 0:
            confidence = min(50 + hits * 10, 90)
            return value, confidence
    return None, 0


def classify_rule_based(title: str, description: str) -> ClassificationResult:
    combined = f"{title} {description}"

    severity, sev_conf = _match_rules(combined, SEVERITY_RULES)
    category, cat_conf = _match_rules(combined, CATEGORY_RULES)

    severity = severity or Severity.MEDIUM
    category = category or Category.OTHER
    confidence = (sev_conf + cat_conf) // 2 or 40

    reasoning = (
        f"Rule-based classification: severity matched '{severity.value}', "
        f"category matched '{category.value}' via keyword analysis."
    )

    return ClassificationResult(
        severity=severity,
        category=category,
        method=ClassificationMethod.RULE_BASED,
        confidence=confidence,
        reasoning=reasoning,
    )


def classify_with_ai(
    title: str,
    description: str,
    steps: Optional[str] = None,
    expected: Optional[str] = None,
    actual: Optional[str] = None,
) -> ClassificationResult:
    """Call OpenAI to classify the bug report. Falls back to rule-based on any error."""
    if not settings.openai_api_key:
        return classify_rule_based(title, description)

    client = OpenAI(api_key=settings.openai_api_key)

    bug_text = f"Title: {title}\nDescription: {description}"
    if steps:
        bug_text += f"\nSteps to Reproduce: {steps}"
    if expected:
        bug_text += f"\nExpected: {expected}"
    if actual:
        bug_text += f"\nActual: {actual}"

    system_prompt = """You are an expert QA engineer. Classify bug reports.
Return ONLY valid JSON with this exact structure:
{
  "severity": "<critical|high|medium|low>",
  "category": "<ui|backend|performance|security|data|network|other>",
  "confidence": <integer 0-100>,
  "reasoning": "<one sentence explanation>"
}
Severity guide:
- critical: data loss, security breach, production down, crash
- high: blocking functionality, major feature broken
- medium: feature works incorrectly, non-blocking bug
- low: cosmetic, typo, minor UX issue"""

    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": bug_text},
            ],
            temperature=0.1,
            max_tokens=300,
        )
        raw = response.choices[0].message.content.strip()
        data = json.loads(raw)

        return ClassificationResult(
            severity=Severity(data["severity"]),
            category=Category(data["category"]),
            method=ClassificationMethod.AI,
            confidence=int(data["confidence"]),
            reasoning=data["reasoning"],
        )
    except Exception as exc:
        # Graceful fallback
        result = classify_rule_based(title, description)
        result.reasoning = f"AI failed ({exc}), used rule-based fallback. {result.reasoning}"
        return result
