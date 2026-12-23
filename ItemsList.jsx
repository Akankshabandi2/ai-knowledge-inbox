function formatTimestamp(unixSeconds) {
  return new Date(unixSeconds * 1000).toLocaleString();
}

export default function ItemsList({ items, loading }) {
  return (
    <section className="card">
      <h2>Saved items ({items.length})</h2>
      {loading && <div className="empty-state">Loading…</div>}
      {!loading && items.length === 0 && (
        <div className="empty-state">Nothing saved yet — add a note or URL above.</div>
      )}
      <ul className="item-list">
        {items.map((item) => (
          <li className="item-row" key={item.id}>
            <span className="badge">{item.source_type}</span>
            <strong>{item.title || "(untitled)"}</strong>
            <div className="item-meta">
              {item.char_count.toLocaleString()} chars · {formatTimestamp(item.created_at)}
              {item.source && (
                <>
                  {" · "}
                  <a href={item.source} target="_blank" rel="noreferrer">
                    source
                  </a>
                </>
              )}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
