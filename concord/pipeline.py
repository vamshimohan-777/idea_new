"""Concord pipeline entry point: py -3.11 -I concord/pipeline.py <stage>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

STAGES = {
    "g1-layout": "concord.g1_audit",
    "extract": "concord.extract",
    "g1-data": "concord.g1_data",
    "gates": "concord.gates",
    "demo": "concord.demo",
    "report": "concord.report",
    "extract-1998": "concord.extract_1998",
    "gates-v2": "concord.gates_v2",
    "gates-v3": "concord.gates_v3",
    "gates-v31": "concord.gates_v31",
    "audit-v4": "concord.audit_v4",
    "gates-v4": "concord.gates_v4",
    "posthoc-v4": "concord.posthoc_v4",
    "gates-v5": "concord.gates_v5",
    "gates-v6": "concord.gates_v6",
    "gates-v7": "concord.gates_v7",
    "gates-v8": "concord.gates_v8",
    "export-app": "concord.export_app",
    "build-app": "concord.build_app",
    "figures": "concord.figures",
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in STAGES:
        sys.exit(f"usage: pipeline.py <{'|'.join(STAGES)}>")
    module = __import__(STAGES[sys.argv[1]], fromlist=["main"])
    module.main()


if __name__ == "__main__":
    main()
