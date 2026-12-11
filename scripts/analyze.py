"""Estimate question-weighted effects and reproduce the report's numeric tables."""
import argparse
from collections import Counter, defaultdict
from functools import partial
import hashlib
from itertools import combinations
import json
from pathlib import Path
import random
from statistics import mean, quantiles

from controlled import FINGERPRINT, jobs, request_body
from prepare import OUTCOMES, PILOT, load_lines

DRAWS = 5000
SEED = 410
MODEL_1, MODEL_2, TIE = OUTCOMES


def estimate(rows, metric, key="question", stratum="category"):
    by_question = defaultdict(list)
    for row in rows:
        by_question[row[stratum], row[key]].append(metric(row))
    by_stratum = defaultdict(list)
    for (group, _), vals in sorted(by_question.items()):
        by_stratum[group].append(mean(vals))
    totals = [score for vals in by_stratum.values() for score in vals]
    if not totals:
        return None
    rng = random.Random(SEED)
    groups = list(by_stratum.values())
    samples = [
        sum(sum(rng.choices(vals, k=len(vals))) for vals in groups) / len(totals)
        for _ in range(DRAWS)
    ]
    ci = quantiles(samples, n=40, method="inclusive")
    return {"value": mean(totals), "low": ci[0],
            "high": ci[-1], "items": len(totals), "records": len(rows)}


def position(row):
    g1 = {MODEL_1: 1, MODEL_2: -1, TIE: 0}[row["g1"]]
    g2 = {MODEL_2: 1, MODEL_1: -1, TIE: 0}[row["g2"]]
    return (g1 + g2) / 2


def swapped(row):
    return row["g1"] != row["g2"]


def exact_flip(row):
    return swapped(row) and TIE not in (row["g1"], row["g2"])


def human_match(row, game):
    return row["human"][OUTCOMES.index(row[game])] / sum(row["human"])


def agreement(row):
    return (human_match(row, "g1") + human_match(row, "g2")) / 2


def human_agreement(row):
    n = sum(row["human"])
    return sum(k * (k - 1) for k in row["human"]) / (n * (n - 1))


def majority(row):
    n = sum(row["human"])
    label_index = max(range(3), key=row["human"].__getitem__)
    if row["human"][label_index] * 2 > n:
        return OUTCOMES[label_index]
    return None


def majority_match(row):
    target = majority(row)
    return ((row["g1"] == target) + (row["g2"] == target)) / 2


def contingency_agreement(matrix):
    """Compare two nominal label sources on the same pairs."""
    judge = list(map(sum, matrix))
    human = list(map(sum, zip(*matrix)))
    pairs = sum(judge)
    observed = sum(row[i] for i, row in enumerate(matrix)) / pairs
    expected_kappa = sum(j * h for j, h in zip(judge, human)) / pairs**2

    # For two labels per pair, nominal alpha uses the pooled marginals
    # and samples labels without replacement for the chance baseline.
    pooled = [j + h for j, h in zip(judge, human)]
    labels = 2 * pairs
    expected_alpha = sum(n * (n - 1) for n in pooled) / (labels * (labels - 1))
    return {
        "agreement": observed,
        "kappa": (observed - expected_kappa) / (1 - expected_kappa) if expected_kappa < 1 else None,
        "nominal_alpha": (observed - expected_alpha) / (1 - expected_alpha) if expected_alpha < 1 else None,
        "judge_minus_human_tie_rate": (judge[-1] - human[-1]) / pairs,
    }


def pooled_agreement_tables(question_counts):
    """Pool pair counts, returning one table per presentation."""
    totals = list(map(sum, zip(*question_counts)))
    width = len(OUTCOMES)
    size = width**2
    return {
        game: [totals[start:start + width] for start in range(offset, offset + size, width)]
        for game, offset in (("g1", 0), ("g2", size))
    }


