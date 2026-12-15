-- Parameters: source TEXT, max_hops INTEGER >= 0
-- UNION deduplicates (node, depth), not node alone.
-- The final MIN gives minimum directed distance up to the hop limit.
WITH RECURSIVE walk(node, depth) AS (
  SELECT ?, 0
  UNION
  SELECT e.dst, w.depth + 1
  FROM edges e JOIN walk w ON e.src = w.node
  WHERE w.depth < ?
)
SELECT node, MIN(depth) AS distance
FROM walk GROUP BY node ORDER BY node;
