"""OpenLineage emitter: sends OpenLineage events to Marquez."""
import os
import json
import time
from uuid import uuid4
from pathlib import Path
import httpx

OL_URL = os.environ.get("OPENLINEAGE_URL", "http://localhost:5000")
OL_NAMESPACE = os.environ.get("OPENLINEAGE_NAMESPACE", "privacy-aware")


def _save_event(payload: dict) -> None:
    base_dir = Path(__file__).resolve().parents[2]
    out_dir = base_dir / "data" / "lineage"
    out_dir.mkdir(parents=True, exist_ok=True)
    events_path = out_dir / "events.jsonl"
    with open(events_path, "a") as f:
        f.write(json.dumps(payload) + "\n")


def emit_complete(job_name: str, inputs: list[str], outputs: list[str]) -> None:
    """Emit a synthetic START + COMPLETE event for a non-dbt step (e.g. tokenization)."""
    run_id = str(uuid4())
    event_time = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
    for state in ["START", "COMPLETE"]:
        payload = {
            "eventType": state,
            "eventTime": event_time,
            "run": {"runId": run_id},
            "job": {"namespace": OL_NAMESPACE, "name": job_name},
            "inputs": [{"namespace": "duckdb", "name": n} for n in inputs],
            "outputs": [{"namespace": "duckdb", "name": n} for n in outputs],
            "producer": "https://github.com/jtb2096/privacy-aware-data-framework",
        }
        _save_event(payload)
        try:
            httpx.post(f"{OL_URL}/api/v1/lineage", json=payload, timeout=5)
        except Exception:
            pass


def emit_dbt_lineage() -> None:
    """Parse dbt manifest.json and run_results.json, and emit OpenLineage events to Marquez."""
    base_dir = Path(__file__).resolve().parents[2]
    dbt_target = base_dir / "dbt_project" / "target"
    manifest_path = dbt_target / "manifest.json"
    run_results_path = dbt_target / "run_results.json"

    if not manifest_path.exists() or not run_results_path.exists():
        print("  dbt run artifacts not found. Run dbt compile / run first.")
        return

    with open(manifest_path) as f:
        manifest = json.load(f)
    with open(run_results_path) as f:
        run_results = json.load(f)

    nodes = manifest.get("nodes", {})
    sources = manifest.get("sources", {})

    def resolve_dataset_name(node_id: str) -> str:
        if node_id.startswith("source."):
            src = sources.get(node_id, {})
            return f"{src.get('source_name')}.{src.get('name')}"
        elif node_id.startswith("model."):
            node = nodes.get(node_id, {})
            return f"analytics.{node.get('name')}"
        return node_id

    print(f"Emitting dbt lineage to Marquez at {OL_URL}...")
    for result in run_results.get("results", []):
        node_id = result.get("unique_id")
        if not node_id.startswith("model."):
            continue

        node = nodes.get(node_id)
        if not node:
            continue

        model_name = node.get("name")
        status = result.get("status")

        # Resolve inputs and outputs
        depends_on = node.get("depends_on", {}).get("nodes", [])
        inputs = [resolve_dataset_name(dep) for dep in depends_on]
        outputs = [f"analytics.{model_name}"]

        # Generate timestamps
        timing = result.get("timing", [])
        start_time = None
        end_time = None
        for t in timing:
            if t.get("name") == "execute":
                start_time = t.get("started_at")
                end_time = t.get("completed_at")
                break
        if not start_time:
            start_time = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
        if not end_time:
            end_time = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())

        run_id = str(uuid4())
        producer = "https://github.com/jtb2096/privacy-aware-data-framework"

        # Emit START
        start_payload = {
            "eventType": "START",
            "eventTime": start_time,
            "run": {"runId": run_id},
            "job": {
                "namespace": OL_NAMESPACE,
                "name": f"dbt.{model_name}"
            },
            "inputs": [{"namespace": "duckdb", "name": inp} for inp in inputs],
            "outputs": [{"namespace": "duckdb", "name": out} for out in outputs],
            "producer": producer,
        }

        # Emit COMPLETE or FAIL
        ol_status = "COMPLETE" if status == "success" else "FAIL"
        complete_payload = {
            "eventType": ol_status,
            "eventTime": end_time,
            "run": {"runId": run_id},
            "job": {
                "namespace": OL_NAMESPACE,
                "name": f"dbt.{model_name}"
            },
            "inputs": [{"namespace": "duckdb", "name": inp} for inp in inputs],
            "outputs": [{"namespace": "duckdb", "name": out} for out in outputs],
            "producer": producer,
        }

        _save_event(start_payload)
        _save_event(complete_payload)
        try:
            httpx.post(f"{OL_URL}/api/v1/lineage", json=start_payload, timeout=5)
            httpx.post(f"{OL_URL}/api/v1/lineage", json=complete_payload, timeout=5)
            print(f"  Emitted lineage for model dbt.{model_name} ({ol_status})")
        except Exception:
            print(f"  Saved lineage for model dbt.{model_name} ({ol_status}) locally (Marquez offline)")


if __name__ == "__main__":
    emit_dbt_lineage()
