
import math, numpy as np, cadquery as cq

def line_circle(p, d, r):
    # p + t d, |p+td|^2 = r^2, return points
    a = d @ d; b = 2*p @ d; c = p @ p - r*r
    disc = b*b - 4*a*c
    if disc < 0: return []
    ts = [(-b - math.sqrt(disc))/(2*a), (-b + math.sqrt(disc))/(2*a)]
    return [p + t*d for t in ts]

def diffuser_vanes(N=15, r_le=35.0, r_te=48.0, alpha_deg=67.0, div_deg=9.0, vane_le_t=1.0, h=6.0):
    alpha = math.radians(alpha_deg)
    pitch = 2*math.pi*r_le/N
    perp = pitch*math.cos(alpha)
    throat = perp - vane_le_t
    print('perp pitch', perp, 'throat', throat)
    half = throat/2
    hd = math.radians(div_deg/2)
    # channel walls: list of (point, direction) for left and right wall of each channel
    walls = []
    for i in range(N):
        phi = 2*math.pi*i/N
        rad = np.array([math.cos(phi), math.sin(phi)])
        tan = np.array([-math.sin(phi), math.sin(0)+math.cos(phi)])
        d = math.cos(alpha)*rad + math.sin(alpha)*tan
        n = np.array([-d[1], d[0]])  # left normal
        C = r_le*rad
        # throat at C, walls offset +-half along n, wall directions rotated by +-hd
        def rot(v, a):
            return np.array([v[0]*math.cos(a)-v[1]*math.sin(a), v[0]*math.sin(a)+v[1]*math.cos(a)])
        left = (C + n*half, rot(d, hd))    # diverging: left wall turns left
        right = (C - n*half, rot(d, -hd))
        walls.append((left, right))
    vanes = []
    polys = []
    for i in range(N):
        # vane i lies between right wall of channel i and left wall of channel i+1
        (p1, d1) = walls[i][1]
        (p2, d2) = walls[(i+1) % N][0]
        def hit(p, d, r, outward=True):
            pts = line_circle(p, d, r)
            # choose intersection in forward direction
            pts = [q for q in pts if (q-p) @ d > -1e-6]
            return pts[0] if pts else None
        a_in = hit(p1, d1, r_le); a_out = hit(p1, d1, r_te)
        b_in = hit(p2, d2, r_le); b_out = hit(p2, d2, r_te)
        polys.append((a_in, a_out, b_out, b_in))
    return polys

if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Circle
    polys = diffuser_vanes()
    fig, ax = plt.subplots(figsize=(7,7))
    for a_in, a_out, b_out, b_in in polys:
        print([None if q is None else np.round(q,2) for q in (a_in, a_out, b_out, b_in)])
        if any(q is None for q in (a_in, a_out, b_out, b_in)): continue
        ax.add_patch(Polygon([a_in, a_out, b_out, b_in], fc='#8899aa', ec='k'))
    ax.add_patch(Circle((0,0), 33.2, fc='none', ec='b', ls='--'))
    ax.add_patch(Circle((0,0), 35, fc='none', ec='g', ls=':'))
    ax.add_patch(Circle((0,0), 48, fc='none', ec='r', ls=':'))
    ax.set_aspect('equal'); ax.set_xlim(-55,55); ax.set_ylim(-55,55)
    fig.savefig('/workspace/turbine_cad/renders/proto_diff.png', dpi=90)
