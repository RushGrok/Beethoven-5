
import sys
sys.path.insert(0, '/workspace/turbine_cad/scripts')
from render_util import *
from PIL import Image, ImageDraw, ImageFont

D = '/workspace/turbine_cad/out_parts/diffuser_family/'
REN = '/workspace/turbine_cad/renders/'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT2 = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'

rings = [
    ('ring_A_66mm_KJ66', 'A: 66 mm KJ66', (0.55, 0.72, 0.58), 'bore 66.40 | LE 70.0 | 15 vanes | 67.0 deg | vane h 6.0'),
    ('ring_B_52mm', 'B: 52 mm', (0.62, 0.70, 0.86), 'bore 52.31 | LE 55.15 | 13 vanes | 65.6 deg | vane h 4.5'),
    ('ring_C_40mm', 'C: 40 mm', (0.86, 0.62, 0.40), 'bore 40.24 | LE 42.42 | 11 vanes | 65.9 deg | vane h 3.5'),
    ('ring_D_71mm_upgrade', 'D: 71 mm upgrade', (0.80, 0.62, 0.80), 'bore 71.43 | LE 75.30 | 17 vanes | 65.8 deg | vane h 6.2'),
]

def panel(items, elev, azim, size=(700, 700)):
    fig = plt.figure(figsize=(size[0] / 100, size[1] / 100), dpi=100)
    ax = fig.add_subplot(111, projection='3d')
    ax.set_proj_type('ortho')
    draw(ax, items, elev=elev, azim=azim)
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()
    plt.close(fig)
    im = Image.fromarray(buf)
    g = np.array(im.convert('L'))
    mask = g < 245
    rows = np.where(mask.any(1))[0]; cols = np.where(mask.any(0))[0]
    return im.crop((max(cols[0] - 8, 0), max(rows[0] - 8, 0), cols[-1] + 8, rows[-1] + 8))

# ---------- family side by side ----------
panels = []
bp_items_f = [(read_stl(D + '00_common_backplate.stl'), (0.55, 0.57, 0.62))]
panels.append((panel(bp_items_f, -62, -60), 'Common backplate (front)', 'pilot dia 90 | 6x M2.5 on BC 98 | OD 102'))
panels.append((panel(bp_items_f, 62, -60), 'Common backplate (back)', '18 straighteners | 4 casing lugs'))
for f, title, col, sub in rings:
    panels.append((panel([(read_stl(D + f + '.stl'), col)], -62, -60), title, sub))

W = 640
ims = []
for im, t, s in panels:
    sc = W / im.width
    ims.append(im.resize((W, int(im.height * sc)), Image.LANCZOS))
H = max(i.height for i in ims)
cols_n = 3
rows_n = 2
canvas = Image.new('RGB', (cols_n * W + 40, rows_n * (H + 90) + 90), 'white')
dr = ImageDraw.Draw(canvas)
fb = ImageFont.truetype(FONT, 34)
ft = ImageFont.truetype(FONT, 26)
fs = ImageFont.truetype(FONT2, 19)
dr.text((20, 20), 'Modular diffuser family: one common backplate + four 10 mm rings', fill='black', font=fb)
for i, ((_, t, s), im) in enumerate(zip(panels, ims)):
    cx = 20 + (i % cols_n) * W
    cy = 90 + (i // cols_n) * (H + 90)
    canvas.paste(im, (cx + (W - im.width) // 2, cy + (H - im.height) // 2))
    dr.text((cx + 12, cy + H + 8), t, fill='black', font=ft)
    dr.text((cx + 12, cy + H + 42), s, fill=(60, 60, 60), font=fs)
canvas.save(REN + 'diffuser_family_side_by_side.png')

# ---------- exploded: ring A off the common backplate ----------
bp = read_stl(D + '00_common_backplate.stl')
ra = read_stl(D + 'ring_A_66mm_KJ66.stl').copy()
sp = read_stl(D + 'spacer_A_66mm_KJ66_h0.7.stl').copy()
ra[:, :, 2] -= 55
sp[:, :, 2] -= 27
items = [(bp, (0.55, 0.57, 0.62)), (sp, (0.85, 0.8, 0.45)), (ra, (0.55, 0.72, 0.58))]
# orient so axis is roughly vertical-ish but show separation: use swap to put Z horizontal
items2 = [(t[:, :, [2, 0, 1]], c) for t, c in items]
im = panel(items2, 18, -78, (1700, 800))
canvas = Image.new('RGB', (max(im.width, 1700), im.height + 130), 'white')
canvas.paste(im, ((canvas.width - im.width)//2, 75))
dr = ImageDraw.Draw(canvas)
dr.text((20, 16), 'Exploded: ring A (66 mm) and seat spacer lifted off the common backplate', fill='black', font=fb)
dr.text((20, canvas.height - 40), 'Ring A (green, wedge vanes)   -   0.7 mm seat spacer   -   common backplate (pilot boss, 6x M2.5 holes, lugs, straighteners)', fill=(50, 50, 50), font=fs)
canvas.save(REN + 'diffuser_family_exploded.png')
print('ok')
