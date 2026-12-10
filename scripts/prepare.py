"""Verify pinned MT-Bench inputs and produce compact, derived first-turn records."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.request import urlopen

import duckdb

HF_SPACE = "https://huggingface.co/spaces/lmsys/mt-bench/resolve/a4b674ca573c24143824ac7f60d9173e7081e37d"
HF_DATA = "https://huggingface.co/datasets/lmsys/mt_bench_human_judgments/resolve/f7d2896d2cc5d80f8b55c2bbc722613555233c25"
SOURCES = {
    "questions.jsonl": (
        "https://raw.githubusercontent.com/lm-sys/FastChat/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/data/mt_bench/question.jsonl",
        "119565adbab82227089cefdb44c8d7e2cf04dc0a0ec233634c82e7d4e2a944f7",
    ),
    "gpt4.jsonl": (
        f"{HF_SPACE}/data/mt_bench/model_judgment/gpt-4_pair.jsonl",
        "d662c0b7d1d297f0494fcb4cc09fe8f054fa22d75deb4754a483a921984bc585",
    ),
    "human.parquet": (
        f"{HF_DATA}/data/human-00000-of-00001-25f4910818759289.parquet",
        "4877bc46a40929f4082c3c79593700fb897b1d6c7f4c473032694a01322f5769",
    ),
}
PILOT = frozenset(range(81, 152, 10))
BASELINE = "gpt-3.5-turbo"
OUTCOMES = ("model_1", "model_2", "tie")
QUESTION_BLOCK = re.compile(r"\A\[User Question\]\n(.*?)\n\n\[The Start of ", re.DOTALL)


def load_lines(path):
    with path.open(encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def file_digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def obtain(cache):
    cache.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in SOURCES.items():
        path = cache / name
        if not path.exists():
            temporary = path.with_suffix(".partial")
            with urlopen(url, timeout=90) as response, temporary.open("wb") as file:
                shutil.copyfileobj(response, file)
            if file_digest(temporary) != digest:
                raise ValueError(f"Checksum mismatch: {url}")
            temporary.replace(path)
        if file_digest(path) != digest:
            raise ValueError(f"Checksum mismatch: {path}")


def prompt_parts(text):
    question_match = QUESTION_BLOCK.search(text)
    if question_match is None:
        raise ValueError("Missing or malformed question in judge prompt")
    answers = []
    for side in "AB":
        start = f"[The Start of Assistant {side}'s Answer]"
        end = f"[The End of Assistant {side}'s Answer]"
        if text.count(start) != 1 or text.count(end) != 1:
            raise ValueError(f"Ambiguous candidate block {side}")
        before, after = text.split(start)
        if end in before:
            raise ValueError(f"Misordered candidate block {side}")
        answers.append(after.split(end)[0].strip())
    return question_match[1].strip(), answers


def pair_key(question, left, right):
    if left == right:
        raise ValueError("Expected two different candidate IDs")
    return question, *sorted((left, right))


def study(cache, output):
    questions = {q["question_id"]: q for q in load_lines(cache / "questions.jsonl")}
    categories = defaultdict(list)
    for qid, row in questions.items():
        categories[row["category"]].append(qid)
    assert len(questions) == 80 and sorted(map(len, categories.values())) == [10] * 8
    assert {min(ids) for ids in categories.values()} == PILOT

    records, answers_by_key = {}, {}
    audit = Counter()
    for row in load_lines(cache / "gpt4.jsonl"):
        if row["turn"] != 1:
            continue
        audit["archive_first_turn_rows"] += 1
        qid, left, right = row["question_id"], row["model_1"], row["model_2"]
        key = pair_key(qid, left, right)
        if key in records or BASELINE not in (left, right):
            raise ValueError(f"Unexpected comparison or duplicate {key}")
        question, answers = prompt_parts(row["g1_user_prompt"])
        reverse_question, reverse_answers = prompt_parts(row["g2_user_prompt"])
        if question != questions[qid]["turns"][0].strip() or question != reverse_question or answers != reverse_answers[::-1]:
            raise ValueError(f"Displayed texts disagree under order swap: {key}")
        game1, game2 = row["g1_winner"], row["g2_winner"]
        if {game1, game2} - {*OUTCOMES, "error"}:
            raise ValueError(f"Unexpected verdict vocabulary: {key}")
        audit["archive_invalid_verdicts"] += (game1 == "error") + (game2 == "error")
        records[key] = {
            "question": qid, "category": questions[qid]["category"],
            "split": "pilot" if qid in PILOT else "test", "models": [left, right],
            "judge_template": row["judge"][1], "g1": game1, "g2": game2,
            "words": [len(a.split()) for a in answers], "human": [0, 0, 0],
        }
        answers_by_key[key] = (question, dict(zip((left, right), answers)))

    connection = duckdb.connect()
    rows = connection.execute(
        "SELECT question_id, model_a, model_b, winner, judge, conversation_a, conversation_b "
        "FROM read_parquet(?) WHERE turn = 1", [str(cache / "human.parquet")],
    ).fetchall()
    connection.close()
    votes = defaultdict(set)
    keys_with_raw_votes = set()
    for qid, left, right, winner, rater, conversation_a, conversation_b in rows:
        audit["human_first_turn_rows"] += 1
        key = pair_key(qid, left, right)
        if key not in records:
            continue
        audit["human_joined_by_key"] += 1
        question, answers = answers_by_key[key]
        for model, conversation in ((left, conversation_a), (right, conversation_b)):
            messages = [(message["role"], message["content"].strip()) for message in conversation[:2]]
            if messages != [("user", question), ("assistant", answers[model])]:
                raise ValueError(f"Human and judge candidate texts disagree: {key}")
        if winner == "tie":
            label = "tie"
        else:
            winning_model = {"model_a": left, "model_b": right}[winner]
            label = OUTCOMES[records[key]["models"].index(winning_model)]
        vote_key = (key, rater)
        audit["human_repeated_rater_pair_rows"] += vote_key in votes
        votes[vote_key].add(label)
        keys_with_raw_votes.add(key)
        audit["human_verified_text_votes"] += 1
        audit["human_test_verified_text_votes"] += qid not in PILOT

    for (key, _), labels in votes.items():
        if len(labels) != 1:
            audit["human_conflicting_rater_pairs_omitted"] += 1
            continue
        records[key]["human"][OUTCOMES.index(next(iter(labels)))] += 1
    audit["human_verified_pairs"] = len(keys_with_raw_votes)
    audit["human_test_verified_pairs"] = sum(key[0] not in PILOT for key in keys_with_raw_votes)
    assert len(records) == 2400
    assert len({key[0] for key in records}) == 80
    assert audit["human_joined_by_key"] == audit["human_verified_text_votes"]
    output.mkdir(parents=True, exist_ok=True)
    with (output / "mt-bench.jsonl").open("w", encoding="utf-8") as file:
        for key in sorted(records):
            file.write(json.dumps(records[key], sort_keys=True) + "\n")
    (output / "input-audit.json").write_text(json.dumps(dict(sorted(audit.items())), indent=2) + "\n")
    print(f"Verified {len(records)} archived pairs and {audit['human_verified_text_votes']} matched votes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path(".cache/mt-bench"))
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    obtain(args.cache)
    study(args.cache, args.output)
