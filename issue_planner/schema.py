from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TaskItem(BaseModel):
    title: str = Field(min_length=3, description="Short task title.")
    description: str = Field(min_length=10, description="Concrete implementation step.")
    priority: Literal["high", "medium", "low"]


class RiskItem(BaseModel):
    risk: str = Field(min_length=5, description="Potential delivery or technical risk.")
    impact: str = Field(min_length=5, description="Why this risk matters.")
    mitigation: str = Field(min_length=5, description="How to reduce the risk.")


class TestCase(BaseModel):
    title: str = Field(min_length=3, description="Short test case title.")
    description: str = Field(min_length=10, description="What should be verified.")


class ImplementationPlan(BaseModel):
    summary: str = Field(
        min_length=20,
        description="A concise summary of the work in 2 to 4 sentences.",
    )
    assumptions: list[str] = Field(
        default_factory=list,
        description="Reasonable assumptions when the issue text is incomplete.",
    )
    tasks: list[TaskItem] = Field(
        min_length=2,
        description="Ordered implementation tasks.",
    )
    risks: list[RiskItem] = Field(
        default_factory=list,
        description="Key risks and how to mitigate them.",
    )
    test_cases: list[TestCase] = Field(
        min_length=2,
        description="Tests that should be run before shipping.",
    )
    open_questions: list[str] = Field(
        default_factory=list,
        description="Clarifications needed before implementation is final.",
    )


class PlannerRunArtifact(BaseModel):
    generated_at: datetime
    model: str
    used_mock: bool
    issue_text: str
    system_prompt: str
    user_prompt: str
    plan: ImplementationPlan


class EvaluationCase(BaseModel):
    id: str = Field(min_length=2, description="Stable identifier for the evaluation case.")
    description: str = Field(min_length=5, description="Short human-readable description.")
    issue_text: str = Field(min_length=20, description="Input issue or spec text.")
    min_tasks: int = Field(default=2, ge=0)
    min_test_cases: int = Field(default=2, ge=0)
    min_assumptions: int = Field(default=0, ge=0)
    min_open_questions: int = Field(default=0, ge=0)
    required_concepts_anywhere: list[list[str]] = Field(
        default_factory=list,
        description=(
            "Each inner list is a synonym group. At least one term from each group "
            "must appear somewhere in the generated plan."
        ),
    )
    required_concepts_in_test_cases: list[list[str]] = Field(
        default_factory=list,
        description=(
            "Each inner list is a synonym group. At least one term from each group "
            "must appear in the generated test cases."
        ),
    )
    forbidden_terms_anywhere: list[str] = Field(
        default_factory=list,
        description="Terms that should not appear anywhere in the generated plan.",
    )


class EvaluationCheck(BaseModel):
    name: str
    passed: bool
    details: str
    points_awarded: int
    points_possible: int


class EvaluationCaseResult(BaseModel):
    case_id: str
    description: str
    passed: bool
    score_percentage: float
    checks: list[EvaluationCheck]
    error: str | None = None


class EvaluationReport(BaseModel):
    generated_at: datetime
    model: str
    used_mock: bool
    total_cases: int
    passed_cases: int
    overall_score_percentage: float
    case_results: list[EvaluationCaseResult]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    model: str
    api_key_configured: bool


class PlanRequest(BaseModel):
    issue_text: str = Field(min_length=1, description="Issue or short spec text.")
    use_mock: bool = Field(
        default=False,
        description="When true, bypasses the OpenAI API and returns the mock plan.",
    )
    include_artifact: bool = Field(
        default=False,
        description="When true, include prompts and metadata in the response.",
    )


class PlanResponse(BaseModel):
    model: str
    used_mock: bool
    plan: ImplementationPlan
    artifact: PlannerRunArtifact | None = None
