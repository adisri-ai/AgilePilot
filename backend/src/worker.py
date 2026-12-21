import logging
from core.container import Container
from infrastructure.messaging.event_bus import RedisEventBus
from infrastructure.messaging.job_queue import RedisJobQueue

logger = logging.getLogger(__name__)
MAX_RETRIES = 3


def run_worker():
    container = Container()
    settings = container.settings
    queue = RedisJobQueue(settings.redis_url)
    event_bus = RedisEventBus(settings.redis_url)
    service = container.sprint_service

    print("[AgilePilot Worker] Listening on Redis queue...")

    while True:
        job = queue.dequeue(timeout_seconds=5)
        if not job:
            continue

        run_id = job["run_id"]
        prd_text = job["prd_text"]
        user_id = job.get("user_id")
        project_id = job.get("project_id")
        channel = f"run:{run_id}:events"
        attempts = job.get("attempts", 0) + 1

        try:
            event_bus.publish(channel, "started", {"run_id": run_id, "attempt": attempts})
            thread_id = service._thread_id(run_id, user_id, project_id)
            config = {"configurable": {"thread_id": thread_id}}
            initial_state = service._build_initial_state(prd_text, settings.max_debate_rounds)

            for update in service._graph.stream(initial_state, config=config, stream_mode="updates"):
                for node_name in update.keys():
                    event_bus.publish(channel, "node_update", {"node": node_name, "run_id": run_id})

            final_data = service.get_run(run_id, user_id=user_id, project_id=project_id)
            event_bus.publish(channel, "complete", final_data)

        except Exception as exc:
            logger.exception("Job %s failed on attempt %d", run_id, attempts)
            if attempts < MAX_RETRIES:
                job["attempts"] = attempts
                queue.enqueue(job)
            else:
                queue.send_to_dlq(job, str(exc))
                event_bus.publish(
                    channel,
                    "error",
                    {"run_id": run_id, "message": f"Failed after {MAX_RETRIES} retries (moved to DLQ): {exc}"},
                )


if __name__ == "__main__":
    run_worker()