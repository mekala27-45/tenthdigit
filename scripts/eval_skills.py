"""Run the evals of every runtime skill and write results/skills/evals.json.

Grounding and the rule tier need no model and run on every commit. The behavior tier replays the
desk with the skill loaded, from recordings; with none recorded it reports not recorded, and a skill
loads on the first two tiers alone until recordings exist.

python scripts/eval_skills.py           # writes the results
python scripts/eval_skills.py --check   # fails when the written results are out of date
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_skills import evals, ground, parse

SKILLS = ROOT / "skills"
EVALS = ROOT / "evals" / "skills"
OUT = ROOT / "results" / "skills" / "evals.json"


def results() -> list[evals.Result]:
    found: list[evals.Result] = []
    for skill in parse.read_all(SKILLS):
        sources_path = skill.path.parent / "sources.json"
        case_path = EVALS / f"{skill.name}.yaml"
        if not sources_path.exists():
            grounding = evals.Tier(status="failed", problems=["no sources.json"])
        else:
            problems = ground.agrees(skill, ground.read(sources_path))
            grounding = evals.Tier(status="failed" if problems else "passed", problems=problems)
        if not case_path.exists() or not sources_path.exists():
            rules = evals.Tier(status="failed", problems=["no eval cases"])
            cases = 0
        else:
            ev = evals.read(case_path)
            cases = len(ev.cases)
            rules = evals.rule_tier(skill, ev, ground.read(sources_path))
        behavior = evals.Tier(
            status="not recorded", problems=["no recordings of the desk with this skill yet"]
        )
        found.append(
            evals.Result(skill=skill.name, cases=cases, grounding=grounding, rules=rules, behavior=behavior)
        )
    return found


def render(found: list[evals.Result]) -> str:
    report = {
        "skills": [json.loads(r.model_dump_json()) for r in found],
        "loading": sorted(r.skill for r in found if r.loads),
        "cases": sum(r.cases for r in found),
    }
    return json.dumps(report, indent=1) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    found = results()
    text = render(found)
    failed = [r.skill for r in found if not r.loads]
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("results/skills/evals.json is out of date; run python scripts/eval_skills.py")
            return 1
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, encoding="utf-8")
    print(f"{len(found) - len(failed)} skills load; {sum(r.cases for r in found)} cases")
    for name in failed:
        print(f"{name} does not load")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
