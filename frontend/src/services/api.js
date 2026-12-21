const API_BASE = "http://localhost:8000/api/v1";

export async function initStreamRun(prdText) {
  const res = await fetch(`${API_BASE}/runs/init`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prd_text: prdText }),
  });
  if (!res.ok) throw new Error("Failed to initialize refinement run");
  return res.json();
}

export function subscribeToRunStream(runId, { onEvent, onComplete, onError }) {
  const es = new EventSource(`${API_BASE}/runs/${runId}/stream`);

  es.addEventListener("started", (e) => {
    onEvent?.("started", JSON.parse(e.data));
  });

  es.addEventListener("node_update", (e) => {
    onEvent?.("node_update", JSON.parse(e.data));
  });

  es.addEventListener("complete", (e) => {
    onComplete?.(JSON.parse(e.data));
    es.close();
  });

  es.addEventListener("error", (e) => {
    onError?.("Connection interrupted during agent stream.");
    es.close();
  });

  return () => es.close();
}

export async function updateStory(runId, storyId, patch) {
  const res = await fetch(`${API_BASE}/runs/${runId}/stories/${storyId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
  if (!res.ok) throw new Error("Failed to update story");
  return res.json();
}

export async function approveRun(runId) {
  const res = await fetch(`${API_BASE}/runs/${runId}/approve`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to approve run");
  return res.json();
}