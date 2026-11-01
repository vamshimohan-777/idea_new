"""v2 confirmatory cohort (§15.2): ECLS-K 1998-99 K-8 public-use child file.

The NCES archive is a split zip (Childk8p.z01..z05 + .zip) holding one Deflate stream, so it is
inflated by concatenating the parts and streaming them through zlib. Columns are renamed to the
internal names used by the ECLS-K:2011 code (X_CHSEX_R, X_RACETH_R, X_DOBMM_R, X_DOBYY_R, X1AGEENT,
X1FIRKDG) so both cohorts share one pipeline."""
import json
import struct
import zlib

import numpy as np
import pandas as pd

from concord.layout import parse_sps, read_columns
from concord.paths import OUT, PROCESSED, ROOT

RAW = ROOT / "data" / "raw" / "ecls_k1998_data"
LAYOUT = ROOT / "data" / "raw" / "ecls_k1998_layout" / "ECLSK_Kto8_child_SPSS.sps"
DAT = RAW / "extracted" / "childk8p.dat"
PARTS = ["Childk8p.z01", "Childk8p.z02", "Childk8p.z03", "Childk8p.z04", "Childk8p.z05", "Childk8p.zip"]
PARENT = ["LEARN", "CONTRO", "SOCIAL", "IMPULS", "SADLON"]
TEACHER = ["LEARN", "CONTRO", "INTERP", "EXTERN", "INTERN"]
RENAME = {"GENDER": "X_CHSEX_R", "RACE": "X_RACETH_R", "DOBMM": "X_DOBMM_R", "DOBYY": "X_DOBYY_R",
          "P1AGEENT": "X1AGEENT", "P1FIRKDG": "X1FIRKDG"}


def inflate():
    if DAT.exists():
        return
    DAT.parent.mkdir(parents=True, exist_ok=True)
    with open(RAW / PARTS[0], "rb") as fh:
        head = fh.read(4096)
    off = 4 if head[:4] == b"PK\x07\x08" else 0
    sig, _, _, method, _, _, _, _, _, nlen, xlen = struct.unpack("<IHHHHHIIIHH", head[off:off + 30])
    if sig != 0x04034B50 or method != 8:
        raise SystemExit(f"unexpected archive: signature {hex(sig)}, method {method}")
    skip = off + 30 + nlen + xlen
    d = zlib.decompressobj(-15)
    with open(DAT, "wb") as out:
        for i, name in enumerate(PARTS):
            with open(RAW / name, "rb") as fh:
                if i == 0:
                    fh.seek(skip)
                while not d.eof:
                    chunk = fh.read(1 << 22)
                    if not chunk:
                        break
                    out.write(d.decompress(chunk))
            if d.eof:
                break
    if not d.eof:
        raise SystemExit("deflate stream ended early: an archive part is missing or truncated")


def wanted(layout):
    cols = ["CHILDID"] + list(RENAME) + ["S1_ID", "S2_ID", "T2_ID", "T4_ID", "C2PW0", "C4R4RSCL", "C4R4MSCL"]
    for w in (1, 2, 4):
        cols += [f"P{w}{s}" for s in PARENT]
    for w in (1, 2, 4, 5, 6):
        cols += [f"T{w}{s}" for s in TEACHER]
    outcome_pat = r"ATTENTION|ACTIVITY|ADHD|HYPERACT|RITALIN|STIMULANT|MEDICATION|PRESCRIPTION|MEDICINE"
    out = layout[layout.name.str.match(r"^P\d") & layout.label.str.contains(outcome_pat, case=False, regex=True)]
    cols += out.name.tolist() + [c for c in layout.name if c.startswith(("U2RIEP", "U4RIEP", "U5RIEP", "U6RIEP"))]
    cols += [f"P{w}DISABL" for w in (1, 4, 5, 6, 7)] + [f"P{w}DIAGNO" for w in (1, 4, 5, 6, 7)]
    have = set(layout.name)
    return list(dict.fromkeys(c for c in cols if c in have))


def main():
    inflate()
    layout, vlabels, n_rec, _ = parse_sps(LAYOUT)
    cols = wanted(layout)
    df = read_columns(DAT, layout, cols, n_rec).rename(columns=RENAME)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED / "ecls_k1998_concord_raw.parquet", index=False)
    rng = np.random.default_rng(20261102)
    u = rng.random(len(df))
    split = np.where(u < 0.6, "train", np.where(u < 0.8, "cal", "test"))
    pd.DataFrame({"CHILDID": df["CHILDID"], "split": split}).to_parquet(PROCESSED / "split_1998.parquet", index=False)
    labels = {c: layout.set_index("name").label.get(c, "") for c in cols}
    vl = {RENAME.get(c, c): {str(k): v for k, v in vlabels.get(c, {}).items()} for c in cols
          if c in vlabels and len(vlabels[c]) <= 30}
    info = {"n_children": int(len(df)), "n_columns": len(cols), "labels": labels, "value_labels": vl,
            "split_counts": {k: int((split == k).sum()) for k in ("train", "cal", "test")}}
    (OUT / "v2").mkdir(parents=True, exist_ok=True)
    (OUT / "v2" / "extract_1998_info.json").write_text(json.dumps(info, indent=1))
    print(json.dumps({k: v for k, v in info.items() if k not in ("labels", "value_labels")}, indent=1))


if __name__ == "__main__":
    main()
