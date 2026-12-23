/**
 * Thin fetch wrapper. Kept dependency-free (no axios) since the surface
 * area is three endpoints. Throws an Error with a readable message on
 * non-2xx responses so components can show it directly.
 */
async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      /* response had no JSON body */
    }
    throw new Error(detail);
  }
  return res.json();
}

export function ingest({ sourceType, content }) {
  return request("/ingest", {
    method: "POST",
    body: JSON.stringify({ source_type: sourceType, content }),
  });
}

export function getItems() {
  return request("/items");
}

export function query({ question, topK = 4 }) {
  return request("/query", {
    method: "POST",
    body: JSON.stringify({ question, top_k: topK }),
  });
}
