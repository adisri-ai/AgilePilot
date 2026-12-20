import { useState } from "react";

export default function PrdInputForm({ onSubmit, loading }) {
  const [prd, setPrd] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (prd.trim().length >= 10) onSubmit(prd);
  };

  return (
    <form onSubmit={handleSubmit} className="prd-form">
      <textarea
        rows={5}
        placeholder="Paste a rough PRD or feature wish (e.g. 'Let users export monthly invoices as PDF')..."
        value={prd}
        onChange={(e) => setPrd(e.target.value)}
        disabled={loading}
      />
      <button type="submit" disabled={loading || prd.trim().length < 10}>
        {loading ? "Agents Refining..." : "Refine into Sprint Stories"}
      </button>
    </form>
  );
}