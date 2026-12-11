#!/usr/bin/env python3
"""Répartition du flux sur le radiateur, débit d'air et vue de dessus (CSV d'export_radiator.py)
Usage : plot_radiator.py <cas> <dossier_csv> <dossier_sortie>"""
import csv, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scipy.interpolate import griddata
import analyze as an
case, src, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
g = an.geom(case); t, p, yb, d, zb, H = (g[k] for k in ('t', 'pitch', 'gapWall', 'depth', 'zb', 'H')); yf = yb + d
BLUE, ORANGE, INK, MUTE, GRID = '#2a78d6', '#eb6834', '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'font.size': 11, 'axes.edgecolor': MUTE, 'axes.labelcolor': INK, 'xtick.color': MUTE, 'ytick.color': MUTE,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.axisbelow': True, 'axes.titlelocation': 'left', 'axes.titlesize': 12})
ld = lambda n: np.genfromtxt(f'{src}/{n}.csv', delimiter=',', names=True)
w = ld('radiateur'); x, y, z, A = (w[k] for k in ('Points0', 'Points1', 'Points2', 'Area'))
conv, rad = w['wallHeatFlux'] + w['qr'], -w['qr']       # [W/m²], cédés par le radiateur
e = 1e-5
faces = {'flancs (entre ailettes)': abs(x - t/2) < e, 'chant avant': abs(y - yf) < e, 'chant arrière (côté mur)': abs(y - yb) < e,
         'dessous': abs(z - zb) < e, 'dessus': abs(z - zb - H) < e}
tot = an.N2*(conv*A).sum()
rows = [dict(face=n, surface_m2=round(an.N2*A[m].sum(), 2), convection_W=round(an.N2*(conv*A)[m].sum(), 1),
             part_convection_pct=round(100*an.N2*(conv*A)[m].sum()/tot, 1), convection_W_m2=round((conv*A)[m].sum()/A[m].sum()),
             rayonnement_W=round(an.N2*(rad*A)[m].sum(), 1)) for n, m in faces.items()]
with open(f'{out}/flux_par_face.csv', 'w', newline='') as fh:
    c = csv.DictWriter(fh, rows[0].keys()); c.writeheader(); c.writerows(rows)
for r in rows: print(r)
s = ld('sortie')
for n, lo, hi in (('entre les ailettes', yb, yf), ('entre mur et ailettes', 0, yb)):
    m = (s['Points1'] > lo) & (s['Points1'] < hi); q = (s['U2']*s['Area'])[m]; T = s['T'][m]
    print(f'air {n}, 2 cm sous le haut : {an.N2*3600*q.sum():.0f} m³/h à {q.sum()/(q/T).sum() - 273.15:.1f} °C')

fig, ax = plt.subplots(figsize=(8.6, 4.4), layout='constrained')
edges = np.linspace(zb, zb + H, 41); mid = (edges[:-1] + edges[1:])/2 - zb
for n, col in (('chant avant', ORANGE), ('flancs (entre ailettes)', BLUE)):
    v = [(conv*A)[k].sum()/A[k].sum() for k in (faces[n] & (z >= a) & (z < b) for a, b in zip(edges[:-1], edges[1:]))]
    ax.plot(mid, v, color=col, lw=2, label=n)
ax.set(xlabel="hauteur sur l'ailette [m]", ylabel='flux convectif [W/m²]', xlim=(0, H), ylim=(0, None), title="Flux convectif le long de l'ailette")
ax.grid(color=GRID); ax.legend(frameon=False)
fig.savefig(f'{out}/flux_ailette.png', dpi=140)

a = ld('mi_hauteur'); X0, Y0, T0 = a['Points0'], a['Points1'], a['T'] - 273.15
XS = np.concatenate([k*p + sg*X0 for k in range(-3, 4) for sg in (1, -1)]); n = len(XS)//len(X0)
XX, YY = np.meshgrid(np.linspace(-2.5*p, 2.5*p, 500), np.linspace(0.001, 0.22, 450))
Th = griddata((XS, np.tile(Y0, n)), np.tile(T0, n), (XX, YY))
fig, ax = plt.subplots(figsize=(5.6, 6.2), layout='constrained')
cf = ax.contourf(XX*1e3, YY*1e3, Th, levels=np.linspace(20, 40, 41), cmap='inferno', extend='both')
for k in range(-2, 3): ax.add_patch(Rectangle(((k*p - t/2)*1e3, yb*1e3), t*1e3, d*1e3, fc='#c9ccd1', ec='k', lw=.8))
ax.axhline(0, color='0.45', lw=8)
ax.set_aspect('equal'); ax.set(xlabel='le long du radiateur [mm]', ylabel='distance au mur [mm]', ylim=(0, 220))
fig.colorbar(cf, ax=ax, shrink=.7, label='°C', ticks=range(20, 41, 4))
fig.savefig(f'{out}/vue_dessus.png', dpi=110)
