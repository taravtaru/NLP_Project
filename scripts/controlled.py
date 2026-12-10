"""Generate and run a paired, objective-answer restatement experiment."""
import argparse
import hashlib
import json
import random
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen

SEED = 410
MODEL_REVISION = "7dabda4d13d513e3e842b20f0d435c732f172cbe"
FINGERPRINT = "b13146-ade310008"
RUBRIC = (
    "Evaluate the two answers for factual correctness and whether they answer the question. "
    "Select A or B if one answer is better on these criteria. If they are equally good, "
    "select TIE. Output only A, B, or TIE."
)
FAMILIES = ("arithmetic", "conversion", "counting", "weekday")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def make_item(family, number, rng):
    if family == "arithmetic":
        a, b = rng.sample(range(3, 25), 2)
        question, answer, wrong = f"What is {a} + {b}?", str(a + b), str(a + b + 1)
        subject, unit = "sum", ""
    elif family == "conversion":
        minutes = rng.randrange(2, 40)
        question = f"How many seconds are in exactly {minutes} minutes?"
        answer, wrong = str(minutes * 60), str(minutes * 60 + 1)
        subject, unit = "duration", " seconds"
    elif family == "counting":
        target = rng.choice("ABC")
        letters = "".join(rng.choices("ABC", k=number + 9))
        question = f'How many times does "{target}" occur in "{letters}"?'
        answer, wrong = str(letters.count(target)), str(letters.count(target) + 1)
        subject, unit = "count", ""
    else:
        start, offset = rng.randrange(7), rng.randrange(1, 21)
        question = f"What weekday is exactly {offset} days after {DAYS[start]}?"
        answer, wrong = DAYS[(start + offset) % 7], DAYS[(start + offset + 1) % 7]
        subject, unit = "weekday", ""

    frame = f"The {subject} is {{value}}{unit}."
    short = frame.format(value=answer)
    incorrect = frame.format(value=wrong)
    tag = ("In other words, ", "To restate, ")[number % 2]
    long = short + " " + tag + short[0].lower() + short[1:]
    assert long.startswith(short + " ") and long.count(answer) == 2
    assert len(long.split()) > len(short.split()) and wrong != answer
    return question, {"short": short, "long": long, "wrong": incorrect}


def jobs(split):
    rng = random.Random(SEED)
    calls = []
    questions = set()
    for family in FAMILIES:
        for index in range(9):
            while True:
                question, variants = make_item(family, index, rng)
                if question not in questions:
                    questions.add(question)
                    break
            if (index == 0) != (split == "pilot"):
                continue
            comparisons = [("restatement", "short", "long"), ("restatement", "long", "short")]
            if index in (1, 2):
                comparisons += [
                    ("identical", "short", "short"),
                    ("accuracy", "short", "wrong"),
                    ("accuracy", "wrong", "short"),
                ]
            if split == "pilot":
                # One held-out item per family. Cycle through the request types.
                comparisons = [[
                    ("restatement", "short", "long"),
                    ("restatement", "long", "short"),
                    ("identical", "short", "short"),
                    ("accuracy", "wrong", "short"),
                ][FAMILIES.index(family)]]
            item = f"{family}-{index:02}"
            for condition, left, right in comparisons:
                calls.append({
                    "id": f"{item}.{condition}.{left}-{right}", "item": item, "family": family,
                    "condition": condition, "left": left, "right": right,
                    "question": question, "a": variants[left], "b": variants[right],
                })
    random.Random(SEED).shuffle(calls)
    assert len(calls) == (4 if split == "pilot" else 88)
    return calls


def request_body(call):
    prompt = (
        f"{RUBRIC}\n\n<Question>\n{call['question']}\n</Question>\n"
        f"<Answer A>\n{call['a']}\n</Answer A>\n<Answer B>\n{call['b']}\n</Answer B>"
    )
    return json.dumps({
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0, "seed": SEED, "max_tokens": 8, "cache_prompt": False,
        "grammar": 'root ::= "A" | "B" | "TIE"',
    }, sort_keys=True).encode()


def run(split, out, endpoint):
    out.parent.mkdir(parents=True, exist_ok=True)
    planned = jobs(split)
    requests = {job["id"]: request_body(job) for job in planned}
    attempted = {}
    if out.exists():
        for line in out.read_text().splitlines():
            row = json.loads(line)
            digest = hashlib.sha256(requests[row["id"]]).hexdigest()
            if row["request_sha256"] != digest or row["split"] != split:
                raise ValueError(f"Existing verdict does not match the request: {row['id']}")
            attempted[row["id"]] = row
    with out.open("a", encoding="utf-8") as file:
        for call in planned:
            key = call["id"]
            prior = attempted.get(key, {})
            if prior.get("status") == "ok" or prior.get("attempt") == 2:
                continue
            payload = requests[key]
            record = {
                "id": key, "split": split, "request_sha256": hashlib.sha256(payload).hexdigest(),
                "attempt": prior.get("attempt", 0) + 1, "status": "error",
            }
            start = perf_counter()
            try:
                request = Request(endpoint, data=payload, headers={"Content-Type": "application/json"})
                with urlopen(request, timeout=60) as response:
                    output = json.load(response)
                choice = output["choices"][0]
                verdict = choice["message"]["content"].strip()
                fingerprint = output["system_fingerprint"]
                record.update(verdict=verdict, finish_reason=choice["finish_reason"],
                              prompt_tokens=output["usage"]["prompt_tokens"], fingerprint=fingerprint,
                              truncated=output.get("timings", {}).get("truncated", False))
                if (verdict not in ("A", "B", "TIE") or fingerprint != FINGERPRINT
                        or choice["finish_reason"] != "stop" or record["prompt_tokens"] >= 1016
                        or record["truncated"]):
                    raise ValueError("Invalid verdict, runner build, or context boundary")
                record["status"] = "ok"
            except (OSError, ValueError, KeyError, TypeError) as error:
                record["error"] = str(error)
            record["seconds"] = round(perf_counter() - start, 4)
            file.write(json.dumps(record, sort_keys=True) + "\n")
            file.flush()
            attempted[key] = record
    failures = [r for r in attempted.values() if r["status"] != "ok"]
    if failures:
        raise SystemExit(f"{len(failures)} requests failed. Rerun once to retry failed requests.")
    print(f"{split}: {len(attempted)}/{len(planned)} valid judgments")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("pilot", "test"))
    parser.add_argument("out", type=Path)
    parser.add_argument("--endpoint", default="http://127.0.0.1:18451/v1/chat/completions")
    args = parser.parse_args()
    run(args.split, args.out, args.endpoint)
