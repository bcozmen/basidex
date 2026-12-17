CYPHER 25
MATCH (node:{label})
    SEARCH node IN (
        VECTOR INDEX {index_name}
        FOR $query_embedding
        LIMIT $limit
    ) SCORE AS score

RETURN node, score
ORDER BY score DESC;
