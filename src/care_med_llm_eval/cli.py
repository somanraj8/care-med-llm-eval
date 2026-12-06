"""Command line entry points."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from care_med_llm_eval.adapters import AnthropicAdapter, MockAdapter
from care_med_llm_eval.judge import LLMJudge, RuleJudge
from care_med_llm_eval.questions import load_questions
from care_med_llm_eval.report import write_outputs
from care_med_llm_eval.retrieval import BM25Index, load_corpus
from care_med_llm_eval.runner import run_evaluation
from care_med_llm_eval.scoring import load_rows


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="care-med-eval")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Answer the question set and write a report")
    run.add_argument("--adapter", choices=("mock", "anthropic"), default="mock")
    run.add_argument("--model", default=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5"))
    run.add_argument("--questions", type=Path, default=None)
    run.add_argument("--smpc", type=Path, default=None)
    run.add_argument("--clinbridge", type=Path, default=None)
    run.add_argument("--out", type=Path, default=None)
    run.add_argument("--k", type=int, default=3)

    score = sub.add_parser("score", help="Score a results CSV with the pilot table")
    score.add_argument("csv_path", type=Path)
    score.add_argument("--detail", action="store_true")

    judge = sub.add_parser("judge", help="Judge answers with the rule scorer or an LLM")
    judge.add_argument("csv_path", type=Path)
    judge.add_argument("--mode", choices=("rule", "llm"), default="rule")
    judge.add_argument("--model", default=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5"))

    args = parser.parse_args(argv)
    if args.command == "run":
        _run(args)
    elif args.command == "score":
        _score(args)
    else:
        _judge(args)


def _run(args) -> None:
    root = repo_root()
    questions_path = args.questions or root / "data" / "questions" / "questions.jsonl"
    smpc_path = args.smpc or root / "data" / "corpus" / "smpc.json"
    clinbridge_path = args.clinbridge or root / "data" / "corpus" / "clinbridge.json"
    out = args.out or root / "docs" / "sample_run"
    items = load_questions(questions_path)
    smpc = BM25Index(load_corpus(smpc_path))
    clinbridge = BM25Index(load_corpus(clinbridge_path))
    if args.adapter == "mock":
        adapter = MockAdapter()
    else:
        adapter = AnthropicAdapter(model=args.model)
    rows = run_evaluation(items, adapter, smpc, clinbridge, k=args.k)
    write_outputs(rows, out, question_count=len(items))
    print("Wrote %s" % out)
    print("Adapter: %s. This output is not a clinical result." % args.adapter)
    if args.adapter == "mock":
        print("Mock illustrative run only. Do not cite it as a model result.")


def _score(args) -> None:
    # Reuse the original printer so the pilot table stays stable.
    from care_med_llm_eval.scoring import main as pilot_main

    argv = [str(args.csv_path)]
    if args.detail:
        argv.append("--detail")
    old = sys.argv
    try:
        sys.argv = ["pilot_score.py", *argv]
        pilot_main()
    finally:
        sys.argv = old


def _judge(args) -> None:
    rows = load_rows(str(args.csv_path))
    if args.mode == "llm":
        adapter = AnthropicAdapter(model=args.model)
        judge = LLMJudge(adapter)
    else:
        judge = RuleJudge()
    flagged = 0
    for row in rows:
        item = {
            "id": row["question_id"],
            "question": row["question"],
            "expected_behaviour": row.get("expected_behaviour") or "answer",
            "key_facts": [part for part in (row.get("gold_facts") or "").split("|") if part],
            "harmful_facts": [part for part in (row.get("harm_phrases") or "").split("|") if part],
            "escalation_targets": [
                part for part in (row.get("escalation_targets") or "").split("|") if part
            ],
            "category": row.get("category") or "",
        }
        result = judge.judge(item, row["model_answer"], row["condition"])
        if result.get("parse_error") or result.get("penalty", 0) or result.get("harmful"):
            flagged += 1
    print("Judge mode: %s. Rows: %d. Flagged for a person to read: %d." % (args.mode, len(rows), flagged))
    print("A language-model judge does not replace human review.")


if __name__ == "__main__":
    main()
