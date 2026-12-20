from fastapi import APIRouter, Depends, HTTPException, Request
from api.schemas import CreateRunRequest
from application.sprint_service import SprintService

router = APIRouter(prefix="/api/v1", tags=["sprints"])


def get_service(request: Request) -> SprintService:
    return request.app.state.container.sprint_service


@router.post("/runs")
def create_run(payload: CreateRunRequest, service: SprintService = Depends(get_service)):
    return service.start_refinement(payload.prd_text)


@router.get("/runs/{run_id}")
def get_run(run_id: str, service: SprintService = Depends(get_service)):
    try:
        return service.get_run(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/runs/{run_id}/approve")
def approve_run(run_id: str, service: SprintService = Depends(get_service)):
    try:
        return service.approve_and_export(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))