#!/usr/bin/env python3
import json
import re
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

SUPPORTED_EXTENSIONS = {".pdf", ".pdfx", ".musicxml", ".xml"}
STOPWORDS = {
    "a", "an", "and", "arr", "arranged", "book", "choral", "copy", "edition",
    "final", "marked", "octavo", "of", "p", "revised", "rev", "sa", "satb",
    "score", "ssa", "ssaa", "ssatb", "ttbb", "the", "unmarked", "version", "vocal",
}


def load_config(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ensure_dirs(config):
    output_dir = Path(config["state"]["output_dir"])
    tmp_dir = Path(config["state"]["tmp_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    return output_dir, tmp_dir


def normalize_text(text):
    text = text.lower().replace("&", " and ")
    text = re.sub(r"\.(pdf|pdfx|musicxml|xml)$", "", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def significant_tokens(text):
    tokens = []
    for token in normalize_text(text).split():
        if token in STOPWORDS:
            continue
        if len(token) == 1 and not token.isdigit():
            continue
        tokens.append(token)
    return tokens


def canonical_text(text):
    tokens = significant_tokens(text)
    return " ".join(tokens) if tokens else normalize_text(text)


def parse_dated_folder(name):
    match = re.match(r"^(\d{1,2})\.(\d{1,2})\.(\d{2})", name or "")
    if not match:
        return None
    month, day, year = map(int, match.groups())
    try:
        return date(2000 + year, month, day)
    except ValueError:
        return None


def is_supported_score(name):
    return Path(name).suffix.lower() in SUPPORTED_EXTENSIONS


def build_local_index(root):
    records = []
    for path in Path(root).rglob("*"):
        if not path.is_file():
            continue
        records.append(
            {
                "path": str(path),
                "name": path.name,
                "normalized": normalize_text(path.name),
                "canonical": canonical_text(path.name),
                "tokens": significant_tokens(path.name),
            }
        )
    return records


def score_match(query_name, candidate_name):
    query_norm = normalize_text(query_name)
    candidate_norm = normalize_text(candidate_name)
    if query_norm == candidate_norm:
        return 1.0
    query_tokens = significant_tokens(query_name)
    candidate_tokens = significant_tokens(candidate_name)
    if not query_tokens or not candidate_tokens:
        return 0.0
    query_set = set(query_tokens)
    candidate_set = set(candidate_tokens)
    shared = query_set & candidate_set
    if not shared:
        return 0.0
    overlap = (2 * len(shared)) / (len(query_set) + len(candidate_set))
    seq = SequenceMatcher(None, canonical_text(query_name), canonical_text(candidate_name)).ratio()
    bonus = 0.0
    if query_set == candidate_set:
        bonus += 0.2
    if canonical_text(query_name) in canonical_text(candidate_name) or canonical_text(candidate_name) in canonical_text(query_name):
        bonus += 0.08
    return min(1.0, 0.62 * overlap + 0.38 * seq + bonus)


def find_best_local_match(query_name, local_records):
    query_norm = normalize_text(query_name)
    query_set = set(significant_tokens(query_name))
    scored = []
    for record in local_records:
        score = score_match(query_name, record["name"])
        if score <= 0:
            continue
        shared = len(query_set & set(record["tokens"]))
        scored.append({"score": score, "shared": shared, "candidate": record})
    if not scored:
        return None
    scored.sort(key=lambda item: (-item["score"], -item["shared"], item["candidate"]["name"].lower()))
    best = scored[0]
    second_score = scored[1]["score"] if len(scored) > 1 else 0.0
    if query_norm == best["candidate"]["normalized"]:
        match_type = "exact"
    elif best["score"] >= 0.84 and best["shared"] >= 2 and best["score"] - second_score >= 0.08:
        match_type = "renamed"
    elif best["score"] >= 0.9 and best["shared"] >= 2:
        match_type = "renamed"
    elif best["score"] >= 0.78 and best["shared"] >= 2:
        match_type = "ambiguous"
    else:
        match_type = "missing"
    return {
        "match_type": match_type,
        "score": round(best["score"], 4),
        "candidate": best["candidate"],
    }
