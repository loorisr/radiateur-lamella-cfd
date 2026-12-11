#!/usr/bin/env python3
"""(Re)génère tous les cas OpenFOAM de l'étude dans cases/.
Usage : python3 scripts/generate_cases.py [nom_du_cas ...]"""
import os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
K = 273.15
# ΔT nominal -> température d'eau aller / retour [°C] (air à 20 °C)
DT = {10: (31, 29), 20: (42, 38), 30: (53, 47), 40: (64, 56), 50: (75, 65), 60: (86, 74)}

def water(ti, to): return dict(Tin=ti + K, Tout=to + K)

CASES = {}
for dt, w in DT.items():
    # A : convection seule, murs adiabatiques, garde au sol 12 cm
    CASES[f'convection_DT{dt}'] = ('make_case.py', dict(**water(*w), ENDTIME=1500))
    # B : rayonnement fvDOM couplé, mur extérieur isolé R = 4, garde au sol 15 cm
    CASES[f'murR4_DT{dt}'] = ('make_case.py', dict(**water(*w), RAD=1, Rwall=4.04, Text=278.15, zb=0.15, ENDTIME=1200))
# C : eau 40/35 °C, trois murs extérieurs
w = dict(**water(40, 35), RAD=1, Text=278.15, zb=0.15)
CASES['murR4_40-35'] = ('make_case.py', dict(**w, Rwall=4.04, ENDTIME=1000))
CASES['pierre_40-35'] = ('make_case.py', dict(**w, Rwall=0.358, ENDTIME=1000))
CASES['pierre_reflecteur_40-35'] = ('make_case.py', dict(**w, Rwall=0.358, REFL=1, Rfoam=0.05, EPS_REFL=0.05, ENDTIME=1200))
# D : sensibilité à la garde au sol (à comparer à convection_DT20)
CASES['garde_sol_15cm_DT20'] = ('make_case.py', dict(**water(42, 38), zb=0.15, ENDTIME=1000))
# E : ventilateurs en façade (étude exploratoire, première géométrie : pas 29 mm, ailette 12 mm)
g = dict(pitch=0.029, t=0.012, depth=0.110, gapWall=0.045, RES=0.55, ENDTIME=1500)
CASES['ventilateur_sans'] = ('make_fan_case.py', dict(**g, FAN=0))
CASES['ventilateur_avec'] = ('make_fan_case.py', dict(**g, FAN=1))

# variables reconnues par les générateurs : retirées de l'environnement pour un résultat déterministe
CLEAN = 'RAD Rwall Text EPS zb REFL Rfoam EPS_REFL Tin Tout Tamb t pitch depth gapWall ENDTIME NP FAN RES Q NPHI NTHETA'.split()

if __name__ == '__main__':
    base = {k: v for k, v in os.environ.items() if k not in CLEAN}
    names = sys.argv[1:] or list(CASES)
    for n in names:
        if n not in CASES: sys.exit(f"Cas inconnu : {n}\nCas disponibles : {', '.join(CASES)}")
    for n in names:
        script, var = CASES[n]
        env = {**base, 'NP': '8', **{k: (f'{v:.2f}' if k in ('Tin', 'Tout') else str(v)) for k, v in var.items()}}
        subprocess.run([sys.executable, f'{ROOT}/scripts/{script}', f'{ROOT}/cases/{n}'], env=env, check=True, stdout=subprocess.DEVNULL)
        print('généré :', n)
