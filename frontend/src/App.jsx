import { useState, useRef } from "react";
import {
  initStreamRun,
  subscribeToRunStream,
  updateStory,
  approveRun,
} from "./services/api";
import PrdInputForm from "./components/PrdInputForm";
import AgentPipeline from "./components/AgentPipeline";
import StoryCard from "./components/StoryCard";
import "./App.css";

export default function App() {
  const [run, setRun] = useState(null);
  const [loading, setLoading] = useState(false);
  const [completedNodes, setCompletedNodes] = useState([]);
  const [error, setError] = useState("");
  const [exportedKeys, setExportedKeys] = useState([]);
  const closeStreamRef = useRef(null);

  const handleRefine = async (prdText) => {
    closeStreamRef.current?.();
    setLoading(true);
    setError("");
    setRun(null);
    setExportedKeys([]);
    setCompletedNodes([]);

    try {
      const { run_id } = await initStreamRun(prdText);
      closeStreamRef.current = subscribeToRunStream(run_id, {
        onEvent: (event, data) => {
          if (event === "node_update" && data.node) {
            setCompletedNodes((prev) =>
              prev.includes(data.node) ? prev : [...prev, data.node]
            );
          }
        },
        onComplete: (finalData) => {
          setRun(finalData);
          setLoading(false);
        },
        onError: (msg) => {
          setError(msg);
          setLoading(false);
        },
      });
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  };

  const handleEditStory = async (storyId, patch) => {
    if (!run) return;
    try {
      const updated = await updateStory(run.run_id, storyId, patch);
      setRun(updated);
    } catch (err) {
      setError(err.message);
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
    <div className="app-shell">
      <header className="hero-header">
        <div className="brand">
          <span className="brand-dot" />
          <h1>AgilePilot</h1>
        </div>
        <p className="subtitle">
          Spec-to-Sprint Multi-Agent Grooming • LangGraph + Groq
        </p>
      </header>

      <main className="container">
        <section className="glass-panel">
          <PrdInputForm onSubmit={handleRefine} loading={loading} />
        </section>

        {error && <div className="error-banner">{error}</div>}

        {(loading || completedNodes.length > 0) && (
          <AgentPipeline completedNodes={completedNodes} isRunning={loading} />
        )}

        {run && (
          <section className="results">
            <div className="run-stats">
              <div className="stat-box">
                <span className="stat-label">Run ID</span>
                <span className="stat-value">#{run.run_id}</span>
              </div>
              <div className="stat-box">
                <span className="stat-label">Status</span>
                <span className={`stat-value status-${run.status}`}>{run.status}</span>
              </div>
              <div className="stat-box">
                <span className="stat-label">Stories</span>
                <span className="stat-value">{run.stories.length}</span>
              </div>
              <div className="stat-box">
                <span className="stat-label">Debate Rounds</span>
                <span className="stat-value">{run.debate_round}</span>
              </div>
            </div>

            {run.stories.map((item) => (
              <StoryCard
                key={item.story.id}
                item={item}
                editable={run.awaiting_approval}
                onSaveEdit={handleEditStory}
              />
            ))}

            {run.awaiting_approval && (
              <div className="approval-bar">
                <div>
                  <strong>Human-in-the-Loop Gate</strong>
                  <p>Review or edit any story above before exporting to your tracker.</p>
                </div>
                <button className="btn-approve" onClick={handleApprove} disabled={loading}>
                  Approve & Export Sprint
                </button>
              </div>
            )}

            {exportedKeys.length > 0 && (
              <div className="success-banner">
                ✓ Exported to tracker: <strong>{exportedKeys.join(", ")}</strong>
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}