from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from openai import OpenAI, OpenAIError

from issue_planner.config import Settings
from issue_planner.prompts import SYSTEM_PROMPT, build_user_prompt
from issue_planner.schema import (
    ImplementationPlan,
    PlannerRunArtifact,
    RiskItem,
    TaskItem,
    TestCase,
)


@dataclass(slots=True)
class PlannerRun:
    issue_text: str
    system_prompt: str
    user_prompt: str
    plan: ImplementationPlan
    model: str
    used_mock: bool

    def to_artifact(self) -> PlannerRunArtifact:
        return PlannerRunArtifact(
            generated_at=datetime.now(timezone.utc),
            model=self.model,
            used_mock=self.used_mock,
            issue_text=self.issue_text,
            system_prompt=self.system_prompt,
            user_prompt=self.user_prompt,
            plan=self.plan,
        )


class IssuePlanner:
    def __init__(self, settings: Settings, use_mock: bool = False) -> None:
        self.settings = settings
        self.use_mock = use_mock

    def generate(self, issue_text: str) -> ImplementationPlan:
        return self.generate_run(issue_text).plan

    def generate_run(self, issue_text: str) -> PlannerRun:
        system_prompt = SYSTEM_PROMPT
        user_prompt = build_user_prompt(issue_text)

        if self.use_mock:
            plan = self._mock_plan(issue_text)
            return PlannerRun(
                issue_text=issue_text,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                plan=plan,
                model=self.settings.model,
                used_mock=True,
            )

        if not self.settings.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is not set. Add it to your environment or run with --mock."
            )

        client = OpenAI(api_key=self.settings.openai_api_key)
        try:
            response = client.responses.parse(
                model=self.settings.model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                text_format=ImplementationPlan,
            )
        except OpenAIError as exc:
            raise RuntimeError(f"OpenAI API request failed: {exc}") from exc

        plan = getattr(response, "output_parsed", None)
        if plan is None:
            raw_output = getattr(response, "output_text", "") or "No output text available."
            raise RuntimeError(
                "The model response could not be parsed into the ImplementationPlan schema.\n"
                f"Raw output:\n{raw_output}"
            )

        return PlannerRun(
            issue_text=issue_text,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            plan=plan,
            model=self.settings.model,
            used_mock=False,
        )

    def _mock_plan(self, issue_text: str) -> ImplementationPlan:
        topic = issue_text.strip().splitlines()[0][:80] or "the requested change"

        return ImplementationPlan(
            summary=(
                "This change should be implemented as a small, well-scoped feature with clear "
                "input handling, backend logic updates if needed, and verification before release. "
                "The first pass should focus on correctness and clarity rather than optimization."
            ),
            assumptions=[
                "The issue text describes a single feature or bug fix, not a large multi-team initiative.",
                "The current codebase already has a place where this behavior logically belongs.",
            ],
            tasks=[
                TaskItem(
                    title="Understand the current flow",
                    description=(
                        f"Inspect the existing code paths related to '{topic}' and identify where "
                        "input is received, processed, and surfaced to the user."
                    ),
                    priority="high",
                ),
                TaskItem(
                    title="Implement the required behavior",
                    description=(
                        "Update the relevant application logic so the requested behavior is handled "
                        "correctly, and keep the change minimal and well-contained."
                    ),
                    priority="high",
                ),
                TaskItem(
                    title="Add validation and edge-case handling",
                    description=(
                        "Handle missing data, invalid states, and user-facing failure cases so the "
                        "feature does not silently break under incomplete inputs."
                    ),
                    priority="medium",
                ),
            ],
            risks=[
                RiskItem(
                    risk="The issue text may omit constraints from surrounding systems.",
                    impact="Implementation could solve the local symptom while breaking adjacent behavior.",
                    mitigation="Review nearby flows and confirm assumptions before finalizing the change.",
                )
            ],
            test_cases=[
                TestCase(
                    title="Happy path",
                    description="Verify the requested behavior works correctly under normal expected input.",
                ),
                TestCase(
                    title="Edge input handling",
                    description="Verify the system responds safely when input is missing, malformed, or incomplete.",
                ),
            ],
            open_questions=[
                "Are there any non-functional requirements such as latency, security, or analytics tracking?",
                "Should the change preserve backward compatibility with an existing API or workflow?",
            ],
        )
