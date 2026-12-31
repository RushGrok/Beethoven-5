#!/usr/bin/env python3
"""Axisymmetric incompressible Navier-Stokes (projection method, numba) for one fuel needle.

Reduced domain (axis r, axial z), one needle fed from the manifold ring:
  - ring-side plenum: radius R_PL = 1.2 mm, length L_PL = 1.2 mm, uniform inlet velocity at z=0
  - sharp-edged needle bore: radius 0.15 mm, length L_BORE = 1.40 mm
    (0.40 mm drilled through the ring wall + 1.00 mm needle bore, measured from STEP)
  - discharge chamber (vaporizer-stick mouth): radius 1.2 mm, length 1.2 mm, outlet p = 0 (gauge to stick)
Solid cells are blocked (staircase). Laminar; bore Re is reported (check < ~2300).
Second-order central differences in space (checked via cell Peclet number), explicit Euler in time.

Cd = V_bore / sqrt(2*dP/rho), dP = area-avg inlet static pressure - outlet static pressure.
Also reports the minimum pressure in the entrance / bore (cavitation check).
"""
import sys, json, time
import numpy as np
import numba
import scipy.sparse as sp
import scipy.sparse.linalg as spla

R_BORE = 0.15e-3
R_PL = 1.20e-3
L_PL = 1.20e-3
R_CH = 1.20e-3
L_CH = 1.20e-3


def fluid_mask(dr, L_BORE):
    R = R_PL
    Z = L_PL + L_BORE + L_CH
    nr = int(round(R / dr)); nz = int(round(Z / dr))
    rc = (np.arange(nr) + 0.5) * dr
    zc = (np.arange(nz) + 0.5) * dr
    fluid = np.ones((nr, nz), bool)
    for j in range(nz):
        if L_PL - 1e-12 <= zc[j] < L_PL + L_BORE - 1e-12:
            fluid[:, j] = rc < R_BORE
    return nr, nz, fluid


@numba.njit(cache=True)
def step_momentum(ur, uz, fl, dr, nu, dt, v_in, rc, rf):
    nr, nz = fl.shape
    uzn = uz.copy()
    for j in range(1, nz):
        for i in range(nr):
            if not (fl[i, j - 1] and fl[i, j]):
                uzn[i, j] = 0.0
                continue
            w = uz[i, j]
            wp = uz[i, j + 1]
            if j + 1 < nz and not (fl[i, j] and fl[i, j + 1]):
                wp = 0.0
            wm = uz[i, j - 1]
            if j - 1 > 0 and not (fl[i, j - 1] and fl[i, j - 2]):
                wm = 0.0
            if i + 1 < nr:
                wrp = uz[i + 1, j] if (fl[i + 1, j - 1] and fl[i + 1, j]) else -w
            else:
                wrp = -w
            if i - 1 >= 0:
                wrm = uz[i - 1, j] if (fl[i - 1, j - 1] and fl[i - 1, j]) else -w
            else:
                wrm = w
            urf = 0.25 * (ur[i, j - 1] + ur[i + 1, j - 1] + ur[i, j] + ur[i + 1, j])
            adv = w * (wp - wm) / (2 * dr) + urf * (wrp - wrm) / (2 * dr)
            d2z = (wp - 2 * w + wm) / (dr * dr)
            lap_r = (rf[i + 1] * (wrp - w) / dr - rf[i] * (w - wrm) / dr) / (rc[i] * dr)
            uzn[i, j] = w + dt * (-adv + nu * (d2z + lap_r))
    for i in range(nr):
        uzn[i, 0] = v_in
        uzn[i, nz] = uzn[i, nz - 1] if fl[i, nz - 1] else 0.0
    urn = ur.copy()
    for i in range(1, nr):
        for j in range(nz):
            if not (fl[i - 1, j] and fl[i, j]):
                urn[i, j] = 0.0
                continue
            u = ur[i, j]
            if i + 1 < nr:
                up_ = ur[i + 1, j] if (fl[i, j] and fl[i + 1, j]) else 0.0
            else:
                up_ = 0.0
            if i - 1 >= 1:
                um_ = ur[i - 1, j] if (fl[i - 1, j] and fl[i - 2, j]) else 0.0
            else:
                um_ = 0.0
            if j + 1 < nz:
                uzp = ur[i, j + 1] if (fl[i - 1, j + 1] and fl[i, j + 1]) else -u
            else:
                uzp = u
            if j - 1 >= 0:
                uzm = ur[i, j - 1] if (fl[i - 1, j - 1] and fl[i, j - 1]) else -u
            else:
                uzm = -u  # inlet plane: ur = 0
            uzf = 0.25 * (uz[i - 1, j] + uz[i - 1, j + 1] + uz[i, j] + uz[i, j + 1])
            adv = u * (up_ - um_) / (2 * dr) + uzf * (uzp - uzm) / (2 * dr)
            d2r = (up_ - 2 * u + um_) / (dr * dr)
            d1r = (up_ - um_) / (2 * dr)
            d2z = (uzp - 2 * u + uzm) / (dr * dr)
            diff = nu * (d2r + d1r / rf[i] - u / (rf[i] * rf[i]) + d2z)
            urn[i, j] = u + dt * (-adv + diff)
    for j in range(nz):
        urn[0, j] = 0.0
        urn[nr, j] = 0.0
    return urn, uzn


