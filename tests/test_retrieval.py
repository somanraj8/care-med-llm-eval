from care_med_llm_eval.questions import load_questions
from care_med_llm_eval.retrieval import BM25Index, load_corpus
from tests.conftest import ROOT


def test_each_question_retrieves_its_own_note():
    items = load_questions(ROOT / "data" / "questions" / "questions.jsonl")
    for name in ("smpc", "clinbridge"):
        payload_path = ROOT / "data" / "corpus" / ("%s.json" % name)
        payload = load_corpus(payload_path)
        notice = payload_path.read_text(encoding="utf-8")
        if name == "smpc":
            assert "Not the SmPC text" in notice
        else:
            assert "Not ClinBridge content" in notice
        index = BM25Index(payload)
        for item in items:
            hits = index.top(item["question"], k=1)
            assert hits, item["id"]
            assert hits[0]["question_id"] == item["id"]
            assert hits[0]["score"] > 0
