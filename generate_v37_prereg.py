#!/usr/bin/env python3
"""v3.7 Pre-Registration PDF generator. Reads only: the published v3.6 per-seed file
(seeds 100-149), the v3.7 analytic expectation, the pre-freeze closure (G0) result, the
smoke log and the logic-test output. No v3.7 quantity on a registered seed is read."""
import os, io, json, csv, re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, KeepTogether, Image as RLImage)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

_DIR = os.path.dirname(os.path.abspath(__file__))
DOI = '10.5281/zenodo.24975644'
V36_POST = '10.5281/zenodo.24964324'
V36_PRE = '10.5281/zenodo.24958008'
V35_POST = '10.5281/zenodo.24917540'
V35_PRE = '10.5281/zenodo.24857386'
V34_POST = '10.5281/zenodo.24827079'
DATE = '2026-12-09'

# ── inputs ──
P36 = {}
with open(os.path.join(_DIR, 'v36_prereg_per_seed.csv')) as f:
    for r in csv.DictReader(f):
        P36.setdefault((r['arm'], int(r['x'])), []).append(r)


def p36(arm, x, what, e):
    rs = P36[(arm, x)]
    if what == 'rho':
        return float(np.mean([float(r[f'ul2s_{e}']) / float(r['ul_full']) for r in rs]))
    if what == 'rho_sd':
        return float(np.std([float(r[f'ul2s_{e}']) / float(r['ul_full']) for r in rs], ddof=1))
    if what == 'inband_lost':
        return sum(float(r[f'lostin_w_{e}']) for r in rs) / sum(float(r[f'lost_w_{e}']) for r in rs)
    if what == 'inband_removed':
        return sum(float(r[f'remin_w_{e}']) for r in rs) / sum(float(r[f'rem_w_{e}']) for r in rs)
    if what == 'lost_sum':
        return sum(float(r[f'lost_w_{e}']) for r in rs)
    return float(np.mean([float(r[f'{what}_{e}']) for r in rs]))


AN = json.load(open(os.path.join(_DIR, 'analytic_expectations_v37.json')))
CLO = json.load(open(os.path.join(_DIR, 'v37_prefreeze_closure.json')))
SMOKE = open(os.path.join(_DIR, 'smoke_run.log')).read()
LT = re.search(r'(\d+)/(\d+) logic tests passed', open(os.path.join(_DIR, 'logic_tests_v37_output.txt')).read())

# ── styles ──
for name, path in [('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                   ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                   ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
                   ('DejaVu-BoldItalic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf')]:
    pdfmetrics.registerFont(TTFont(name, path))
registerFontFamily('DejaVu', normal='DejaVu', bold='DejaVu-Bold', italic='DejaVu-Italic', boldItalic='DejaVu-BoldItalic')
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1'); LTGREEN = HexColor('#e8f5e9')
sTitle = ParagraphStyle('T', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE, alignment=TA_CENTER, spaceAfter=4*mm)
sSub = ParagraphStyle('S', fontName=FONT, fontSize=10, leading=13, textColor=GREY, alignment=TA_CENTER, spaceAfter=6*mm)
sSubMain = ParagraphStyle('SM', parent=sSub, fontSize=11, textColor=BLUE)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE, spaceBefore=7*mm, spaceAfter=3*mm, keepWithNext=1)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE, spaceBefore=4*mm, spaceAfter=2*mm, keepWithNext=1)
sBody = ParagraphStyle('B', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=2*mm)
sBullet = ParagraphStyle('Bu', parent=sBody, leftIndent=6*mm, firstLineIndent=-3*mm, spaceAfter=1.5*mm)
sCap = ParagraphStyle('C', fontName=FONTI, fontSize=8, leading=10, textColor=GREY, spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFoot = ParagraphStyle('F', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY, alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Bx', parent=sBody, backColor=LTYELLOW, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sGreen = ParagraphStyle('G', parent=sBody, backColor=LTGREEN, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)
lp, ffit, epss = "λ<sub>pos</sub>", "f<sub>fit</sub>", "ε*"
ULf, UL2, ULp, rho, ell = "UL<sub>full</sub>", "UL<sub>2s</sub>", "UL<sub>pos</sub>", "ρ", "ℓ"
t1ho, rhoho, ffho, e1ho = "t<sub>1</sub><super>ho</super>", "ρ<super>ho</super>", "f<sub>fit</sub><super>ho</super>", "ε<sub>1</sub><super>ho</super>"


def P(t, s=sBody):
    return Paragraph(t, s)


def H(c):
    return [P(x, sTH) for x in c]


def table(h, rows, w):
    t = Table([h] + rows, colWidths=w, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return t


def pc(v, d=2):
    return f"{(v - 1) * 100:+.{d}f}%"


# ── published v3.6 numbers used below (arm M, x = 0) ──
R98, R97, R95 = (p36('M', 0, 'rho', e) for e in ('0.98', '0.97', '0.95'))
F98, F97, F95 = (p36('M', 0, 'ffit', e) for e in ('0.98', '0.97', '0.95'))
L97, L95 = p36('M', 0, 'ell', '0.97'), p36('M', 0, 'ell', '0.95')
IB97, IB95 = p36('M', 0, 'inband_lost', '0.97'), p36('M', 0, 'inband_lost', '0.95')
SD97, SD95 = p36('M', 0, 'rho_sd', '0.97'), p36('M', 0, 'rho_sd', '0.95')
N95_above = sum(1 for r in P36[('M', 0)] if float(r['ul2s_0.95']) / float(r['ul_full']) > 1.01)
KW = float(np.mean([float(r['K_w']) for r in P36[('M', 0)]]))
STEPS = (0.97, 0.965, 0.96, 0.955, 0.95)
# interpolation of the cost between the published 3% and 5% points (in the loss budget b = 1 - eps*)
lin = {e: R97 + (R95 - R97) * (0.97 - e) / 0.02 for e in STEPS}
geo = {e: 1 + (R97 - 1) * ((R95 - 1) / (R97 - 1)) ** ((0.97 - e) / 0.02) for e in STEPS}
ibl = {e: IB97 + (IB95 - IB97) * (0.97 - e) / 0.02 for e in STEPS}
A0 = AN['0']
binom_sd = float(np.sqrt(0.97 * 0.03 / KW))


def fig():
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.1), dpi=200)
    b = [1 - e for e in STEPS]
    a = ax[0]
    a.plot([0.02, 0.03, 0.05], [(R98 - 1) * 100, (R97 - 1) * 100, (R95 - 1) * 100], 's', color='#d0611a', ms=5,
           label='published v3.6 (seeds 100–149)', zorder=3)
    a.plot(b, [(lin[e] - 1) * 100 for e in STEPS], '--', color='#888888', lw=1.0, label='linear interpolation')
    a.plot(b, [(geo[e] - 1) * 100 for e in STEPS], ':', color='#1f6fb4', lw=1.3, label='geometric interpolation')
    a.plot([0.035], [0.5], marker='v', color='#2a9d5c', ms=6)
    a.annotate('C2 margin', (0.035, 0.5), textcoords='offset points', xytext=(6, 2), fontsize=6, color='#2a9d5c')
    a.plot([0.03], [1.0], marker='v', color='#2a9d5c', ms=6, mfc='none')
    a.annotate('C3 margin (held-out)', (0.03, 1.0), textcoords='offset points', xytext=(-70, 4), fontsize=6, color='#2a9d5c')
    for x in b[1:-1]:
        a.axvline(x, color='#cccccc', lw=0.6, zorder=0)
    a.set_xlabel(r'stage-1 signal loss budget $1-\varepsilon^*$', fontsize=7.5)
    a.set_ylabel(r'$(\mathrm{UL}_\mathrm{2s}/\mathrm{UL}_\mathrm{full}-1)\times100\,\%$', fontsize=7.5)
    a.set_title('(a) sensitivity cost', fontsize=8, loc='left'); a.tick_params(labelsize=6.5)
    a.legend(fontsize=5.8, frameon=False, loc='upper left')
    a = ax[1]
    a.plot([0.03, 0.05], [IB97, IB95], 's', color='#d0611a', ms=5, label='published v3.6, lost signal', zorder=3)
    a.plot(b, [ibl[e] for e in STEPS], '--', color='#888888', lw=1.0, label='linear interpolation')
    a.plot(b, [A0[str(e)]['inband_share_removed'] for e in STEPS], ':', marker='o', mfc='none', color='#1f6fb4', lw=1.1,
           ms=3.5, label='analytic, all removed signal')
    a.axhline(0.5, color='#888888', lw=0.7, ls='-')
    a.plot([0.04], [0.5], marker='^', color='#2a9d5c', ms=6)
    a.annotate('S2 (> 0.5)', (0.04, 0.5), textcoords='offset points', xytext=(-8, -11), fontsize=6, color='#2a9d5c')
    a.plot([0.05], [0.5], marker='v', color='#2a9d5c', ms=6)
    a.annotate('S3 (< 0.5)', (0.05, 0.5), textcoords='offset points', xytext=(-34, 5), fontsize=6, color='#2a9d5c')
    for x in b[1:-1]:
        a.axvline(x, color='#cccccc', lw=0.6, zorder=0)
    a.set_ylim(0.2, 1.02)
    a.set_xlabel(r'stage-1 signal loss budget $1-\varepsilon^*$', fontsize=7.5)
    a.set_ylabel('in-band share (arm M, x = 0)', fontsize=7.5)
    a.set_title('(b) location of the lost signal', fontsize=8, loc='left'); a.tick_params(labelsize=6.5)
    a.legend(fontsize=5.8, frameon=False, loc='lower left')
    fig.tight_layout()
    bb = io.BytesIO(); fig.savefig(bb, format='png'); plt.close(fig); bb.seek(0)
    return bb


OUT = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v3.7_Pre-Registration_Fine-Loss-Budget-Scan-and-'
                   f'Held-Out-Threshold-Calibration_{DATE}.pdf')
doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v3.7 Pre-Registration', author='W. S. Paik')
S = []
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v3.7 — Pre-Registration", sTitle))
S.append(P("Fine Loss-Budget Scan Between 3% and 5% and Held-Out Threshold Calibration of the Two-Stage Discriminator", sSubMain))
S.append(P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;DOI: {DOI}"
           f"&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>Predecessor: v3.6 post-registration, DOI {V36_POST}", sSub))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY)); S.append(Spacer(1, 4*mm))

# 1
S.append(P("1. Abstract", sH1))
S.append(P(
    f"v3.6 (post-registration DOI {V36_POST}, verdict SUPPORTED) measured the two-stage scheme — a position-based "
    f"pre-selection {lp} ≥ t<sub>1</sub> keeping a fraction {epss} of the signal, then the full material tag on the "
    f"survivors — at {epss} = 0.98, 0.97 and 0.95 on seeds 100–149. At a 3% stage-1 loss budget ({epss} = 0.97) the "
    f"mean change of the toy upper-limit (UL) proxy was {pc(R97, 3)} with {ffit} = {F97:.3f} of the conversion "
    f"candidates sent to the full fit; at 5% it was {pc(R95)}. The in-band share of the lost signal was "
    f"{IB97 * 100:.1f}% at 3% and {IB95 * 100:.1f}% at 5%. No budget between 3% and 5% was measured, so where the cost "
    f"starts to rise and where the share changes were left open. In v3.6, as in v3.5, the stage-1 threshold was also "
    f"set on the same signal sample on which it was evaluated."))
S.append(P(
    f"v3.7 addresses both on 50 new evaluation seeds (i = 150–199) with the v3.6 code path unchanged: (i) a fine scan "
    f"at {epss} = 0.965, 0.96 and 0.955 between the published 0.97 and 0.95, which are repeated; (ii) a <b>held-out "
    f"threshold</b>: for every evaluation seed i the stage-1 threshold is set on the signal of an independent "
    f"calibration seed j = i + 50 (j = 200–249) and applied unchanged to seed i, at {epss} = 0.97–0.95. Three gates, "
    f"four Core, six Secondary and two Diagnostic predictions are fixed below."))
S.append(P(
    f"<b>No pilot.</b> Seeds 150–249 have not been run. The only pre-freeze execution of the full v3.7 code path was a "
    f"smoke test on the unregistered seeds i = 0 (evaluation) and 1 (calibration), which printed PASS/FAIL only; its "
    f"values were not read and were not used for any prediction or margin. The predictions rest on the published v3.6 "
    f"per-seed results (seeds 100–149) and on an analytic calculation with the frozen tag formula that generates no toy "
    f"sample. Before freezing, gate G0 was run on seeds 100–149 and reproduced the {CLO['g0']['n_rows']} published v3.6 "
    f"rows exactly, computing only published quantities.", sBox))

