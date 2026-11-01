"""G1 data audit, layout part: which of the required variables exist in the public-use file."""
import json
import re

from concord.layout import parse_sps
from concord.paths import LAYOUT_SPS, OUT

# Label patterns for each requirement in proposal §7 (G1 a-e) plus the recorded extras.
PATTERNS = {
    "teacher_scales": r"TEACHER REPORT (APPROACHES TO LEARNING|SELF-CONTROL|INTERPERSONAL|EXTERNALIZING|INTERNALIZING)",
    "teacher_cbq": r"ATTENTIONAL FOCUS|INHIBITORY CONTROL",
    "parent_scales": r"PARENT REPORT (APPROACHES|SELF-CONTROL|SOCIAL INTERACTION|SAD/LONELY|IMPULSIVE)",
    "exec_function": r"CARD SORT|DCCS|NUMBERS REVERSED|FLANKER",
    "birth_age": r"BIRTH|\bDOB\b|\bAGE\b",
    "first_time_k": r"FIRST[- ]TIME|REPEAT|RETAIN",
    "sex": r"\bSEX\b|GENDER",
    "race": r"RACE",
    "diagnosis": r"ADHD|ATTENTION DEFICIT|HYPERACTIV|AUTISM|LEARNING DISAB|DEVELOPMENTAL DELAY|DIAGNOS",
    "home_language": r"HOME LANGUAGE|LANGUAGE.*HOME|PRIMARY LANGUAGE",
    "ses": r"\bSES\b|SOCIOECONOMIC",
}


def main():
    layout, vlabels, n_rec, lrecl = parse_sps(LAYOUT_SPS)
    out = OUT / "g1"
    out.mkdir(parents=True, exist_ok=True)
    layout.to_csv(out / "layout_variables.csv", index=False)
    matches = {}
    for key, pat in PATTERNS.items():
        rx = re.compile(pat, re.I)
        hit = layout[layout["label"].str.contains(rx)]
        matches[key] = hit[["name", "label"]].values.tolist()
    summary = {
        "n_variables": int(len(layout)),
        "records_per_child": n_rec,
        "lrecl": lrecl,
        "n_value_label_blocks": len(vlabels),
        "match_counts": {k: len(v) for k, v in matches.items()},
    }
    (out / "g1_layout_matches.json").write_text(json.dumps(matches, indent=1))
    (out / "g1_layout_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    for key in PATTERNS:
        rows = matches[key]
        print(f"\n== {key} ({len(rows)}) ==")
        for name, label in rows[:60]:
            print(f"  {name:14s} {label}")
        if len(rows) > 60:
            print(f"  ... {len(rows) - 60} more")


if __name__ == "__main__":
    main()
