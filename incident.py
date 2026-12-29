"""Run a disposable document export job and reconstruct outcomes from its evidence."""

import argparse, json, sqlite3, time, os
from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def collect():
    start = time.monotonic_ns()
    events = []

    def mark(source, job, event):
        events.append(
            dict(
                us=(time.monotonic_ns() - start) // 1000,
                source=source,
                job=job,
                event=event,
            )
        )

    with TemporaryDirectory() as temp, closing(sqlite3.connect(":memory:")) as db:
        folder = Path(temp)
        db.execute(
            "CREATE TABLE exports(job TEXT PRIMARY KEY, state TEXT CHECK(state='ready'))"
        )
        current = None

        def trace(sql):
            verb = sql.split()[0]
            if current and verb in {"BEGIN", "INSERT", "COMMIT", "ROLLBACK"}:
                mark("sqlite", current, verb)

        db.set_trace_callback(trace)
        for job in ("A", "B", "C", "D"):
            current = job
            mark("application", job, "start")
            staged = folder / (job + ".part")
            final = folder / (job + ".txt")
            staged.write_text("lab document " + job)
            if staged.is_file():
                mark("filesystem", job, "staged")
            try:
                with db:
                    db.execute(
                        "INSERT INTO exports VALUES (?,?)",
                        (job, "invalid" if job == "B" else "ready"),
                    )
                    if job != "D":
                        os.replace(staged, final)
                        if final.is_file():
                            mark("filesystem", job, "published")
                    if job == "C":
                        raise RuntimeError("deliberate cancellation after rename")
                mark("application", job, "acknowledged")
            except (sqlite3.IntegrityError, RuntimeError) as exc:
                mark("application", job, type(exc).__name__)
        current = None
        saved = {k for k, in db.execute("SELECT job FROM exports")}
        for job in ("A", "B", "C", "D"):
            mark("db inventory", job, "row present" if job in saved else "row absent")
            mark(
                "file inventory",
                job,
                (
                    "file present"
                    if (folder / (job + ".txt")).is_file()
                    else "file absent"
                ),
            )
    return events


def analyse(events):
    groups = {}
    for item in events:
        job = groups.setdefault(item["job"], {})
        job.setdefault(item["source"], set()).add(item["event"])
    result = {}
    for job, streams in sorted(groups.items()):
        db = streams.get("db inventory", set())
        fs = streams.get("file inventory", set())
        if (
            len(db) != 1
            or len(fs) != 1
            or not db <= {"row present", "row absent"}
            or not fs <= {"file present", "file absent"}
        ):
            result[job] = "Inconclusive"
            continue
        result[job] = {
            (True, True): "Consistent publication",
            (False, False): "No final publication",
            (False, True): "File without committed row",
            (True, False): "Committed row without file",
        }["row present" in db, "file present" in fs]
    return result


def reconcile():
    # Apply a second, isolated exercise. Preserve ambiguous artifacts for review.
    with TemporaryDirectory() as temp, closing(sqlite3.connect(":memory:")) as db:
        directory = Path(temp)
        db.execute("CREATE TABLE jobs(job TEXT PRIMARY KEY,state TEXT)")
        db.execute("INSERT INTO jobs VALUES ('A','ready'),('D','ready')")
        for job in "AC":
            (directory / (job + ".txt")).write_text("training document")

        def step():
            log = []
            with db:
                for job in "ABCD":
                    file = directory / (job + ".txt")
                    row = db.execute(
                        "SELECT state FROM jobs WHERE job=?", (job,)
                    ).fetchone()
                    if file.exists() and not row:
                        file.rename(file.with_suffix(".review"))
                        log.append(job + " held for review")
                    if not file.exists() and row == ("ready",):
                        db.execute(
                            "UPDATE jobs SET state='missing' WHERE job=?", (job,)
                        )
                        log.append(job + " marked missing")
            return log

        first = step()
        second = step()
        ready = [job for job, in db.execute("SELECT job FROM jobs WHERE state='ready'")]
        return dict(
            first=first,
            second=second,
            ready=ready,
            held=(directory / "C.review").is_file(),
        )


def render(events):
    findings = analyse(events)
    masked = analyse([e for e in events if e["source"] != "file inventory"])
    result = reconcile()
    lines = [
        "# Evidence review · local document service",
        "",
        "The run used a temporary directory and in-memory SQLite. Offsets are microseconds since the start of this recording. No host identifiers or paths were retained.",
        "",
        "| Job | Full inventory | File inventory withheld |",
        "|---|---|---|",
    ]
    for key, value in findings.items():
        lines.append(f"| {key} | {value} | {masked.get(key,'Inconclusive')} |")
    lines += [
        "",
        "## Interpretation",
        "",
        "C was cancelled after publication. SQLite rolled back its row but could not undo the independent file rename. D was acknowledged even though the final document was missing. A commit proves a database outcome, not an end-to-end publication.",
        "",
        "B left a staged file during this run. The classification concerns final documents only. A missing observation is not treated as proof of absence. Filesystem checks were recorded by the service, not an independent endpoint monitor.",
        "",
        "## Controlled reconciliation replay",
        "",
        "A separate temporary copy of the same end state held the orphan for review and marked the missing document unavailable. It did not reconstruct missing content. This is an idempotence check, not an atomic storage guarantee.",
        "",
        f"- First pass: {', '.join(result['first'])}",
        f"- Changes on repeat: {len(result['second'])}",
        f"- Still ready: {', '.join(result['ready'])}",
        "",
        "## Recorded timeline",
        "",
        "| Offset (µs) | Job | Source | Observation |",
        "|---:|---|---|---|",
    ]
    for e in events:
        lines.append(f"| {e['us']} | {e['job']} | {e['source']} | {e['event']} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    log = ROOT / "reports/session.json"
    report = ROOT / "reports/incident.md"
    if args.record:
        events = collect()
        log.write_text(json.dumps(events, indent=2) + "\n")
        report.write_text(render(events))
    frozen = json.loads(log.read_text())
    if report.read_text() != render(frozen) or analyse(frozen) != analyse(collect()):
        raise SystemExit("Reproduction mismatch")
    print(analyse(frozen))
