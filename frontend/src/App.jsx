import { useState } from "react";
import { startRefinement, approveRun } from "./services/api";
import PrdInputForm from "./components/PrdInputForm";
import StoryCard from "./components/StoryCard";
import "./App.css";

export default function App() {
  const [run, setRun] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [exportedKeys, setExportedKeys] = useState([]);

  const handleRefine = async (prdText) => {
    setLoading(true);
    setError("");
    setExportedKeys([]);
    try {
      const data = await startRefinement(prdText);
      setRun(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async () => {
    if (!run) return;
    setLoading(true);
    try {
      const res = await approveRun(run.run_id);
      setExportedKeys(res.exported_keys);
      setRun({ ...run, status: "approved", awaiting_approval: false });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="container">
      <h1>Spec-to-Sprint Refiner</h1>
      <p className="subtitle">
        Multi-agent Agile backlog grooming powered by LangGraph + Groq
      </p>

      <PrdInputForm onSubmit={handleRefine} loading={loading} />

      {error && <p className="error">{error}</p>}

      {run && (
        <section className="results">
          <div className="run-meta">
            <span>Run ID: <strong>{run.run_id}</strong></span>
            <span>Status: <strong>{run.status}</strong></span>
            <span>Debate Rounds: <strong>{run.debate_round}</strong></span>
          </div>

          {run.stories.map((item) => (
            <StoryCard key={item.story.id} item={item} />
          ))}

          {run.awaiting_approval && (
            <div className="approval-bar">
              <p>Review the refined stories and estimates above.</p>
              <button onClick={handleApprove} disabled={loading}>
                Approve & Export Stories
              </button>
            </div>
          )}

          {exportedKeys.length > 0 && (
            <div className="success-banner">
              Exported locally: {exportedKeys.join(", ")}
            </div>
          )}
        </section>
      )}
    </main>
  );
}