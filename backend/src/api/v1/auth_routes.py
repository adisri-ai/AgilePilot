import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status

from api.dependencies import get_current_user
from api.schemas import (
    CreateProjectRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
)
from core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/v1", tags=["auth & projects"])


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request):
    container = request.app.state.container
    try:
        user = container.workspace_repo.create_user(
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
        )
    except Exception:
        raise HTTPException(status_code=409, detail="Email already registered")

    return {
        "user": {"id": user["id"], "email": user["email"], "full_name": user["full_name"]},
        "access_token": create_access_token(user["id"], user["email"], container.settings),
        "refresh_token": create_refresh_token(user["id"], container.settings),
        "token_type": "bearer",
    }


@router.post("/auth/login")
def login(payload: LoginRequest, request: Request):
    container = request.app.state.container
    user = container.workspace_repo.get_user_by_email(payload.email)
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return {
        "user": {"id": user["id"], "email": user["email"], "full_name": user["full_name"]},
        "access_token": create_access_token(user["id"], user["email"], container.settings),
        "refresh_token": create_refresh_token(user["id"], container.settings),
        "token_type": "bearer",
    }


@router.post("/auth/refresh")
def refresh(payload: RefreshRequest, request: Request):
    container = request.app.state.container
    try:
        decoded = decode_token(payload.refresh_token, container.settings, expected_type="refresh")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    user = container.workspace_repo.get_user_by_id(decoded["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return {
        "access_token": create_access_token(user["id"], user["email"], container.settings),
        "token_type": "bearer",
    }


@router.get("/auth/me")
def me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.post("/projects", status_code=status.HTTP_201_CREATED)
def create_project(
    payload: CreateProjectRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    repo = request.app.state.container.workspace_repo
    return repo.create_project(
        user_id=current_user["id"],
        name=payload.name,
        description=payload.description,
    )


@router.get("/projects")
def list_projects(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    repo = request.app.state.container.workspace_repo
    return repo.list_projects(user_id=current_user["id"])