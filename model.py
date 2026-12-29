import json
import math
import os
import re
import sys
from collections import Counter, defaultdict


def resource_path(name):
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, name)


def tokens_of(text):
    text = text.lower()
    text = re.sub(r"https?://\S+|www\.\S+", " رابط ", text)
    return re.findall(r"[a-zçğıöşüâîû]+|[\u0600-\u06ff]+|\d+", text)


class NaiveBayes:
    def __init__(self):
        self.class_count = Counter()
        self.word_count = defaultdict(Counter)
        self.vocab = set()
        self.total_words = Counter()
        self.trained = False

    def train(self, rows):
        for row in rows:
            label = row["label"]
            self.class_count[label] += 1
            for tok in tokens_of(row["text"]):
                self.word_count[label][tok] += 1
                self.vocab.add(tok)
                self.total_words[label] += 1
        self.trained = bool(rows)

    def scam_probability(self, text):
        if not self.trained:
            return 0.5
        toks = tokens_of(text)
        if not toks:
            return 0.5
        scores = {}
        total_docs = sum(self.class_count.values())
        v = len(self.vocab)
        for label in ("scam", "legit"):
            s = math.log((self.class_count[label] + 1) / (total_docs + 2))
            denom = self.total_words[label] + v
            for tok in toks:
                s += math.log((self.word_count[label][tok] + 1) / denom)
            scores[label] = s
        m = max(scores.values())
        a = math.exp(scores["scam"] - m)
        b = math.exp(scores["legit"] - m)
        return a / (a + b)


_model = None


def get_model():
    global _model
    if _model is None:
        _model = NaiveBayes()
        path = resource_path(os.path.join("data", "train.json"))
        try:
            with open(path, encoding="utf-8") as f:
                _model.train(json.load(f))
        except Exception:
            pass
    return _model
