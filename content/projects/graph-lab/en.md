## Same edges, different questions

Kruskal connects all vertices at minimum total cost. It processes edges by weight and skips cycles. A disconnected graph yields a forest. Sorting takes O(E log E).

Dijkstra finds shortest paths from one source. This version scans for the nearest unvisited vertex in O(V²) total, plus edge traversal. Weights must be nonnegative.

Bellman–Ford treats A B −2 as a directed edge from A to B. After V − 1 passes, a further improvement reveals a reachable negative cycle. Runtime is O(VE).

## Try it

Add E A −20 in Bellman–Ford mode and watch distances keep decreasing.
