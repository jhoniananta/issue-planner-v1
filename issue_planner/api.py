from __future__ import annotations

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from issue_planner.config import load_settings
from issue_planner.planner import IssuePlanner
from issue_planner.schema import HealthResponse, PlanRequest, PlanResponse

load_dotenv()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Issue Planner API",
        version="1.0.0",
        description="HTTP API for generating structured implementation plans from issue text.",
    )

    # Keep CORS open for local frontend development. Tighten this for production.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        settings = load_settings()
        return HealthResponse(
            status="ok",
            model=settings.model,
            api_key_configured=bool(settings.openai_api_key),
        )

    @app.post("/plan", response_model=PlanResponse)
    def create_plan(request: PlanRequest) -> PlanResponse:
        issue_text = request.issue_text.strip()
        if not issue_text:
            raise HTTPException(status_code=400, detail="issue_text cannot be empty.")

        settings = load_settings()
        planner = IssuePlanner(settings=settings, use_mock=request.use_mock)

        try:
            run = planner.generate_run(issue_text)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        return PlanResponse(
            model=run.model,
            used_mock=run.used_mock,
            plan=run.plan,
            artifact=run.to_artifact() if request.include_artifact else None,
        )

    return app


app = create_app()