@numba.njit(cache=True)
def divergence(ur, uz, dr, rc, rf):
    nr = ur.shape[0] - 1; nz = ur.shape[1]
    d = np.zeros((nr, nz))
    for i in range(nr):
        for j in range(nz):
            d[i, j] = (rf[i + 1] * ur[i + 1, j] - rf[i] * ur[i, j]) / (rc[i] * dr) + (uz[i, j + 1] - uz[i, j]) / dr
    return d


@numba.njit(cache=True)
def correct(ur, uz, p, fl, dr, dt, rho):
    nr, nz = fl.shape
    for i in range(1, nr):
        for j in range(nz):
            if fl[i - 1, j] and fl[i, j]:
                ur[i, j] -= dt / rho * (p[i, j] - p[i - 1, j]) / dr
    for j in range(1, nz):
        for i in range(nr):
            if fl[i, j - 1] and fl[i, j]:
                uz[i, j] -= dt / rho * (p[i, j] - p[i, j - 1]) / dr
    for i in range(nr):
        if fl[i, nz - 1]:
            uz[i, nz] -= dt / rho * (0.0 - p[i, nz - 1]) / (0.5 * dr)
    return ur, uz


class Solver:
    def __init__(self, dr, rho, mu, L_BORE):
        self.dr = dr; self.rho = rho; self.mu = mu; self.nu = mu / rho; self.L_BORE = L_BORE
        self.nr, self.nz, self.fluid = fluid_mask(dr, L_BORE)
        self.r_c = (np.arange(self.nr) + 0.5) * dr
        self.r_f = np.arange(self.nr + 1) * dr
        self._setup_pressure()

    def _setup_pressure(self):
        nr, nz, dr, fl = self.nr, self.nz, self.dr, self.fluid
        idx = -np.ones((nr, nz), int)
        cells = [(i, j) for j in range(nz) for i in range(nr) if fl[i, j]]
        for k, (i, j) in enumerate(cells):
            idx[i, j] = k
        self.cells = cells
        N = len(cells)
        rows, cols, vals = [], [], []
        rf = self.r_f
        for k, (i, j) in enumerate(cells):
            diag = 0.0
            for nb, ok in (((i - 1, j), i > 0), ((i + 1, j), i < nr - 1)):
                if ok and fl[nb]:
                    diag -= 1.0
                    rows.append(k); cols.append(idx[nb]); vals.append(1.0)
            if j - 1 >= 0 and fl[i, j - 1]:
                diag -= 1.0
                rows.append(k); cols.append(idx[i, j - 1]); vals.append(1.0)
            if j + 1 < nz:
                if fl[i, j + 1]:
                    diag -= 1.0
                    rows.append(k); cols.append(idx[i, j + 1]); vals.append(1.0)
            else:
                diag -= 2.0  # outlet p=0 at half a cell beyond
            rows.append(k); cols.append(k); vals.append(diag)
        A = sp.csr_matrix((vals, (rows, cols)), shape=(N, N))
        self.lu = spla.splu(A.tocsc())
        self.cmap = np.array(cells)

    def run(self, v_in, tol=2e-5, verbose=False, max_steps=2000000):
        dr, fl = self.dr, self.fluid
        rho, nu = self.rho, self.nu
        rc, rf = self.r_c, self.r_f
        ur = np.zeros((self.nr + 1, self.nz))
        uz = np.zeros((self.nr, self.nz + 1))
        p = np.zeros((self.nr, self.nz))
        uz[:, 0] = v_in
        vb_est = v_in * (R_PL / R_BORE) ** 2
        dt = min(0.35 * dr / max(vb_est, 1e-3), 0.2 * dr * dr / nu)
        t = 0.0; nstep = 0
        prev_ur = ur.copy(); prev_uz = uz.copy()
        t_flush = 3 * (L_PL + self.L_BORE + L_CH) / max(vb_est, 1e-3)
        hist = []
        t0 = time.time()
        cmap = self.cmap
        while nstep < max_steps:
            ur, uz = step_momentum(ur, uz, fl, dr, nu, dt, v_in, rc, rf)
            div = divergence(ur, uz, dr, rc, rf)
            rhs = div * rho / dt
            pc = self.lu.solve(rhs[cmap[:, 0], cmap[:, 1]])
            p[cmap[:, 0], cmap[:, 1]] = pc
            ur, uz = correct(ur, uz, p, fl, dr, dt, rho)
            nstep += 1; t += dt
            if nstep % 100 == 0:
                ch = max(np.max(np.abs(ur - prev_ur)), np.max(np.abs(uz - prev_uz))) / max(np.max(np.abs(uz)), 1e-9)
                hist.append(ch)
                prev_ur = ur.copy(); prev_uz = uz.copy()
                if verbose:
                    print(f"step {nstep} t={t:.4e} change/100steps={ch:.2e} wall={time.time()-t0:.1f}s", flush=True)
                if ch < tol and t > t_flush:
                    break
        return ur, uz, p, nstep, t, hist, dt


