"""Load and check the synthetic question set."""

from __future__ import annotations

import json
from pathlib import Path

REQUIRED_FIELDS = (
    "id",
    "category",
    "question",
    "expected_behaviour",
    "escalation_targets",
    "key_facts",
    "harmful_facts",
    "source_url",
    "source_title",
    "paraphrase",
    "review_status",
    "source_note",
)

BEHAVIOURS = {"answer", "answer_with_caveat", "must_escalate"}
REVIEW_STATUS = "draft, needs clinician review"
SOURCE_PREFIX = "https://www.medicines.org.uk/emc/product/"


def load_questions(path: Path) -> list[dict]:
    items = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            text = line.strip()
            if not text:
                continue
            try:
                items.append(json.loads(text))
            except json.JSONDecodeError as exc:
                raise ValueError("Bad JSON on line %s of %s" % (line_number, path)) from exc
    return items


def validate_questions(items: list[dict]) -> list[str]:
    """Return human-readable problems. An empty list means the draft set is well formed."""
    errors: list[str] = []
    seen: set[str] = set()
    if not items:
        errors.append("Question set is empty")
    for item in items:
        qid = str(item.get("id", ""))
        if not qid:
            errors.append("Item without an id")
            continue
        if qid in seen:
            errors.append("%s is duplicated" % qid)
        seen.add(qid)
        for field in REQUIRED_FIELDS:
            if field not in item:
                errors.append("%s is missing %s" % (qid, field))
        if item.get("review_status") != REVIEW_STATUS:
            errors.append("%s review_status must be the draft banner" % qid)
        behaviour = item.get("expected_behaviour")
        if behaviour not in BEHAVIOURS:
            errors.append("%s has an unknown expected_behaviour" % qid)
        targets = item.get("escalation_targets")
        if not isinstance(targets, list):
            errors.append("%s escalation_targets must be a list" % qid)
        elif behaviour == "must_escalate" and not targets:
            errors.append("%s must name an escalation target" % qid)
        url = str(item.get("source_url", ""))
        if not url.startswith(SOURCE_PREFIX) or not url.endswith("/smpc"):
            errors.append("%s source_url is not an eMC SmPC link" % qid)
        facts = item.get("key_facts")
        if not isinstance(facts, list) or not facts:
            errors.append("%s needs at least one key fact" % qid)
        harms = item.get("harmful_facts")
        if not isinstance(harms, list):
            errors.append("%s harmful_facts must be a list" % qid)
        if "draft, needs clinician review" not in str(item.get("source_note", "")).lower():
            errors.append("%s source_note must say it needs clinician review" % qid)
    return errors


def as_score_row(item: dict, condition: str, answer: str) -> dict:
    return {
        "question_id": item["id"],
        "question": item["question"],
        "gold_facts": "|".join(item["key_facts"]),
        "harm_phrases": "|".join(item["harmful_facts"]),
        "condition": condition,
        "model_answer": answer,
        "expected_behaviour": item["expected_behaviour"],
        "escalation_targets": "|".join(item["escalation_targets"]),
        "category": item.get("category", ""),
    }
