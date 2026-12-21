from core.config import Settings
from domain.ports import LLMProvider, IssueTracker
from infrastructure.llm.factory import create_llm_provider
from infrastructure.persistence.checkpointer import create_checkpointer
from infrastructure.persistence.idempotency import IdempotencyStore, InMemoryIdempotencyStore, PostgresIdempotencyStore
from infrastructure.trackers.mock_adapter import MockTrackerAdapter
from agents.graph_builder import build_sprint_graph
from application.sprint_service import SprintService
from infrastructure.persistence.repositories import (
    InMemoryWorkspaceRepository,
    PostgresWorkspaceRepository,
    WorkspaceRepository,
)


class Container:
    """Composes concrete adapters into application services (DI Root)."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.llm: LLMProvider = create_llm_provider(self.settings)
        self.tracker: IssueTracker = MockTrackerAdapter()
        self.checkpointer = create_checkpointer(self.settings)
        self.idempotency_store: IdempotencyStore = (
            PostgresIdempotencyStore(self.settings.database_url)
            if self.settings.checkpointer_backend == "postgres"
            else InMemoryIdempotencyStore()
        )
        self.graph = build_sprint_graph(
            llm=self.llm,
            checkpointer=self.checkpointer,
            max_debate_rounds=self.settings.max_debate_rounds,
        )
        self.sprint_service = SprintService(
            graph=self.graph,
            tracker=self.tracker,
        )
        self.workspace_repo: WorkspaceRepository = (
            PostgresWorkspaceRepository(self.settings.database_url)
            if self.settings.checkpointer_backend == "postgres"
            else InMemoryWorkspaceRepository()
        )