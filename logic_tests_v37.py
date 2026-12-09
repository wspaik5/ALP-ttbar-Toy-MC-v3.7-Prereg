#!/usr/bin/env python3
"""v3.7 decision-logic tests (synthetic inputs and the published v3.6 CSV only; no toy
sample is generated and no registered seed is touched)."""
import csv, os, copy
import numpy as np
import run_v37_prereg as R

PASS = []


def check(name, cond):
    PASS.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


ek = R.ek
rng = np.random.default_rng(11)


def synth(n, shift):
    return dict(z=rng.uniform(200, 2500, n), m=rng.uniform(0, 3.5 * R.R35.v32.M_ALP, n),
                w=np.ones(n), base=rng.uniform(0, 1, n) < 0.9), rng.normal(shift, 12, n)


# ── key format: the new budgets get distinct keys ──
check("keys of the six in-sample budgets are distinct", len({ek(e) for e in R.EPS_IN}) == 6)
check("0.965 and 0.955 do not collide with 0.97/0.96/0.95", ek(0.965) == '0.965' and ek(0.955) == '0.955')
check("held-out budgets are a subset of the in-sample budgets", set(R.EPS_HO) <= set(R.EPS_IN))

# ── stage-1 threshold rule at the new budgets (published integer rule) ──
for e in (0.965, 0.96, 0.955):
    n = 1000
    lp = rng.normal(0, 1, n)
    t1, e1 = R.R35.stage1_threshold(lp, np.ones(n), np.ones(n, bool), e)
    need = -((-int(round(e * 1000)) * n) // 1000)
    check(f"threshold rule at eps* = {e}: ceil(eps*n) pass and eps1 >= eps*",
          (lp >= t1).sum() == need and e1 >= e)

# ── two_stage(): in-sample threshold reproduces the published arithmetic; achieved eps ──
for trial in range(3):
    sig, ls = synth(800, 15.0)
    conv, lc = synth(900, 0.0)
    lps, lpc = rng.normal(0, 2, 800), rng.normal(-1, 2, 900)
    full = R.R36.scan1w(sig, conv, ls, lc)
    inb = R.R36.in_band(sig['z'])
    t1, e1 = R.R35.stage1_threshold(lps, sig['w'], sig['base'], 0.96)
    d = R.two_stage(sig, conv, np.array([], int), ls, lc, lps, lpc, t1, full['sel'], inb)
    s2 = R.R35.scan1(R.R35.trimmed(sig, np.array([], int), lps >= t1),
                     R.R35.trimmed(conv, np.array([], int), lpc >= t1), ls, lc)
    check(f"two_stage UL equals the published two-stage scan (trial {trial})", d['ul2s'] == s2['limit'] and d['t2s'] == s2['t'])
    check(f"two_stage achieved eps equals eps1 for an in-sample threshold (trial {trial})", abs(d['epsa'] - e1) < 1e-12)
    check(f"bound UL_2s <= UL_full/(1-ell) (trial {trial})", d['ul2s'] <= full['limit'] / (1 - d['ell']) * (1 + 1e-12))
    check(f"lost signal is a subset of removed signal (trial {trial})", d['lost_w'] <= d['rem_w'] and d['lostin_w'] <= d['lost_w'])

# ── held-out threshold: a calibration threshold applied to another sample ──
lp_cal, lp_ev = rng.normal(0, 1, 5000), rng.normal(0.3, 1, 5000)
t1h, _ = R.R35.stage1_threshold(lp_cal, np.ones(5000), np.ones(5000, bool), 0.97)
check("held-out threshold is a value of the calibration sample", t1h in set(lp_cal.tolist()))
check("held-out achieved eps can differ from the target (shifted evaluation sample)",
      (lp_ev >= t1h).mean() > 0.97)


# ── G0 on the published v3.6 rows ──
def per_seed_from_csv():
    ps = {}
    with open(os.path.join(R._DIR, 'v36_prereg_per_seed.csv')) as f:
        for r in csv.DictReader(f):
            row = dict(arm=r['arm'], x=int(r['x']))
            for k, kq in R.G0_PAIRS:
                row[k] = float(r[kq])
            for k, kq in R.G0_T:
                row[k] = R._tval(r[kq])
            for k, kq in R.G0_T1:
                row[k] = float(r[kq])
            ps.setdefault(int(r['seed_i']), []).append(row)
    return [dict(seed_i=i, rows=rows) for i, rows in sorted(ps.items())]
ps = per_seed_from_csv()
ok, d = R.g0_check(ps)
check("G0 passes on the published v3.6 rows themselves (900 rows)", ok and d['n_rows'] == 900)
check("G0 covers the lost-signal location keys", ('lostin_w_0.950', 'lostin_w_0.95') in R.G0_PAIRS)
bad = copy.deepcopy(ps); bad[3]['rows'][5]['ul2s_0.970'] *= 1 + 1e-8
check("G0 fails on a 1e-8 relative change of one value", not R.g0_check(bad)[0])
bad = copy.deepcopy(ps); bad[2]['rows'][1]['lostin_w_0.950'] += 1.0
check("G0 fails on a changed in-band lost weight", not R.g0_check(bad)[0])
bad = copy.deepcopy(ps); bad[0]['rows'][0]['t2s_0.980'] = 99.0
check("G0 fails on a changed threshold", not R.g0_check(bad)[0])
check("G0 fails with a missing seed", not R.g0_check(ps[:-1])[0])
bad = copy.deepcopy(ps); bad[1]['rows'][3]['t1_0.970'] += 5e-10
check("G0 fails when a stage-1 threshold t1 changes by 5e-10 (exact comparison)", not R.g0_check(bad)[0])
bad = copy.deepcopy(ps); bad[1]['rows'][3]['t1_0.980'] = np.nextafter(bad[1]['rows'][3]['t1_0.980'], np.inf)
check("G0 fails when t1 moves by one floating-point step", not R.g0_check(bad)[0])
bad = copy.deepcopy(ps); bad[0]['rows'][0]['t1_0.950'] = float('nan')
check("G0 fails when t1 is NaN", not R.g0_check(bad)[0])
check("t1 is compared exactly, not with the relative tolerance",
      all(k.startswith('t1_') for k, _ in R.G0_T1) and not any(k.startswith('t1_') for k, _ in R.G0_PAIRS))
bad = copy.deepcopy(ps); bad[4]['rows'][2]['ul_full'] = float('nan')
check("G0 fails when a computed UL is NaN", not R.g0_check(bad)[0])
bad = copy.deepcopy(ps); bad[4]['rows'][2]['ul2s_0.950'] = float('inf')
check("G0 fails on a finite/infinite mismatch", not R.g0_check(bad)[0])

import tempfile, shutil, sys as _sys
_tmp = tempfile.mkdtemp()
_saved_dir = R._DIR
with open(os.path.join(_saved_dir, 'v36_prereg_per_seed.csv')) as f:
    _lines = list(csv.reader(f))
_hdr = _lines[0]; _j = _hdr.index('ul_full')
_lines[5][_j] = 'nan'
with open(os.path.join(_tmp, 'v36_prereg_per_seed.csv'), 'w', newline='') as f:
    csv.writer(f).writerows(_lines)
R._DIR = _tmp
check("G0 fails when a finite UL in the reference CSV is replaced by NaN", not R.g0_check(ps)[0])
_lines[5][_j] = ''
with open(os.path.join(_tmp, 'v36_prereg_per_seed.csv'), 'w', newline='') as f:
    csv.writer(f).writerows(_lines)
check("G0 fails when a reference value is missing", not R.g0_check(ps)[0])

# registered run stops on a G0 failure and never runs seeds 150-249
shutil.copy(os.path.join(_saved_dir, 'v36_prereg_per_seed.csv'), os.path.join(_tmp, 'v36_prereg_per_seed.csv'))
CALLS = []
class _FakePool:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def map(self, f, seeds):
        CALLS.append((f.__name__, list(seeds)))
        return [dict(seed_i=i, rows=[]) for i in seeds]        # empty rows -> G0 fails
_saved_pool, _saved_argv = R._pool, _sys.argv
R._pool, _sys.argv = (lambda: _FakePool()), ['run_v37_prereg.py']
try:
    R.main(); code = 0
except SystemExit as e:
    code = e.code
R._pool, _sys.argv = _saved_pool, _saved_argv
check("registered run exits with a failure code (2) when G0 fails", code == 2)
check("registered run never maps seeds 150-249 after a G0 failure",
      [c[0] for c in CALLS] == ['_closure'] and CALLS[0][1] == R.CLOSURE_SEEDS)
fj = os.path.join(_tmp, 'v37_g0_failure.json')
_fd = __import__('json').load(open(fj)) if os.path.exists(fj) else {}
check("G0 failure details are written (gate, row count, verdict)",
      _fd.get('g0_passed') is False and _fd['g0']['n_rows'] == 0 and _fd['overall_verdict'].startswith('NOT EVALUATED'))
check("no registered output is written after a G0 failure",
      not any(os.path.exists(os.path.join(_tmp, f)) for f in
              ('v37_prereg_results.json', 'v37_prereg_per_seed.csv', 'v37_prereg_prediction_scorecard.csv')))
# --closure also exits with code 2 and writes the failure JSON
for f in ('v37_g0_failure.json',):
    if os.path.exists(os.path.join(_tmp, f)):
        os.remove(os.path.join(_tmp, f))
CALLS.clear()
R._pool, _sys.argv = (lambda: _FakePool()), ['run_v37_prereg.py', '--closure']
try:
    R.main(); code = 0
except SystemExit as e:
    code = e.code
R._pool, _sys.argv = _saved_pool, _saved_argv
check("--closure exits with code 2 when G0 fails", code == 2)
_fd = __import__('json').load(open(fj)) if os.path.exists(fj) else {}
check("--closure writes the G0 failure JSON", _fd.get('g0_passed') is False and _fd.get('mode') == 'closure')
check("--closure maps only seeds 100-149", [c[0] for c in CALLS] == ['_closure'] and CALLS[0][1] == R.CLOSURE_SEEDS)
R._DIR = _saved_dir
shutil.rmtree(_tmp)


# ── G1 / G2 ──
def g1_rows(seeds=None, cal=None, **over):
    r = dict(arm='M', x=0, ul_full=1.0, scanw_dev=0.0, scanw_same_t=True)
    ff = dict(zip(R.EPS_IN, (0.4, 0.15, 0.1, 0.07, 0.05, 0.03)))
    for e in R.EPS_IN:
        r.update({f'eps1_{ek(e)}': e + 1e-5, f'ffit_{ek(e)}': ff[e], f'ell_{ek(e)}': 0.01, f'ul2s_{ek(e)}': 1.005})
    for e in R.EPS_HO:
        r.update({f'ellho_{ek(e)}': 0.01, f'ul2sho_{ek(e)}': 1.005, f't1ho_in_cal_{ek(e)}': True})
    r.update(over)
    seeds = R.SEEDS if seeds is None else seeds
    cal = [i + R.CAL_OFFSET for i in seeds] if cal is None else cal
    return [dict(seed_i=i, cal_seed_j=j, rows=[dict(r)]) for i, j in zip(seeds, cal)]
check("G1 passes on a consistent input", R.g1_check(g1_rows())[0])
check("G1 fails when eps1 < eps*", not R.g1_check(g1_rows(**{'eps1_0.965': 0.9649}))[0])
check("G1 fails when f_fit is not ordered", not R.g1_check(g1_rows(**{'ffit_0.960': 0.2}))[0])
check("G1 fails when the in-sample bound is violated", not R.g1_check(g1_rows(**{'ul2s_0.955': 1.02}))[0])
check("G1 fails when the held-out bound is violated", not R.g1_check(g1_rows(**{'ul2sho_0.970': 1.02}))[0])
check("G1 fails when scan1w deviates", not R.g1_check(g1_rows(scanw_dev=1e-9))[0])
check("G1 fails when a held-out ell is outside [0, 1]", not R.g1_check(g1_rows(**{'ellho_0.950': 1.01}))[0])
check("G1 fails when a held-out threshold is not from the calibration sample",
      not R.g1_check(g1_rows(**{'t1ho_in_cal_0.960': False}))[0])
check("G1 fails when calibration seeds overlap evaluation seeds",
      not R.g1_check(g1_rows(cal=list(R.SEEDS)))[0])
check("G1 fails when calibration seeds overlap published seeds",
      not R.g1_check(g1_rows(cal=[i - 50 for i in R.SEEDS]))[0])
check("G1 accepts eps1 exactly equal to eps*", R.g1_check(g1_rows(**{'eps1_0.980': 0.98}))[0])
check("G1 fails when a held-out UL is NaN (bound not finite)", not R.g1_check(g1_rows(**{'ul2sho_0.960': float('nan')}))[0])
check("G1 fails when scan1w deviation is NaN", not R.g1_check(g1_rows(scanw_dev=float('nan')))[0])


def g2_rows(nbad, key):
    out = []
    for i in range(50):
        r = dict(arm='M', x=0)
        for e in R.EPS_IN:
            r.update({f't2s_{ek(e)}': 20.0, f'B2s_{ek(e)}': 1.0})
        for e in R.EPS_HO:
            r.update({f't2sho_{ek(e)}': 20.0, f'B2sho_{ek(e)}': 1.0})
        if i < nbad:
            r[key] = 100.0
        out.append(dict(seed_i=i, rows=[r]))
    return out
saved = R.ARMS, R.X_GRID
R.ARMS, R.X_GRID = ('M',), [0]
check("G2 passes with 2/50 at the ceiling", R.g2_check(g2_rows(2, 't2s_0.960'))[0])
check("G2 fails with 3/50 at the ceiling (in-sample)", not R.g2_check(g2_rows(3, 't2s_0.960'))[0])
check("G2 fails with 3/50 at the ceiling (held-out)", not R.g2_check(g2_rows(3, 't2sho_0.955'))[0])
R.ARMS, R.X_GRID = saved


# ── Predictions and verdict ──
def agg_ok(over=None):
    m0 = {'rho_0.970': 1.0002, 'rho_0.965': 1.001, 'rho_0.960': 1.003, 'rho_0.955': 1.007, 'rho_0.950': 1.013,
          'inband_lost_0.970': 0.75, 'inband_lost_0.965': 0.68, 'inband_lost_0.960': 0.58,
          'inband_lost_0.955': 0.48, 'inband_lost_0.950': 0.40,
          'rhoho_0.970': 1.0003, 'ffitho_0.970': 0.11, 'drho_ho_0.970': 0.0001}
    for e in R.EPS_HO:
        m0[f'eps1ho_{ek(e)}'] = e + 0.0005
    a = {('M', 0): m0, ('M', 400): {'rho_0.960': 1.002}}
    for (arm, x, k), v in (over or {}).items():
        a.setdefault((arm, x), {})[k] = v
    return {f'arm={arm},x={x}': v for (arm, x), v in a.items()}

def status(agg, gates_ok=True, g2_ok=True):
    p = R.evaluate_predictions(agg, gates_ok, g2_ok)
    return {q['id']: q['status'] for q in p}, p
G = dict(g0_passed=True, g1_passed=True, g2_passed=True)
st, p = status(agg_ok())
check("all predictions confirmed on a passing input", all(v == 'CONFIRMED' for v in st.values()))
check("verdict SUPPORTED when C1-C4 confirmed", R.overall_verdict(G, p) == 'SUPPORTED')
for key, val, pid in ((('M', 0, 'rho_0.965'), 1.005, 'C2'), (('M', 0, 'rhoho_0.970'), 1.01, 'C3'),
                      (('M', 0, 'inband_lost_0.960'), 0.5, 'S2'), (('M', 0, 'inband_lost_0.950'), 0.5, 'S3'),
                      (('M', 0, 'rho_0.950'), 1.01, 'S4'), (('M', 0, 'ffitho_0.970'), 0.3, 'S5'),
                      (('M', 0, 'drho_ho_0.970'), 0.002, 'S6'), (('M', 0, 'drho_ho_0.970'), -0.002, 'S6'),
                      (('M', 400, 'rho_0.960'), 1.003, 'D1')):
    st, _ = status(agg_ok({key: val}))
    check(f"tie on the {pid} margin ({val}) is REFUTED", st[pid] == 'REFUTED')
st, _ = status(agg_ok({('M', 0, 'eps1ho_0.970'): 0.965}))
check("C4 at exactly 0.965 is CONFIRMED (criterion >=)", st['C4'] == 'CONFIRMED')
st, _ = status(agg_ok({('M', 0, 'eps1ho_0.970'): 0.9649999}))
check("C4 below 0.965 is REFUTED", st['C4'] == 'REFUTED')
st, _ = status(agg_ok({('M', 0, 'rho_0.960'): 1.001}))
check("C1 refuted on a tie inside the scan", st['C1'] == 'REFUTED')
st, _ = status(agg_ok({('M', 0, 'rho_0.955'): 1.002}))
check("C1 refuted on a reversal inside the scan", st['C1'] == 'REFUTED')
st, _ = status(agg_ok({('M', 0, 'inband_lost_0.955'): 0.58}))
check("S1 refuted on a tie inside the scan", st['S1'] == 'REFUTED')
st, _ = status(agg_ok({('M', 0, 'eps1ho_0.955'): 0.9605}))
check("D2 refuted when one held-out budget misses by 0.0055", st['D2'] == 'REFUTED')
st, p = status(agg_ok({('M', 0, 'rho_0.965'): 1.006}))
check("C2 refuted alone -> PARTIAL", R.overall_verdict(G, p) == 'PARTIAL')
st, p = status(agg_ok({('M', 0, 'eps1ho_0.970'): 0.96}))
check("C4 refuted alone -> PARTIAL", R.overall_verdict(G, p) == 'PARTIAL')
st, p = status(agg_ok({('M', 0, 'rho_0.965'): 1.006, ('M', 0, 'rhoho_0.970'): 1.02}))
check("C2 and C3 refuted -> NOT SUPPORTED", R.overall_verdict(G, p) == 'NOT SUPPORTED')
st, p = status(agg_ok({('M', 0, 'inband_lost_0.960'): 0.45}))
check("S2 refuted does not change a SUPPORTED verdict", st['S2'] == 'REFUTED' and R.overall_verdict(G, p) == 'SUPPORTED')
st, p = status(agg_ok({('M', 0, 'rhoho_0.970'): float('nan')}))
check("non-finite Core input -> INDETERMINATE", st['C3'] == 'NOT EVALUABLE' and R.overall_verdict(G, p) == 'INDETERMINATE')
st, p = status(agg_ok({('M', 0, 'inband_lost_0.955'): float('nan')}))
check("undefined pooled share -> S1 NOT EVALUABLE, verdict unchanged",
      st['S1'] == 'NOT EVALUABLE' and R.overall_verdict(G, p) == 'SUPPORTED')
st, p = status(agg_ok(), gates_ok=False)
check("gate failure -> NOT EVALUATED", all(v == 'NOT EVALUATED' for v in st.values())
      and R.overall_verdict(dict(G, g1_passed=False), p).startswith('NOT EVALUATED'))
st, p = status(agg_ok(), g2_ok=False)
check("ceiling failure -> INDETERMINATE", all(v == 'NOT EVALUABLE' for v in st.values())
      and R.overall_verdict(dict(G, g2_passed=False), p).startswith('INDETERMINATE'))
check("means are rounded to 10 decimals before comparison",
      status(agg_ok({('M', 0, 'rho_0.965'): 1.005 - 1e-12}))[0]['C2'] == 'REFUTED')

print(f"\n{sum(PASS)}/{len(PASS)} logic tests passed")
