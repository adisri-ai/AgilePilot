from langgraph.checkpoint.memory import MemorySaver
from core.config import Settings


def create_checkpointer(settings: Settings):
    # MVP: MemorySaver. Swap to PostgresSaver here when scaling for HLD.
    return MemorySaver()