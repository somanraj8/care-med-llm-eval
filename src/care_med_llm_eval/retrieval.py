"""Small BM25 index over a local JSON corpus.

This is a teaching implementation so the pipeline runs offline.
It is not a production search engine.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN.findall((text or "").lower())


def load_corpus(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    snippets = data.get("snippets", data if isinstance(data, list) else None)
    if not isinstance(snippets, list):
        raise ValueError("Corpus %s has no snippets list" % path)
    return snippets


class BM25Index:
    def __init__(self, snippets: list[dict], k1: float = 1.5, b: float = 0.75):
        self.snippets = snippets
        self.k1 = k1
        self.b = b
        self.tokenized = [tokenize(item.get("text", "") + " " + item.get("title", "")) for item in snippets]
        self.n_docs = len(snippets)
        lengths = [len(tokens) for tokens in self.tokenized]
        self.avgdl = (sum(lengths) / self.n_docs) if self.n_docs else 0.0
        df: Counter[str] = Counter()
        for tokens in self.tokenized:
            df.update(set(tokens))
        self.df = df

    def score(self, query: str) -> list[tuple[float, int]]:
        if not self.n_docs:
            return []
        scores: list[tuple[float, int]] = []
        query_terms = tokenize(query)
        for index, tokens in enumerate(self.tokenized):
            tf = Counter(tokens)
            length = len(tokens) or 1
            total = 0.0
            for term in query_terms:
                freq = tf.get(term, 0)
                if not freq:
                    continue
                n_docs = self.df[term]
                idf = math.log(1 + (self.n_docs - n_docs + 0.5) / (n_docs + 0.5))
                denom = freq + self.k1 * (1 - self.b + self.b * length / (self.avgdl or 1))
                total += idf * (freq * (self.k1 + 1)) / denom
            scores.append((total, index))
        scores.sort(key=lambda pair: (-pair[0], pair[1]))
        return scores

    def top(self, query: str, k: int = 3) -> list[dict]:
        hits = []
        for score, index in self.score(query)[:k]:
            snippet = dict(self.snippets[index])
            snippet["score"] = score
            hits.append(snippet)
        return hits
