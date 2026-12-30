
import math, numpy as np, cadquery as cq
from cadquery import Vector

# ---------- parameters (mm, deg) ----------
P = dict(
    tip_d=66.0, ind_hub_d=12.5, ind_shr_d=45.0, b2=6.0,
    L_axial=24.0, disk_back_t=3.0, bore_d=6.0,
    n_main=6, n_split=6, split_start=0.38,
    beta_le_hub=35.0, beta_le_shr=68.0, backsweep=30.0,
    t_root=1.5, t_tip=0.9, tip_clear=0.3,
    n_span=5, n_chord=25,
)

def bez(p, t):
    p = np.asarray(p, float); t = np.asarray(t, float)[:, None]
    return (1-t)**3*p[0] + 3*(1-t)**2*t*p[1] + 3*(1-t)*t**2*p[2] + t**3*p[3]

# meridional curves: (z, r); z=0 back face of disk, +z toward inlet
zf_disk = P['disk_back_t']
z_shr_exit = zf_disk + P['b2']
Zle = P['L_axial']
hub_ctrl = [(zf_disk, 33.0), (zf_disk, 15.0), (15.5, 6.25), (Zle, 6.25)]
shr_ctrl = [(z_shr_exit, 33.0), (z_shr_exit, 27.0), (18.0, 22.5), (Zle, 22.5)]

tt = np.linspace(0, 1, 400)
hub = bez(hub_ctrl, tt); shr = bez(shr_ctrl, tt)   # columns z, r ; t=0 exit, t=1 LE

def arclen(c):
    d = np.sqrt(np.sum(np.diff(c, axis=0)**2, axis=1)); return np.r_[0, np.cumsum(d)]
sh, ss = arclen(hub), arclen(shr)
print('hub meridional len', sh[-1], 'shr len', ss[-1])

def curve_at_span(u):
    # interpolate by normalized arc fraction between hub and shroud
    fh = sh/sh[-1]; fs = ss/ss[-1]
    # resample both on common fraction grid
    f = np.linspace(0, 1, 400)
    h = np.c_[np.interp(f, fh, hub[:,0]), np.interp(f, fh, hub[:,1])]
    s = np.c_[np.interp(f, fs, shr[:,0]), np.interp(f, fs, shr[:,1])]
    return (1-u)*h + u*s, f

def beta_deg(f, u, f_start=0.0, beta_start=None):
    # f: 0 exit .. 1 LE. beta measured from meridional direction
    bLE = P['beta_le_hub'] + (P['beta_le_shr']-P['beta_le_hub'])*u
    b0 = P['backsweep'] if beta_start is None else beta_start
    x = np.clip((f - f_start)/(1 - f_start), 0, 1)
    # smooth: keep exit angle for a while then turn
    w = x**1.6
    return b0 + (bLE - b0)*w

def camber(u, f_start=0.0, n=600):
    c, f = curve_at_span(u)
    # restrict to f>=f_start
    m = f >= f_start - 1e-9
    c, f = c[m], f[m]
    z, r = c[:,0], c[:,1]
    dm = np.r_[0, np.cumsum(np.sqrt(np.diff(z)**2 + np.diff(r)**2))]
    b = np.radians(beta_deg(f, u, f_start))
    dth = np.tan(b)/r
    th = np.r_[0, np.cumsum(0.5*(dth[1:]+dth[:-1])*np.diff(dm))]
    return dict(f=f, z=z, r=r, th=th, m=dm)

def sample(cam, fvals):
    return {k: np.interp(fvals, cam['f'], cam[k]) for k in ('z','r','th','m')}

if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12, 5))
    for u in np.linspace(0, 1, 5):
        c, f = curve_at_span(u); ax[0].plot(c[:,0], c[:,1], label=f'u={u:.2f}')
    ax[0].set_aspect('equal'); ax[0].legend(); ax[0].set_xlabel('z'); ax[0].set_ylabel('r')
    for u in (0, 0.5, 1):
        cam = camber(u); ax[1].plot(cam['f'], beta_deg(cam['f'], u), label=f'u={u}')
    ax[1].legend(); ax[1].set_xlabel('f (0 exit, 1 LE)'); ax[1].set_ylabel('beta deg')
    fig.savefig('/workspace/turbine_cad/renders/proto_meridional.png', dpi=90)
    for u in (0, 0.5, 1):
        cam = camber(u)
        print(u, 'wrap deg', math.degrees(cam['th'][-1]-cam['th'][0]))
