import math, numpy as np

def half_thickness(s, t_max, r_nose, r_tail, xc=0.35):
    """NACA-type thickness sized so the nose curvature radius is r_nose, with a rounded tail of radius r_tail."""
    L = s[-1]
    x = s / L
    tn = math.sqrt(r_nose / (1.1019 * L))
    def base(xx):
        xx = np.clip(xx, 0, 1)
        return 5*tn*(0.2969*np.sqrt(xx) - 0.1260*xx - 0.3516*xx**2 + 0.2843*xx**3 - 0.1036*xx**4)
    yt = L*np.sqrt(base(x)**2 + (r_tail * x**2 / L)**2)
    # replace the very tip of the tail by a circular arc of radius r_tail
    st = L - s
    m = st < r_tail
    yt[m] = np.sqrt(np.maximum(0, r_tail**2 - (r_tail - st[m])**2))
    return yt

def airfoil(X, Y, t_max, r_nose, r_tail, n_cap=18):
    """Closed outline around camber polyline (X, Y) from LE nose to TE tip."""
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))])
    L = s[-1]
    yt = half_thickness(s, t_max, r_nose, r_tail)
    tx = np.gradient(X, s); ty = np.gradient(Y, s); n = np.hypot(tx, ty); tx /= n; ty /= n
    nx, ny = -ty, tx
    i0 = int(np.argmin(np.abs(s - r_nose)))
    i1 = int(np.argmin(np.abs(s - (L - r_tail))))
    idx = np.arange(i0, i1 + 1)
    up = np.c_[X[idx] + nx[idx]*yt[idx], Y[idx] + ny[idx]*yt[idx]]
    lo = np.c_[X[idx] - nx[idx]*yt[idx], Y[idx] - ny[idx]*yt[idx]]
    def cap(cx, cy, p_from, p_to, dx, dy):
        r = math.hypot(p_from[0]-cx, p_from[1]-cy)
        a1 = math.atan2(p_from[1]-cy, p_from[0]-cx); a2 = math.atan2(p_to[1]-cy, p_to[0]-cx)
        through = math.atan2(dy, dx)
        d2 = (a2 - a1) % (2*math.pi); d1 = (through - a1) % (2*math.pi)
        if d1 > d2:
            d2 -= 2*math.pi
        aa = a1 + np.linspace(0, d2, n_cap)[1:-1]
        return np.c_[cx + r*np.cos(aa), cy + r*np.sin(aa)], r
    j, k = i0, i1
    lec, rlc = cap(X[j], Y[j], lo[0], up[0], -tx[j], -ty[j])
    tec, rtc = cap(X[k], Y[k], up[-1], lo[-1], tx[k], ty[k])
    P = np.vstack([up, tec, lo[::-1], lec])
    return P, dict(le_radius=rlc, te_radius=rtc, chord=L, t_max=float(2*yt.max()),
                   le_center=(float(X[j]), float(Y[j])), te_center=(float(X[k]), float(Y[k])))

def ring_camber(r_le, r_te, a_le, a_te, npts=400, ext_le=0.0, ext_te=0.0):
    """Camber from the LE nose (radius r_le) to the TE tip (radius r_te).
    Angle from radial varies linearly with radius. Returns X, Y."""
    # extend slightly so nose/tip circles land on r_le / r_te
    fr = np.linspace(0, 1, npts)
    r = r_le + fr*(r_te - r_le)
    al = np.radians(a_le + (a_te - a_le)*fr)
    dth = np.tan(al)/r
    th = np.concatenate([[0], np.cumsum(0.5*(dth[1:] + dth[:-1])*np.diff(r))])
    return r*np.cos(th), r*np.sin(th)
