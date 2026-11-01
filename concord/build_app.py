"""Build single-file, offline versions of the app: app/dist/concord.html and app/dist/concord-selftest.html.

Every stylesheet and script is inlined, so the file opens from disk, from an email attachment or from a
data: preview without needing any other file."""
import hashlib
import re

from concord.paths import ROOT

APP = ROOT / "app"
DIST = APP / "dist"


def safe_js(text):
    return re.sub(r"</(script)", r"<\\/\1", text, flags=re.IGNORECASE)


def inline(html, base):
    def css(m):
        return "<style>\n" + (base / m.group(1)).read_text(encoding="utf-8") + "\n</style>"

    def js(m):
        return "<script>\n" + safe_js((base / m.group(1)).read_text(encoding="utf-8")) + "\n</script>"

    html = re.sub(r'<link rel="stylesheet" href="([^"]+)">', css, html)
    return re.sub(r'<script src="([^"]+)"></script>', js, html)


def main():
    DIST.mkdir(exist_ok=True)
    # Write exact bytes (LF): text-mode writes on Windows would turn \n into \r\n and break the checksum.
    out = inline((APP / "index.html").read_text(encoding="utf-8"), APP)
    (DIST / "concord.html").write_bytes(out.encode("utf-8"))
    test = inline((APP / "tests" / "parity.html").read_text(encoding="utf-8"), APP / "tests")
    (DIST / "concord-selftest.html").write_bytes(test.encode("utf-8"))
    digest = hashlib.sha256((DIST / "concord.html").read_bytes()).hexdigest()
    (DIST / "SHA256SUMS.txt").write_bytes(f"{digest}  concord.html\n".encode("utf-8"))
    print({"concord.html KB": round(len(out.encode()) / 1024), "selftest KB": round(len(test.encode()) / 1024),
           "sha256": digest[:16]})


if __name__ == "__main__":
    main()
