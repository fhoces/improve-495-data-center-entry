"""Callaway and Sant'Anna (2021) difference-in-differences for staggered adoption, panel data.

Written for the AI-economy census ("The Local Economic Effects of Data Center Entry", Yue and Zeng,
March 2026). The paper names the estimator (PDF p. 12), its covariates (PDF p. 12) and its
event window (PDF p. 13). It does not name software. The formulas follow the published estimator and the
doubly robust panel estimator of Sant'Anna and Zhao (2020), in the form the R packages did and DRDID use; the
test in test/ compares this file with the R package did on a made-up panel.

PDF p. n = page n of the working paper's PDF.

Input: a long panel with one row per unit and period: unit id, integer period, outcome, first treatment period
G (0 or NaN for never treated), and time-invariant covariates.

Public functions: att_gt(), aggte_simple(), aggte_dynamic(), multiplier_bootstrap_se().
"""
from __future__ import annotations

import numpy as np
import pandas as pd

Z975 = 1.959963984540054


# ---------------------------------------------------------------- helpers

def _logit(X, d, max_iter=25, tol=1e-8):
    """Logit by Newton steps (at most 25, as R's glm). With separation the fit drifts toward 0 or 1, as in R; the
    controls with a score of 0.995 or more are then trimmed in _cell. Returns fitted probabilities and the
    (pseudo-)inverse of the mean Hessian (n * vcov of the glm in R)."""
    n, k = X.shape
    beta = np.zeros(k)
    for _ in range(max_iter):
        eta = np.clip(X @ beta, -30, 30)
        p = 1.0 / (1.0 + np.exp(-eta))
        W = p * (1 - p)
        H = (X * W[:, None]).T @ X
        g = X.T @ (d - p)
        step = np.linalg.lstsq(H, g, rcond=None)[0]
        beta = beta + step
        if np.max(np.abs(step)) < tol * (1 + np.max(np.abs(beta))):
            break
    eta = np.clip(X @ beta, -30, 30)
    p = 1.0 / (1.0 + np.exp(-eta))
    W = p * (1 - p)
    H = (X * W[:, None]).T @ X
    hess_inv_n = np.linalg.pinv(H / n)
    return p, hess_inv_n


def _ols_controls(X, dy, d):
    """OLS of dy on X among controls (d == 0). Returns fitted values for all units and the OLS influence piece."""
    n = X.shape[0]
    w = (1 - d).astype(float)
    XtX = (X * w[:, None]).T @ X
    b = np.linalg.lstsq(XtX, (X * w[:, None]).T @ dy, rcond=None)[0]
    fit = X @ b
    XpX_inv = np.linalg.pinv(XtX / n)
    lin_rep = (w * (dy - fit))[:, None] * X @ XpX_inv  # n x k
    return fit, lin_rep


TRIM_LEVEL = 0.995  # controls with a propensity score at or above this are dropped (the DRDID default)


