import { useState } from "react";

const FIBONACCI = [1, 2, 3, 5, 8, 13];

export default function StoryCard({ item, onSaveEdit, editable }) {
  const { story, findings, votes, final_points, needs_spike } = item;
  const [isEditing, setIsEditing] = useState(false);
  const [title, setTitle] = useState(story.title);
  const [description, setDescription] = useState(story.description);
  const [points, setPoints] = useState(final_points);
  const [criteriaText, setCriteriaText] = useState(story.acceptance_criteria.join("\n"));

  const handleSave = async () => {
    await onSaveEdit(story.id, {
      title,
      description,
      final_points: Number(points),
      acceptance_criteria: criteriaText
        .split("\n")
        .map((s) => s.trim())
        .filter(Boolean),
    });
    setIsEditing(false);
  };

  return (
    <article className="story-card">
      <div className="story-header">
        <div className="story-title-group">
          <span className="story-id">{story.id}</span>
          {isEditing ? (
            <input
              className="edit-input"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          ) : (
            <h3>{story.title}</h3>
          )}
        </div>

        <div className="story-actions">
          {isEditing ? (
            <select
              className="points-select"
              value={points}
              onChange={(e) => setPoints(e.target.value)}
            >
              {FIBONACCI.map((f) => (
                <option key={f} value={f}>
                  {f} pts
                </option>
              ))}
            </select>
          ) : (
            <span className={`points-badge ${needs_spike ? "spike" : ""}`}>
              {final_points} pts {needs_spike ? "⚠ Spike" : ""}
            </span>
          )}
          {editable && !isEditing && (
            <button className="btn-ghost" onClick={() => setIsEditing(true)}>
              Edit
            </button>
          )}
        </div>
      </div>

      {isEditing ? (
        <div className="edit-body">
          <label>Description</label>
          <textarea
            rows={2}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <label>Acceptance Criteria (one per line)</label>
          <textarea
            rows={3}
            value={criteriaText}
            onChange={(e) => setCriteriaText(e.target.value)}
          />
          <div className="edit-footer">
            <button className="btn-ghost" onClick={() => setIsEditing(false)}>
              Cancel
            </button>
            <button className="btn-primary" onClick={handleSave}>
              Save Changes
            </button>
          </div>
        </div>
      ) : (
        <>
          <p className="story-desc">{story.description}</p>
          <div className="section-block">
            <h4>Acceptance Criteria</h4>
            <ul className="criteria-list">
              {story.acceptance_criteria.map((c, idx) => (
                <li key={idx}>{c}</li>
              ))}
            </ul>
          </div>
        </>
      )}

      <div className="section-block">
        <h4>Specialist Review Findings</h4>
        <div className="findings-grid">
          {findings.map((f, idx) => (
            <div key={idx} className={`finding-card severity-${f.severity}`}>
              <div className="finding-top">
                <span className={`role-tag role-${f.role.toLowerCase()}`}>{f.role}</span>
                <span className="severity-tag">{f.severity}</span>
              </div>
              <p className="finding-comment">{f.comment}</p>
              <div className="finding-suggestion">+ {f.suggested_criterion}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="section-block">
        <h4>Planning Poker Votes</h4>
        <div className="votes-grid">
          {votes.map((v, idx) => (
            <div key={idx} className="vote-card">
              <div className="vote-top">
                <strong>{v.role}</strong>
                <span className="vote-pts">{v.points}</span>
              </div>
              <p className="vote-reason">{v.reasoning}</p>
            </div>
          ))}
        </div>
      </div>
    </article>
  );
}