# 2
S.append(P("2. Motivation", sH1))
rows = []
for x in (0, 200, 400):
    rows.append([P(str(x), sTD)] +
                [P(f"{p36('M', x, 'ffit', e):.3f}", sTD) for e in ('0.98', '0.97', '0.95')] +
                [P(pc(p36('M', x, 'rho', e), 3 if e != '0.95' else 2), sTD) for e in ('0.98', '0.97', '0.95')] +
                [P(f"{p36('M', x, 'inband_lost', e) * 100:.1f}%", sTD) for e in ('0.97', '0.95')])
S.append(table(H(["x", f"{ffit} 0.98", f"{ffit} 0.97", f"{ffit} 0.95", "cost 0.98", "cost 0.97", "cost 0.95",
                  "in-band lost 0.97", "in-band lost 0.95"]),
               rows, [10*mm, 17*mm, 17*mm, 17*mm, 19*mm, 19*mm, 19*mm, 26*mm, 26*mm]))
S.append(P(f"Table 1. Published v3.6 values, arm M, means over seeds 100–149 (computed from v36_prereg_per_seed.csv, "
           f"included unchanged). Cost = {UL2}/{ULf} − 1 at the stated {epss}; in-band lost = pooled in-band share of "
           f"the lost signal.", sCap))
S.append(P(
    f"Between the 3% and 5% budgets the cost rises from {pc(R97, 3)} to {pc(R95)} and the fraction of the full-tag "
    f"signal lost in stage 1, {ell}, from {L97 * 100:.3f}% to {L95 * 100:.2f}%, a factor of about {L95 / L97:.0f}. "
    f"Whether this rise is gradual or concentrated near one end decides how much room an operating point has, and "
    f"whether it coincides with the change in where the lost signal lies is the open question stated in the v3.6 "
    f"post-registration. v3.7 places three budgets in between."))
S.append(P(
    f"The second point concerns the threshold itself. In v3.5 and v3.6, t<sub>1</sub>({epss}) was set as a quantile of the "
    f"same signal sample on which the cost was measured, so ε<sub>1</sub> ≥ {epss} held by construction. A real "
    f"pre-selection fixes its threshold on one sample (simulation or a control sample) and applies it to other data. "
    f"The v3.6 post-registration (§10.1) therefore planned to separate the sample that sets the stage-1 threshold from "
    f"the sample that evaluates it; v3.7 tests this first in the toy, before the geometry changes in v4.0, so that a "
    f"difference seen in v4.0 is not confounded with the threshold procedure."))