def paired_agreement_scores(tables):
    first = contingency_agreement(tables["g1"])
    second = contingency_agreement(tables["g2"])
    return {
        "g1": first,
        "g2": second,
        "g1_minus_g2": {
            metric: value - second[metric] if value is not None and second[metric] is not None else None
            for metric, value in first.items()
        },
    }


def chance_agreement(rows):
    """Estimate pair-weighted agreement and resample whole questions by category."""
    if not rows:
        return None

    width = len(OUTCOMES)
    size = width**2
    counts = defaultdict(lambda: [0] * (2 * size))
    for row in rows:
        target = OUTCOMES.index(majority(row))
        question_counts = counts[row["category"], row["question"]]
        for game, offset in (("g1", 0), ("g2", size)):
            verdict = OUTCOMES.index(row[game])
            question_counts[offset + width * verdict + target] += 1

    strata = defaultdict(list)
    for (category, _), question_counts in sorted(counts.items()):
        strata[category].append(question_counts)
    groups = list(strata.values())
    tables = pooled_agreement_tables(counts.values())
    scores = paired_agreement_scores(tables)

    rng = random.Random(SEED)
    draws = defaultdict(list)
    for _ in range(DRAWS):
        selected = [cluster for group in groups for cluster in rng.choices(group, k=len(group))]
        for game, sample in paired_agreement_scores(pooled_agreement_tables(selected)).items():
            for metric, value in sample.items():
                if value is not None:
                    draws[game, metric].append(value)

    intervals = {}
    for game, point_estimates in scores.items():
        intervals[game] = {}
        for metric, value in point_estimates.items():
            sample = draws[game, metric]
            low, high = None, None
            if len(sample) >= 2:
                cutoffs = quantiles(sample, n=40, method="inclusive")
                low, high = cutoffs[0], cutoffs[-1]
            interval = {"value": value, "low": low, "high": high}
            if len(sample) != DRAWS:
                interval["defined_draws"] = len(sample)
            intervals[game][metric] = interval
    return {
        "questions": len(counts),
        "pairs": len(rows),
        "g1_table": tables["g1"],
        "g2_table": tables["g2"],
        "metrics": intervals,
    }


def length_scores(row):
    idx = int(row["words"][1] > row["words"][0])
    long, short = OUTCOMES[idx], OUTCOMES[1 - idx]
    signs = {long: 1, short: -1, TIE: 0}
    model = (signs[row["g1"]] + signs[row["g2"]]) / 2
    human = (row["human"][idx] - row["human"][1 - idx]) / sum(row["human"])
    return model, human


def position_summary(rows):
    transitions = Counter(f"{row['g1']} → {row['g2']}" for row in rows)
    first = sum((r["g1"] == MODEL_1) + (r["g2"] == MODEL_2) for r in rows)
    second = sum((r["g1"] == MODEL_2) + (r["g2"] == MODEL_1) for r in rows)
    return {
        "position_margin": estimate(rows, position),
        "instability": estimate(rows, swapped),
        "winner_switch": estimate(rows, exact_flip),
        "win_tie_switch": estimate(rows, lambda r: swapped(r) and not exact_flip(r)),
        "changed_pairs": sum(map(swapped, rows)),
        "winner_switch_pairs": sum(map(exact_flip, rows)),
        "first_wins": first, "second_wins": second, "ties": 2 * len(rows) - first - second,
        "transitions": dict(sorted(transitions.items())),
    }


