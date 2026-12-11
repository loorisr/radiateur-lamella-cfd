#!/usr/bin/env python3
"""Champs de température et de vitesse (coupes exportées par export_slices.py)
  plot_fields.py radiateur <dossier_csv> <image.png>
  plot_fields.py ventilateur <csv_sans> <csv_avec> <image.png>"""
import sys, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scipy.interpolate import griddata
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
ld = lambda f: np.genfromtxt(f, delimiter=',', names=True)
yi = np.linspace(0.001, 0.45, 260); zi = np.linspace(0.001, 1.4, 800); YY, ZZ = np.meshgrid(yi, zi)

def panel(ax, a, field, box, vmax, title, fan=False):
    pts = (a['Points1'], a['Points2']); g = lambda q: griddata(pts, q, (YY, ZZ))
    if field == 'T':
        c = ax.contourf(YY, ZZ, g(a['T'] - 273.15), levels=np.linspace(20, 40, 41), cmap='inferno', extend='both')
    else:
        vy, vz = g(a['U1']), g(a['U2'])
        c = ax.contourf(YY, ZZ, np.hypot(vy, vz), levels=np.linspace(0, vmax, 41), cmap='viridis', extend='max')
        ax.streamplot(yi, zi, np.nan_to_num(vy), np.nan_to_num(vz), color='w', linewidth=0.55, density=1.4, arrowsize=0.7)
    y0, z0, d = box
    ax.add_patch(Rectangle((y0, z0), d, 0.80, fill=False, ec='w', lw=1.3, ls='--'))
    if fan: ax.add_patch(Rectangle((y0 + d, 0.669), 0.025, 0.162, fc='#e8e8e8', ec='k', lw=0.8))
    ax.set_xlim(0, 0.45); ax.set_ylim(0, 1.4); ax.set_aspect('equal')
    ax.set_title(title, fontsize=11); ax.set_xlabel('distance au mur [m]')
    return c

if sys.argv[1] == 'radiateur':
    a = ld(f'{sys.argv[2]}/yz_canal.csv'); out = sys.argv[3]; box = (0.040, 0.15, 0.113)
    fig, axs = plt.subplots(1, 2, figsize=(8, 8), sharey=True, layout='constrained')
    c = panel(axs[0], a, 'T', box, None, "Température de l'air")
    fig.colorbar(c, ax=axs[0], shrink=0.6, label='°C', ticks=range(20, 41, 4))
    c = panel(axs[1], a, 'U', box, 0.6, 'Vitesse et lignes de courant')
    fig.colorbar(c, ax=axs[1], shrink=0.6, label='m/s', ticks=np.arange(0, 0.61, 0.1))
else:
    sans, avec, out = sys.argv[2:5]; box = (0.045, 0.12, 0.110)
    fig, axs = plt.subplots(1, 3, figsize=(11, 8), sharey=True, layout='constrained')
    panel(axs[0], ld(f'{sans}/yz_centre.csv'), 'U', box, 1.0, 'Sans ventilateur')
    panel(axs[1], ld(f'{avec}/yz_centre.csv'), 'U', box, 1.0, 'Face au ventilateur', True)
    c = panel(axs[2], ld(f'{avec}/yz_entre.csv'), 'U', box, 1.0, 'Entre deux ventilateurs')
    fig.colorbar(c, ax=axs, shrink=0.6, label='vitesse [m/s]', ticks=np.arange(0, 1.01, 0.2))
axs[0].set_ylabel('hauteur [m]')
fig.savefig(out, dpi=110); print(out)
