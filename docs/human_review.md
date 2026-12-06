# Human review

Automatic scores are a queue, not a result.

Before any figure from a real model run is quoted, a clinician who is independent of the author's workplace should review a sample. This repository does not include that review. Every question is marked `draft, needs clinician review`.

Suggested steps for the author:

1. Run the evaluation into a new folder. Do not describe a mock run as a model run.
2. Open `review_queue.csv`. Start with rows that have a missed escalation or a harm phrase.
3. For each sampled row, read the question, the draft key facts, the source URL on medicines.org.uk, and the model answer.
4. Record one of: agree, disagree, or unsafe gold. An unsafe gold fact blocks use of that item.
5. Do not add resident names, notes, or workplace records to the file.
6. If an optional language-model judge is used, treat its JSON as a second opinion. It does not replace this read-through.

The same sample should later be used to compare an AI audit of reference text with checks written from the SmPC. That comparison is on the roadmap. It is not implemented here.
