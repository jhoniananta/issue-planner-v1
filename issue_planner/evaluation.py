from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Iterable

from issue_planner.planner import IssuePlanner, PlannerRun
from issue_planner.schema import (
    EvaluationCase,
    EvaluationCaseResult,
    EvaluationCheck,
    EvaluationReport,
)


@dataclass(slots=True)
class EvaluationOutcome:
    report: EvaluationReport
    case_runs: dict[str, PlannerRun]


def load_evaluation_cases(dataset_path: Path) -> list[EvaluationCase]:
    raw_cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    return [EvaluationCase.model_validate(item) for item in raw_cases]


def _normalize(text: str) -> str:
    return text.casefold()


def _format_concept_group(group: Iterable[str]) -> str:
    return " / ".join(group)


def _missing_concept_groups(text: str, groups: list[list[str]]) -> list[str]:
    normalized_text = _normalize(text)
    missing_groups: list[str] = []

    for group in groups:
        if not any(_normalize(term) in normalized_text for term in group):
            missing_groups.append(_format_concept_group(group))

    return missing_groups


def _present_forbidden_terms(text: str, terms: list[str]) -> list[str]:
    normalized_text = _normalize(text)
    return [term for term in terms if _normalize(term) in normalized_text]


def _plan_text(run: PlannerRun) -> str:
    plan = run.plan
    parts = [
        plan.summary,
        *plan.assumptions,
        *plan.open_questions,
    ]
    parts.extend(task.title for task in plan.tasks)
    parts.extend(task.description for task in plan.tasks)
    parts.extend(risk.risk for risk in plan.risks)
    parts.extend(risk.impact for risk in plan.risks)
    parts.extend(risk.mitigation for risk in plan.risks)
    parts.extend(test.title for test in plan.test_cases)
    parts.extend(test.description for test in plan.test_cases)
    return "\n".join(parts)


def _test_case_text(run: PlannerRun) -> str:
    parts: list[str] = []
    for test_case in run.plan.test_cases:
        parts.append(test_case.title)
        parts.append(test_case.description)
    return "\n".join(parts)


def _check_minimum(name: str, actual: int, minimum: int, label: str) -> EvaluationCheck:
    passed = actual >= minimum
    return EvaluationCheck(
        name=name,
        passed=passed,
        details=f"{label}: actual={actual}, expected>={minimum}",
        points_awarded=1 if passed else 0,
        points_possible=1,
    )


def evaluate_case(planner: IssuePlanner, case: EvaluationCase) -> tuple[EvaluationCaseResult, PlannerRun | None]:
    try:
        run = planner.generate_run(case.issue_text)
    except Exception as exc:
        result = EvaluationCaseResult(
            case_id=case.id,
            description=case.description,
            passed=False,
            score_percentage=0.0,
            checks=[],
            error=str(exc),
        )
        return result, None

    checks: list[EvaluationCheck] = [
        _check_minimum("minimum_tasks", len(run.plan.tasks), case.min_tasks, "tasks"),
        _check_minimum(
            "minimum_test_cases",
            len(run.plan.test_cases),
            case.min_test_cases,
            "test_cases",
        ),
        _check_minimum(
            "minimum_assumptions",
            len(run.plan.assumptions),
            case.min_assumptions,
            "assumptions",
        ),
        _check_minimum(
            "minimum_open_questions",
            len(run.plan.open_questions),
            case.min_open_questions,
            "open_questions",
        ),
    ]

    full_text = _plan_text(run)
    missing_anywhere = _missing_concept_groups(full_text, case.required_concepts_anywhere)
    checks.append(
        EvaluationCheck(
            name="required_concepts_anywhere",
            passed=not missing_anywhere,
            details=(
                "All required concept groups found."
                if not missing_anywhere
                else f"Missing concept groups: {', '.join(missing_anywhere)}"
            ),
            points_awarded=2 if not missing_anywhere else 0,
            points_possible=2,
        )
    )

    test_text = _test_case_text(run)
    missing_test_concepts = _missing_concept_groups(test_text, case.required_concepts_in_test_cases)
    checks.append(
        EvaluationCheck(
            name="required_concepts_in_test_cases",
            passed=not missing_test_concepts,
            details=(
                "All required test-case concept groups found."
                if not missing_test_concepts
                else f"Missing test-case concept groups: {', '.join(missing_test_concepts)}"
            ),
            points_awarded=2 if not missing_test_concepts else 0,
            points_possible=2,
        )
    )

    forbidden_present = _present_forbidden_terms(full_text, case.forbidden_terms_anywhere)
    checks.append(
        EvaluationCheck(
            name="forbidden_terms_anywhere",
            passed=not forbidden_present,
            details=(
                "No forbidden terms found."
                if not forbidden_present
                else f"Forbidden terms found: {', '.join(forbidden_present)}"
            ),
            points_awarded=1 if not forbidden_present else 0,
            points_possible=1,
        )
    )

    total_awarded = sum(check.points_awarded for check in checks)
    total_possible = sum(check.points_possible for check in checks)
    score_percentage = round((total_awarded / total_possible) * 100, 2) if total_possible else 100.0
    passed = all(check.passed for check in checks)

    result = EvaluationCaseResult(
        case_id=case.id,
        description=case.description,
        passed=passed,
        score_percentage=score_percentage,
        checks=checks,
    )
    return result, run


def evaluate_dataset(
    planner: IssuePlanner,
    cases: list[EvaluationCase],
) -> EvaluationOutcome:
    case_results: list[EvaluationCaseResult] = []
    case_runs: dict[str, PlannerRun] = {}

    for case in cases:
        result, run = evaluate_case(planner, case)
        case_results.append(result)
        if run is not None:
            case_runs[case.id] = run

    passed_cases = sum(1 for result in case_results if result.passed)
    overall_score_percentage = round(
        sum(result.score_percentage for result in case_results) / len(case_results),
        2,
    ) if case_results else 100.0

    report = EvaluationReport(
        generated_at=datetime.now(timezone.utc),
        model=planner.settings.model,
        used_mock=planner.use_mock,
        total_cases=len(case_results),
        passed_cases=passed_cases,
        overall_score_percentage=overall_score_percentage,
        case_results=case_results,
    )
    return EvaluationOutcome(report=report, case_runs=case_runs)
