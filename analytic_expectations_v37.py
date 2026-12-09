#!/usr/bin/env python3
"""v3.7 analytic expectations: stage-1 threshold, cost proxy f_fit and the in-band share of
the signal that stage 1 removes, for eps* = 0.98, 0.97, 0.965, 0.96, 0.955, 0.95 (the v3.7 in-sample scan;
the held-out threshold is not modelled: in the idealised population it equals the in-sample one).

Same idealised populations and numerical integration as analytic_expectations_v35.py
(published with v3.5, imported unchanged; identical to analytic_expectations_v36.py
except for the list of budgets): frozen tag formula and geometry constants only,
no simulated toy sample and no random numbers. A signal vertex counts as in-band when its
true z lies within Z_d +/- HW_d of a material band. The full tag (and therefore the share of
removed signal that the full tag would have kept) is not modelled here.
"""
import os, sys, json
import numpy as np
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _DIR)
import analytic_expectations_v35 as A

TARGETS = (0.98, 0.97, 0.965, 0.96, 0.955, 0.95)
X_LIST = [0, 200, 400]


def main():
    res = {}
    qb = A.conv_band_prob()
    zs = np.arange(A.mt.Z_LO + 0.05, A.mt.Z_HI, 0.1)
    dist = np.abs(zs[:, None] - A.Z[None, :])
    near = dist.min(1) < 50.0
    s_sig = np.where(near, 1.0, 3.0)
    close = dist.min(1) < 40.0
    inb = (dist <= A.H[None, :]).any(1)
    zc, wc, sc = [], [], []
    for d in range(len(A.Z)):
        g = np.linspace(A.Z[d] - A.H[d], A.Z[d] + A.H[d], 121)
        zc += list(g); wc += [qb[d] / len(g)] * len(g); sc += [1.0] * len(g)
    zc, wc, sc = np.array(zc), np.array(wc), np.array(sc)
    T = A.FINE
    for x in X_LIST:
        fac = np.sqrt(1 + 1.25 * x / 200.0)
        ci, co = close & inb, close & ~inb
        e_in = A.fraction_above(zs[ci], np.ones(ci.sum()), s_sig[ci], T, fac)
        e_out = A.fraction_above(zs[co], np.ones(co.sum()), s_sig[co], T, fac)
        f_in, f_out = ci.mean(), co.mean()
        rem_in, rem_out = f_in * (1 - e_in), f_out * (1 - e_out)
        eps = 1 - rem_in - rem_out
        ffit = A.fraction_above(zc, wc, sc, T, fac)
        row = dict(signal_in_band_fraction=round(float(inb.mean()), 5))
        for e in TARGETS:
            i = max(k for k, v in enumerate(eps) if v >= e)
            rem = rem_in[i] + rem_out[i]
            row[str(e)] = dict(t1=T[i], eps1=round(float(eps[i]), 5), f_fit=round(float(ffit[i]), 4),
                               inband_share_removed=round(float(rem_in[i] / rem), 4) if rem > 0 else None)
        res[str(x)] = row
        print(f"x={x:3d} (signal in band {row['signal_in_band_fraction']:.4f}): " + "  ".join(
            f"eps*={e}: t1={row[str(e)]['t1']:+.2f} f_fit={row[str(e)]['f_fit']:.4f} "
            f"in-band share of removed={row[str(e)]['inband_share_removed']}" for e in TARGETS))
    json.dump(res, open(os.path.join(_DIR, 'analytic_expectations_v37.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
