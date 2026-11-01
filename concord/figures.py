"""Patent drawings (black line art with reference numerals) and manuscript figures, written as SVG.

Data figures read the validation outputs in outputs/v3 and outputs/v31, so they always match the results."""
import json
import math

from concord.paths import OUT, ROOT

FIG = ROOT / "drafts" / "figures"
FONT = "font-family='Arial, Helvetica, sans-serif'"


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.parts = w, h, []
        self.parts.append(f"<title>{title}</title>")
        self.parts.append("<defs><marker id='arr' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' "
                          "orient='auto-start-reverse'><path d='M0,0 L10,5 L0,10 z' fill='#000'/></marker></defs>")
        self.parts.append(f"<rect width='{w}' height='{h}' fill='#fff'/>")

    def text(self, x, y, s, size=13, anchor="middle", weight="normal", color="#000", italic=False, rotate=None):
        style = " font-style='italic'" if italic else ""
        rot = f" transform='rotate({rotate} {x} {y})'" if rotate else ""
        s = str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.parts.append(f"<text x='{x}' y='{y}' {FONT} font-size='{size}' text-anchor='{anchor}' font-weight='{weight}' "
                          f"fill='{color}'{style}{rot}>{s}</text>")

    def box(self, x, y, w, h, lines, num=None, dash=False, rx=6, size=13, fill="#fff"):
        d = " stroke-dasharray='6 4'" if dash else ""
        self.parts.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{rx}' fill='{fill}' stroke='#000' stroke-width='1.6'{d}/>")
        top = y + h / 2 - (len(lines) - 1) * (size + 3) / 2 + size / 3
        for i, ln in enumerate(lines):
            self.text(x + w / 2, top + i * (size + 3), ln, size=size, weight="bold" if i == 0 else "normal")
        if num:
            self.text(x + w - 4, y + h + 14, str(num), size=12, anchor="end", italic=True)

    def diamond(self, cx, cy, w, h, lines, num=None):
        self.parts.append(f"<polygon points='{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}' fill='#fff' stroke='#000' stroke-width='1.6'/>")
        for i, ln in enumerate(lines):
            self.text(cx, cy + 4 + (i - (len(lines) - 1) / 2) * 15, ln, size=12)
        if num:
            self.text(cx + w / 2 + 4, cy + h / 2, str(num), size=12, anchor="start", italic=True)

    def arrow(self, x1, y1, x2, y2, label=None, dash=False, lx=None, ly=None):
        d = " stroke-dasharray='6 4'" if dash else ""
        self.parts.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='#000' stroke-width='1.5' marker-end='url(#arr)'{d}/>")
        if label:
            self.text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 6, label, size=11)

    def poly(self, pts, dash=False):
        d = " stroke-dasharray='6 4'" if dash else ""
        p = " ".join(f"{x},{y}" for x, y in pts)
        self.parts.append(f"<polyline points='{p}' fill='none' stroke='#000' stroke-width='1.5' marker-end='url(#arr)'{d}/>")

    def line(self, x1, y1, x2, y2, color="#000", width=1.4, dash=False):
        d = " stroke-dasharray='5 4'" if dash else ""
        self.parts.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{color}' stroke-width='{width}'{d}/>")

    def circle(self, cx, cy, r, label=None, fill="#fff", stroke="#000"):
        self.parts.append(f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='{fill}' stroke='{stroke}' stroke-width='1.6'/>")
        if label:
            self.text(cx, cy + 4, label, size=12)

    def rect(self, x, y, w, h, fill, stroke="none"):
        self.parts.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{fill}' stroke='{stroke}'/>")

    def save(self, name):
        FIG.mkdir(parents=True, exist_ok=True)
        svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {self.w} {self.h}' width='{self.w}' height='{self.h}'>"
               + "".join(self.parts) + "</svg>\n")
        (FIG / name).write_text(svg, encoding="utf-8")
        return name


