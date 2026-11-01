from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYOUT_SPS = ROOT / "data" / "raw" / "ecls_k2011_layout" / "ECLSK2011_K5PUF.sps"
DATA_ZIP = ROOT / "data" / "raw" / "ecls_k2011_data" / "ChildK5p.zip"
DATA_DAT = ROOT / "data" / "raw" / "ecls_k2011_data" / "extracted" / "childK5p.dat"
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
