import { useState } from "react";
import { query } from "../api.js";

export default function AskQuestion() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await query({ question });
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card">
      <h2>Ask a question</h2>
      {error && <div className="error-banner">{error}</div>}
      <form onSubmit={handleSubmit} className="row">
        <input
          type="text"
          placeholder="What do you want to know about your saved content?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button type="submit" disabled={loading || !question.trim()}>
          {loading ? "Asking…" : "Ask"}
        </button>
      </form>

      {result && (
        <div style={{ marginTop: 16 }}>
          <div className="answer-box">
            {result.answer}
            <div className="item-meta" style={{ marginTop: 8 }}>
              answered by: {result.answered_by}
            </div>
          </div>

          <h2 style={{ fontSize: "0.95rem" }}>Sources</h2>
          {result.sources.length === 0 && (
            <div className="empty-state">No matching sources.</div>
          )}
          {result.sources.map((s) => (
            <div className="source-card" key={s.chunk_id}>
              <div>
                <strong>{s.title || s.source || `item ${s.item_id}`}</strong>{" "}
                <span className="score">score {s.score}</span>
              </div>
              <div>{s.snippet}</div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
