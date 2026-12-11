#!/usr/bin/env python3
"""Bilans de puissance à partir des historiques de flux -> results/*.csv
Usage : python3 scripts/analyze.py           données publiées (results/monitoring/)
        python3 scripts/analyze.py --runs    vos calculs (runs/) ; écrit dans runs/analyse/
Conventions OpenFOAM : wallHeatFlux > 0 = chaleur cédée à l'air, rayonnement net compris ;
qr > 0 = rayonnement net reçu par la paroi."""
import csv, glob, json, math, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RUNS = '--runs' in sys.argv
N2, TA, RSI, L = 60, 20.0, 0.13, 0.90       # demi-tranches, air [°C], résistance superficielle [m²K/W], longueur [m]
SIGMA, EPS = 5.670e-8, 0.90
A_ENV = 2*0.88*0.80 + 2*0.88*0.113 + 2*0.80*0.113   # enveloppe rayonnante du radiateur [m²]
DOC_P50, DOC_N = 30*65.2, 1.313             # donnée constructeur

def series(case, name):
    p = (f'{ROOT}/runs/{case}/postProcessing/{name}/*/surfaceFieldValue.dat' if RUNS
         else f'{ROOT}/results/monitoring/{case}/{name}.dat')
    rows = {}
    for f in sorted(glob.glob(p), key=lambda f: float(f.split('/')[-2]) if RUNS else 0):
        for l in open(f):
            if not l.startswith('#'): rows[int(l.split()[0])] = float(l.split()[1])
    return sorted(rows.items())

def mean(v, n):
    x = [q for i, q in v if i > v[-1][0] - n]; return sum(x)/len(x)

def doc(dt): return DOC_P50*(dt/50)**DOC_N
def lmtd(ti, to): return (ti - to)/math.log((ti - TA)/(to - TA))
def geom(case): return json.load(open(f'{ROOT}/cases/{case}/geom.json'))

def base(case):
    g = geom(case); ti, to = g['Tin'] - 273.15, g['Tout'] - 273.15
    return g, ti, to, dict(cas=case, dT_log_K=round(lmtd(ti, to), 2), T_aller_C=round(ti), T_retour_C=round(to))

def coupled(case):
    """Rayonnement fvDOM couplé + mur extérieur (moyenne des 300 dernières itérations)."""
    v = series(case, 'radiatorFlux')
    if not v: return None
    g, ti, to, r = base(case)
    tot = N2*mean(v, 300); rad = -N2*mean(series(case, 'qrRad'), 300)
    bare = -N2*mean(series(case, 'wallFlux'), 300)
    refl = -N2*mean(series(case, 'reflectorFlux'), 300) if g['REFL'] else 0.0
    ar = L*g['H'] if g['REFL'] else 0.0; ab = L*g['Htop'] - ar; dT = TA - (g['Text'] - 273.15)
    ref = dT*(ab/(RSI + g['Rwall']) + (ar/(RSI + g['Rwall'] + g['Rfoam'])))   # même mur sans radiateur
    useful = tot - (bare + refl - ref); d = doc(lmtd(ti, to))
    r.update(convection_W=tot - rad, rayonnement_W=rad, puissance_W=tot, perte_mur_W=bare + refl,
             perte_mur_sans_radiateur_W=ref, surperte_W=bare + refl - ref, utile_W=useful,
             T_mur_hors_reflecteur_C=g['Text'] - 273.15 + bare*g['Rwall']/ab,
             part_utile_pct=100*useful/tot, constructeur_W=d, ecart_constructeur_pct=100*(tot/d - 1), iterations=v[-1][0])
    return r

def envelope(case):
    """Convection CFD + rayonnement estimé sur l'enveloppe vers 20 °C (500 dernières itérations)."""
    v = series(case, 'radiatorFlux')
    if not v: return None
    _, ti, to, r = base(case)
    conv = N2*mean(v, 500); tm = (ti + to)/2 + 273.15
    rad = SIGMA*EPS*A_ENV*(tm**4 - (TA + 273.15)**4); d = doc(lmtd(ti, to))
    r.update(convection_W=conv, rayonnement_W=rad, puissance_W=conv + rad, constructeur_W=d,
             ecart_constructeur_pct=100*((conv + rad)/d - 1), iterations=v[-1][0])
    return r

def fan():
    rows = []; a = 2*0.87*0.80 + 2*0.87*0.110 + 2*0.80*0.110
    q = EPS*SIGMA*((273.15 + 37.5)**4 - (273.15 + TA)**4)
    for case, masked in (('ventilateur_sans', 0), ('ventilateur_avec', 3*0.162**2)):
        v = series(case, 'radiatorFlux')
        if not v: continue
        conv = 6*mean(v, 300); rad = q*(a - masked)      # 5 éléments calculés -> 30
        rows.append(dict(cas=case, convection_W=conv, rayonnement_W=rad, puissance_W=conv + rad, iterations=v[-1][0]))
    return rows

def fit(rows):
    x = [math.log(r['dT_log_K']) for r in rows]; y = [math.log(r['puissance_W']) for r in rows]
    mx, my = sum(x)/len(x), sum(y)/len(y)
    n = sum((a - mx)*(b - my) for a, b in zip(x, y))/sum((a - mx)**2 for a in x)
    return math.exp(my - n*mx), n

def tables():
    ok = lambda rows: [r for r in rows if r]
    dts = (10, 20, 30, 40, 50, 60)
    return {
        'serie_enveloppe': ok([envelope(f'convection_DT{d}') for d in dts]),
        'serie_murR4': ok([coupled(f'murR4_DT{d}') for d in dts]),
        'comparaison_murs_40-35': ok([coupled(c) for c in ('murR4_40-35', 'pierre_40-35', 'pierre_reflecteur_40-35')]),
        'ventilateurs': fan()}

if __name__ == '__main__':
    out = f'{ROOT}/runs/analyse' if RUNS else f'{ROOT}/results'
    os.makedirs(out, exist_ok=True)
    for name, rows in tables().items():
        if not rows: continue
        rows = [{k: round(x, 1) if isinstance(x, float) and k != 'dT_log_K' else x for k, x in r.items()} for r in rows]
        with open(f'{out}/{name}.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
        print(f'\n{name}')
        for r in rows: print('  ' + '  '.join(f'{k}={x}' for k, x in r.items()))
    if not RUNS:
        for n in ('serie_enveloppe', 'serie_murR4'):
            print(n, ': P = %.1f ΔT^%.2f' % fit(tables()[n]))