def fig1():
    s = Svg(940, 560, "FIG. 1 - System architecture")
    s.text(470, 28, "FIG. 1", size=16, weight="bold")
    s.box(30, 60, 210, 70, ["Caregiver client device", "instrument module", "computes scale scores"], 110)
    s.box(30, 190, 210, 70, ["Teacher client device", "instrument module", "computes scale scores"], 120)
    s.box(30, 320, 210, 70, ["Device-task module", "stimulus + timing/gaze", "computes task scores"], 130)
    s.box(330, 70, 280, 320, [], 200, fill="#fff")
    s.text(470, 95, "Reconciliation engine", size=14, weight="bold")
    s.box(350, 115, 240, 110, ["Parameter store", "restriction operators (λ, γ)", "residuals Ψ, construct corr. Φ", "normalisers, calibration refs"], 210, size=12)
    s.box(350, 255, 240, 110, ["Posterior / harmonic extension", "reconciled profile θ̂", "estimates of unobserved scales", "referral probability P"], 220, size=12)
    s.arrow(470, 225, 470, 255)
    for y in (95, 225, 355):
        s.arrow(240, y, 330, 230)
    s.text(285, 420, "scale scores only", size=11)
    s.box(690, 70, 220, 90, ["Decision gate", "refer only if P ≥ p_refer", "AND two settings observed"], 300, size=12)
    s.box(690, 190, 220, 90, ["Localisation + certificate", "coboundaries, style shift", "Mondrian conformal p"], 400, size=12)
    s.box(690, 310, 220, 80, ["Output module", "profile, decision, flags,", "next query, FHIR export"], 500, size=12)
    s.arrow(610, 290, 690, 115)
    s.arrow(610, 300, 690, 235)
    s.arrow(800, 160, 800, 190)
    s.arrow(800, 280, 800, 310)
    s.box(330, 450, 280, 80, ["Acquisition controller", "selects item AND informant", "max Δvar(D) per unit burden"], 600, size=12)
    s.arrow(470, 390, 470, 450)
    s.poly([(330, 490), (135, 490), (135, 390)], dash=True)
    s.text(232, 508, "query sent to the selected informant's device", size=11)
    return s.save("patent_fig1_architecture.svg")


def fig2():
    s = Svg(940, 520, "FIG. 2 - Evidence complex for one subject")
    s.text(470, 28, "FIG. 2", size=16, weight="bold")
    cons = ["ATT", "SC", "SOC", "EXT", "INT"]
    cx = {c: 150 + i * 160 for i, c in enumerate(cons)}
    for c in cons:
        s.circle(cx[c], 90, 30, "θ " + c)
    s.text(905, 94, "consensus constructs 230", size=12, anchor="end", italic=True)
    scales = [("P", c) for c in cons] + [("T", c) for c in cons] + [("T", "ATT"), ("T", "SC"), ("D", "ATT"), ("D", "ATT")]
    xs = [60 + i * 63 for i in range(len(scales))]
    for (inf, c), x in zip(scales, xs):
        s.box(x - 24, 240, 48, 40, [inf + "·" + c], size=11, rx=3)
        s.line(x, 240, cx[c], 120)
    s.text(905, 300, "observed scale nodes 240", size=12, anchor="end", italic=True)
    styles = {"P": 200, "T": 470, "D": 780}
    for inf, x in styles.items():
        s.circle(x, 420, 30, "g " + inf)
    for (inf, c), x in zip(scales, xs):
        s.line(x, 280, styles[inf], 390, dash=True)
    s.text(905, 470, "informant style factors 250", size=12, anchor="end", italic=True)
    s.text(470, 490, "solid: consensus loading λ (equal for the parent/teacher primary pair of each construct)", size=11)
    s.text(470, 508, "dashed: style loading γ", size=11)
    return s.save("patent_fig2_evidence_complex.svg")


def fig3():
    s = Svg(760, 720, "FIG. 3 - Per-subject computation")
    s.text(380, 28, "FIG. 3", size=16, weight="bold")
    steps = [("Receive observed scale scores x_O", 310), ("Normalise: reference mid-rank ECDF", 320),
             ("Posterior Σ_post, η̂ (harmonic extension)", 330), ("Referral probability P = P(D > τ | x_O)", 340),
             ("Decision gate (two-setting rule)", 350), ("Output: profile, decision, flags, next query", 360)]
    y = 60
    for i, (label, num) in enumerate(steps):
        s.box(200, y, 360, 56, [label], num, size=12)
        if i < len(steps) - 1:
            s.arrow(380, y + 56, 380, y + 96)
        y += 96
    s.box(590, 252, 150, 76, ["Coboundaries,", "style shift,", "conformal p"], 370, size=11)
    s.arrow(560, 252, 590, 280)
    s.poly([(665, 328), (665, 604), (560, 604)])
    s.box(20, 252, 150, 76, ["Estimates of", "unobserved", "scales"], 380, size=11)
    s.arrow(200, 280, 170, 290)
    return s.save("patent_fig3_computation_flow.svg")


