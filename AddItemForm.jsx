import { useState } from "react";
import { ingest } from "../api.js";

export default function AddItemForm({ onIngested }) {
  const [sourceType, setSourceType] = useState("note");
  const [content, setContent] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!content.trim()) return;
    setLoading(true);
    setError(null);
    try {
      await ingest({ sourceType, content });
      setContent("");
      onIngested();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card">
      <h2>Add a note or URL</h2>
      {error && <div className="error-banner">{error}</div>}
      <form onSubmit={handleSubmit}>
        <div className="row" style={{ marginBottom: 8 }}>
          <select value={sourceType} onChange={(e) => setSourceType(e.target.value)}>
            <option value="note">Note</option>
            <option value="url">URL</option>
          </select>
        </div>
        {sourceType === "note" ? (
          <textarea
            rows={4}
            placeholder="Paste or type a note…"
            value={content}
            onChange={(e) => setContent(e.target.value)}
          />
        ) : (
          <input
            type="text"
            placeholder="https://example.com/article"
            value={content}
            onChange={(e) => setContent(e.target.value)}
          />
        )}
        <div style={{ marginTop: 10 }}>
          <button type="submit" disabled={loading || !content.trim()}>
            {loading ? "Adding…" : "Add"}
          </button>
        </div>
      </form>
    </section>
  );
}
