
import struct, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

def read_stl(path):
    with open(path, 'rb') as f:
        data = f.read()
    if data[:5] == b'solid' and b'facet' in data[:500]:
        verts = []
        for line in data.decode(errors='ignore').splitlines():
            line = line.strip()
            if line.startswith('vertex'):
                verts.append([float(x) for x in line.split()[1:4]])
        return np.array(verts).reshape(-1, 3, 3)
    n = struct.unpack('<I', data[80:84])[0]
    arr = np.frombuffer(data[84:84+n*50], dtype=np.uint8).reshape(n, 50)
    floats = arr[:, :48].copy().view('<f4').reshape(n, 12)
    return floats[:, 3:12].reshape(n, 3, 3)

def shade(tris, base, light=(0.4, -0.6, 0.7), ambient=0.35):
    n = np.cross(tris[:,1]-tris[:,0], tris[:,2]-tris[:,0])
    ln = np.linalg.norm(n, axis=1); ln[ln==0] = 1
    n = n/ln[:,None]
    L = np.array(light, float); L /= np.linalg.norm(L)
    d = np.abs(n @ L)  # two-sided
    k = ambient + (1-ambient)*d
    base = np.array(base)
    cols = np.clip(k[:,None]*base[None,:], 0, 1)
    return np.c_[cols, np.ones(len(cols))]

def draw(ax, items, elev=25, azim=-60, title=None):
    allpts = []
    for tris, color in items:
        pc = Poly3DCollection(tris, facecolors=shade(tris, color), edgecolors='none', linewidths=0)
        ax.add_collection3d(pc)
        allpts.append(tris.reshape(-1, 3))
    pts = np.vstack(allpts)
    mn, mx = pts.min(0), pts.max(0)
    c = (mn+mx)/2; rad = (mx-mn).max()/2*1.02
    ax.set_xlim(c[0]-rad, c[0]+rad); ax.set_ylim(c[1]-rad, c[1]+rad); ax.set_zlim(c[2]-rad, c[2]+rad)
    ax.set_box_aspect((1,1,1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    if title: ax.set_title(title)
