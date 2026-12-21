import uuid
from datetime import datetime, timezone
from typing import Protocol


class WorkspaceRepository(Protocol):
    def create_user(self, email: str, password_hash: str, full_name: str) -> dict: ...
    def get_user_by_email(self, email: str) -> dict | None: ...
    def get_user_by_id(self, user_id: str) -> dict | None: ...
    def create_project(self, user_id: str, name: str, description: str = "") -> dict: ...
    def list_projects(self, user_id: str) -> list[dict]: ...
    def get_project(self, user_id: str, project_id: str) -> dict | None: ...


class InMemoryWorkspaceRepository:
    def __init__(self):
        self._users: dict[str, dict] = {}
        self._projects: dict[str, dict] = {}

    def create_user(self, email: str, password_hash: str, full_name: str) -> dict:
        if self.get_user_by_email(email):
            raise ValueError("Email already registered")
        user_id = str(uuid.uuid4())
        user = {
            "id": user_id,
            "email": email.lower(),
            "password_hash": password_hash,
            "full_name": full_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._users[user_id] = user
        return user

    def get_user_by_email(self, email: str) -> dict | None:
        target = email.lower()
        return next((u for u in self._users.values() if u["email"] == target), None)

    def get_user_by_id(self, user_id: str) -> dict | None:
        return self._users.get(user_id)

    def create_project(self, user_id: str, name: str, description: str = "") -> dict:
        project_id = str(uuid.uuid4())
        project = {
            "id": project_id,
            "user_id": user_id,
            "name": name,
            "description": description,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._projects[project_id] = project
        return project

    def list_projects(self, user_id: str) -> list[dict]:
        return [p for p in self._projects.values() if p["user_id"] == user_id]

    def get_project(self, user_id: str, project_id: str) -> dict | None:
        p = self._projects.get(project_id)
        if not p or p["user_id"] != user_id:
            return None
        return p


class PostgresWorkspaceRepository:
    def __init__(self, database_url: str):
        from psycopg_pool import ConnectionPool

        self._pool = ConnectionPool(
            conninfo=database_url,
            max_size=5,
            kwargs={"autocommit": True},
        )

    def create_user(self, email: str, password_hash: str, full_name: str) -> dict:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (email, password_hash, full_name)
                    VALUES (%s, %s, %s)
                    RETURNING id::text, email, password_hash, full_name, created_at::text
                    """,
                    (email.lower(), password_hash, full_name),
                )
                row = cur.fetchone()
        return {
            "id": row[0],
            "email": row[1],
            "password_hash": row[2],
            "full_name": row[3],
            "created_at": row[4],
        }

    def get_user_by_email(self, email: str) -> dict | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, email, password_hash, full_name, created_at::text
                    FROM users WHERE email = %s
                    """,
                    (email.lower(),),
                )
                row = cur.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "email": row[1],
            "password_hash": row[2],
            "full_name": row[3],
            "created_at": row[4],
        }

    def get_user_by_id(self, user_id: str) -> dict | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, email, password_hash, full_name, created_at::text
                    FROM users WHERE id = %s::uuid
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "email": row[1],
            "password_hash": row[2],
            "full_name": row[3],
            "created_at": row[4],
        }

    def create_project(self, user_id: str, name: str, description: str = "") -> dict:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO projects (user_id, name, description)
                    VALUES (%s::uuid, %s, %s)
                    RETURNING id::text, user_id::text, name, description, created_at::text
                    """,
                    (user_id, name, description),
                )
                row = cur.fetchone()
        return {
            "id": row[0],
            "user_id": row[1],
            "name": row[2],
            "description": row[3] or "",
            "created_at": row[4],
        }

    def list_projects(self, user_id: str) -> list[dict]:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, user_id::text, name, description, created_at::text
                    FROM projects WHERE user_id = %s::uuid ORDER BY created_at DESC
                    """,
                    (user_id,),
                )
                rows = cur.fetchall()
        return [
            {
                "id": r[0],
                "user_id": r[1],
                "name": r[2],
                "description": r[3] or "",
                "created_at": r[4],
            }
            for r in rows
        ]

    def get_project(self, user_id: str, project_id: str) -> dict | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, user_id::text, name, description, created_at::text
                    FROM projects WHERE id = %s::uuid AND user_id = %s::uuid
                    """,
                    (project_id, user_id),
                )
                row = cur.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "user_id": row[1],
            "name": row[2],
            "description": row[3] or "",
            "created_at": row[4],
        }