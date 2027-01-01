-- An independent retrospective check. No tables or stored procedures are needed.
WITH candidates AS (
    SELECT *, rank() OVER (PARTITION BY incident ORDER BY similarity DESC) AS position
    FROM jsonb_to_recordset(%s) AS c(
        incident int, ref text, similarity double precision, trust double precision,
        used boolean, running boolean, aligned boolean
    )
), policy(ref, needs_running, needs_alignment) AS (
    VALUES ('REDIS-PORT-01', true, false), ('REDIS-STOPPED-01', false, true)
), knowledge AS (
    SELECT key AS ref, value::boolean AS clause_found FROM jsonb_each_text(%s)
)
SELECT incident, position, ref, similarity, trust, used, clause_found,
       running = needs_running AND aligned = needs_alignment AS evidence_matches,
       position = 1 AND NOT used AS top_hit_rejected,
       used = (running = needs_running AND aligned = needs_alignment) AS agrees_with_evidence
FROM candidates
LEFT JOIN policy USING (ref)
LEFT JOIN knowledge USING (ref)
ORDER BY incident, position, ref