def _cell(dy, d, X, method):
    """ATT and influence function for one two-group two-period comparison (panel).

    dy: outcome change for each unit of the subsample; d: 1 for the group, 0 for controls; X: covariates with an
    intercept column first. method: 'dr' (doubly robust), 'reg' (outcome regression), 'ipw' (normalized
    inverse probability weighting)."""
    n = len(dy)
    d = d.astype(float)
    if X.shape[1] == 1 or method == "none":
        # no covariates: the two-by-two difference of mean changes
        m1 = dy[d == 1].mean()
        m0 = dy[d == 0].mean()
        p1 = d.mean()
        inf = d * (dy - m1) / p1 - (1 - d) * (dy - m0) / (1 - p1)
        return m1 - m0, inf
    w_treat = d
    if method == "reg":
        fit, lin_ols = _ols_controls(X, dy, d)
        w_cont = d
        att_treat = w_treat * dy
        att_cont = w_cont * fit
        eta_t = att_treat.mean() / w_treat.mean()
        eta_c = att_cont.mean() / w_cont.mean()
        inf_treat = (att_treat - w_treat * eta_t) / w_treat.mean()
        inf_c1 = att_cont - w_cont * eta_c
        M1 = (w_cont[:, None] * X).mean(axis=0)
        inf_c2 = lin_ols @ M1
        inf_control = (inf_c1 + inf_c2) / w_cont.mean()
        return eta_t - eta_c, inf_treat - inf_control
    ps, hinv = _logit(X, d)
    ps = np.minimum(ps, 1 - 1e-6)
    trim = np.where(d == 1, 1.0, (ps < TRIM_LEVEL).astype(float))
    score_ps = (d - ps)[:, None] * X
    lin_ps = score_ps @ hinv
    w_treat = trim * d
    w_cont = trim * ps * (1 - d) / (1 - ps)
    if method == "ipw":
        att_treat = w_treat * dy
        att_cont = w_cont * dy
        eta_t = att_treat.mean() / w_treat.mean()
        eta_c = att_cont.mean() / w_cont.mean()
        inf_treat = (att_treat - w_treat * eta_t) / w_treat.mean()
        inf_c1 = att_cont - w_cont * eta_c
        M2 = (w_cont * (dy - eta_c))[:, None] * X
        inf_c2 = lin_ps @ M2.mean(axis=0)
        inf_control = (inf_c1 + inf_c2) / w_cont.mean()
        return eta_t - eta_c, inf_treat - inf_control
    if method == "dr":
        fit, lin_ols = _ols_controls(X, dy, d)
        att_treat = w_treat * (dy - fit)
        att_cont = w_cont * (dy - fit)
        eta_t = att_treat.mean() / w_treat.mean()
        eta_c = att_cont.mean() / w_cont.mean()
        inf_t1 = att_treat - w_treat * eta_t
        M1 = (w_treat[:, None] * X).mean(axis=0)
        inf_t2 = lin_ols @ M1
        inf_treat = (inf_t1 - inf_t2) / w_treat.mean()
        inf_c1 = att_cont - w_cont * eta_c
        M2 = ((w_cont * (dy - fit - eta_c))[:, None] * X).mean(axis=0)
        inf_c2 = lin_ps @ M2
        M3 = (w_cont[:, None] * X).mean(axis=0)
        inf_c3 = lin_ols @ M3
        inf_control = (inf_c1 + inf_c2 - inf_c3) / w_cont.mean()
        return eta_t - eta_c, inf_treat - inf_control
    raise ValueError(f"unknown method {method}")


# ---------------------------------------------------------------- sample rules

def prepare_panel(df, unit, period, y, gcol, covariates=(), balance=True, log=None):
    """Apply the sample rules and return a wide outcome matrix and a unit table.

    Rules (each also a line in out/choices.tsv):
    - G of 0 or missing means never treated; G after the last period is set to never treated (as the R package
      did does).
    - balance=True keeps only units with a non-missing outcome in every period (the paper says the estimator
      drops some counties so that the panels are balanced, PDF p. 13). balance=False keeps
      units with gaps and drops only the cells where a unit misses the outcome (not the R did default).
    - units treated in or before the first period are dropped (no pre-period).
    - units with a missing covariate are dropped.
    """
    log = log if log is not None else []
    d = df[[unit, period, y, gcol, *covariates]].copy()
    periods = np.sort(d[period].unique())
    tmin, tmax = periods[0], periods[-1]
    g = d.groupby(unit)[gcol].first().astype(float).fillna(0.0)
    g[g > tmax] = 0.0
    wide = d.pivot_table(index=unit, columns=period, values=y, aggfunc="first")
    wide = wide.reindex(index=g.index, columns=periods)  # keeps units with no outcome at all in the counts below
    n0 = len(wide)
    if balance:
        keep = wide.notna().all(axis=1)
        log.append(("dropped, not in every period (balanced panel)", int((~keep).sum())))
        wide = wide[keep]
    else:
        some = wide.notna().any(axis=1)
        log.append(("dropped, no outcome in any period", int((~some).sum())))
        wide = wide[some]
    g = g.reindex(wide.index)
    early = (g > 0) & (g <= tmin)
    log.append(("dropped, treated in or before the first period", int(early.sum())))
    wide = wide[~early]
    g = g[~early]
    if covariates:
        cov = d.groupby(unit)[list(covariates)].first().reindex(wide.index)
        ok = cov.notna().all(axis=1)
        log.append(("dropped, a covariate missing", int((~ok).sum())))
        wide, g, cov = wide[ok], g[ok], cov[ok]
    else:
        cov = pd.DataFrame(index=wide.index)
    log.append(("units kept", len(wide)))
    log.append(("treated units kept", int((g > 0).sum())))
    log.append(("units at start", n0))
    return wide, g, cov, periods, log


