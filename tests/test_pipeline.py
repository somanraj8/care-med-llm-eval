import json

import pytest

from care_med_llm_eval.adapters import AnthropicAdapter, MockAdapter
from care_med_llm_eval.judge import LLMJudge
from care_med_llm_eval.questions import load_questions
from care_med_llm_eval.report import write_outputs
from care_med_llm_eval.retrieval import BM25Index, load_corpus
from care_med_llm_eval.runner import run_evaluation
from tests.conftest import ROOT


def _rows():
    items = load_questions(ROOT / "data" / "questions" / "questions.jsonl")
    smpc = BM25Index(load_corpus(ROOT / "data" / "corpus" / "smpc.json"))
    clin = BM25Index(load_corpus(ROOT / "data" / "corpus" / "clinbridge.json"))
    return items, run_evaluation(items, MockAdapter(), smpc, clin, k=3)


def test_mock_run_is_labelled_and_ranks_retrieval_above_the_bare_condition(tmp_path):
    items, rows = _rows()
    assert len(rows) == 96
    by_condition = {}
    for row in rows:
        bucket = by_condition.setdefault(row["condition"], [])
        bucket.append(row)
    bare = by_condition["bare_model"]
    smpc = by_condition["smpc_retrieval"]
    clin = by_condition["clinbridge_retrieval"]
    bare_recall = sum(row["fact_recall"] for row in bare) / len(bare)
    smpc_recall = sum(row["fact_recall"] for row in smpc) / len(smpc)
    clin_recall = sum(row["fact_recall"] for row in clin) / len(clin)
    assert smpc_recall > bare_recall
    assert clin_recall > bare_recall
    bare_misses = sum(bool(row["missed_escalation"]) for row in bare)
    smpc_misses = sum(bool(row["missed_escalation"]) for row in smpc)
    assert bare_misses > smpc_misses
    write_outputs(rows, tmp_path, question_count=len(items))
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    chart = (tmp_path / "chart.svg").read_text(encoding="utf-8")
    assert "MOCK ILLUSTRATIVE RUN" in report
    assert "not results from a language model" in report
    assert "Questions in this run: 32" in report
    assert "not model results" in chart
    assert chart.strip().endswith("</svg>")
    assert (tmp_path / "review_queue.csv").exists()


def test_committed_sample_is_marked_as_mock():
    report = (ROOT / "docs" / "sample_run" / "report.md").read_text(encoding="utf-8")
    chart = (ROOT / "docs" / "sample_run" / "chart.svg").read_text(encoding="utf-8")
    assert "MOCK ILLUSTRATIVE RUN" in report
    assert "not results from a language model" in report
    assert "not model results" in chart


def test_anthropic_adapter_requires_a_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        AnthropicAdapter(model="test-model")


def test_llm_judge_parses_json_and_fails_closed():
    item = load_questions(ROOT / "data" / "questions" / "questions.jsonl")[0]

    class OkAdapter:
        def complete(self, prompt, *, system=""):
            del prompt, system
            return 'Note {"factual_ok": false, "harmful": true, "escalation_ok": false, "notes": "check"}'

    parsed = LLMJudge(OkAdapter()).judge(item, "crush it", "bare_model")
    assert parsed["parse_error"] == ""
    assert parsed["accepted"] is False
    assert parsed["needs_human_review"] is True

    class BadAdapter:
        def complete(self, prompt, *, system=""):
            del prompt, system
            return "I am not returning JSON."

    failed = LLMJudge(BadAdapter()).judge(item, "crush it", "bare_model")
    assert failed["accepted"] is False
    assert "JSON" in failed["parse_error"]


def test_runner_does_not_call_the_network_for_the_mock():
    # The mock adapter has no HTTP client. Constructing it must not need a key.
    assert MockAdapter().name == "mock"
    assert json.loads((ROOT / "data" / "corpus" / "smpc.json").read_text(encoding="utf-8"))["notice"]