# 3
S.append(P("3. Experimental Design", sH1))
S.append(P("3.1 Configuration", sH2))
cfg = [
    ["Evaluation seeds", "i = 150–199 (new; data seeds 100i+5, 100i+11, pile-up 100i+77, 100i+78; not used in v3.0–v3.6)"],
    ["Calibration seeds", "j = i + 50 = 200–249 (new); used only to set the held-out stage-1 threshold"],
    ["Arms, overlay", "T, M (primary), M0; x ∈ {0, 25, 50, 100, 200, 400}; v3.2 overlay unchanged"],
    ["Grid, trimming, UL proxy", "v3.4 threshold grid (96 values, max 100); 1% trimming of the conversion sample; max(3, 2√B)/S over the registered mass windows"],
    ["In-sample budgets", f"{epss} ∈ {{0.98, 0.97, 0.965, 0.96, 0.955, 0.95}}; integer rule ⌈{epss}·n⌉ as in v3.5/v3.6"],
    ["Held-out budgets", f"{epss} ∈ {{0.97, 0.965, 0.96, 0.955, 0.95}}; same rule, applied to the calibration seed"],
    ["Code path", "run_v36_prereg.py and run_v35_prereg.py imported unchanged (tag arrays, scans, stage-1 rule, lost-signal scan, band test); new code in run_v37_prereg.py"],
    ["Frozen modules", "endcap_sim.py, mtag_v24.py, mtag_v22.py (MD5-verified, unchanged since v3.0)"],
]
S.append(table(H(["Item", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in cfg], [40*mm, 130*mm]))
S.append(P("3.2 Two-Stage Scheme and Lost Signal (unchanged from v3.6)", sH2))
S.append(P(
    f"The stage-1 <b>loss budget</b> is 1 − {epss}. Stage 1 keeps {lp} ≥ t<sub>1</sub>({epss}), where t<sub>1</sub> is the "
    f"largest base-signal {lp} value such that at least ⌈{epss}·n⌉ of the n base signal vertices pass. Stage 2 applies "
    f"the full-tag scan to the stage-1 survivors of the trimmed sample. {ffit} is the fraction of base conversions with "
    f"{lp} ≥ t<sub>1</sub>, a toy proxy for the number of full vertex fits, not a CPU time. The sensitivity cost is "
    f"{rho}({epss}) = {UL2}({epss}) / {ULf}. The lost signal is K ∩ {{{lp} &lt; t<sub>1</sub>}}, with K the base signal "
    f"selected by the full-tag optimum (first minimising mass window at the selected threshold); {ell} is its weighted "
    f"fraction of K. A vertex is in-band when its true z lies within Z<sub>d</sub> ± HW<sub>d</sub> of one of the 17 "
    f"material bands of mtag_v24; the in-band share of lost signal is pooled over seeds. All definitions and their "
    f"code are those of v3.6 [I1, I2]; only the budgets are new."))
S.append(P("3.3 Held-Out Threshold (new)", sH2))
S.append(P(
    f"For evaluation seed i, arm a and overlay x, the held-out threshold {t1ho}({epss}) is the published stage-1 rule "
    f"applied to the base signal of calibration seed j = i + 50 under the same arm and overlay; seed i is not used. "
    f"{t1ho} is then applied unchanged to seed i: stage 1 keeps {lp} ≥ {t1ho}, stage 2 is the same scan, and "
    f"{rhoho}, {ffho}, {ell}<super>ho</super> and the in-band shares are computed exactly as for the in-sample threshold. "
    f"The achieved fraction {e1ho} — the weighted fraction of seed i's base signal with {lp} ≥ {t1ho} — is no longer "
    f"≥ {epss} by construction and is recorded. The in-sample threshold of v3.6 is computed on every evaluation seed "
    f"alongside, so the two procedures are compared on the same events. Calibration and evaluation seeds are "
    f"generated by the same toy, so this tests statistical independence of the threshold, not a change of conditions."))
S.append(P(
    f"<b>Scope of the held-out calibration.</b> Only the stage-1 threshold {t1ho} is fixed on the calibration seed. "
    f"The stage-2 threshold and mass window, and the threshold and mass window of the full-tag reference ({ULf} and "
    f"the selection K that defines the lost signal), are each optimised on the evaluation seed, exactly as in v3.6. "
    f"v3.7 therefore tests the transfer of the stage-1 threshold alone, not of the whole selection.", sBox))
S.append(P(
    f"The bound {UL2} ≤ {ULf} / (1 − {ell}) of v3.6 holds for any stage-1 threshold, because applying the full-tag "
    f"threshold and window to the stage-1 survivors is always a feasible point of the stage-2 scan; G1 checks it for "
    f"both the in-sample and the held-out thresholds.", sBody))
S.append(P("3.4 Gates", sH2))
gates = [
    ["G0", "Reproduction", f"On seeds 100–149, the published v3.6 rows (full tag, {lp}, in-sample two-stage and lost-signal "
     f"location at {epss} = 0.98, 0.97, 0.95): relative 1e-9 for values; the thresholds t<sub>full</sub>, t<sub>pos</sub>, "
     f"stage-1 t<sub>1</sub> and stage-2 t<sub>2s</sub> exactly identical; a NaN, a missing value or a "
     f"finite/non-finite mismatch counts as a failure. Only published quantities are computed on these seeds. If G0 fails, "
     f"the run stops before any seed 150–249 is run."],
    ["G1", "Structure", f"Seeds 150–199 (calibration 200–249): in-sample ε<sub>1</sub> ≥ {epss}; in-sample {ffit} non-increasing as "
     f"{epss} falls; window-tracking scan equal to the published scan (relative 1e-12, same threshold); 0 ≤ {ell} ≤ 1 for both "
     f"thresholds; {UL2} ≤ {ULf}/(1 − {ell}) (relative 1e-9) for both thresholds on rows with {ell} &lt; 1; every {t1ho} is a "
     f"{lp} value of the calibration seed's base signal; evaluation, calibration and published seeds are disjoint."],
    ["G2", "Ceiling", f"For every arm, x, {epss} and threshold mode: at most 5% of seeds (≤ 2 of 50) with the two-stage "
     f"optimum at λ = 100 and B &gt; 0."],
]
S.append(table(H(["ID", "Gate", "Criterion"]), [[P(a, sTDB), P(b, sTD), P(c, sTDL)] for a, b, c in gates], [12*mm, 24*mm, 134*mm]))
S.append(P("3.5 Descriptive Quantities (No Prediction)", sH2))
S.append(P(
    f"For every arm, x, {epss} and threshold mode: {ffit}, {rho}, {ell}, t<sub>1</sub>, ε<sub>1</sub> (or {e1ho}), the "
    f"in-band share of lost and of removed signal, the per-seed difference ({UL2}<super>ho</super> − {UL2})/{ULf}, and the "
    f"cost-only break-even ratio 1 − {ffit} (stage 1 saves computation when c<sub>pos</sub>/c<sub>fit</sub> &lt; 1 − {ffit} "
    f"in a model with constant per-candidate costs). No cost ratio is assumed."))

# 4
S.append(P("4. Pre-Freeze Work (Disclosed)", sH1))
S.append(P("4.1 Analytic Expectation", sH2))
S.append(P(
    "analytic_expectations_v37.py is analytic_expectations_v36.py with the v3.7 list of budgets (idealised flat signal "
    "and band-distributed conversions, frozen tag formula, numerical integration, no toy sample). It does not model the "
    "full tag, so it says nothing directly about the lost signal, and it does not model the held-out threshold, which "
    "in an idealised population equals the in-sample one."))
rows = []
for e in ('0.98', '0.97', '0.965', '0.96', '0.955', '0.95'):
    a = AN['0'][e]
    rows.append([P(e, sTD), P(f"{a['t1']:+.2f}", sTD), P(f"{a['f_fit']:.3f}", sTD), P(f"{a['inband_share_removed']:.2f}", sTD),
                 P(f"{AN['400'][e]['f_fit']:.3f}", sTD)])
S.append(table(H([epss, "t<sub>1</sub> (x = 0)", f"{ffit} (x = 0)", "in-band share of removed signal (x = 0)", f"{ffit} (x = 400)"]),
               rows, [18*mm, 26*mm, 26*mm, 60*mm, 26*mm]))
S.append(P(f"Table 2. Analytic expectation (analytic_expectations_v37.json); values at 0.98, 0.97 and 0.95 are identical to "
           f"the published v3.6 analytic file. The analytic {ffit} overstated the toy in v3.6 (0.273 against {F97:.3f} at "
           f"{epss} = 0.97), and the analytic in-band share of all removed signal is not the share of the lost signal.", sCap))
S.append(RLImage(fig(), width=170*mm, height=170*mm * 3.1 / 7.2))
S.append(P("Figure 1. Arm M, x = 0. (a) Sensitivity cost against the stage-1 loss budget: published v3.6 values "
           "(squares), linear and geometric interpolation between the published 3% and 5% points, and the C2 and C3 "
           "margins (triangles). (b) Pooled in-band share of the lost signal: published v3.6 values (squares), linear "
           "interpolation, and the analytic in-band share of all removed signal (open circles); triangles mark the S2 and S3 "
           "criteria. Grey vertical lines are the new budgets. No v3.7 value is shown; no registered seed has been run.", sCap))
S.append(P("4.2 Other Pre-Freeze Runs", sH2))
smoke_ok = 'PASS' in SMOKE
for t in [
    f"• <b>G0 (closure mode, seeds 100–149):</b> {CLO['g0']['n_rows']} rows, {CLO['g0']['n_mismatches']} mismatches, maximum "
    f"relative deviation {CLO['g0']['max_rel_deviation']:g}, including the lost-signal weights and their in-band parts. "
    f"Only published v3.6 quantities were computed; seeds 150–249 were not touched.",
    f"• <b>Smoke test (pre-freeze seeds i = 0 and 1, not registered):</b> {'PASS' if smoke_ok else 'FAIL'}. It runs the full "
    f"v3.7 code path, so the new quantities are computed internally for seed 0 with seed 1 as calibration, but only "
    f"PASS/FAIL is printed; no value is written, read or used for any prediction or margin.",
    f"• <b>Decision-logic tests:</b> {LT.group(1)}/{LT.group(2)} passed (synthetic inputs and the published v3.6 CSV), "
    f"including G0 failing on NaN or missing values and stopping the run, distinct keys for the new budgets, the integer threshold rule at 0.965, 0.96 and 0.955, equality of the "
    f"two-stage evaluation with the published scan, the bound of Section 3.3, the held-out threshold checks, ties on "
    f"every margin and the verdict map.",
    "• <b>Data at freeze:</b> seeds 150–249 have not been run; no output exists for them.",
]:
    S.append(P(t, sBullet))

# 5
S.append(P("5. Hypothesis and Predictions", sH1))
S.append(P(
    f"<b>Hypothesis.</b> In this toy the sensitivity cost of the two-stage scheme rises monotonically between the 3% and "
    f"5% stage-1 loss budgets and stays below 0.5% at 3.5%; and the 3% operating point found in v3.6 survives a "
    f"stage-1 threshold set on an independent sample, with the cost still below 1% and a mean achieved signal "
    f"retention of at least 96.5%.", sGreen))
PR = [
    ["C1", "Core", f"{rho}(0.97) &lt; {rho}(0.965) &lt; {rho}(0.96) &lt; {rho}(0.955) &lt; {rho}(0.95), in-sample", "M, x = 0"],
    ["C2", "Core", f"{rho}(0.965) &lt; 1.005, in-sample", "M, x = 0"],
    ["C3", "Core", f"{rhoho}(0.97) &lt; 1.01, held-out", "M, x = 0"],
    ["C4", "Core", f"{e1ho}(0.97) ≥ 0.965, held-out", "M, x = 0"],
    ["S1", "Secondary", "pooled in-band share of lost signal falls strictly from 0.97 to 0.965, 0.96, 0.955, 0.95 (in-sample)", "M, x = 0"],
    ["S2", "Secondary", "pooled in-band share of lost signal &gt; 0.5 at ε* = 0.96 (in-sample)", "M, x = 0"],
    ["S3", "Secondary", "pooled in-band share of lost signal &lt; 0.5 at ε* = 0.95 (the v3.6 S4 refutation replicates)", "M, x = 0"],
    ["S4", "Secondary", f"{rho}(0.95) &gt; 1.01 (in-sample; replication)", "M, x = 0"],
    ["S5", "Secondary", f"{ffho}(0.97) &lt; 0.30, held-out", "M, x = 0"],
    ["S6", "Secondary", f"|mean ({UL2}<super>ho</super> − {UL2})/{ULf}| &lt; 0.002 at ε* = 0.97", "M, x = 0"],
    ["D1", "Diagnostic", f"{rho}(0.96, x = 400) &lt; {rho}(0.96, x = 0), in-sample", "M"],
    ["D2", "Diagnostic", f"max over ε* ∈ {{0.97, …, 0.95}} of |{e1ho} − ε*| &lt; 0.005", "M, x = 0"],
]
S.append(table(H(["ID", "Tier", "Criterion (means over seeds 150–199 unless stated)", "Arm, x"]),
               [[P(a, sTDB), P(b, sTD), P(c, sTDL), P(d, sTD)] for a, b, c, d in PR], [12*mm, 22*mm, 110*mm, 26*mm]))
S.append(P(f"{rho} = {UL2}/{ULf}; superscript ho denotes the held-out threshold of Section 3.3. Pooled shares as in "
           f"Section 3.2.", sCap))
S.append(P("5.1 Rationale and Margins", sH2))
for t in [
    f"<b>C1.</b> {ell} rose by a factor of about {L95 / L97:.0f} between the published 3% and 5% points; a larger stage-1 "
    f"cut removes a superset of the signal, so more of the full-tag selection is lost at each step. The order is not "
    f"guaranteed by construction, because stage 2 re-optimises the cut and mass window at each budget, and the steps "
    f"near 3% may be small compared with the seed-to-seed spread (standard deviation {SD97 * 100:.3f}% at 0.97 in v3.6, "
    f"so about {SD97 / np.sqrt(50) * 100:.3f}% on a mean over 50 seeds). C1 needs strict order of all five means.",
    f"<b>C2.</b> Between the published points ({pc(R97, 3)} at 3%, {pc(R95)} at 5%) a linear interpolation in the loss "
    f"budget gives {pc(lin[0.965], 2)} at 3.5%, and a geometric interpolation of the excess cost (consistent with the "
    f"steep rise of {ell}) gives {pc(geo[0.965], 2)}. The margin 0.5% lies above both.",
    f"<b>C3.</b> The in-sample cost at 3% was {pc(R97, 3)}, far below 1%; the 1% margin is the v3.6 C3 margin, kept "
    f"so that C3 asks whether the v3.6 operating point survives the held-out threshold, not whether it reproduces "
    f"exactly. A held-out threshold is expected to change the achieved fraction by a few tenths of a percentage point (D2), and the "
    f"cost between 3% and 3.5% is expected to change by much less than 1%.",
    f"<b>C4, D2.</b> C4 is a one-sided lower bound: the mean achieved signal retention at the 3% budget must be at "
    f"least 96.5%, so a retention above the target (for example 98%) also passes C4; deviations in either direction "
    f"are tested by D2 (|{e1ho} − {epss}| &lt; 0.005 for every held-out budget). The calibration and evaluation seeds "
    f"come from the same toy, so their stage-1 quantiles differ by sampling fluctuation only. As an illustrative scale, "
    f"for a sample of about {KW:,.0f} signal vertices (the mean weighted full-tag signal per seed in the v3.6 CSV, used "
    f"here only as an example size, not as the number of base signal vertices) the binomial spread of the passing "
    f"fraction at 0.97 would be about {binom_sd * 100:.2f} percentage points per sample and about "
    f"{binom_sd * np.sqrt(2) * 100:.2f} for the difference of two samples, and smaller for a mean over 50 seeds. The "
    f"0.5-percentage-point margins allow in addition for a systematic shift of the quantile, for example from ties in {lp}.",
    f"<b>S1–S3.</b> Linear interpolation of the published shares gives {ibl[0.965] * 100:.0f}%, {ibl[0.96] * 100:.0f}% and "
    f"{ibl[0.955] * 100:.0f}% at 3.5%, 4% and 4.5%, so the crossing of 50% would lie between 4% and 4.5%; S2 places it "
    f"after 4%. The lost weight grows steeply with the budget (summed over seeds {p36('M', 0, 'lost_sum', '0.97'):.0f} at 3% "
    f"against {p36('M', 0, 'lost_sum', '0.95'):.0f} at 5% in v3.6), so the share at small budgets rests on few vertices "
    f"and the interpolation is uncertain. S3 replicates the v3.6 S4 refutation ({IB95 * 100:.1f}%). These are location "
    f"hypotheses and enter no verdict.",
    f"<b>S4.</b> Replication of the published cost at 5% ({pc(R95)}; all {N95_above} of 50 seeds above 1.01 in v3.6).",
    f"<b>S5.</b> The in-sample {ffit}(0.97) was {F97:.3f}; a shift of the achieved fraction by a few tenths of a "
    f"percentage point moves it far less than to the 0.30 margin of v3.6 C4, which is kept.",
    f"<b>S6.</b> The difference between the held-out and in-sample costs on the same events should be of the order of "
    f"the cost slope times the shift in the achieved fraction; with the interpolated slope near 3% this is well below "
    f"0.2% of {ULf}.",
    f"<b>D1.</b> The v3.6 trend at 5% (cost {pc(R95)} at x = 0, {pc(p36('M', 400, 'rho', '0.95'))} at x = 400) tested at 4%.",
]:
    S.append(P(t, sBody))
S.append(P("5.2 Interpretation Map", sH2))
imap = [
    ["C1–C4 ✓", "SUPPORTED", "In this toy the cost rises monotonically between 3% and 5%, a 3.5% budget still costs under "
     "0.5%, and the 3% operating point survives a stage-1 threshold set on an independent sample (cost under 1%, mean "
     "achieved signal retention of at least 96.5%)."],
    ["C2 ✗ and C3 ✗", "NOT SUPPORTED", "The cost already exceeds 0.5% at 3.5%, and the 3% point exceeds 1% once its "
     "threshold is set on an independent sample: the v3.6 operating point does not carry over to v4.0 as it stands."],
    ["otherwise", "PARTIAL", "For example: the scan is not monotonic (C1 ✗) but both cost margins hold; or the held-out "
     "threshold retains less than 96.5% of the signal on average (C4 ✗)."],
]
S.append(table(H(["Core outcome", "Verdict", "Reading"]), [[P(a, sTD), P(b, sTDB), P(c, sTDL)] for a, b, c in imap],
               [32*mm, 30*mm, 108*mm]))
S.append(P("5.3 Decision Rules", sH2))
for t in [
    "• <b>Order.</b> G0 on seeds 100–149, then one pass over seeds 150–199 with calibration seeds 200–249; G1 and G2 are "
    "evaluated before any prediction.",
    "• <b>Gate failures.</b> G0 fails (in the registered run or in --closure mode): the details are written to "
    "v37_g0_failure.json and the runner exits with code 2 "
    "before any evaluation or calibration seed is run; verdict NOT EVALUATED (code failure). G1 fails: every "
    "prediction NOT EVALUATED, run reported as a code failure. G2 fails: every "
    "prediction NOT EVALUABLE, verdict INDETERMINATE (ceiling); all values are still reported.",
    "• <b>Thresholds.</b> Means are rounded to 10 decimals; a value equal to a margin counts as REFUTED, except C4, whose "
    "criterion is ≥ 0.965. C1 and S1 need strict order of all five values.",
    "• <b>Non-finite values</b> give NOT EVALUABLE. A pooled share with no lost signal at all is NOT EVALUABLE.",
    "• <b>Overall verdict.</b> NOT EVALUATED if G0 or G1 fails; INDETERMINATE if G2 fails or any of C1–C4 is not evaluable; "
    "SUPPORTED if C1–C4 are all confirmed; NOT SUPPORTED if C2 and C3 are both refuted; PARTIAL otherwise.",
    "• <b>Reporting.</b> All budgets, threshold modes, arms and x are reported, including values no prediction uses.",
]:
    S.append(P(t, sBullet))

# 6
S.append(P("6. Interpretive Limits", sH1))
for t in [
    f"• {ffit} is a toy proxy for the number of full fits; it is not a CPU time, a trigger rate or a memory cost.",
    "• The UL proxy is not an analysis sensitivity; the overlay is the uncalibrated v3.2 overlay without fake vertices, "
    "and x is a toy label.",
    "• The held-out threshold comes from an independent sample of the same toy. It tests the statistical part of a "
    "threshold transfer only; a real transfer from simulation to data adds mismodelling, which this toy cannot test.",
    "• In-band is defined by the true vertex position and the toy band geometry; a real detector's material map differs.",
    "• Nothing here is calibrated to LHCb or any other detector.",
]:
    S.append(P(t, sBullet))

# 7
S.append(P("7. Archived Code and Outputs", sH1))
S.append(P(
    "run_v37_prereg.py (registered runner: --closure, --smoke, full run), logic_tests_v37.py and output, "
    "analytic_expectations_v37.py with its JSON and output, v37_prefreeze_closure.json, closure_run.log, smoke_run.log, "
    "generate_v37_prereg.py; unchanged and MD5-verified: run_v36_prereg.py, v36_prereg_per_seed.csv, "
    "analytic_expectations_v36.py/.json, run_v35_prereg.py, v35_prereg_per_seed.csv, analytic_expectations_v35.py/.json, "
    "run_v34_prereg.py, run_v33_prereg.py, fitterm_v33.py, run_v32_prereg.py, pileup_v32.py, v34_prereg_per_seed.csv, "
    "v32_prereg_per_seed.csv, and frozen/ (endcap_sim.py, mtag_v24.py, mtag_v22.py). The registered run writes "
    "v37_prereg_results.json, v37_prereg_per_seed.csv and v37_prereg_prediction_scorecard.csv."))

# 8
S.append(P("8. Future Directions", sH1))
S.append(P("Carried forward from the v3.6 post-registration (§10) and placed after v3.7. Plan only: the criteria, margins "
           "and validation procedures of later studies will be fixed in their own pre-registrations.", sBox))
S.append(P("8.1 Planned v4.0 Study Using the Run 3 LHCb VELO Upgrade I", sH2))
for t in [
    "• <b>Detector baseline and sources.</b> A simplified geometry based on the Run 3 LHCb VELO Upgrade I (hybrid pixel "
    "modules and the RF foil, in the configuration operated after the foil replacement that followed the 2023 vacuum "
    "incident), taken from the Upgrade I detector paper [V1] and cross-checked against the VELO operation paper [V2] "
    "(Section 3.2 and Fig. 6, including the tomography of the replaced RF foil). The Run 1–2 strip-VELO material map [V3] "
    "is cited for its method only. Every dimension and modelling assumption will be listed with its source.",
    "• <b>First test: the effect of the geometry.</b> The one-dimensional z bands are replaced by a simplified "
    "three-dimensional material model with pixel modules and RF foil; on the same samples the full tag alone is compared "
    "with the position-based stage 1 followed by the full tag. Lost signal is counted per material component (modules, "
    "RF foil, other), with true and reconstructed vertex distributions shown separately. All selection scores use "
    "reconstructable quantities only.",
    "• <b>What carries over.</b> The v3.6 operating points (ε* = 0.97 primary, 0.98 conservative, 0.95 the known costly "
    "reference) and, from v3.7, the location of the cost rise between 3% and 5% and the held-out threshold procedure. If "
    "v3.7 confirms that a held-out threshold preserves the 3% point, v4.0 uses held-out thresholds throughout; otherwise "
    "the v4.0 pre-registration states how the threshold is set. The full tag alone is the reference in every comparison.",
    "• <b>Performance and cost reported together.</b> Signal efficiency, photon-conversion background pass rate, fraction "
    "of candidates sent to the full fit, and the change in the toy UL proxy; reconstruction time for the stage-1 score "
    "where run times can be compared, call counts otherwise; sensitivity to the assumed material budget and vertex "
    "resolution.",
    "• <b>Upgrade II and dimuons later.</b> The public Upgrade II material scenarios and timing targets [E12, E13] enter "
    "only as an exploratory test after the Run 3 baseline; the VELO Upgrade II TDR is expected in the first quarter of "
    "2027 [E14]. The dimuon control channel (m ≥ 2m<sub>μ</sub>, strongly reduced conversion background) follows the "
    "electron baseline.",
]:
    S.append(P(t, sBullet))
S.append(P("8.2 Material and Timing Programme (v4.x–v5.0)", sH2))
for t in [
    "• <b>Material axis.</b> For thin material the conversion probability is approximately proportional to the "
    "X/X<sub>0</sub> traversed. The v3.6/v3.7 quantities are followed as X/X<sub>0</sub> is varied at fixed geometry and "
    "incidence angle. Published values set the range: the Run 3 VELO [V1, V2]; LHCb Upgrade II scenarios of 0.8% and "
    "1.6% X<sub>0</sub> per module [E12]; and, for FCC-ee, a factor of about 3.3 between the first barrel layer of the IDEA "
    "concept [F7] (about 0.25% X<sub>0</sub>) and a proposed curved-MAPS layer (about 0.075% X<sub>0</sub>) [F3, F4], with "
    "the full vertex detector (about 2%) and the beam pipe (about 0.7%) kept separate.",
    "• <b>Timing axis, hadron collider.</b> At LHCb Upgrade II, 50 ps per hit and about 20 ps per track are design goals "
    "[E12, E13, E14]. In the toy the pile-up reduction they would bring is approximated by an exploratory scan of an "
    "effective overlay strength x; converting ps to x needs a separate calibration.",
    "• <b>Timing axis, FCC-ee.</b> In the cited Z-pole scenario with 20 ns bunch spacing an integration time of about "
    "1 μs or less is proposed [F4]; timing there enters as time-of-flight. A v5.0 study would test whether the "
    "reconstructed time residual of ALP → e<super>+</super>e<super>−</super> candidates helps against conversions, "
    "following a heavy-neutral-lepton simulation study that assumed 30 ps track TOF [F5].",
    "• <b>Context.</b> The European Strategy update adopted by the CERN Council on 22 May 2026 names FCC-ee as the preferred "
    "next flagship collider, with a project decision targeted for 2028 [F6]; the FCC Feasibility Study Report describes "
    "the physics, detector concepts and accelerator [F1, F2]. These values set what to scan, not a calibration of the toy.",
]:
    S.append(P(t, sBullet))
S.append(P("8.3 Event-Generation Upgrade: MadGraph + Pythia (v4.x, after v4.0)", sH2))
for t in [
    "• In the first comparison only the signal generator changes; the Run 3 VELO geometry of v4.0, the detector response "
    "and the photon-conversion background are held fixed. tt̄ + ALP events are generated with MadGraph5_aMC@NLO [G1] and "
    "a public ALP UFO model [G2] and showered with Pythia 8 [G3]; the material tag, two-stage selection, UL proxy, gates "
    "and pre-registration rules are unchanged. The ALP mass, proper lifetime cτ, production channel and "
    "e<super>+</super>e<super>−</super> decay settings are fixed in that study's own pre-registration.",
    "• Conversion background from generated events (propagated through the v4.0 material model), Delphes [G4] for "
    "resolutions and efficiencies only, and Geant4 [G5] on a simplified VELO-like geometry follow as separate later "
    "comparisons. Generator versions, model, cards and seeds are archived and MD5-verified; showered samples are far more "
    "expensive than the toy, and any reduction in sample size is fixed before the registered run.",
]:
    S.append(P(t, sBullet))
S.append(P("8.4 Other Directions", sH2))
for t in [
    f"• <b>Cost model.</b> A figure of merit combining a stated cost ratio c<sub>pos</sub>/c<sub>fit</sub> with the UL proxy. "
    f"In a simple model with constant per-candidate costs the cost-only break-even at {epss} = 0.97 was c<sub>pos</sub>/"
    f"c<sub>fit</sub> ≈ {1 - F97:.2f} in v3.6; v3.7 adds the held-out value.",
    "• <b>Stage-1 criterion that spares out-of-band signal.</b> If v3.7 locates where the in-band share of the lost signal "
    "drops below one half, a measured-quantity stage-1 criterion that spares out-of-band signal can be designed and "
    "pre-registered separately; whether the out-of-band loss causes the cost needs such an intervention, not the scan alone.",
    f"• The directions carried in the v3.6 and v3.5 post-registrations (DOI {V36_POST}, {V35_POST}) stand.",
]:
    S.append(P(t, sBullet))

# 9
S.append(P("9. DOI Chain", sH1))
chain = [("<b>v3.7 prereg</b>", DOI, "Fine Loss-Budget Scan Between 3% and 5% and Held-Out Threshold Calibration (this document)"),
         ("v3.6 post-reg", V36_POST, "Loss-Budget Scan and Location of the Removed Signal — results (SUPPORTED)"),
         ("v3.6 prereg", V36_PRE, "Loss-Budget Scan of the Two-Stage Discriminator and Location of the Removed Signal"),
         ("v3.5 post-reg", V35_POST, "Combined and Two-Stage Discriminators — results (NOT SUPPORTED)"),
         ("v3.5 prereg", V35_PRE, "Combined and Two-Stage Discriminators with the Measured Fit Term")]
S.append(table(H(["Version", "DOI", "Description"]), [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                                                       for a, b, c in chain], [28*mm, 50*mm, 92*mm]))
S.append(P("Earlier versions are listed in the DOI chains of the v3.1 and v3.4 records.", sCap))

# 10
REFS = ["[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
        "[E3] A. L. Read, J. Phys. G 28 (2002) 2693.",
        "[E5] NumPy, numpy.org. [E6] ReportLab, reportlab.com. [E7] SciPy, scipy.org.",
        "[E12] LHCb Collaboration, LHCb Upgrade II Scoping Document, CERN-LHCC-2024-010, LHCB-TDR-026 (2025), "
        "https://doi.org/10.17181/CERN.2RXP.HDK0.",
        "[E13] LHCb Collaboration, Technology developments for LHCb Upgrade II, LHCb-PUB-2025-002, arXiv:2504.03088 (2025), "
        "https://arxiv.org/abs/2504.03088.",
        "[E14] N. Harnew for the LHCb Collaboration, LHCb Upgrade II: status and physics prospects, LHCb-PROC-2026-002, "
        "arXiv:2611.35278 (2026), https://arxiv.org/abs/2611.35278.",
        "[V1] LHCb Collaboration, The LHCb Upgrade I, JINST 19 (2024) P05065, arXiv:2305.10515, https://arxiv.org/abs/2305.10515.",
        "[V2] D. Friday, on behalf of LHCb, The LHCb VELO detector: Design, operation and first results, "
        "Nucl. Instrum. Meth. A 1070 (2025) 170028, https://doi.org/10.1016/j.nima.2024.170028.",
        "[V3] M. Alexander et al., Mapping the material in the LHCb vertex locator using secondary hadronic interactions, "
        "JINST 13 (2018) P06008, arXiv:1803.07466, https://arxiv.org/abs/1803.07466 (Run 1–2 strip VELO; cited for the method).",
        "[F1] FCC Collaboration, Future Circular Collider Feasibility Study Report, Volume 1: Physics, Experiments, Detectors, "
        "arXiv:2505.00272 (2025), https://arxiv.org/abs/2505.00272.",
        "[F2] FCC Collaboration, Future Circular Collider Feasibility Study Report, Volume 2: Accelerators, Technical "
        "Infrastructure and Safety, arXiv:2505.00274 (2025), https://arxiv.org/abs/2505.00274.",
        "[F3] A. Ilg, F. Palla, Design, performance and future prospects of vertex detectors at the FCC-ee, arXiv:2506.02675 "
        "(2025), https://arxiv.org/abs/2506.02675.",
        "[F4] A. Ilg, A. Macchiolo, F. Palla, The vertexing challenge at FCC-ee, arXiv:2502.04071 (2025), "
        "https://arxiv.org/abs/2502.04071.",
        "[F5] R. Aleksan, E. Perez, G. Polesello, N. Valle, Timing-based mass measurement of exotic long-lived particles at "
        "the FCC-ee, arXiv:2406.05102 (2024), https://arxiv.org/abs/2406.05102.",
        "[F6] CERN Council, Resolution on the 2026 update of the European Strategy for Particle Physics (22 May 2026), "
        "https://council.web.cern.ch/sites/default/files/c-e-3997-Council%20Resolution%20on%20the%202026%20update%20of%20the%20European%20Strategy%20for%20Particle%20Physics.pdf; "
        "European Strategy Group, CERN-ESU-2025-002 (Dec. 2025), https://cds.cern.ch/record/2950671.",
        "[F7] The IDEA detector concept for FCC-ee, arXiv:2502.21223 (2025), https://arxiv.org/abs/2502.21223; CLD – a "
        "detector concept for the FCC-ee, arXiv:1911.12230 (2019), https://arxiv.org/abs/1911.12230.",
        "[G1] J. Alwall et al., The automated computation of tree-level and next-to-leading order differential cross "
        "sections, and their matching to parton shower simulations, JHEP 07 (2014) 079, arXiv:1405.0301.",
        "[G2] I. Brivio et al., ALPs effective field theory and collider signatures, Eur. Phys. J. C 77 (2017) 572, "
        "arXiv:1701.05379.",
        "[G3] C. Bierlich et al., A comprehensive guide to the physics and usage of PYTHIA 8.3, SciPost Phys. Codebases 8 "
        "(2022), arXiv:2203.11601.",
        "[G4] J. de Favereau et al., DELPHES 3: a modular framework for fast simulation of a generic collider experiment, "
        "JHEP 02 (2014) 057, arXiv:1307.6346.",
        "[G5] S. Agostinelli et al., GEANT4 – a simulation toolkit, Nucl. Instrum. Meth. A 506 (2003) 250.",
        f"[I1] W. S. Paik, v3.6 post-registration, DOI: {V36_POST}.",
        f"[I2] W. S. Paik, v3.6 pre-registration, DOI: {V36_PRE}.",
        f"[I3] W. S. Paik, v3.5 post-registration, DOI: {V35_POST}."]
S.append(KeepTogether([P("10. References", sH1), P(REFS[0])]))
for r in REFS[1:]:
    S.append(P(r))
S.append(Spacer(1, 5*mm)); S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Pre-registration DOI {DOI}.", sFoot))
doc.build(S)
print(OUT)
