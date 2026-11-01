# Concord runbook

The design, every frozen plan (v1, v2, v3, v3.1), the results and the deviations are in [CONCORD_research_proposal.md](CONCORD_research_proposal.md). The frozen copies and their SHA-256 hashes are in `outputs/frozen/`.

This file is operational and may change.

- **Environment:** Python 3.11 via the `py` launcher, with numpy, scipy, pandas and pyarrow. Always run with `-I`.
- **Drafts:** [drafts/provisional_patent_concord.md](drafts/provisional_patent_concord.md) and [drafts/manuscript_concord.md](drafts/manuscript_concord.md). Both are confidential until a provisional patent application is filed.

## Data (free, public-use, no registration)

| Cohort | Files | Source | Notes |
|---|---|---|---|
| ECLS-K:2011 | `ECLSK2011_K5PUF.sps`, `ChildK5p.zip` (483 MB) | https://nces.ed.gov/ecls/data/2019/ | The zip is Deflate64. Extract it with the Windows built-in zip handler (Shell.Application CopyHere) into `data/raw/ecls_k2011_data/extracted/`. |
| ECLS-K 1998–99 | `ECLSK_Kto8_child_SPSS.sps`, `Childk8p.z01`–`.z05` and `.zip` (266 MB) | https://nces.ed.gov/ecls/data/ | Split archive, standard Deflate. `extract-1998` inflates it by streaming. |

## Stages

**ECLS-K:2011:**
```bash
py -3.11 -I concord/pipeline.py extract
```
```bash
py -3.11 -I concord/pipeline.py g1-data
```

**ECLS-K 1998–99:**
```bash
py -3.11 -I concord/pipeline.py extract-1998
```

**v1, historical** (stopped at G2):
```bash
py -3.11 -I concord/pipeline.py gates
```

**v2, historical** (1998 confirmatory run; stopped at G3):
```bash
py -3.11 -I concord/pipeline.py gates-v2 ecls1998
```

**v3** (all gates, with roles per cohort):
```bash
py -3.11 -I concord/pipeline.py gates-v3 ecls2011
```
```bash
py -3.11 -I concord/pipeline.py gates-v3 ecls1998
```

**v3.1** (fall-K replications, both cohorts):
```bash
py -3.11 -I concord/pipeline.py gates-v31
```

**v4 audit** (committed files only, no microdata; regenerates `app/tests/parity-vectors-v4.js`):
```bash
python -I concord/pipeline.py audit-v4
```

**v4 real-data gates** (§19.3). Run `extract` and `extract-1998` again first, because v4 needs the school and teacher IDs and a weight column that earlier extracts left out. The split seeds are unchanged, so the same children stay in the same splits.
```bash
python -I concord/pipeline.py gates-v4
```

**v4 post-hoc breakdown** (descriptive, written after the gates were seen):
```bash
python -I concord/pipeline.py posthoc-v4
```

On a machine short of memory, set `OPENBLAS_NUM_THREADS=1` and `ARROW_DEFAULT_MEMORY_POOL=system` first.

**v5 and v6** (§20, §21). Run `extract` and `extract-1998` again first if your extracts predate the academic-score columns.
```bash
python -I concord/pipeline.py gates-v5
```
```bash
python -I concord/pipeline.py gates-v6
```

**v7** (§22, benchmark against simple rules):
```bash
python -I concord/pipeline.py gates-v7
```

**v8** (§23, disagreement signal and simple gate):
```bash
python -I concord/pipeline.py gates-v8
```

**v4 tests:**
```bash
python -m unittest discover -s tests
```

**Product demo** (v2 engine, ECLS-K:2011): write `examples/` from training percentiles (not real children), then run one example.
```bash
py -3.11 -I concord/pipeline.py demo --make-examples
```
```bash
py -3.11 -I concord/pipeline.py demo examples/teacher_only_attention_gap.json
```

**Product app** (offline; see [app/README.md](app/README.md)):
```bash
py -3.11 -I concord/pipeline.py export-app
```
```bash
node app/tests/run-parity.js
```
```bash
py -3.11 -I concord/pipeline.py build-app
```
The result is `app/dist/concord.html`, a single 295 KB offline file. To preview it in the Browser pane, use the `concord-app` configuration in `.claude/launch.json`.

**Patent drawings and paper figures** (SVG, in `drafts/figures/`):
```bash
py -3.11 -I concord/pipeline.py figures
```

**Compile every result** into `outputs/report/results.md`:
```bash
py -3.11 -I concord/pipeline.py report
```

## Steps only you can do

- **Patent:** a professional prior-art search, then a provisional filing, using `drafts/provisional_patent_concord.md`. Do this *before* any submission or preprint.
- **OSF:** the existing plans, v4 included, can only be filed as retrospective, and must be labelled so. Register the next plan before it runs.
- **Manuscript:** fill in authors, funding, the ethics-exemption wording and the references marked [verify], then submit once the patent is filed.
- **External validation:** the project is limited to open data, so the Millennium Cohort Study and Fragile Families, which need registration, are out of scope. Rerun v6 on ECLS-K:2024 if NCES releases it.
