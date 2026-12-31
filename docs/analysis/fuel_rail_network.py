#!/usr/bin/env python3
"""1-D hydraulic network for the Beethoven 5 fuel rail.

Path: fuel inlet fitting (4.2 mm bore, then 3.2 mm neck) -> feed tube 14b (3.2 mm ID)
-> manifold ring 03r (3.2 mm bore, centreline R 35.5 mm, single side feed at 270 deg)
-> six 0.30 mm needle bores (03n1-6 + holes through the ring wall) -> vaporizer sticks
at combustor pressure.

Losses: Darcy-Weisbach with Re-dependent friction (64/Re laminar, Churchill all-Re),
entrance/exit minor losses, and a short-tube discharge coefficient for the needles.
Pressures are gauge relative to ambient; the driving pressure for the rail is
p_inlet_gauge - (p_combustor - p_ambient).
"""
import json, math
import numpy as np

# ---------------- geometry (mm), measured from STEP in out_parts ----------------
D_FIT = 4.2e-3;  L_FIT = 10.4e-3     # fitting bore 4.2 from y=-65.5 to ~-55.1
D_NECK = 3.2e-3; L_NECK = 1.0e-3     # fitting neck 3.2, ~-55.1 to ~-54.1
D_FEED = 3.2e-3; L_FEED = 17.0e-3    # tube bore + ring feed bore to ring centreline (~-54.1 to -37.1)
D_RING = 3.2e-3
R_RING = 35.5e-3
D_N = 0.30e-3
L_N = 1.40e-3                        # 0.40 through ring wall + 1.00 needle
FEED_ANGLE = 270.0
NEEDLE_ANGLES = [180.0, 120.0, 60.0, 0.0, 300.0, 240.0]  # 03n1..03n6

RHO = 800.0
NU = 1.75e-6          # mid of 1.5-2 cSt
P_AMB = 96.4e3
P_COMB = 1.56 * P_AMB  # 150.4 kPa abs
DP_COMB = P_COMB - P_AMB
G_S_DESIGN = 2.9

CD_NEEDLE = 0.78      # nominal, replaced by CFD result if available


def friction(Re, rel_rough=0.0):
    if Re < 10.0:
        return 64.0 / max(Re, 1e-6)
    # Churchill (1977), valid laminar, transitional, turbulent
    A = (2.457 * math.log(1.0 / ((7.0 / Re) ** 0.9 + 0.27 * rel_rough))) ** 16
    B = (37530.0 / Re) ** 16
    return 8.0 * ((8.0 / Re) ** 12 + 1.0 / (A + B) ** 1.5) ** (1.0 / 12.0)


def pipe_dp(mdot, D, L, K_minor=0.0, nu=NU):
    A = math.pi * D * D / 4
    V = mdot / RHO / A
    Re = V * D / nu
    f = friction(Re)
    return (f * L / D + K_minor) * 0.5 * RHO * V * V, V, Re


def needle_dp(mdot_n, Cd=CD_NEEDLE):
    A = math.pi * D_N * D_N / 4
    V = mdot_n / RHO / A
    return 0.5 * RHO * (V / Cd) ** 2, V


def ring_segments():
    """Split ring into segments between nodes. Nodes: feed T (270) and 6 needles.
    Returns list of (node_a, node_b, length). Nodes named 'F' and 'N1'..'N6'."""
    pts = [("F", FEED_ANGLE)] + [(f"N{i+1}", a) for i, a in enumerate(NEEDLE_ANGLES)]
    pts_sorted = sorted(pts, key=lambda p: p[1] % 360)
    segs = []
    n = len(pts_sorted)
    for k in range(n):
        a = pts_sorted[k]; b = pts_sorted[(k + 1) % n]
        dth = (b[1] - a[1]) % 360
        segs.append((a[0], b[0], R_RING * math.radians(dth)))
    return segs


