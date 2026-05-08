from __future__ import annotations

import argparse
from pathlib import Path
import sys

from dotenv import load_dotenv

from issue_planner.config import load_settings
from issue_planner.evaluation import evaluate_dataset, load_evaluation_cases
from issue_planner.planner import IssuePlanner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a local evaluation dataset against the issue planner."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("evals") / "sample_cases.json",
        help="Path to the evaluation dataset JSON file.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run evals without calling the OpenAI API.",
    )
    parser.add_argument(
        "--save-report",
        type=Path,
        help="Optional path to save the evaluation report JSON.",
    )
    parser.add_argument(
        "--save-runs-dir",
        type=Path,
        help="Optional directory to save one full run artifact per evaluation case.",
    )
    parser.add_argument(
        "--fail-under",
        type=float,
        default=0.0,
        help="Exit with code 1 if the overall score falls below this percentage.",
    )
    return parser


def maybe_write_text(path: Path | None, content: str) -> None:
    if path is None:
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def save_case_runs(base_dir: Path | None, case_runs: dict[str, object]) -> None:
    if base_dir is None:
        return

    base_dir.mkdir(parents=True, exist_ok=True)
    for case_id, run in case_runs.items():
        artifact_path = base_dir / f"{case_id}.json"
        artifact_path.write_text(
            run.to_artifact().model_dump_json(indent=2),
            encoding="utf-8",
        )


def print_console_summary(report) -> None:
    print(
        f"Overall score: {report.overall_score_percentage}% "
        f"({report.passed_cases}/{report.total_cases} cases passed)"
    )

    for result in report.case_results:
        status = "PASS" if result.passed else "FAIL"
        print(f"\n[{status}] {result.case_id} - {result.description} ({result.score_percentage}%)")
        if result.error:
            print(f"  Error: {result.error}")
            continue

        for check in result.checks:
            prefix = "ok" if check.passed else "x"
            print(f"  - {prefix} {check.name}: {check.details}")


def main() -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args()

    try:
        cases = load_evaluation_cases(args.dataset)
    except Exception as exc:
        parser.exit(1, f"Error loading dataset: {exc}\n")
        return 1

    planner = IssuePlanner(settings=load_settings(), use_mock=args.mock)

    try:
        outcome = evaluate_dataset(planner, cases)
    except Exception as exc:
        parser.exit(1, f"Error running evaluation: {exc}\n")
        return 1

    print_console_summary(outcome.report)

    if args.save_report:
        maybe_write_text(args.save_report, outcome.report.model_dump_json(indent=2))
    save_case_runs(args.save_runs_dir, outcome.case_runs)

    if outcome.report.overall_score_percentage < args.fail_under:
        print(
            f"\nFailing because overall score {outcome.report.overall_score_percentage}% "
            f"is below threshold {args.fail_under}%.",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
