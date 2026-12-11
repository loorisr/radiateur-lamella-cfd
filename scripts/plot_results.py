#!/usr/bin/env python3
"""Figures de synthèse à partir de results/monitoring/ -> results/figures/"""
import os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import analyze as an
OUT = f'{an.ROOT}/results/figures'; os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, AQUA, INK, MUTE, GRID = '#2a78d6', '#eb6834', '#1baf7a', '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'font.size': 11, 'axes.edgecolor': MUTE, 'axes.labelcolor': INK, 'xtick.color': MUTE,
                     'ytick.color': MUTE, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.axisbelow': True, 'axes.titlelocation': 'left', 'axes.titlesize': 12})
T = an.tables(); env, r4, murs = T['serie_enveloppe'], T['serie_murR4'], T['comparaison_murs_40-35']

fig, ax = plt.subplots(figsize=(8.6, 5.4), layout='constrained')
x = [5 + i/4 for i in range(229)]
ax.plot(x, [an.doc(v) for v in x], color=MUTE, lw=1.6, ls='--', label='Loi constructeur (65,2 W/élément à ΔT50, n = 1,313)')
for rows, col, mk, lab in ((env, ORANGE, 's', 'CFD convection + rayonnement estimé vers 20 °C'),
                           (r4, BLUE, 'o', 'CFD rayonnement couplé, mur isolé R = 4')):
    ax.plot([r['dT_log_K'] for r in rows], [r['puissance_W'] for r in rows], mk + '-', color=col, lw=2, ms=8, mec='white', mew=1.5, label=lab)
for r in r4:
    ax.annotate(f"{r['puissance_W']:.0f} W", (r['dT_log_K'], r['puissance_W']), xytext=(8, -15), textcoords='offset points', fontsize=9, color=INK)
ax.set(xlabel='ΔT logarithmique eau − air [K]', ylabel='puissance du radiateur [W]', xlim=(5, 65), ylim=(0, 2800),
       title="Puissance selon l'écart de température eau − air")
ax.grid(color=GRID); ax.legend(frameon=False, loc='upper left', fontsize=10)
fig.savefig(f'{OUT}/puissance_vs_dT.png', dpi=140)

fig, ax = plt.subplots(figsize=(8.6, 3.6), layout='constrained')
names = ['Mur isolé R = 4', 'Mur en pierre', 'Mur en pierre\n+ réflecteur']
for i, r in enumerate(murs):
    u, s = r['utile_W'], r['surperte_W']
    ax.barh(i, u, color=BLUE, height=.5, label='utile à la pièce' if i == 0 else None)
    ax.barh(i, s, left=u + 2, color=ORANGE, height=.5, label='perdue par le mur à cause du radiateur' if i == 0 else None)
    ax.text(u/2, i, f'{u:.0f} W', ha='center', va='center', color='white', weight='bold')
    ax.text(u + s + 8, i, f"{r['puissance_W']:.0f} W émis, dont {s:.0f} W perdus", va='center', color=INK, fontsize=10)
ax.set_yticks(range(3), names, color=INK); ax.invert_yaxis(); ax.set(xlim=(0, 760), xlabel='puissance [W]', title='Devenir de la chaleur émise, eau à 40/35 °C')
ax.grid(axis='x', color=GRID); ax.legend(frameon=False, loc='upper center', bbox_to_anchor=(.45, -.2), ncol=2, fontsize=10)
fig.savefig(f'{OUT}/comparaison_murs.png', dpi=140)

fig, ax = plt.subplots(figsize=(8.6, 4.2), layout='constrained')
for c, col, lab in (('pierre_40-35', ORANGE, 'Mur en pierre'), ('murR4_40-35', BLUE, 'Mur isolé R = 4'),
                    ('pierre_reflecteur_40-35', AQUA, 'Mur en pierre + réflecteur')):
    v = an.series(c, 'radiatorFlux')
    ax.plot([i for i, _ in v], [an.N2*q for _, q in v], color=col, lw=2, label=lab)
ax.set(xlabel='itération', ylabel='puissance du radiateur [W]', xlim=(0, 1200), ylim=(350, 800), title='Convergence des calculs à 40/35 °C')
ax.grid(color=GRID); ax.legend(frameon=False)
fig.savefig(f'{OUT}/convergence.png', dpi=140)
