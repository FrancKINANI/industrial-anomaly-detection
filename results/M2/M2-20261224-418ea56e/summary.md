# M2-E5 — SLIC + RAG cost

- Data: `real_dataset`, 42 MVTec normal validation images (1 warm-up excluded).
- Single-threaded per-image median / p95:
  - SLIC: 1490.1 / 1536.7 ms
  - RAG build (LAB): 75.8 / 87.0 ms
  - cut at lambda_ref=6.072: 37.5 / 43.0 ms
  - total: 1605.1 / 1654.4 ms
- Feasibility only; declared hardware and single-threaded protocol.
