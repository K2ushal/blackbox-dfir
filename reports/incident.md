# Evidence review · local document service

The run used a temporary directory and in-memory SQLite. Offsets are microseconds since the start of this recording. No host identifiers or paths were retained.

| Job | Full inventory | File inventory withheld |
|---|---|---|
| A | Consistent publication | Inconclusive |
| B | No final publication | Inconclusive |
| C | File without committed row | Inconclusive |
| D | Committed row without file | Inconclusive |

## Interpretation

C was cancelled after publication. SQLite rolled back its row but could not undo the independent file rename. D was acknowledged even though the final document was missing. A commit proves a database outcome, not an end-to-end publication.

B left a staged file during this run. The classification concerns final documents only. A missing observation is not treated as proof of absence. Filesystem checks were recorded by the service, not an independent endpoint monitor.

## Controlled reconciliation replay

A separate temporary copy of the same end state held the orphan for review and marked the missing document unavailable. It did not reconstruct missing content. This is an idempotence check, not an atomic storage guarantee.

- First pass: C held for review, D marked missing
- Changes on repeat: 0
- Still ready: A

## Recorded timeline

| Offset (µs) | Job | Source | Observation |
|---:|---|---|---|
| 849 | A | application | start |
| 929 | A | filesystem | staged |
| 968 | A | sqlite | BEGIN |
| 975 | A | sqlite | INSERT |
| 1004 | A | filesystem | published |
| 1006 | A | sqlite | COMMIT |
| 1008 | A | application | acknowledged |
| 1009 | B | application | start |
| 1043 | B | filesystem | staged |
| 1047 | B | sqlite | BEGIN |
| 1049 | B | sqlite | INSERT |
| 1077 | B | sqlite | ROLLBACK |
| 1081 | B | application | IntegrityError |
| 1082 | C | application | start |
| 1111 | C | filesystem | staged |
| 1114 | C | sqlite | BEGIN |
| 1116 | C | sqlite | INSERT |
| 1131 | C | filesystem | published |
| 1133 | C | sqlite | ROLLBACK |
| 1138 | C | application | RuntimeError |
| 1138 | D | application | start |
| 1163 | D | filesystem | staged |
| 1165 | D | sqlite | BEGIN |
| 1167 | D | sqlite | INSERT |
| 1171 | D | sqlite | COMMIT |
| 1173 | D | application | acknowledged |
| 1194 | A | db inventory | row present |
| 1516 | A | file inventory | file present |
| 1518 | B | db inventory | row absent |
| 1542 | B | file inventory | file absent |
| 1542 | C | db inventory | row absent |
| 1551 | C | file inventory | file present |
| 1552 | D | db inventory | row present |
| 1631 | D | file inventory | file absent |
