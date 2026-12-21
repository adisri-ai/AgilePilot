from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from api.schemas import CreateRunRequest, UpdateStoryRequest
from application.sprint_service import SprintService

router = APIRouter(prefix="/api/v1", tags=["sprints"])


def get_service(request: Request) -> SprintService:
    return request.app.state.container.sprint_service


@router.post("/runs")
def create_run(payload: CreateRunRequest, service: SprintService = Depends(get_service)):
    return service.start_refinement(payload.prd_text)


@router.post("/runs/init")
def init_stream_run(payload: CreateRunRequest, service: SprintService = Depends(get_service)):
    run_id = service.init_stream_run(payload.prd_text)
    return {"run_id": run_id, "status": "initialized"}


@router.get("/runs/{run_id}/stream")
def stream_run(run_id: str, service: SprintService = Depends(get_service)):
    return StreamingResponse(
        service.stream_run(run_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.get("/runs/{run_id}")
def get_run(run_id: str, service: SprintService = Depends(get_service)):
    try:
        return service.get_run(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/runs/{run_id}/stories/{story_id}")
def edit_story(
    run_id: str,
    story_id: str,
    payload: UpdateStoryRequest,
    service: SprintService = Depends(get_service),
):
    try:
        return service.update_story(
            run_id=run_id,
            story_id=story_id,
            title=payload.title,
            description=payload.description,
            acceptance_criteria=payload.acceptance_criteria,
            final_points=payload.final_points,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/runs/{run_id}/approve")
def approve_run(run_id: str, service: SprintService = Depends(get_service)):
    try:
        return service.approve_and_export(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))