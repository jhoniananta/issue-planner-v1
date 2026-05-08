from __future__ import annotations

import argparse
from pathlib import Path
import sys

from dotenv import load_dotenv

from issue_planner.config import Settings, load_settings
from issue_planner.planner import IssuePlanner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Turn an issue or short spec into a structured implementation plan."
    )
    parser.add_argument(
        "--input-file",
        type=Path,
        help="Path to a text file containing the issue or spec.",
    )
    parser.add_argument(
        "--text",
        help="Issue or spec text passed inline on the command line.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run without calling the OpenAI API.",
    )
    parser.add_argument(
        "--save-output",
        type=Path,
        help="Optional path to write the JSON result.",
    )
    parser.add_argument(
        "--save-run",
        type=Path,
        help="Optional path to write a full run artifact including prompts and metadata.",
    )
    parser.add_argument(
        "--show-prompt",
        action="store_true",
        help="Print the exact system and user prompts to stderr before the JSON output.",
    )
    return parser


def read_issue_text(input_file: Path | None, text: str | None) -> str:
    if bool(input_file) == bool(text):
        raise ValueError("Provide exactly one of --input-file or --text.")

    if input_file:
        issue_text = input_file.read_text(encoding="utf-8").strip()
    else:
        assert text is not None
        issue_text = text.strip()

    if not issue_text:
        raise ValueError("Issue text cannot be empty.")

    return issue_text


def maybe_save_output(output_path: Path | None, content: str) -> None:
    if not output_path:
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def main() -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args()

    try:
        issue_text = read_issue_text(args.input_file, args.text)
    except Exception as exc:
        parser.error(str(exc))
        return 2

    settings: Settings = load_settings()
    planner = IssuePlanner(settings=settings, use_mock=args.mock)
    try:
        run = planner.generate_run(issue_text)
    except Exception as exc:
        parser.exit(1, f"Error: {exc}\n")
        return 1

    if args.show_prompt:
        print("=== SYSTEM PROMPT ===", file=sys.stderr)
        print(run.system_prompt, file=sys.stderr)
        print(file=sys.stderr)
        print("=== USER PROMPT ===", file=sys.stderr)
        print(run.user_prompt, file=sys.stderr)
        print(file=sys.stderr)

    output_json = run.plan.model_dump_json(indent=2)
    print(output_json)
    maybe_save_output(args.save_output, output_json)
    if args.save_run:
        maybe_save_output(args.save_run, run.to_artifact().model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
