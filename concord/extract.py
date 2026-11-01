"""S2: pull the analysis columns out of the public-use file and split children (proposal §5.4)."""
import json

import numpy as np
import pandas as pd

from concord.layout import parse_sps, read_columns
from concord.paths import DATA_DAT, DATA_ZIP, LAYOUT_SPS, OUT, PROCESSED

BASE = ["CHILDID", "X_CHSEX_R", "X_RACETH_R", "X_DOBMM_R", "X_DOBYY_R", "X1FIRKDG",
        "X1KAGE_R", "X1AGEENT", "X12LANGST", "X12SESL", "S1_ID", "S2_ID", "T2_ID", "T4_ID", "W2P0",
        "X4RSCALK5", "X4MSCALK5"]
PARENT = ["PRNAPP", "PRNCON", "PRNSOC", "PRNIMP", "PRNSAD"]
TEACHER_K1 = ["TCHAPP", "TCHCON", "TCHPER", "TCHEXT", "TCHINT", "ATTNFS", "INBCNT"]
TEACHER_G2 = ["TCHAPP", "TCHCON", "TCHPER", "TCHEXT", "TCHINT", "ATTMCQ", "INTMCQ"]
DIRECT = {1: ["DCCSTOT", "NRWABL"], 2: ["DCCSTOT", "NRWABL"], 4: ["DCCSTOT", "NRWABL"],
          6: ["DCCSSCR", "NRWABL"], 7: ["DCCSSCR", "NRWABL"], 8: ["DCCSSCR", "NRWABL"],
          9: ["DCCSSCR", "NRWABL"]}
PARENT_WAVES = [1, 2, 4]
TEACHER_WAVES = [1, 2, 4, 6, 7, 8, 9]
OUTCOME_WAVES = [2, 4, 6, 7, 8, 9]


def wanted_columns(layout):
    cols = list(BASE)
    for w in PARENT_WAVES:
        cols += [f"X{w}{s}" for s in PARENT]
    for w in TEACHER_WAVES:
        cols += [f"X{w}{s}" for s in (TEACHER_K1 if w <= 4 else TEACHER_G2)]
        cols += [f"X{w}{s}" for s in DIRECT[w]]
    for w in OUTCOME_WAVES:
        cols += [f"P{w}{s}" for s in ("RECDIA", "MEDHD", "EVALIS", "ADHA", "ADD")]
        cols += [f"X{w}DISABL"]
    cols += ["T2IEP"]
    have = set(layout["name"])
    missing = [c for c in cols if c not in have]
    return [c for c in cols if c in have], missing


def main():
    layout, _, n_rec, _ = parse_sps(LAYOUT_SPS)
    cols, missing = wanted_columns(layout)
    df = read_columns(DATA_DAT if DATA_DAT.exists() else DATA_ZIP, layout, cols, n_rec)
    if len(df) != 18174:
        raise SystemExit(f"expected 18,174 children, read {len(df)}: record layout mismatch")
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED / "ecls_k2011_concord_raw.parquet", index=False)
    rng = np.random.default_rng(20261101)
    u = rng.random(len(df))
    split = np.where(u < 0.6, "train", np.where(u < 0.8, "cal", "test"))
    pd.DataFrame({"CHILDID": df["CHILDID"], "split": split}).to_parquet(PROCESSED / "split.parquet", index=False)
    info = {"n_children": int(len(df)), "n_columns": len(cols), "absent_in_layout": missing,
            "split_counts": {k: int((split == k).sum()) for k in ("train", "cal", "test")}}
    (OUT / "g1").mkdir(parents=True, exist_ok=True)
    (OUT / "g1" / "extract_info.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
