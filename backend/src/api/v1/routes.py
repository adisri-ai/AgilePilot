from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import StreamingResponse
from api.schemas import CreateRunRequest, UpdateStoryRequest
from application.sprint_service import SprintService
from infrastructure.persistence.idempotency import IdempotencyStore

router = APIRouter(prefix="/api/v1", tags=["sprints"])


def get_service(request: Request) -> SprintService:
    return request.app.state.container.sprint_service


def get_idempotency(request: Request) -> tuple[IdempotencyStore, int]:
    container = request.app.state.container
    return container.idempotency_store, container.settings.idempotency_ttl_seconds


@router.post("/runs")
def create_run(
    payload: CreateRunRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: SprintService = Depends(get_service),
    idem: tuple[IdempotencyStore, int] = Depends(get_idempotency),
):
    store, ttl = idem
    endpoint = "POST:/api/v1/runs"
    if idempotency_key:
        lock = store.get_lock(idempotency_key, endpoint) if hasattr(store, "get_lock") else None
        if lock:
            with lock:
                cached = store.get(idempotency_key, endpoint)
                if cached:
                    return cached[1]
                result = service.start_refinement(payload.prd_text)
                store.save(idempotency_key, endpoint, 200, result, ttl)
                return result

        cached = store.get(idempotency_key, endpoint)
        if cached:
            return cached[1]

    result = service.start_refinement(payload.prd_text)
    if idempotency_key:
        store.save(idempotency_key, endpoint, 200, result, ttl)
    return result


@router.post("/runs/init")
def init_stream_run(
    payload: CreateRunRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: SprintService = Depends(get_service),
    idem: tuple[IdempotencyStore, int] = Depends(get_idempotency),
):
    store, ttl = idem
    endpoint = "POST:/api/v1/runs/init"
    if idempotency_key:
        cached = store.get(idempotency_key, endpoint)
        if cached:
            return cached[1]

    run_id = service.init_stream_run(payload.prd_text)
    result = {"run_id": run_id, "status": "initialized"}
    if idempotency_key:
        store.save(idempotency_key, endpoint, 200, result, ttl)
    return result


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
def approve_run(
    run_id: str,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    service: SprintService = Depends(get_service),
    idem: tuple[IdempotencyStore, int] = Depends(get_idempotency),
):
    store, ttl = idem
    endpoint = f"POST:/api/v1/runs/{run_id}/approve"
    if idempotency_key:
        cached = store.get(idempotency_key, endpoint)
        if cached:
            return cached[1]

    try:
        result = service.approve_and_export(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    if idempotency_key:
        store.save(idempotency_key, endpoint, 200, result, ttl)
    return result