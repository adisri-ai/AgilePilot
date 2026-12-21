from langgraph.checkpoint.memory import MemorySaver
from core.config import Settings


def create_checkpointer(settings: Settings):
    """Returns PostgresSaver when CHECKPOINTER_BACKEND=postgres, else MemorySaver."""
    if settings.checkpointer_backend == "postgres":
        from psycopg_pool import ConnectionPool
        from langgraph.checkpoint.postgres import PostgresSaver

        pool = ConnectionPool(
            conninfo=settings.database_url,
            max_size=10,
            kwargs={"autocommit": True, "prepare_threshold": 0},
        )
        checkpointer = PostgresSaver(pool)
        checkpointer.setup()  # Creates LangGraph checkpoint tables automatically
        return checkpointer

    return MemorySaver()