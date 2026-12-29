# A database commit and a published file can disagree

[Incident report](reports/incident.md) · [Recorded evidence](reports/session.json) · [Collector and replay](incident.py)

The original packet study knows the correct ordering in advance. This second exercise collects real SQLite statements, application outcomes and filesystem observations from a controlled local export service. A temporary directory and an in-memory database keep the exercise independent of personal files. The service deliberately exercises four paths. No external incident is claimed.

## Evidence rules

- A trace callback observes SQL execution. The final inventory independently checks whether a row is present.
- A file rename is recorded after checking the new path. A second inventory records final presence or absence, ignoring staging files.
- Join records by job ID. Record a conclusion only if both inventories are present and unambiguous. Reversing the input order leaves the end-state classification unchanged.
- Mask the file inventory to measure how conclusions depend on the source. A gap is labelled inconclusive. It is never converted to a negative observation.

## Reproduce

~~~sh
python -m unittest discover -v
python lab.py --check
python incident.py
~~~

The incident command verifies the rendered report against the saved log, collects a fresh trial, and compares the classified outcomes. Exact microsecond timings naturally change. Use python incident.py --record only to replace the reference. The reconciliation replay operates on a fresh copy of the end state. Repeat application is checked for zero additional changes.

## Independent exercise

Explain the evidence for C and D without consulting the narrative. State what could still be concluded if the database inventory were missing. Add a test for conflicting database observations and explain why the final answer must preserve uncertainty. Keep a short incident note with observed facts, inferences and unresolved questions in separate sections.
