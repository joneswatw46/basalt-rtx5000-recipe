#!/usr/bin/env python3
"""Measure one isolated server per run, or replay raw batches without an API key."""
import argparse
import csv
import json
import os
from pathlib import Path
from stats import summary, q

CASES = {"n1": 1, "n2": 2, "n4": 4, "n6": 6, "n9": 9, "mixed": 6}


def replay(folder, streams=None):
    results = []
    for name, count in CASES.items():
        path = folder / (name + ".batch")
        batch = json.loads(path.read_text())
        rows = batch["rows"]
        if len(rows) != count or not batch["samples"]:
            raise ValueError(f"{name}: incomplete batch or missing concurrency samples")
        for index, row in enumerate(rows):
            limit = ([1024] * 4 + [256, 128])[index] if name == "mixed" else 256
            if (row["index"] != index or row["error"] or not row["done"]
                    or row["finish"] != "length" or row["limit"] != limit
                    or row["usage"]["completion_tokens"] != limit or len(row["events"]) < 2
                    or row["events"] != sorted(row["events"]) or row["end"] <= row["start"]):
                raise ValueError(f"{name}: incomplete or invalid stream {index}")
            if streams is not None:
                t = row["events"]
                gaps = [1000 * (y - x) for x, y in zip(t, t[1:])]
                streams.append(dict(batch=name, lane=index, role=row["role"],
                                    input_tokens=row["usage"]["prompt_tokens"],
                                    cached=row["usage"]["prompt_tokens_details"]["cached_tokens"],
                                    output_tokens=limit, events=len(t), ttft_ms=1000 * t[0],
                                    gap_p50_ms=q(gaps, .5), gap_p95_ms=q(gaps, .95),
                                    gap_p99_ms=q(gaps, .99), worst_ms=max(gaps),
                                    effective_tps=limit / (row["end"] - row["start"])))
        if name == "mixed":
            if not (max(r["start"] + r["events"][0] for r in rows[:4])
                    <= rows[4]["start"] < rows[5]["start"] < min(r["end"] for r in rows[:4])):
                raise ValueError("mixed: requests did not overlap as intended")
        metrics = summary(path)
        metrics.update(output=sum(r["limit"] for r in rows),
                       events=sum(len(r["events"]) for r in rows),
                       short_ms=metrics["first"][-1] if name == "mixed" else None,
                       slowest_three_ms=sorted(metrics["first"])[-3:] if count == 9 else None)
        results.append(metrics)
    return results


def warmup(stream):
    for i in range(6):
        name = f"warm{i}"
        stream.run(name, 6)
        rows = json.loads(Path(name + ".batch").read_text())["rows"]
        if len(rows) != 6 or any(
            r["index"] != j or not r["done"] or r["error"] or r["finish"] != "length"
            or r["usage"]["completion_tokens"] != 256 or r["limit"] != 256
            or r["usage"]["prompt_tokens_details"]["cached_tokens"] != 0
            for j, r in enumerate(rows)
        ):
            raise ValueError(f"{name}: warm-up failed or reused a prefix")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="new results directory, one cold-cache trial")
    mode.add_argument("--replay", type=Path, help="read six existing .batch files offline")
    mode.add_argument("--warmup-only", type=Path, help="six unmeasured six-stream batches in a new directory")
    args = parser.parse_args()
    if args.out or args.warmup_only:
        os.umask(0o077)
        if not os.getenv("KEY_FILE"):
            parser.error("set KEY_FILE to the server API key file")
        import stream
        state = stream.status()
        if state["running"] or state["queued"]:
            parser.error("server is busy")
        folder = (args.out or args.warmup_only).resolve()
        folder.mkdir(parents=True, exist_ok=False)
        original = Path.cwd()
        try:
            os.chdir(folder)
            if args.warmup_only:
                warmup(stream)
                return
            for name, count in CASES.items():
                stream.run(name, count, name == "mixed")
        finally:
            os.chdir(original)
    else:
        folder = args.replay
    streams = []
    results = replay(folder, streams)
    if args.out:
        for filename, rows in [("summary.csv", results), ("streams.csv", streams)]:
            with (folder / filename).open("x", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        (folder / "summary.json").write_text(json.dumps(results, indent=2))
    print("batch  peak  tok/s  TTFT95ms  gap99ms  worst_ms  seconds  cached  preemptions")
    for m in results:
        print(f"{m['batch']:5} {m['running']:5} {m['tps']:6.1f} {m['ttft95']:9.1f} "
              f"{m['p99']:8.2f} {m['stall']:9.1f} {m['seconds']:8.3f} "
              f"{sum(m['cached']):7} {m['preemptions']:12}")
    if any(sum(m["cached"]) or m["preemptions"] or m["running"] != min(m["requests"], 6)
           for m in results):
        raise SystemExit("Not comparable: check cache hits, sampled running counts and preemptions.")


if __name__ == "__main__":
    main()
