const API_BASE = "http://localhost:8000/api/v1";

export async function startRefinement(prdText) {
  const res = await fetch(`${API_BASE}/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prd_text: prdText }),
  });
  if (!res.ok) throw new Error("Failed to start sprint refinement");
  return res.json();
}

export async function approveRun(runId) {
  const res = await fetch(`${API_BASE}/runs/${runId}/approve`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to approve run");
  return res.json();
}