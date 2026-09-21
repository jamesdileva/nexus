"""Head-to-head insight-quality comparison between two Ollama models.

Evaluation harness (not product code): builds a behavior profile on a COPY
of the live database, freezes one behavior summary, then sends the identical
system prompt + summary to both models N times each and scores the outputs.

Usage (from repo root):
    backend/.venv/Scripts/python.exe backend/scripts/compare_insight_models.py

Environment:
    NEXUS_LIVE_DB   Path to the database to copy (default:
                    %LOCALAPPDATA%/Nexus/nexus.db).
    MODELS          Comma-separated model names (default:
                    "llama3.1:8b,qwen2.5:7b-instruct").
    RUNS            Generations per model (default: 3).
    OLLAMA_ENDPOINT Ollama base URL (default: http://127.0.0.1:11434).

Outputs (all under %TEMP%/opencode, never committed):
    model-compare-summary.json  The frozen behavior summary both models saw.
    model-compare-results.jsonl One row per generation (no raw prompt text).
    model-compare-report.md     Automated scores + blinded A/B pairings.

The live database is never touched: everything runs against a temp copy.
"""

from __future__ import annotations

import json
import os
import random
import shutil
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    live_db = Path(
        os.environ.get(
            "NEXUS_LIVE_DB",
            str(Path(os.environ.get("LOCALAPPDATA", "~")) / "Nexus" / "nexus.db"),
        )
    ).expanduser()
    if not live_db.is_file():
        print(f"No live database at {live_db}; aborting.")
        return 2
    models = [
        name.strip()
        for name in os.environ.get(
            "MODELS", "llama3.1:8b,qwen2.5:7b-instruct"
        ).split(",")
        if name.strip()
    ]
    runs = int(os.environ.get("RUNS", "3"))
    endpoint = os.environ.get("OLLAMA_ENDPOINT", "http://127.0.0.1:11434")

    workdir = Path(tempfile.mkdtemp(prefix="nexus-model-compare-"))
    db_copy = workdir / "eval.db"
    shutil.copy(live_db, db_copy)
    os.environ["NEXUS_DB_PATH"] = str(db_copy)

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from sqlmodel import Session  # noqa: E402

    from app.api.v1.onboarding import find_default_user  # noqa: E402
    from app.db.connection import get_engine, init_db, reset_engine  # noqa: E402
    from app.services.analysis.ai_analyzer import AIAnalysisService  # noqa: E402
    from app.services.analysis.behavior_engine import (  # noqa: E402
        BehaviorEngineService,
    )
    from app.services.ai.ollama_client import DEFAULT_SYSTEM_PROMPT  # noqa: E402

    reset_engine()
    init_db()
    with Session(get_engine()) as session:
        user = find_default_user(session)
        if user is None:
            print("No user row in the database copy; aborting.")
            return 2
        profile = BehaviorEngineService(session).build_profile(user.id)
        service = AIAnalysisService(session)
        summary = service._build_behavior_summary(profile)
        prompt = service.build_summary_prompt(summary)
    summary_path = workdir / "model-compare-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, default=str))

    def ollama_generate(model: str) -> tuple[str, int]:
        payload = {
            "model": model,
            "prompt": prompt,
            "system": DEFAULT_SYSTEM_PROMPT,
            "stream": False,
            "options": {"num_predict": 2048, "temperature": 0.3},
        }
        request = urllib.request.Request(
            f"{endpoint.rstrip('/')}/api/generate",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        started = time.monotonic()
        with urllib.request.urlopen(request, timeout=600) as response:
            body = json.loads(response.read().decode())
        return str(body.get("response", "")), int((time.monotonic() - started) * 1000)

    signal_types = {
        str(signal.get("type"))
        for signal in summary.get("friction_signals", [])
        if isinstance(signal, dict)
    }
    results_path = workdir / "model-compare-results.jsonl"
    rounds: list[dict] = []
    with results_path.open("w", encoding="utf-8") as handle:
        for round_index in range(1, runs + 1):
            pair: dict = {"round": round_index, "outputs": {}}
            for model in models:
                try:
                    text, duration_ms = ollama_generate(model)
                    error = None
                except Exception as exc:  # noqa: BLE001 - recorded, not raised
                    text, duration_ms, error = "", 0, f"{type(exc).__name__}: {exc}"
                drafts = AIAnalysisService._parse_insights(text) if text else []
                grounded = sum(
                    1
                    for draft in drafts
                    if draft.evidence
                    and any(
                        any(sig and sig in item for sig in signal_types)
                        for item in draft.evidence
                    )
                )
                row = {
                    "round": round_index,
                    "model": model,
                    "duration_ms": duration_ms,
                    "response_chars": len(text),
                    "valid_json": bool(text.strip()),
                    "draft_count": len(drafts),
                    "grounded_count": grounded,
                    "titles": [draft.title for draft in drafts],
                    "error": error,
                }
                handle.write(json.dumps(row) + "\n")
                handle.flush()
                pair["outputs"][model] = {
                    "text": text,
                    "duration_ms": duration_ms,
                    "error": error,
                }
                print(
                    f"round {round_index} {model}: "
                    f"{len(drafts)} drafts, {duration_ms}ms"
                    + (f" ERROR {error}" if error else "")
                )
            rounds.append(pair)

    blind_labels = ["Output A", "Output B"]
    report = [
        "# Model comparison (automated scores)",
        "",
        f"Date (UTC): {datetime.now(timezone.utc).isoformat()}",
        f"Models: {', '.join(models)}; runs per model: {runs}; "
        "temperature 0.3; num_predict 2048.",
        f"Evidence events: {summary.get('observation', {}).get('event_count')}; "
        f"friction signals: {len(summary.get('friction_signals', []))}; "
        f"workflows: {len(summary.get('workflows', []))}.",
        "",
        "## Automated scoreboard (higher is better)",
        "",
        "| Model | Valid JSON | Drafts (total) | Grounded drafts | Avg latency |",
        "| --- | --- | --- | --- | --- |",
    ]
    with results_path.open(encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    for model in models:
        model_rows = [row for row in rows if row["model"] == model]
        valid = sum(1 for row in model_rows if row["draft_count"] > 0)
        drafts = sum(row["draft_count"] for row in model_rows)
        grounded = sum(row["grounded_count"] for row in model_rows)
        latencies = [row["duration_ms"] for row in model_rows if row["duration_ms"]]
        avg_latency = (
            f"{sum(latencies) // len(latencies)}ms" if latencies else "n/a"
        )
        report.append(
            f"| {model} | {valid}/{len(model_rows)} | {drafts} | "
            f"{grounded} | {avg_latency} |"
        )
    report += [
        "",
        "## Blinded A/B rounds (labels shuffled per round)",
        "",
    ]
    rng = random.Random(20260915)
    key: dict[tuple[int, str], str] = {}
    for pair in rounds:
        order = models[:]
        rng.shuffle(order)
        labels = {}
        for label, model in zip(blind_labels, order):
            labels[label] = model
            key[(pair["round"], label)] = model
        report.append(f"### Round {pair['round']}")
        report.append("")
        for label in blind_labels:
            model = labels[label]
            output = pair["outputs"][model]
            report.append(f"#### {label} ({output['duration_ms']}ms)")
            report.append("")
            if output["error"]:
                report.append(f"ERROR: {output['error']}")
            else:
                report.append("```")
                report.append(output["text"][:4000])
                report.append("```")
            report.append("")
    report += [
        "## Blinding key (reveal AFTER voting)",
        "",
        "```",
        json.dumps(
            {f"round {rnd} {label}": model for (rnd, label), model in sorted(key.items())},
            indent=2,
        ),
        "```",
        "",
    ]
    report_path = workdir / "model-compare-report.md"
    report_path.write_text("\n".join(report))
    print(f"workdir: {workdir}")
    print(f"report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
