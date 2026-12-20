export default function StoryCard({ item }) {
  const { story, findings, votes, final_points, needs_spike } = item;

  return (
    <div className="story-card">
      <div className="story-header">
        <h3>
          [{story.id}] {story.title}
        </h3>
        <span className="points-badge">
          {final_points} pts {needs_spike ? "(Needs Spike)" : ""}
        </span>
      </div>
      <p>{story.description}</p>

      <h4>Acceptance Criteria</h4>
      <ul>
        {story.acceptance_criteria.map((c, idx) => (
          <li key={idx}>{c}</li>
        ))}
      </ul>

      <h4>Specialist Review Findings (QA / Security / UX)</h4>
      <div className="findings-grid">
        {findings.map((f, idx) => (
          <div key={idx} className={`finding-item severity-${f.severity}`}>
            <strong>{f.role}</strong> ({f.severity}): {f.comment}
            <div className="suggestion">Suggested: {f.suggested_criterion}</div>
          </div>
        ))}
      </div>

      <h4>Planning Poker Estimates</h4>
      <div className="votes-row">
        {votes.map((v, idx) => (
          <div key={idx} className="vote-pill">
            <strong>{v.role}:</strong> {v.points} pts — <em>{v.reasoning}</em>
          </div>
        ))}
      </div>
    </div>
  );
}