def fig4():
    s = Svg(760, 760, "FIG. 4 - Acquisition controller loop")
    s.text(380, 28, "FIG. 4", size=16, weight="bold")
    s.box(230, 50, 300, 50, ["Start: current observed set O"], 610, size=12)
    s.box(230, 140, 300, 60, ["Candidates: unanswered scales of", "ALL informants + device tasks"], 620, size=12)
    s.box(230, 240, 300, 60, ["Score each j: Δv_j / b_j", "(posterior-variance reduction of D)"], 630, size=12)
    s.box(230, 340, 300, 50, ["Select j* and its informant s(j*)"], 640, size=12)
    s.box(230, 430, 300, 50, ["Dispatch query to device of s(j*)"], 650, size=12)
    s.box(230, 520, 300, 50, ["Receive response; update posterior + gate"], 660, size=12)
    s.diamond(380, 650, 220, 90, ["Confident decision", "under the gate?"], 670)
    for y1, y2 in ((100, 140), (200, 240), (300, 340), (390, 430), (480, 520), (570, 605)):
        s.arrow(380, y1, 380, y2)
    s.arrow(490, 650, 620, 650, label="yes")
    s.box(620, 625, 120, 50, ["Output"], 680, size=12)
    s.poly([(270, 650), (120, 650), (120, 170), (230, 170)])
    s.text(140, 640, "no", size=11, anchor="start")
    return s.save("patent_fig4_controller_loop.svg")


def fig5():
    s = Svg(760, 560, "FIG. 5 - Output screen")
    s.text(380, 28, "FIG. 5", size=16, weight="bold")
    s.box(40, 50, 680, 480, [], 700, rx=10)
    s.box(70, 75, 620, 70, ["Decision banner: REFER / RULE OUT / COLLECT MORE", "P(refer) gauge with thresholds 0.02 and 0.80"], 710, size=12)
    s.box(70, 165, 300, 200, ["Reconciled profile", "five constructs, percentile", "± 1 SD band"], 720, size=12)
    s.box(390, 165, 300, 200, ["Consistency", "calibrated p, style shift,", "per-construct gap bars"], 730, size=12)
    s.box(70, 385, 620, 60, ["Next query: informant + scale + uncertainty reduction"], 740, size=12)
    s.box(70, 460, 620, 50, ["Export: FHIR bundle, PDF, case file"], 750, size=12)
    return s.save("patent_fig5_output_screen.svg")


def fig6():
    s = Svg(900, 420, "FIG. 6 - Privacy-preserving embodiment")
    s.text(450, 28, "FIG. 6", size=16, weight="bold")
    s.box(40, 120, 230, 120, ["Clinician device", "runs the engine offline", "(< 1 MB parameters)"], 800, size=12)
    s.box(630, 120, 230, 120, ["Informant device", "enters scale scores only", "(item answers stay local)"], 810, size=12)
    s.arrow(270, 150, 630, 150, label="request code: engine, informant, scales, token", ly=140)
    s.arrow(630, 210, 270, 210, label="reply code: scale scores + token (no names, no items)", ly=228)
    s.text(450, 300, "No server. Codes can travel by message, e-mail or QR.", size=12)
    s.text(450, 322, "Embodiment of claims 7 and 8.", size=12, italic=True)
    return s.save("patent_fig6_privacy_flow.svg")


def load(c):
    j = lambda p: json.loads(p.read_text())
    return {g: j(OUT / "v3" / c / f"{g}.json") for g in ("G3", "G4", "G5")}, j(OUT / "v31" / c / "results.json")


def fig7(color=False, name="patent_fig7_validation.svg", title="FIG. 7"):
    s = Svg(820, 440, title + " - Queries to a confident decision")
    s.text(410, 28, title, size=16, weight="bold")
    data = []
    for c, lab in (("ecls2011", "ECLS-K:2011"), ("ecls1998", "ECLS-K 1998-99")):
        g, _ = load(c)
        data.append((lab, [("Concord", g["G4"]["concord"]["mean_queries"]), ("Teacher-first", g["G4"]["teacher_first"]["mean_queries"]),
                           ("Parent-first", g["G4"]["parent_first"]["mean_queries"])]))
    x0, y0, H, maxv = 90, 360, 280, 9
    s.line(x0, y0, 790, y0)
    s.line(x0, y0, x0, y0 - H)
    for t in range(0, 10, 2):
        y = y0 - t / maxv * H
        s.line(x0 - 5, y, x0, y)
        s.text(x0 - 9, y + 4, str(t), size=11, anchor="end")
    s.text(40, y0 - H / 2, "mean queries to decision", size=12, rotate=-90)
    fills = {"Concord": "#2f5fd0" if color else "#000", "Teacher-first": "#9aa3b2" if color else "#fff",
             "Parent-first": "#5b6474" if color else "url(#hatch)"}
    s.parts.insert(2, "<defs><pattern id='hatch' width='6' height='6' patternUnits='userSpaceOnUse'><path d='M0,6 L6,0' stroke='#000' stroke-width='1'/></pattern></defs>")
    gx = 150
    for lab, bars in data:
        for i, (pol, v) in enumerate(bars):
            x = gx + i * 70
            h = v / maxv * H
            s.parts.append(f"<rect x='{x}' y='{y0 - h}' width='54' height='{h}' fill='{fills[pol]}' stroke='#000' stroke-width='1.2'/>")
            s.text(x + 27, y0 - h - 6, f"{v:.2f}", size=11)
            s.text(x + 27, y0 + 16, pol, size=10)
        s.text(gx + 97, y0 + 40, lab, size=13, weight="bold")
        gx += 340
    return s.save(name)