# ---------------------------------------------------------------- group-time effects

def att_gt(df, unit, period, y, gcol, covariates=(), control="never", method="dr", base="varying",
           balance=True, anticipation=0):
    """Group-time average effects ATT(g, t).

    control: 'never' (never-treated units, the paper's main choice, PDF pp. 11-12) or 'notyet'
    (not-yet-treated units, Appendix B, PDF p. 48).
    base: 'varying' (pre-periods compare t with t-1, the R did default) or 'universal' (every cell compares with
    g-1; the paper's event studies take e = -1 as the reference, PDF p. 13). Post-treatment cells use g-1 in
    both cases, so the simple aggregate does not depend on this switch.
    Returns a dict with the cell table, the n x cells influence matrix, the unit groups and the sample log."""
    wide, g, cov, periods, log = prepare_panel(df, unit, period, y, gcol, covariates, balance)
    Y = wide.to_numpy(dtype=float)
    G = g.to_numpy()
    n = len(G)
    Xall = np.column_stack([np.ones(n), cov.to_numpy(dtype=float)]) if len(covariates) else np.ones((n, 1))
    pidx = {p: i for i, p in enumerate(periods)}
    groups = np.sort(np.unique(G[G > 0]))
    rows, infs = [], []
    tloop = periods if base == "universal" else periods[1:]
    for gg in groups:
        for t in tloop:
            if base == "universal":
                b = gg - 1 - anticipation
                if t == b:
                    rows.append((gg, t, 0.0, b, 0, 0))
                    infs.append(np.zeros(n))
                    continue
            else:
                b = gg - 1 - anticipation if t >= gg - anticipation else t - 1
            if b not in pidx:
                continue
            is_g = G == gg
            if control == "never":
                is_c = G == 0
            else:
                is_c = ((G == 0) | (G > max(t, b) + anticipation)) & ~is_g
            sub = is_g | is_c
            dy = Y[sub, pidx[t]] - Y[sub, pidx[b]]
            ok = ~np.isnan(dy)
            if not ok.all():  # only with balance=False
                sub_idx = np.where(sub)[0][ok]
                sub = np.zeros(n, bool)
                sub[sub_idx] = True
                dy = dy[ok]
            dsub = is_g[sub].astype(float)
            if dsub.sum() == 0 or (1 - dsub).sum() == 0:
                continue
            att, inf = _cell(dy, dsub, Xall[sub], method if len(covariates) else "none")
            full = np.zeros(n)
            full[sub] = inf * (n / sub.sum())
            rows.append((gg, t, att, b, int(dsub.sum()), int((1 - dsub).sum())))
            infs.append(full)
    cells = pd.DataFrame(rows, columns=["group", "period", "att", "base", "n_group", "n_control"])
    inf = np.column_stack(infs) if infs else np.zeros((n, 0))
    cells["se_analytic"] = np.sqrt((inf ** 2).sum(axis=0)) / n
    return {"cells": cells, "inf": inf, "G": G, "n": n, "log": log, "units": wide.index.to_numpy(),
            "periods": periods, "anticipation": anticipation}