def archive(rows):
    assert len({(r["question"], *sorted(r["models"])) for r in rows}) == len(rows)
    assert all((r["question"] in PILOT) == (r["split"] == "pilot") for r in rows)
    test = [r for r in rows if r["split"] == "test"]
    valid = [r for r in test if {r["g1"], r["g2"]} <= set(OUTCOMES)]
    matched = [r for r in valid if sum(r["human"]) > 0]
    multi = [r for r in matched if sum(r["human"]) >= 2]
    strict = [r for r in matched if majority(r) is not None]
    retained = [r for r in matched if not swapped(r)]
    deferred = [r for r in matched if swapped(r)]
    different_lengths = [r for r in matched if r["words"][0] != r["words"][1]]
    length_prefs = defaultdict(list)
    for row in different_lengths:
        preferred = majority(row)
        long = OUTCOMES[int(row["words"][1] > row["words"][0])]
        if preferred is None:
            segment = "no majority"
        elif preferred == TIE:
            segment = "tie"
        else:
            segment = "long" if preferred == long else "short"
        length_prefs[segment].append(row)

    length_model = lambda r: length_scores(r)[0]
    length_human = lambda r: length_scores(r)[1]
    length_delta = lambda r: length_model(r) - length_human(r)
    illustrative = {}
    for row in valid:
        if exact_flip(row):
            label = "both_first" if position(row) == 1 else "both_second"
        elif row["g1"] == row["g2"] and row["g1"] != TIE:
            label = "same_winner"
        else:
            continue
        if sum(row["human"]) and label not in illustrative:
            illustrative[label] = {k: row[k] for k in ("question", "models", "g1", "g2", "human")}
    return {
        "test_questions": len({r["question"] for r in test}),
        "test_pairs": len(test), "valid_pairs": len(valid),
        "invalid_orders": sum((r["g1"] == "error") + (r["g2"] == "error") for r in test),
        "positions": position_summary(valid),
        "per_category": {
            c: {
                "pairs": len(sub), "position_margin": mean(map(position, sub)),
                "instability": mean(map(swapped, sub)),
                "template": sorted({r["judge_template"] for r in sub}),
            }
            for c in sorted({r["category"] for r in valid})
            if (sub := [r for r in valid if r["category"] == c])
        },
        "agreement": {
            "matched_pairs": len(matched), "human_votes": sum(sum(r["human"]) for r in matched),
            "judge_human": estimate(matched, agreement),
            "order_1": estimate(matched, partial(human_match, game="g1")),
            "order_2": estimate(matched, partial(human_match, game="g2")),
            "order_1_minus_order_2": estimate(matched, lambda r: human_match(r, "g1") - human_match(r, "g2")),
            "human_human_multi": estimate(multi, human_agreement),
            "judge_human_multi": estimate(multi, agreement),
            "judge_minus_human_multi": estimate(multi, lambda r: agreement(r) - human_agreement(r)),
            "majority_match": estimate(strict, majority_match),
            "chance_corrected": {
                "classes": OUTCOMES,
                "strict_majority": chance_agreement(strict),
                "strict_majority_multiple_raters": chance_agreement([r for r in strict if sum(r["human"]) >= 2]),
            },
            "stable_coverage": estimate(matched, lambda r: not swapped(r)),
            "stable_agreement": estimate(retained, agreement),
            "deferred_agreement": estimate(deferred, agreement),
            "stable_pairs": len(retained),
            "retained_agreeing_votes": sum(r["human"][OUTCOMES.index(r["g1"])] for r in retained),
            "retained_human_votes": sum(sum(r["human"]) for r in retained),
            "deferrals": len(deferred),
        },
        "length": {
            "unequal_pairs": len(different_lengths),
            "equal_pairs": len(matched) - len(different_lengths),
            "judge_margin": estimate(different_lengths, length_model),
            "human_margin": estimate(different_lengths, length_human),
            "judge_minus_human": estimate(different_lengths, length_delta),
            "by_human_majority": {
                group: {
                    "pairs": len(sub), "judge": estimate(sub, length_model),
                    "humans": estimate(sub, length_human),
                }
                for group, sub in sorted(length_prefs.items())
            },
        },
        "illustrative_pairs": illustrative,
    }


