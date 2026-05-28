"""Visualize OpenLineage events in Mermaid format.

Run:
    python -m scripts.visualize_lineage
"""
import json
from pathlib import Path


def main():
    base_dir = Path(__file__).resolve().parents[1]
    events_path = base_dir / "data" / "lineage" / "events.jsonl"
    out_path = base_dir / "docs" / "lineage.md"

    if not events_path.exists():
        print("No lineage events found. Run tokenization and dbt lineage emission first.")
        return

    edges = set()
    datasets = set()
    jobs = set()

    with open(events_path) as f:
        for line in f:
            if not line.strip():
                continue
            event = json.loads(line)
            # We look at COMPLETE events to trace completed runs
            if event.get("eventType") != "COMPLETE":
                continue

            job_name = event.get("job", {}).get("name")
            inputs = [inp.get("name") for inp in event.get("inputs", [])]
            outputs = [out.get("name") for out in event.get("outputs", [])]

            jobs.add(job_name)
            for inp in inputs:
                datasets.add(inp)
                edges.add((inp, f"job_{job_name}"))
            for out in outputs:
                datasets.add(out)
                edges.add((f"job_{job_name}", out))

    # Construct Mermaid Flowchart
    lines = ["```mermaid", "flowchart TD", "  %% Datasets (Nodes)"]
    for dataset in sorted(datasets):
        lines.append(f'  {dataset.replace(".", "_")}["DB: {dataset}"]')

    lines.append("\n  %% Jobs (Processes)")
    for job in sorted(jobs):
        lines.append(f'  job_{job.replace(".", "_")}["Job: {job}"]')

    lines.append("\n  %% Connections")
    for src, dst in sorted(edges):
        lines.append(f'  {src.replace(".", "_")} --> {dst.replace(".", "_")}')
    lines.append("```")

    mermaid_code = "\n".join(lines)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        f.write("# Data Lineage Map (Generated from OpenLineage events)\n\n")
        f.write(mermaid_code + "\n")

    print(f"wrote data lineage diagram to {out_path}")
    print("\nGenerated Mermaid Diagram:\n")
    print(mermaid_code)


if __name__ == "__main__":
    main()
