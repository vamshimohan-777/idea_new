"""S6: collect outputs/g1 and outputs/gates into outputs/report/results.md (and print it)."""
import json

from concord.paths import OUT

ORDER = ["S3_fit", "G2", "G3", "G4", "G5", "D1"]


def main():
    lines = ["# Concord pipeline results", ""]
    g1 = OUT / "g1" / "g1_data.json"
    if g1.exists():
        d = json.loads(g1.read_text())
        lines += ["## G1 data audit", "", "```json",
                  json.dumps({k: v for k, v in d.items() if k != "outcome_code_counts"}, indent=1), "```", ""]
    for name in ORDER:
        p = OUT / "gates" / f"{name}.json"
        if p.exists():
            lines += [f"## {name}", "", "```json", p.read_text(), "```", ""]
    stop = OUT / "gates" / "STOP.md"
    if stop.exists():
        lines += ["## STOP (v1)", "", stop.read_text(), ""]
    for cohort in ("ecls1998", "ecls2011"):
        d = OUT / "v2" / cohort
        if not d.exists():
            continue
        lines += [f"# v2 · {cohort}", ""]
        for name in ("G1", "S3_fit", "G2", "G3", "G4", "G5", "D1"):
            p = d / f"{name}.json"
            if p.exists():
                lines += [f"## {name}", "", "```json", p.read_text(), "```", ""]
        if (d / "STOP.md").exists():
            lines += ["## STOP (v2)", "", (d / "STOP.md").read_text(), ""]
    for cohort in ("ecls2011", "ecls1998"):
        d = OUT / "v3" / cohort
        if d.exists():
            lines += [f"# v3 · {cohort}", ""]
            for name in ("G1", "S3_fit", "G2", "G3", "G4", "G5", "D1"):
                p = d / f"{name}.json"
                if p.exists():
                    lines += [f"## {name}", "", "```json", p.read_text(), "```", ""]
        p = OUT / "v31" / cohort / "results.json"
        if p.exists():
            lines += [f"# v3.1 · {cohort}", "", "```json", p.read_text(), "```", ""]
    out = OUT / "report"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