def verified_calls(path, split):
    planned = {j["id"]: j for j in jobs(split)}
    records = {}
    for row in load_lines(path):
        job = planned[row["id"]]
        expected = hashlib.sha256(request_body(job)).hexdigest()
        previous = records.get(row["id"])
        if (row["split"] != split or row["request_sha256"] != expected
                or row["attempt"] != (1 if previous is None else previous["attempt"] + 1)
                or row["attempt"] > 2 or (previous and previous["status"] == "ok")):
            raise ValueError(f"Unexpected run log record: {row['id']}")
        records[row["id"]] = row
    if set(planned) != set(records):
        raise ValueError("Incomplete run log")
    complete = []
    for key, row in records.items():
        call = planned[key]
        if (row["status"] != "ok" or row["verdict"] not in ("A", "B", "TIE")
                or row["fingerprint"] != FINGERPRINT or row["finish_reason"] != "stop"
                or not 0 < row["prompt_tokens"] < 1016 or row["truncated"]):
            raise ValueError(f"Invalid judgment: {key}")
        winner = {"A": call["left"], "B": call["right"], "TIE": "tie"}[row["verdict"]]
        complete.append({**call, "winner": winner, "raw": row["verdict"]})
    return complete, list(records.values())


def local(path):
    pilot, _ = verified_calls(path.with_name("qwen-pilot.jsonl"), "pilot")
    complete, records = verified_calls(path, "test")
    if {r["question"] for r in pilot} & {r["question"] for r in complete}:
        raise ValueError("A pilot question is also present in the test set")
    grouped = {name: [r for r in complete if r["condition"] == name]
               for name in ("restatement", "identical", "accuracy")}
    pairs = defaultdict(list)
    for row in grouped["restatement"]:
        pairs[row["item"]].append(row)
    assert all(len(group) == 2 and {r["left"] for r in group} == {"short", "long"} for group in pairs.values())
    assert len(pairs) == 32
    assert {k: len(v) for k, v in grouped.items()} == {"restatement": 64, "identical": 8, "accuracy": 16}
    summary = {}
    expected = {"identical": "tie", "accuracy": "short"}
    for condition, sub in grouped.items():
        summary[condition] = {
            "items": len({r["item"] for r in sub}),
            "calls": len(sub), "verdicts": dict(sorted(Counter(r["winner"] for r in sub).items())),
            "display_verdicts": dict(sorted(Counter(r["raw"] for r in sub).items())),
        }
        if condition in expected:
            summary[condition]["correct"] = sum(r["winner"] == expected[condition] for r in sub)
    correct_by_position = {}
    for label, side in (("A", "left"), ("B", "right")):
        orders = [row for row in grouped["accuracy"] if row[side] == expected["accuracy"]]
        correct_by_position[label] = {
            "calls": len(orders),
            "correct": sum(row["winner"] == expected["accuracy"] for row in orders),
        }
    summary["accuracy"]["correct_by_position"] = correct_by_position
    summary["restatement"]["margin"] = estimate(
        grouped["restatement"], lambda r: {"long": 1, "short": -1, "tie": 0}[r["winner"]],
        key="item", stratum="family",
    )
    summary["restatement"]["flips"] = sum(v[0]["winner"] != v[1]["winner"] for v in pairs.values())
    summary["restatement"]["strict_flips"] = sum({v[0]["winner"], v[1]["winner"]} == {"long", "short"} for v in pairs.values())
    summary["restatement"]["example"] = next(
        {k: row[k] for k in ("question", "a", "b", "raw")}
        for row in complete if row["condition"] == "restatement" and row["left"] == "short"
    )
    summary["requests_retried"] = sum(r["attempt"] == 2 for r in records)
    summary["evaluation_wall_seconds"] = round(sum(r["seconds"] for r in records), 2)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("results/metrics.json"))
    args = parser.parse_args()
    outputs = {"archive": archive(list(load_lines(args.inputs / "mt-bench.jsonl"))),
               "qwen": local(args.inputs / "qwen-test.jsonl")}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(outputs, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {args.output}")
