"""REST endpoints consumed by the Next.js frontend."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..auth import require_founder, require_founder_or_cron
from ..domain.enums import Market, Period, ResultStatus
from ..domain.models import (
    AnalysisRunResult,
    AnalyticsSummary,
    AutomationRunRecord,
    HealthResponse,
    ManualOddsRequest,
    MarketProbabilityView,
    MatchAnalysis,
    PredictionRecord,
    ResultUpdateRequest,
    SettlementSummary,
)
from ..providers.base import ProviderError
from ..services.pipeline import BoomPickService

router = APIRouter(prefix="/api", tags=["BoomPick"])


def get_service(request: Request) -> BoomPickService:
    return request.app.state.service


@router.get("/health", response_model=HealthResponse)
def health(service: BoomPickService = Depends(get_service)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=service.settings.version,
        provider=service.provider.name,
        model_version=service.settings.model_version,
        repository=service.repo.name,
        auth_required=service.settings.auth_enabled,
    )


@router.get("/fixtures", dependencies=[Depends(require_founder)])
def list_fixtures(
    on_date: date = Query(default_factory=date.today, alias="date"),
    service: BoomPickService = Depends(get_service),
):
    try:
        return service.fixtures(on_date)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post(
    "/analysis/run",
    response_model=AnalysisRunResult,
    dependencies=[Depends(require_founder_or_cron)],
)
def run_analysis(
    on_date: date = Query(default_factory=date.today, alias="date"),
    sandbox: bool = Query(default=False),
    service: BoomPickService = Depends(get_service),
) -> AnalysisRunResult:
    try:
        summary, _ = service.run_analysis(on_date, is_sandbox=sandbox)
        return AnalysisRunResult(**summary)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get(
    "/analysis/{fixture_id}",
    response_model=MatchAnalysis,
    dependencies=[Depends(require_founder)],
)
def get_analysis(
    fixture_id: str,
    service: BoomPickService = Depends(get_service),
) -> MatchAnalysis:
    analysis = service.get_analysis(fixture_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="No analysis exists for this fixture")
    return analysis


@router.post(
    "/fixtures/{fixture_id}/odds",
    response_model=list[MarketProbabilityView],
    dependencies=[Depends(require_founder)],
)
def add_manual_odds(
    fixture_id: str,
    payload: ManualOddsRequest,
    service: BoomPickService = Depends(get_service),
) -> list[MarketProbabilityView]:
    try:
        return service.add_manual_odds(fixture_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/selections", dependencies=[Depends(require_founder)])
def list_selections(
    on_date: date = Query(default_factory=date.today, alias="date"),
    sort: Literal["ev", "probability", "confidence"] = "ev",
    service: BoomPickService = Depends(get_service),
):
    return service.selections(on_date, sort)


@router.get("/accumulator", dependencies=[Depends(require_founder)])
def get_accumulator(
    on_date: date = Query(default_factory=date.today, alias="date"),
    target: float | None = Query(default=None, gt=1.0),
    service: BoomPickService = Depends(get_service),
):
    return service.accumulator(on_date, target)


@router.post("/accumulator/generate", dependencies=[Depends(require_founder)])
def generate_accumulator(
    on_date: date = Query(default_factory=date.today, alias="date"),
    target: float | None = Query(default=None, gt=1.0),
    stake: float = Query(default=10.0, gt=0),
    service: BoomPickService = Depends(get_service),
):
    return service.generate_accumulator(on_date, target, stake)


@router.get(
    "/predictions",
    response_model=list[PredictionRecord],
    dependencies=[Depends(require_founder)],
)
def list_predictions(
    on_date: date | None = Query(default=None, alias="date"),
    result: ResultStatus | None = None,
    market: Market | None = None,
    model_version: str | None = None,
    service: BoomPickService = Depends(get_service),
) -> list[PredictionRecord]:
    filters = {
        "date": on_date,
        "result": result,
        "market": market,
        "model_version": model_version,
    }
    return service.predictions(filters)


@router.patch(
    "/predictions/{prediction_id}/result",
    response_model=PredictionRecord,
    dependencies=[Depends(require_founder)],
)
def update_result(
    prediction_id: str,
    payload: ResultUpdateRequest,
    service: BoomPickService = Depends(get_service),
) -> PredictionRecord:
    outcome = payload.actual_outcome
    if payload.result_status == ResultStatus.WON and outcome is None:
        outcome = True
    if payload.result_status == ResultStatus.LOST and outcome is None:
        outcome = False
    updated = service.update_result(prediction_id, payload.result_status, outcome)
    if updated is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return updated


@router.delete("/predictions/sandbox", dependencies=[Depends(require_founder)])
def clear_sandbox_predictions(service: BoomPickService = Depends(get_service)) -> dict:
    removed = service.clear_sandbox_predictions()
    return {"removed": removed}


@router.get(
    "/analytics",
    response_model=AnalyticsSummary,
    dependencies=[Depends(require_founder)],
)
def get_analytics(
    period: Period = Period.MONTH,
    service: BoomPickService = Depends(get_service),
) -> AnalyticsSummary:
    return service.analytics(period)


@router.get(
    "/automation/runs",
    response_model=list[AutomationRunRecord],
    dependencies=[Depends(require_founder)],
)
def list_automation_runs(
    limit: int = Query(default=30, ge=1, le=100),
    service: BoomPickService = Depends(get_service),
) -> list[AutomationRunRecord]:
    return service.automation_runs(limit)


@router.post(
    "/automation/run",
    response_model=AnalysisRunResult,
    dependencies=[Depends(require_founder_or_cron)],
)
def run_automation(
    on_date: date = Query(default_factory=date.today, alias="date"),
    sandbox: bool = Query(default=False),
    service: BoomPickService = Depends(get_service),
) -> AnalysisRunResult:
    try:
        summary, _ = service.run_analysis(on_date, log_run=True, is_sandbox=sandbox)
        return AnalysisRunResult(**summary)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post(
    "/automation/settle",
    response_model=SettlementSummary,
    dependencies=[Depends(require_founder_or_cron)],
)
def settle_predictions(
    service: BoomPickService = Depends(get_service),
) -> SettlementSummary:
    return service.settle_pending_predictions(log_run=True)
