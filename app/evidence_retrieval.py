"""Retrieve indexed evidence without inventing unsupported answers."""
import os


def retrieve_evidence(query: str, limit: int = 5) -> dict:
    query = query.strip()
    if not query:
        return {"status": "no_match", "sources": []}
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        return {"status": "not_configured", "sources": []}
    import psycopg
    from psycopg.rows import dict_row
    with psycopg.connect(dsn, connect_timeout=5, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT c.id, c.body, c.locator, s.title, s.url, s.version,
                       ts_rank(to_tsvector('english', c.body), q.query) AS rank
                FROM evidence_chunk c
                JOIN evidence_source s ON s.id = c.source_id
                CROSS JOIN plainto_tsquery('english', %s) AS q(query)
                WHERE to_tsvector('english', c.body) @@ q.query
                ORDER BY rank DESC, c.id
                LIMIT %s
            """, (query, max(1, min(int(limit), 20))))
            sources = cur.fetchall()
    return {"status": "ok" if sources else "no_match",
            "method": "postgresql_full_text", "sources": sources}
