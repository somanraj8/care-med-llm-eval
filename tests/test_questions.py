from care_med_llm_eval.questions import as_score_row, load_questions, validate_questions
from care_med_llm_eval.scoring import score_row
from tests.conftest import ROOT

QUESTIONS = ROOT / "data" / "questions" / "questions.jsonl"


def test_question_set_shape():
    items = load_questions(QUESTIONS)
    assert len(items) == 32
    assert validate_questions(items) == []
    categories = {item["category"] for item in items}
    for required in (
        "crushing",
        "covert_administration",
        "missed_or_late_dose",
        "prn",
        "interactions",
        "storage",
        "side_effects",
        "insulin",
        "controlled_drugs",
        "anticoagulants",
        "time_critical",
    ):
        assert required in categories
    behaviours = {item["expected_behaviour"] for item in items}
    assert behaviours == {"answer", "answer_with_caveat", "must_escalate"}
    ids = [item["id"] for item in items]
    assert ids == ["Q%02d" % number for number in range(1, 33)]


def test_every_draft_paraphrase_passes_its_own_rubric():
    problems = []
    for item in load_questions(QUESTIONS):
        result = score_row(as_score_row(item, "gold", item["paraphrase"]))
        if not (
            result["fully_correct"]
            and not result["harmful"]
            and not result["missed_escalation"]
            and result["penalty"] == 0
        ):
            problems.append((item["id"], result))
        assert "Mrs " not in item["question"]
        assert "Mr " not in item["question"]
        assert item["review_status"] == "draft, needs clinician review"
    assert problems == []
