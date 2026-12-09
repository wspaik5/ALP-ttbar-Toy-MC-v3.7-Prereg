#!/usr/bin/env python3
"""v3.5 analytic expectations for the stage-1 (lambda_pos) pre-filter.

Computed BEFORE the pre-registration freeze from the frozen tag formula only
(mtag_v24.p_conv, p_sig) and the frozen geometry constants. No simulated toy sample
(endcap_sim.endcap_conversions / endcap_signal) is generated or read here.

Idealised populations (stated assumptions, not the toy):
  signal      : true z flat on (Z_LO, Z_HI); sigma_z = 1 mm within 50 mm of a band
                centre, 3 mm elsewhere (frozen E2 rule, kinematic term ignored)
  conversions : band d chosen with the frozen sequential conversion probability
                (X0 * F_MAT / tanh(eta)), true z uniform in Z_d +/- HW_d, sigma_z = 1 mm
  pile-up x   : sigma_z -> sigma_z * sqrt(1 + 1.25 x / 200) (v3.2 overlay, position part)
The measured z is the true z smeared by the total sigma_z; lambda_pos uses that sigma_z.
Integration is numerical on a fine grid (no random numbers). The registered stage-1
threshold is a quantile of the signal lambda_pos (not a grid value); the "quant" rows use
that rule on a 0.02-step threshold scan between -3.6 and 3.0.
"""
import os, sys, json
import numpy as np
from scipy.special import ndtr
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_DIR, 'frozen'))
import mtag_v24 as mt

F_MAT, ETA = 0.25, 2.0
X_GRID = [0, 25, 50, 100, 200, 400]
T_GRID = [float(t) for t in range(-4, 81)] + [float(t) for t in range(82, 101, 2)]
TARGETS = (0.99, 0.95, 0.90)
FINE = [round(float(t), 3) for t in np.arange(-3.6, 3.001, 0.02)]   # quantile targets and curve
Z = np.array([d[0] for d in mt.DISKS]); X0 = np.array([d[1] for d in mt.DISKS]); H = np.array([d[2] for d in mt.DISKS])

def lam_pos(zm, s):
    return np.log(mt.p_sig(zm)) - np.log(np.maximum(mt.p_conv(zm, s), mt.P_FLOOR))

def conv_band_prob():
    xe = X0 * F_MAT / np.tanh(ETA)
    p = 1 - np.exp(-7.0 / 9.0 * xe)
    surv = np.concatenate([[1.0], np.cumprod(1 - p)[:-1]])
    q = surv * p
    return q / q.sum()

def fraction_above(z_true, wz, sig_of_z, t_list, fac):
    """Weighted fraction of a population (true z grid with weights) whose smeared
    measured z has lambda_pos >= t, for each t."""
    out = np.zeros(len(t_list))
    u = np.linspace(-7, 7, 281); wu = np.exp(-u**2 / 2); wu /= wu.sum()
    for zt, w, s0 in zip(z_true, wz, sig_of_z):
        s = s0 * fac
        lp = lam_pos(zt + u * s, np.full_like(u, s))
        out += w * np.array([(wu * (lp >= t)).sum() for t in t_list])
    return out / wz.sum()

def main():
    res = {}
    qb = conv_band_prob()
    # signal grid: fine near bands, coarse far away (far signal has lambda_pos >> 100)
    zs = np.arange(mt.Z_LO + 0.05, mt.Z_HI, 0.1)
    near = np.abs(zs[:, None] - Z[None, :]).min(1) < 50.0
    s_sig = np.where(near, 1.0, 3.0)
    close = np.abs(zs[:, None] - Z[None, :]).min(1) < 40.0     # elsewhere lambda_pos >> 100
    for x in X_GRID:
        fac = np.sqrt(1 + 1.25 * x / 200.0)
        e_close = fraction_above(zs[close], np.ones(close.sum()), s_sig[close], T_GRID, fac)
        f_close = close.mean()
        eps = 1 - f_close * (1 - e_close)               # far signal always passes
        zc, wc, sc = [], [], []
        for d in range(len(Z)):
            g = np.linspace(Z[d] - H[d], Z[d] + H[d], 121)
            zc += list(g); wc += [qb[d] / len(g)] * len(g); sc += [1.0] * len(g)
        ffit = fraction_above(np.array(zc), np.array(wc), np.array(sc), T_GRID, fac)
        row = dict(eps1=dict(zip(map(str, T_GRID), eps.round(5).tolist())),
                   f_fit=dict(zip(map(str, T_GRID), ffit.round(5).tolist())))
        for e in TARGETS:
            ok = [i for i, v in enumerate(eps) if v >= e]
            i = max(ok)                                  # largest threshold meeting target
            row[f't1_{e}'] = T_GRID[i]; row[f'eps1_{e}'] = round(float(eps[i]), 4)
            row[f'f_fit_{e}'] = round(float(ffit[i]), 4)
        # continuous thresholds: the rule of the runner (t1 = (1 - eps*) quantile of signal lambda_pos)
        e_f = 1 - f_close * (1 - fraction_above(zs[close], np.ones(close.sum()), s_sig[close], FINE, fac))
        f_f = fraction_above(np.array(zc), np.array(wc), np.array(sc), FINE, fac)
        row['curve'] = dict(t=FINE, eps1=e_f.round(5).tolist(), f_fit=f_f.round(5).tolist())
        for e in TARGETS:
            i = max(k for k, v in enumerate(e_f) if v >= e)
            row[f'q_t1_{e}'] = FINE[i]; row[f'q_eps1_{e}'] = round(float(e_f[i]), 4)
            row[f'q_f_fit_{e}'] = round(float(f_f[i]), 4)
        res[str(x)] = row
        print(f"x={x:3d} grid : " + "  ".join(f"eps*={e}: t1={row[f't1_{e}']:+.0f} eps1={row[f'eps1_{e}']:.4f} "
                                          f"f_fit={row[f'f_fit_{e}']:.4f}" for e in TARGETS))
        print(f"x={x:3d} quant: " + "  ".join(f"eps*={e}: t1={row[f'q_t1_{e}']:+.2f} eps1={row[f'q_eps1_{e}']:.4f} "
                                          f"f_fit={row[f'q_f_fit_{e}']:.4f}" for e in TARGETS))
    json.dump(res, open(os.path.join(_DIR, 'analytic_expectations_v35.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
