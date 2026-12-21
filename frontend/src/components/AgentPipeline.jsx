const PIPELINE_STEPS = [
  { id: "decompose_prd", label: "PM Decomposer", desc: "PRD → User Stories" },
  { id: "qa_review", label: "QA Reviewer", desc: "Edge cases" },
  { id: "security_review", label: "Security", desc: "Auth & risks" },
  { id: "ux_review", label: "UX Designer", desc: "Flows & states" },
  { id: "poker_debate", label: "Planning Poker", desc: "Dev debate" },
  { id: "check_consensus", label: "Consensus", desc: "Fibonacci check" },
];

export default function AgentPipeline({ completedNodes, isRunning }) {
  return (
    <div className="pipeline-card">
      <div className="pipeline-header">
        <span>Multi-Agent Execution Pipeline</span>
        {isRunning && <span className="live-pill">LIVE STREAM</span>}
      </div>
      <div className="pipeline-steps">
        {PIPELINE_STEPS.map((step) => {
          const done = completedNodes.includes(step.id);
          const active = isRunning && !done && completedNodes.length > 0;
          return (
            <div
              key={step.id}
              className={`step-node ${done ? "done" : ""} ${active ? "pulse" : ""}`}
            >
              <div className="step-dot">{done ? "✓" : "•"}</div>
              <div className="step-label">{step.label}</div>
              <div className="step-desc">{step.desc}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}