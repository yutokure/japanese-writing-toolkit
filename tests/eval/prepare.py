"""Print fixed prompts and prepare blinded review files for the quality evaluation."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import sys


CASES = Path(__file__).with_name("cases.json")
CONDITIONS = ("baseline", "nihongo", "yomiyasu", "natural-japanese", "integrated")
REVISION_CONDITIONS = ("before", "after")


def comparison_cases(cases, before_after):
    tags = {"compare", "revision"} if before_after else {"compare"}
    return {case_id: case for case_id, case in cases.items() if tags.intersection(case["tags"])}


def read_results(path, cases, conditions):
    groups = defaultdict(dict)
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError as error:
                raise ValueError(f"line {line_number}: {error}") from error

            if not isinstance(row, dict):
                raise ValueError(f"line {line_number}: expected a JSON object")
            case_id = row.get("case")
            trial = row.get("trial")
            condition = row.get("condition")
            output = row.get("output")
            if (
                not isinstance(case_id, str)
                or case_id not in cases
                or type(trial) is not int
                or trial < 1
                or condition not in conditions
                or not isinstance(output, str)
            ):
                raise ValueError(f"line {line_number}: invalid case, trial, condition, or output")

            group = groups[case_id, trial]
            if condition in group:
                raise ValueError(f"line {line_number}: duplicate case, trial, and condition")
            group[condition] = output

    if not groups:
        raise ValueError("no comparison results")
    for (case_id, trial), group in groups.items():
        missing = set(conditions).difference(group)
        if missing:
            raise ValueError(f"{case_id} trial {trial}: missing {', '.join(sorted(missing))}")
    return groups


def blind(args, cases):
    conditions = REVISION_CONDITIONS if args.before_after else CONDITIONS
    cases = comparison_cases(cases, args.before_after)
    groups = read_results(args.results, cases, conditions)
    review_path = args.output_dir / "review.jsonl"
    key_path = args.output_dir / "private-key.jsonl"
    if review_path.exists() or key_path.exists():
        raise ValueError("review.jsonl or private-key.jsonl already exists")

    rng = random.Random(args.seed)
    with review_path.open("x", encoding="utf-8") as review, key_path.open("x", encoding="utf-8") as key:
        for (case_id, trial), group in sorted(groups.items()):
            case = {name: value for name, value in cases[case_id].items() if name != "tags"}
            shuffled = list(conditions)
            rng.shuffle(shuffled)
            candidates = []
            mapping = {}
            for label, condition in zip("ABCDE", shuffled):
                candidates.append({"label": label, "output": group[condition]})
                mapping[label] = condition
            review.write(json.dumps({"case": case, "trial": trial, "candidates": candidates}, ensure_ascii=False) + "\n")
            key.write(json.dumps({"case": case_id, "trial": trial, "mapping": mapping}) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="list case IDs and modes")
    filters = listing.add_mutually_exclusive_group()
    filters.add_argument("--compare", action="store_true", help="limit the list to the five-condition comparison")
    filters.add_argument("--before-after", action="store_true", help="limit the list to the revision comparison")
    prompt = commands.add_parser("prompt", help="print the unchanged user prompt")
    prompt.add_argument("case")
    blinded = commands.add_parser("blind", help="randomize comparison candidates and write review files")
    blinded.add_argument("results", type=Path, help="UTF-8 JSONL with case, trial, condition, and output")
    blinded.add_argument("output_dir", type=Path, help="existing directory for the review and private key")
    blinded.add_argument("--seed", type=int, required=True)
    blinded.add_argument("--before-after", action="store_true", help="compare before and after instead of five conditions")
    args = parser.parse_args()

    cases = {case["id"]: case for case in json.loads(CASES.read_text(encoding="utf-8"))["cases"]}
    try:
        if args.command == "list":
            if args.compare or args.before_after:
                cases = comparison_cases(cases, args.before_after)
            for case_id, case in cases.items():
                print(f"{case_id}\t{case['mode']}")
        elif args.command == "prompt":
            if args.case not in cases:
                raise ValueError(f"unknown case: {args.case}")
            sys.stdout.write(cases[args.case]["prompt"])
        else:
            blind(args, cases)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
