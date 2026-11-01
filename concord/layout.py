"""Read the NCES SPSS setup file (DATA LIST FIXED, VARIABLE LABEL, VALUE LABELS)
and pull selected columns out of the fixed-width child file."""
import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_REC = re.compile(r"^\s*/(\d+)\s*$")
_VAR = re.compile(rf"^\s*({_NAME})\s+(\d+)-(\d+)\s*(?:\((A|\d+)\))?\s*\.?\s*$")
_LAB = re.compile(rf'^\s*({_NAME})\s+"(.*)"\s*$')
_VBLOCK = re.compile(rf"^\s*/\s*({_NAME})\s*$")
_VVAL = re.compile(r'^\s*"?(-?[0-9.]+)"?\s+"(.*)"\s*$')


def parse_sps(path):
    """Return (layout DataFrame, value_labels dict, n_records, lrecl)."""
    lines = Path(path).read_text(encoding="cp1252").splitlines()
    rows, labels, vlabels = [], {}, {}
    mode, rec, cur, n_records, lrecl = None, None, None, None, None
    for line in lines:
        up = line.strip().upper()
        if up.startswith("FILE HANDLE"):
            m = re.search(r"LRECL=(\d+)", up)
            lrecl = int(m.group(1)) if m else None
            continue
        if up.startswith("DATA LIST"):
            n_records = int(re.search(r"RECORDS\s*=\s*(\d+)", up).group(1))
            mode = "list"
            continue
        if up.startswith("VARIABLE LABEL"):
            mode = "label"
            continue
        if up.startswith("VALUE LABELS"):
            mode = "value"
            continue
        if up == ".":
            mode = None
            continue
        if mode == "list":
            m = _REC.match(line)
            if m:
                rec = int(m.group(1))
                continue
            m = _VAR.match(line)
            if m:
                name, a, b, fmt = m.groups()
                rows.append((name.upper(), rec, int(a), int(b), fmt or ""))
        elif mode == "label":
            m = _LAB.match(line)
            if m:
                labels[m.group(1).upper()] = m.group(2)
        elif mode == "value":
            m = _VBLOCK.match(line)
            if m:
                cur = m.group(1).upper()
                vlabels.setdefault(cur, {})
                continue
            m = _VVAL.match(line)
            if m and cur:
                vlabels[cur][float(m.group(1))] = m.group(2)
    df = pd.DataFrame(rows, columns=["name", "record", "start", "end", "fmt"])
    df["label"] = df["name"].map(labels).fillna("")
    return df, vlabels, n_records, lrecl


def read_columns(zip_path, layout, names, n_records):
    """Stream the fixed-width child file inside the zip and return the named columns.

    Numeric fields are parsed as float (blank -> NaN); string fields are kept as str."""
    spec = layout.set_index("name").loc[list(names)]
    by_rec = {}
    for name, rec, a, b in spec[["record", "start", "end"]].itertuples():
        by_rec.setdefault(rec, []).append((name, a - 1, b))
    out = {n: [] for n in names}

    def consume(text):
        for i, line in enumerate(text):
            fields = by_rec.get(i % n_records + 1)
            if fields:
                for name, a, b in fields:
                    out[name].append(line[a:b])

    if str(zip_path).lower().endswith(".dat"):
        # Already extracted (the NCES zip is Deflate64, which Python's zipfile cannot read).
        with open(zip_path, encoding="cp1252", newline=None) as text:
            consume(text)
    else:
        with zipfile.ZipFile(zip_path) as zf:
            member = [m for m in zf.namelist() if m.lower().endswith(".dat")][0]
            with zf.open(member) as fh:
                consume(io.TextIOWrapper(fh, encoding="cp1252", newline=None))
    frame = {}
    for name in names:
        vals = out[name]
        if spec.loc[name, "fmt"] == "A":
            frame[name] = [v.strip() for v in vals]
        else:
            frame[name] = pd.to_numeric(pd.Series(vals).str.strip().replace("", np.nan), errors="coerce").to_numpy()
    return pd.DataFrame(frame)
