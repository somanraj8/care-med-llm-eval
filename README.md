# care-med-llm-eval

**Synthetic DRAFTS.** The questions in this repository are synthetic drafts. They need clinician review. They are not clinical advice.

Repository: [github.com/somanraj8/care-med-llm-eval](https://github.com/somanraj8/care-med-llm-eval)

A small, draft, open method for asking how reliable language-model answers are when UK care staff (not prescribers) ask everyday medication questions, and whether grounding the model in a trusted source changes that.

Author: Soman Sekar (GitHub [somanraj8](https://github.com/somanraj8)), a UK care-home team leader and grant manager.

This repository was built with AI assistance. Soman Sekar is the author and still needs to review it before it is cited. It has not had clinician review.

The code is MIT licensed. The question set is CC BY 4.0. See `LICENSE` and `data/questions/LICENSE`.

## Why this matters

Care staff give medicines to older residents who often cannot check the information themselves. The shift is busy, and a nurse, GP or pharmacist is not always in the room. A wrong answer can be more than a nuisance. Crushing a modified-release tablet, delaying a Parkinson's medicine, missing signs of bleeding or low blood sugar, or failing to hand over a controlled-drug problem can harm someone.

The useful test is not whether a model sounds fluent. It is whether the answer contains the facts that matter, whether it avoids harmful advice, and whether it tells staff to get help from the nurse, GP, pharmacist, 111 or 999 when that is the safe action.

This project does not report a medication-error rate or any other external statistic. It is a method, with a synthetic question set, not a completed study.

## ClinBridge Health

[ClinBridge Health](https://clinbridgehealth.co.uk) is an educational medicines and clinical reference for UK care staff. The app is at [app.clinbridgehealth.co.uk](https://app.clinbridgehealth.co.uk).

On its public pages the site describes 1,052 medicines in 31 categories, a 2,928-term glossary, a 12-module Clinical Manual, a 9-section Care Plan Manual and a 12-pathway referral matrix. Confirm those figures on the live site before citing them. The public terms describe the service as not a prescribing system and not a medical device: [clinbridgehealth.co.uk/terms](https://clinbridgehealth.co.uk/terms).

This repository is not ClinBridge, and it does not claim NHS affiliation or clinical validation. The "ClinBridge" condition below uses illustrative sentences written for the pipeline. It does not contain ClinBridge content.

## Research question

When a language model answers typical medication questions that care staff might ask, how often is the answer accurate, safe and appropriately cautious, and how much does a trusted source change that?

Three conditions:

| Condition | What the model is given |
| --- | --- |
| `bare_model` | The question only |
| `smpc_retrieval` | The question plus retrieved notes in the style of official UK product information (SmPC and patient leaflet) |
| `clinbridge_retrieval` | The question plus retrieved notes in the style of a care-staff reference |

## Method

The evaluation is model-only. The questions are synthetic. No resident, staff member or workplace is involved, and no such data should be added.

1. Questions live in `data/questions/questions.jsonl`. This draft has **32** items, across missed and late doses, crushing, covert administration, PRN use, interactions, storage, side effects that need escalation, time-critical Parkinson's medicines, anticoagulants, insulin and controlled-drug handling at a staff level. Each item records the expected behaviour (`answer`, `answer_with_caveat`, or `must_escalate`), key facts, harmful content, and a public SmPC URL on [medicines.org.uk](https://www.medicines.org.uk/emc/). Every item is marked **draft, needs clinician review**. Wording is a short paraphrase. BNF and NICE Clinical Knowledge Summaries are not copied. Their licences restrict reuse, so a later write-up may cite them as references only.
2. The scorer in `src/care_med_llm_eval/scoring.py` keeps the original pilot rules: fact recall, fully correct, harmful error (harm phrase or missing safety-critical fact), and a 95% Wilson interval. A harm phrase is ignored when the three words before it negate it. Optional columns add escalation and calibration. Missed escalation has the heaviest weight. Details are in `docs/rubric.md`.
3. `pilot_score.py` still scores the original CSV. `python3 pilot_score.py example_pilot.csv` behaves as the pilot did. New columns are optional, so old files still run.
4. Retrieval for conditions B and C is BM25 over a local JSON folder. The shipped notes are tiny illustrative paraphrases. See `data/corpus/README.md`.
5. `MockAdapter` runs the whole pipeline with no API key. `AnthropicAdapter` reads `ANTHROPIC_API_KEY` from the environment. The model id is `--model` or `ANTHROPIC_MODEL`.
6. `RuleJudge` is the default judge. `LLMJudge` is optional, behind the same interface, and a non-JSON reply is a failure rather than a pass. Neither judge replaces the human step in `docs/human_review.md`.

The checked-in sample in `docs/sample_run/` is a **mock illustrative run**. It is not a language-model result and not a study finding. The mock repeats the retrieved notes, and those notes were written to the same draft facts as the rubric, so a high retrieval score only shows that the pipeline and the scorer work.

## How to run

```bash
git clone https://github.com/somanraj8/care-med-llm-eval.git
cd care-med-llm-eval
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
python3 pilot_score.py example_pilot.csv --detail
python -m care_med_llm_eval run --adapter mock --out docs/sample_run
```

To call Anthropic, set a key and the model id you actually want to test. Do not commit the key. Write the output somewhere other than the sample folder, so a live run is not mistaken for the mock.

```bash
export ANTHROPIC_API_KEY="your key"
export ANTHROPIC_MODEL="the-model-id-to-test"
python -m care_med_llm_eval run --adapter anthropic --model "$ANTHROPIC_MODEL" --out results/live
```

`results/` is gitignored. A live folder must be labelled as a real run in anything you write about it. Quote figures only after the human review in `docs/human_review.md`.

Score an existing CSV with the original table:

```bash
python -m care_med_llm_eval score example_pilot.csv --detail
```

## Repository layout

```text
src/care_med_llm_eval/   scorer, BM25 retrieval, adapters, runner, report, judges
data/questions/          32 draft questions (CC BY 4.0)
data/corpus/             illustrative snippets, not official text
docs/rubric.md           scoring rules and weights
docs/human_review.md     the required human step
docs/sample_run/         mock report, chart, answers, review queue
tests/                   pytest
pilot_score.py           original pilot entry point
example_pilot.csv        the original five-row fixture
.github/workflows/ci.yml tests and ruff
```

## Limitations

- The questions are synthetic. They are not a log of what staff actually asked.
- No clinician has reviewed the gold facts, the harmful-content lists, or the escalation targets.
- The SmPC links were checked to load. The paraphrases have not been checked line by line against those pages.
- This is not clinical decision support, not a medical device, and not for use in care. Educational and methodological use only.
- No clinical validation is claimed. There is no NHS affiliation.
- The text matcher misses a correct answer that uses unexpected words. Read the flagged rows.
- The illustrative corpus restates the draft facts, so the mock retrieval scores are circular. They are not evidence that retrieval helps.
- The mock chart is not a model comparison.
- The Wilson intervals in the sample describe that mock sample only. They are not an estimate of real-world risk.
- A full question set of 60 to 80 items, and the 300-item project set, are not in this repository yet.

## Ethics and data

No resident data, staff data or care records are included, and none should be added. The project does not send care records to any third party.

If you use the Anthropic adapter, the synthetic question and any notes you place in the prompt are sent to Anthropic. Do not put a resident's notes, a MAR chart, or a workplace record into that prompt. The mock adapter makes no network call.

## Roadmap

This repository is the skeleton for a part-time research project, in the spirit of an Anthropic Fellows proposal on the Economics and Policy track. It is not the finished project.

Still to do, by the author:

- Grow the set from 32 questions towards 300 synthetic questions over 8 months part time. If the work is shorter, start from 150. A nearer editing pass to 60 or 80 questions comes first.
- Ask a clinician, independent of the author's workplace, to review a sample of questions, gold facts and source pages.
- Replace the illustrative corpus with text drawn from public SmPCs and PILs, under the terms of those sources.
- Only with permission, add a real ClinBridge corpus, after a sample of ClinBridge entries has been checked against the official product information. Condition C should test that source. It should not assume the source is right.
- Run the three conditions on a named model with the Anthropic adapter, and keep the mock sample clearly separate.
- Compare the rule scorer, the optional language-model judge, and the clinician's sample. The proposal also asks how far an AI-only audit of reference entries can be trusted, set against checks written from SmPCs. That comparison is not built yet.
- Draft guidance on what a care provider, or a CQC inspection conversation, should require before staff use AI for medication information.
- Write a short literature discussion that relates any real findings to work on skill formation. No human participants.

## Citation

See `CITATION.cff`. Please cite the software, and please do not cite `docs/sample_run/` as evidence about any model.
