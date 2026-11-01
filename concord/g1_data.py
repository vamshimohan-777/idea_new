"""G1 data audit, data part: children with complete parent+teacher scales per wave (G1b),
target/next wave selection (§5.4), and availability of the recorded extras."""
import json

import numpy as np
import pandas as pd

from concord import engine as E
from concord.paths import OUT, PROCESSED

OUTCOMES = ["RECDIA", "MEDHD", "EVALIS", "ADHA", "ADD"]


def load():
    raw = pd.read_parquet(PROCESSED / "ecls_k2011_concord_raw.parquet")
    split = pd.read_parquet(PROCESSED / "split.parquet")
    df = raw.merge(split, on="CHILDID")
    scale_cols = sorted({s[0] for w in (1, 2, 4, 6, 7, 8, 9) for s in E.wave_scales(w) if s[0] in df})
    df[scale_cols] = df[scale_cols].where(df[scale_cols] >= 0)
    for c in ("X_CHSEX_R", "X_RACETH_R", "X_DOBMM_R", "X_DOBYY_R", "X1FIRKDG"):
        df[c] = df[c].where(df[c] >= 0)
    return df


def birth_window(df):
    """Born 1 Sep 2004 - 31 Aug 2005 (G3). The public-use file codes birth year as 1 = 2003/2004,
    2 = 2005/2006, so the year is resolved from birth month and age at kindergarten entry
    (X1AGEENT, months, entry taken as 1 Sep 2010). Children without a valid entry age are excluded.
    Returns (in_window boolean array, resolved birth year)."""
    m, cat = df.X_DOBMM_R.to_numpy(float), df.X_DOBYY_R.to_numpy(float)
    age = df.X1AGEENT.where(df.X1AGEENT > 0).to_numpy(float)
    implied = 2010 + 8 / 12 - age / 12
    cands = np.where(cat == 1, 2003.0, np.where(cat == 2, 2005.0, np.nan))
    lo, hi = cands + (m - 0.5) / 12, cands + 1 + (m - 0.5) / 12
    year = np.where(np.abs(lo - implied) <= np.abs(hi - implied), cands, cands + 1)
    year[np.isnan(age) | np.isnan(m) | np.isnan(cat)] = np.nan
    win = ((year == 2004) & (m >= 9)) | ((year == 2005) & (m <= 8))
    return win, year


def complete(df, w, informants=("P", "T")):
    cols = [s[0] for s in E.wave_scales(w) if s[1] in informants]
    if not all(c in df for c in cols):
        return pd.Series(False, index=df.index)
    return df[cols].notna().all(axis=1)


def main():
    df = load()
    counts = {w: int(complete(df, w).sum()) for w in (1, 2, 4)}
    w_star = max(counts, key=lambda w: (counts[w], -w))
    w_plus = next(w for w in (2, 4, 6, 7, 8, 9) if w > w_star and complete(df, w, ("T",)).sum() > 0)
    in_window, year = birth_window(df)
    pt = complete(df, w_star)
    raw = pd.read_parquet(PROCESSED / "ecls_k2011_concord_raw.parquet")
    outcome_codes = {}
    for w in (2, 4, 6, 7, 8, 9):
        for o in OUTCOMES + ["DISABL"]:
            col = f"P{w}{o}" if o != "DISABL" else f"X{w}DISABL"
            if col in raw:
                outcome_codes[col] = {str(int(k)): int(v) for k, v in raw[col].value_counts(dropna=False).items()
                                      if k == k}
    if "T2IEP" in raw:
        outcome_codes["T2IEP"] = {str(int(k)): int(v) for k, v in raw["T2IEP"].value_counts().items()}
    res = {
        "complete_parent_teacher_by_wave": counts,
        "w_star": w_star, "w_plus": w_plus,
        "G1b_n_complete_at_w_star": counts[w_star],
        "device_task_complete_at_w_star": int(complete(df, w_star, ("D",))[pt].sum()),
        "teacher_complete_at_w_plus_given_w_star": int(complete(df, w_plus, ("T",))[pt].sum()),
        "dob_present": int(df.X_DOBMM_R.notna().sum()),
        "first_time_k_and_in_birth_window_and_complete": int(((df.X1FIRKDG == 1) & in_window & pt).sum()),
        "dob_year_category_counts (1=2003/2004, 2=2005/2006)": {
            str(int(k)): int(v) for k, v in df.X_DOBYY_R.value_counts().sort_index().items()},
        "resolved_birth_year_counts": {str(int(k)): int(v) for k, v in
                                       pd.Series(year).value_counts().sort_index().items()},
        "sex_present": int(df.X_CHSEX_R.notna().sum()), "race_present": int(df.X_RACETH_R.notna().sum()),
        "split_counts_complete_at_w_star": df[pt].split.value_counts().to_dict(),
        "outcome_code_counts": outcome_codes,
    }
    res["G1_pass"] = bool(counts[w_star] >= 5000 and res["teacher_complete_at_w_plus_given_w_star"] > 0
                          and res["dob_present"] > 0 and res["sex_present"] > 0 and res["race_present"] > 0)
    (OUT / "g1").mkdir(parents=True, exist_ok=True)
    (OUT / "g1" / "g1_data.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "outcome_code_counts"}, indent=1))
    print("outcome codes (code: count):")
    for col, c in outcome_codes.items():
        print(f"  {col:10s} {c}")


if __name__ == "__main__":
    main()