def forest(name, title, rows, xlabel, ref, log=False, xmin=0.0, xmax=1.0):
    s = Svg(820, 120 + 46 * len(rows), title)
    s.text(410, 28, title, size=15, weight="bold")
    L, R, top = 300, 780, 60
    tx = (lambda v: L + (math.log(v) - math.log(xmin)) / (math.log(xmax) - math.log(xmin)) * (R - L)) if log else \
         (lambda v: L + (v - xmin) / (xmax - xmin) * (R - L))
    bottom = top + 46 * len(rows)
    s.line(tx(ref), top - 10, tx(ref), bottom, color="#5b6474", dash=True)
    for i, (lab, est, lo, hi, ok) in enumerate(rows):
        y = top + 20 + 46 * i
        s.text(20, y + 4, lab, size=12, anchor="start")
        s.line(tx(max(lo, xmin)), y, tx(min(hi, xmax)), y, width=2)
        col = "#1e7a46" if ok else "#b3261e"
        s.parts.append(f"<rect x='{tx(est) - 6}' y='{y - 6}' width='12' height='12' fill='{col}'/>")
        s.text(R + 30, y + 4, f"{est:.3g}", size=11, anchor="end")
    s.line(L, bottom, R, bottom)
    ticks = [0.5, 1, 1.5, 2, 3] if log else [xmin + k * (xmax - xmin) / 4 for k in range(5)]
    for t in ticks:
        if xmin <= t <= xmax:
            s.line(tx(t), bottom, tx(t), bottom + 5)
            s.text(tx(t), bottom + 18, f"{t:g}", size=11)
    s.text((L + R) / 2, bottom + 38, xlabel, size=12)
    return s.save(name)


def paper_figs():
    rows3, rows5 = [], []
    for c, lab in (("ecls2011", "2011"), ("ecls1998", "1998")):
        g, r = load(c)
        for wave, b, se, p in (("spring K", g["G3"]["beta_TP_per_month"], g["G3"]["se_TP"], g["G3"]["one_sided_p_TP"]),
                               ("fall K", r["G3R"]["beta_TP_per_month"], r["G3R"]["se_TP"], r["G3R"]["one_sided_p_TP"])):
            rows3.append((f"ECLS-K {lab}, {wave}", b, b - 1.96 * se, b + 1.96 * se, p < 0.01))
        for wave, o, ci in (("spring K", g["G5"]["OR_flag_adjusted"], g["G5"]["OR_CI95"]),
                            ("fall K", r["G5R"]["OR_flag_adjusted"], r["G5R"]["OR_CI95"])):
            rows5.append((f"ECLS-K {lab}, {wave}", o, ci[0], ci[1], o >= 1.5 and ci[0] > 1))
    a = fig7(color=True, name="paper_fig2_queries.svg", title="Figure 2")
    b = forest("paper_fig3_relative_age.svg", "Figure 3 - Teacher-minus-parent relative-age gradient (95% CI)", rows3,
               "SD per month of relative youth (green: one-sided p < 0.01)", 0.0, xmin=-0.01, xmax=0.03)
    c = forest("paper_fig4_flag_or.svg", "Figure 4 - Flag and later decision change: adjusted OR (95% CI)", rows5,
               "odds ratio, log scale (green: OR ≥ 1.5 and CI > 1)", 1.0, log=True, xmin=0.5, xmax=3.0)
    return [a, b, c]


def main():
    names = [fig1(), fig2(), fig3(), fig4(), fig5(), fig6(), fig7()] + paper_figs()
    print("wrote", len(names), "figures to", FIG)
    for n in names:
        print("  ", n)


if __name__ == "__main__":
    main()
