"""Run only against the isolated synthetic Compose fixture."""
import os
import psycopg
from app.evidence_retrieval import publish, retrieve_evidence
for attempt in range(2):
    publish()
    with psycopg.connect(os.environ['DATABASE_URL']) as db:
        assert db.execute('select count(*),count(embedding) from evidence_chunk').fetchone()==(10,10)
        assert db.execute("select count(*) from evidence_source").fetchone()[0]==3
        print('pgvector',db.execute("select extversion from pg_extension where extname='vector'").fetchone())
    assert retrieve_evidence('Synthetic Analyst')['status']=='ok'