def solve_network(p_in_gauge, Cd=CD_NEEDLE, nu=NU, branch_K=0.0):
    """Return total mass flow (kg/s), per-needle flows, and diagnostics.
    Solves node pressures iteratively: needles as sqrt resistances, ring segments as
    Darcy pipes with Re-dependent f, feed line in series."""
    segs = ring_segments()
    nodes = ["F"] + [f"N{i+1}" for i in range(6)]
    # initial guess
    P = {n: 0.5 * max(p_in_gauge - DP_COMB, 0.0) for n in nodes}
    drive = p_in_gauge - DP_COMB
    if drive <= 0:
        return dict(mdot=0.0, needles={f"N{i+1}": 0.0 for i in range(6)}, P=P)
    A_n = math.pi * D_N ** 2 / 4
    for it in range(20000):
        # flows out of needles (to combustor, gauge 0 relative to combustor)
        qn = {}
        for i in range(6):
            n = f"N{i+1}"
            dpn = max(P[n], 0.0)
            qn[n] = Cd * A_n * math.sqrt(2 * dpn / RHO)
        # segment flows
        qs = []
        for a, b, L in segs:
            dp = P[a] - P[b]
            # invert pipe loss: dp = (f L/D + K) rho V^2/2, iterate f
            V = math.sqrt(2 * abs(dp) / RHO) if dp != 0 else 0.0
            for _ in range(30):
                Re = V * D_RING / nu
                f = friction(Re)
                V = math.sqrt(2 * abs(dp) / RHO / (f * L / D_RING + branch_K + 1e-12))
            qs.append(math.copysign(V * math.pi * D_RING ** 2 / 4 * RHO, dp))
        # feed: inlet pressure -> F, includes fitting, neck, feed tube, T-junction entry loss
        # inlet total gauge pressure is p_in_gauge; losses to F
        # solve feed flow from pressure drop p_in_gauge - DP_COMB - P_F (relative to combustor)
        dpf = drive - P["F"]
        mf = 0.0
        if dpf > 0:
            m = math.sqrt(dpf * RHO) * 1e-6
            for _ in range(60):
                d1, _, _ = pipe_dp(m, D_FIT, L_FIT, 0.5, nu)
                # contraction 4.2 -> 3.2
                A2 = math.pi * D_NECK ** 2 / 4
                V2 = m / RHO / A2
                d2 = 0.35 * 0.5 * RHO * V2 * V2
                d3, _, _ = pipe_dp(m, D_NECK, L_NECK, 0.0, nu)
                d4, _, _ = pipe_dp(m, D_FEED, L_FEED, 1.0, nu)  # + T entry into ring (K~1)
                tot = d1 + d2 + d3 + d4
                if tot <= 0:
                    break
                m *= math.sqrt(dpf / tot)
            mf = m
        # residuals: net inflow at each node
        res = {n: 0.0 for n in nodes}
        res["F"] += mf
        for (a, b, L), q in zip(segs, qs):
            res[a] -= q; res[b] += q
        for i in range(6):
            res[f"N{i+1}"] -= qn[f"N{i+1}"]
        # update pressures with relaxation using local conductance
        maxres = max(abs(v) for v in res.values())
        for n in nodes:
            # conductance estimate
            cond = 0.0
            for (a, b, L), q in zip(segs, qs):
                if n in (a, b):
                    dpn = abs(P[a] - P[b])
                    cond += abs(q) / dpn if dpn > 1e-9 else 1e-9
            if n != "F":
                cond += qn[n] / (2 * P[n]) if P[n] > 1e-9 else 1e-9
            else:
                cond += mf / dpf if dpf > 1e-9 else 1e-9
            P[n] += 0.6 * res[n] / max(cond, 1e-12)
            P[n] = max(P[n], 0.0)
        if maxres < 1e-13:
            break
    needles = {f"N{i+1}": qn[f"N{i+1}"] for i in range(6)}
    return dict(mdot=sum(needles.values()), needles=needles, P=P, feed_mdot=mf, iters=it)


if __name__ == "__main__":
    import sys
    Cd = float(sys.argv[1]) if len(sys.argv) > 1 else CD_NEEDLE
    out = {"Cd": Cd}
    ps = np.linspace(0, 10, 101)
    rows = []
    for pg in ps:
        r = solve_network(pg * 1e5, Cd)
        rows.append((pg, r["mdot"] * 1e3, [r["needles"][f"N{i+1}"] for i in range(6)]))
    out["curve"] = [(a, b) for a, b, _ in rows]
    # design pressure: bisection
    lo, hi = 0.0, 10e5
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if solve_network(mid, Cd)["mdot"] * 1e3 < G_S_DESIGN:
            lo = mid
        else:
            hi = mid
    pdes = 0.5 * (lo + hi)
    rd = solve_network(pdes, Cd)
    out["p_design_gauge_bar"] = pdes / 1e5
    out["design_needles_g_s"] = {k: v * 1e3 for k, v in rd["needles"].items()}
    nd = np.array(list(rd["needles"].values()))
    out["design_split_spread_pct"] = float((nd.max() - nd.min()) / nd.mean() * 100)
    out["design_split_max_dev_pct"] = float(np.max(np.abs(nd / nd.mean() - 1)) * 100)
    for pg in (3.0, 4.0, 5.0):
        r = solve_network(pg * 1e5, Cd)
        nd = np.array(list(r["needles"].values()))
        out[f"flow_at_{pg:g}bar_g_s"] = r["mdot"] * 1e3
        out[f"split_spread_at_{pg:g}bar_pct"] = float((nd.max() - nd.min()) / nd.mean() * 100)
        out[f"needles_at_{pg:g}bar"] = {k: v * 1e3 for k, v in r["needles"].items()}
    # needle velocity at design
    dpn, Vn = needle_dp(G_S_DESIGN / 6 * 1e-3, Cd)
    out["needle_dp_design_Pa"] = dpn
    out["needle_V_design"] = Vn
    out["needle_Re_design"] = Vn * D_N / NU
    # feed/ring velocities at design
    m = G_S_DESIGN * 1e-3
    out["feed_dp_design_Pa"] = pipe_dp(m, D_FEED, L_FEED, 1.0)[0] + pipe_dp(m, D_FIT, L_FIT, 0.5)[0]
    out["feed_V_design"] = pipe_dp(m, D_FEED, L_FEED)[1]
    out["feed_Re_design"] = pipe_dp(m, D_FEED, L_FEED)[2]
    out["DP_comb_bar"] = DP_COMB / 1e5
    print(json.dumps(out, indent=1))