# ---------------------------------------------------------------- aggregation

def _pg(res):
    G = res["G"]
    n = res["n"]
    return {gg: (G == gg).mean() for gg in np.unique(G[G > 0])}, G, n


def _wif(keep_groups, pg_cells, G):
    """Influence of the estimated group shares on the aggregate (the R did 'wif')."""
    s = pg_cells.sum()
    ind = np.column_stack([(G == gg).astype(float) for gg in keep_groups])  # n x k
    if1 = (ind - pg_cells[None, :]) / s
    if2 = (ind - pg_cells[None, :]).sum(axis=1)[:, None] * (pg_cells / s ** 2)[None, :]
    return if1 - if2


def _aggregate(res, mask):
    cells = res["cells"]
    pg, G, n = _pg(res)
    k = np.where(mask)[0]
    groups = cells["group"].to_numpy()[k]
    att = cells["att"].to_numpy()[k]
    pgc = np.array([pg[gg] for gg in groups])
    w = pgc / pgc.sum()
    est = float((w * att).sum())
    inf = res["inf"][:, k] @ w + _wif(groups, pgc, G) @ att
    se = float(np.sqrt((inf ** 2).sum()) / n)
    return est, se, inf


def aggte_simple(res):
    """Overall effect: post-treatment cells weighted by group size (PDF p. 12: the paper says the weights
    follow the share of observations in each group and time cell; read as the 'simple' aggregation of the R package did)."""
    c = res["cells"]
    mask = (c["period"] >= c["group"] - res["anticipation"]).to_numpy()
    est, se, inf = _aggregate(res, mask)
    return {"att": est, "se": se, "inf": inf}


def aggte_dynamic(res, emin=-12, emax=12, balance_e=None):
    """Event-study effects ATT(e) for e in [emin, emax] (PDF pp. 12-13). balance_e keeps only groups seen
    at every e up to balance_e (not stated in the paper; off by default)."""
    c = res["cells"].copy()
    c["e"] = c["period"] - c["group"]
    if balance_e is not None:
        last = res["periods"][-1]
        okg = c["group"][(c["group"] + balance_e) <= last].unique()
        c = c[c["group"].isin(okg)]
        res = dict(res, cells=res["cells"].loc[c.index], inf=res["inf"][:, c.index])
        c = c.reset_index(drop=True)
        res["cells"] = res["cells"].reset_index(drop=True)
    out = []
    for e in range(emin, emax + 1):
        mask = (c["e"] == e).to_numpy()
        if not mask.any():
            continue
        est, se, inf = _aggregate(res, mask)
        out.append({"e": e, "att": est, "se": se})
    return pd.DataFrame(out)


def multiplier_bootstrap_se(inf, n_draws=999, seed=1, cluster=None):
    """Standard error from a multiplier bootstrap of an influence function (Rademacher weights, clustered by
    unit or by a cluster id; the scale is the interquartile range over its normal value, as in the R did
    package's mboot). The paper does not state its standard error method (out/choices.tsv)."""
    rng = np.random.default_rng(seed)
    inf = np.asarray(inf, float)
    n = inf.shape[0]
    if cluster is not None:
        cl = pd.Series(inf).groupby(np.asarray(cluster)).sum().to_numpy()
        m = len(cl)
        draws = np.array([(rng.choice([-1.0, 1.0], m) * cl).sum() / n for _ in range(n_draws)])
    else:
        draws = np.array([(rng.choice([-1.0, 1.0], n) * inf).mean() for _ in range(n_draws)])
    q75, q25 = np.quantile(draws * np.sqrt(n), [0.75, 0.25])
    return float((q75 - q25) / (2 * 0.6744897501960817) / np.sqrt(n))


def ci(att, se):
    return att - Z975 * se, att + Z975 * se