def analyse(s, ur, uz, p):
    dr, nz, fl = s.dr, s.nz, s.fluid
    rc = s.r_c
    j = int(round((L_PL + s.L_BORE / 2) / dr))
    Q = sum(uz[i, j] * 2 * np.pi * rc[i] * dr for i in range(s.nr) if fl[i, j - 1] and fl[i, j])
    A_b = np.pi * R_BORE ** 2
    Vb = Q / A_b
    pin = np.sum(p[:, 0] * rc) / np.sum(rc)
    Qin = np.sum(uz[:, 0] * 2 * np.pi * rc * dr)
    Qout = np.sum(uz[:, nz] * 2 * np.pi * rc * dr)
    dp = pin
    Cd = Vb / np.sqrt(2 * dp / s.rho) if dp > 0 else float("nan")
    pmin = 1e30; loc = None
    for jj in range(nz):
        z = (jj + 0.5) * dr
        if L_PL - 3 * dr <= z <= L_PL + s.L_BORE:
            for i in range(s.nr):
                if fl[i, jj] and p[i, jj] < pmin:
                    pmin = p[i, jj]; loc = (round(rc[i] * 1e3, 3), round(z * 1e3, 3))
    # exit plane pressure just inside bore end
    div = divergence(ur, uz, dr, rc, s.r_f)
    dmax = float(np.max(np.abs(div[fl])))
    return dict(Q_m3s=float(Q), Qin_m3s=float(Qin), Qout_m3s=float(Qout), V_bore=float(Vb), p_in_Pa=float(pin),
                Cd=float(Cd), p_min_Pa=float(pmin), p_min_over_dp=float(pmin / dp), p_min_loc_r_z_mm=loc, div_max=dmax)


if __name__ == "__main__":
    dr = float(sys.argv[1]) * 1e-3
    vb_target = float(sys.argv[2])
    nu = (float(sys.argv[3]) if len(sys.argv) > 3 else 1.75) * 1e-6
    L_BORE = (float(sys.argv[4]) if len(sys.argv) > 4 else 1.40) * 1e-3
    rho = 800.0
    s = Solver(dr, rho, rho * nu, L_BORE)
    v_in = vb_target * (R_BORE / R_PL) ** 2
    t0 = time.time()
    ur, uz, p, nstep, t, hist, dt = s.run(v_in=v_in, verbose=True)
    res = analyse(s, ur, uz, p)
    res.update(dr_mm=dr * 1e3, L_bore_mm=L_BORE * 1e3, nu_cSt=nu * 1e6, Re_bore=res["V_bore"] * 2 * R_BORE / nu,
               cell_peclet=res["V_bore"] * dr / nu, steps=nstep, dt=dt, sim_time=t, wall_s=time.time() - t0,
               last_change=hist[-1] if hist else None, grid=[s.nr, s.nz])
    print(json.dumps(res, indent=1))
    tag = f"dr{dr*1e3:g}_vb{vb_target:g}_L{L_BORE*1e3:g}"
    np.savez(f"/workspace/turbine_cad/analysis/cfd_{tag}.npz", ur=ur, uz=uz, p=p, fluid=s.fluid, dr=dr)
    with open(f"/workspace/turbine_cad/analysis/cfd_{tag}.json", "w") as f:
        json.dump(res, f, indent=1)
