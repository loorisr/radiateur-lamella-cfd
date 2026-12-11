#!/usr/bin/env python3
"""Génère un cas OpenFOAM : tranche périodique (symétrie) d'un élément de radiateur lamella.
x = longueur du radiateur (direction de répétition), y = profondeur (mur -> pièce), z = vertical.
Usage : [VAR=valeur ...] python3 make_case.py <dossier_cas>   (variables : voir README)
"""
import sys, os, json

P = dict(
    pitch=0.030,         # pas des éléments [m] (30 mm à l'axe)
    t=0.010,             # épaisseur d'un élément (10 mm)
    depth=0.113,         # profondeur élément (113 mm)
    H=0.80,              # hauteur élément
    zb=0.12,             # garde au sol
    gapWall=0.040,       # distance mur - arrière ailettes (40 mm)
    Lfront=0.80,         # distance domaine devant le mur
    Htop=2.0,            # hauteur du domaine
    Tin=313.15, Tout=308.15, Tamb=293.15,
)
case = sys.argv[1]
REFL = os.environ.get('REFL') == '1'          # panneau réfléchissant derrière le radiateur
Rfoam = float(os.environ.get('Rfoam', 0.05))  # résistance de la mousse 2 mm [m2K/W]
EPS_REFL = float(os.environ.get('EPS_REFL', 0.05))  # émissivité de la surface réfléchissante
for k in ('Tin','Tout','Tamb','t','pitch','depth','gapWall','zb'):
    if os.environ.get(k): P[k] = float(os.environ[k])
X = [0.0, P['t']/2, P['pitch']/2]
Y = [0.0, P['gapWall'], P['gapWall']+P['depth'], P['Lfront']]
Z = [0.0, P['zb'], P['zb']+P['H'], P['Htop']]
# cellules et gradings par tranche
NX = [(8, '1'), (18, '5')]
NY = [(22, '((0.5 0.5 4)(0.5 0.5 0.25))'), (44, '((0.5 0.5 4)(0.5 0.5 0.25))'), (55, '25')]
NZ = [(18, '((0.5 0.5 4)(0.5 0.5 0.25))' if os.environ.get('RAD') == '1' else '0.15'), (170, '((0.5 0.5 3)(0.5 0.5 0.3333))'), (65, '15')]   # RAD : maillage resserré au sol (stabilité du couplage qr)

def vid(i, j, k): return i + 3*(j + 4*k)
verts = [(X[i], Y[j], Z[k]) for k in range(4) for j in range(4) for i in range(3)]
hole = (0, 1, 1)
patch_names = ['radiator', 'backWall', 'floor', 'top', 'front', 'symPlate', 'symGap']
if REFL: patch_names.append('reflector')
blocks, patches = [], {n: [] for n in patch_names}
def inside(i, j, k): return 0 <= i < 2 and 0 <= j < 3 and 0 <= k < 3 and (i, j, k) != hole
for k in range(3):
    for j in range(3):
        for i in range(2):
            if (i, j, k) == hole: continue
            v = [vid(i,j,k), vid(i+1,j,k), vid(i+1,j+1,k), vid(i,j+1,k),
                 vid(i,j,k+1), vid(i+1,j,k+1), vid(i+1,j+1,k+1), vid(i,j+1,k+1)]
            gx = NX[i][1]; gy = NY[j][1]; gz = NZ[k][1]
            blocks.append(f"hex ({' '.join(map(str,v))}) ({NX[i][0]} {NY[j][0]} {NZ[k][0]}) "
                          f"simpleGrading ({gx} {gy} {gz})")
            # faces (orientation outward-normal handled by blockMesh for boundary faces)
            faces = {
                (-1,0,0): (v[0], v[4], v[7], v[3]), (1,0,0): (v[1], v[2], v[6], v[5]),
                (0,-1,0): (v[0], v[1], v[5], v[4]), (0,1,0): (v[3], v[7], v[6], v[2]),
                (0,0,-1): (v[0], v[3], v[2], v[1]), (0,0,1): (v[4], v[5], v[6], v[7]),
            }
            for (di, dj, dk), f in faces.items():
                ni, nj, nk = i+di, j+dj, k+dk
                if (ni, nj, nk) == hole: name = 'radiator'
                elif inside(ni, nj, nk): continue
                elif di == -1: name = 'symPlate'
                elif di == 1: name = 'symGap'
                elif dj == -1: name = 'reflector' if (REFL and k == 1) else 'backWall'
                elif dj == 1: name = 'front'
                elif dk == -1: name = 'floor'
                else: name = 'top'
                patches[name].append(f)
# --- rayonnement (RAD=1 : fvDOM couplé) et mur extérieur (Rwall = résistance mur + extérieur [m2K/W], Text [K])
RAD = os.environ.get('RAD') == '1'
Rwall = float(os.environ['Rwall']) if os.environ.get('Rwall') else None
Text = float(os.environ.get("Text", 278.15)); EPS = float(os.environ.get('EPS', 0.9))
P.update(RAD=RAD, Rwall=Rwall, Text=Text, EPS=EPS,
         REFL=REFL, Rfoam=Rfoam, EPS_REFL=EPS_REFL)
SYM = 'symmetryPlane' if RAD else 'symmetry'   # specularRadiation exige symmetryPlane
types = dict(radiator='wall', backWall='wall', floor='wall', top='patch', front='patch',
             symPlate=SYM, symGap=SYM)
if REFL: types['reflector'] = 'wall'
hdr = lambda cls, obj, loc='system': f"""FoamFile
{{
    version 2.0; format ascii; class {cls}; location "{loc}"; object {obj};
}}
"""
os.makedirs(f"{case}/system", exist_ok=True)
with open(f"{case}/system/blockMeshDict", 'w') as fh:
    fh.write(hdr('dictionary', 'blockMeshDict'))
    fh.write("scale 1;\nvertices\n(\n" + "\n".join(f"    ({x:.6f} {y:.6f} {z:.6f})" for x,y,z in verts) + "\n);\n")
    fh.write("blocks\n(\n" + "\n".join("    "+b for b in blocks) + "\n);\nedges ();\nboundary\n(\n")
    for n, fl in patches.items():
        fh.write(f"    {n}\n    {{\n        type {types[n]};\n        faces\n        (\n")
        fh.write("\n".join("            (" + " ".join(map(str, f)) + ")" for f in fl))
        fh.write("\n        );\n    }\n")
    fh.write(");\nmergePatchPairs ();\n")
with open(f"{case}/geom.json", 'w') as fh: json.dump(P, fh, indent=1)
print("blocks:", len(blocks), {k: len(v) for k, v in patches.items()})

# ---------------------------------------------------------------- fichiers du cas
NP = int(os.environ.get('NP', 16))
def W(path, cls, obj, body):
    d = os.path.dirname(f"{case}/{path}"); os.makedirs(d, exist_ok=True)
    with open(f"{case}/{path}", 'w') as fh:
        fh.write(hdr(cls, obj, os.path.basename(d)) + body)
Ta = P['Tamb']
grad = (P['Tin']-P['Tout'])/P['H']
Trad = f"""        type exprFixedValue;   // eau {P['Tin']-273.15:.0f} °C en haut -> {P['Tout']-273.15:.0f} °C en bas, profil linéaire
        value uniform {(P['Tin']+P['Tout'])/2};
        valueExpr #{{ {P['Tout']} + {grad:.6f}*(pos().z() - {P['zb']}) #}};"""
open_bc = dict(
    U="type pressureInletOutletVelocity; value uniform (0 0 0);",
    T=f"type inletOutlet; inletValue uniform {Ta}; value uniform {Ta};",
    p="type calculated; value uniform 1e5;",
    p_rgh="type totalPressure; p0 uniform 1e5; rho rho; value uniform 1e5;",
)
wall_bc = dict(U="type noSlip;", T="type zeroGradient;", p="type calculated; value uniform 1e5;",
               p_rgh="type fixedFluxPressure; value uniform 1e5;")
fields = dict(U=('volVectorField', '[0 1 -1 0 0 0 0]', '(0 0 0)'),
              T=('volScalarField', '[0 0 0 1 0 0 0]', str(Ta)),
              p=('volScalarField', '[1 -1 -2 0 0 0 0]', '1e5'),
              p_rgh=('volScalarField', '[1 -1 -2 0 0 0 0]', '1e5'))
for f, (cls, dim, iv) in fields.items():
    bcs = []
    for n in patches:
        if types[n] in ('symmetry', 'symmetryPlane'): s = f"type {types[n]};"
        elif f == 'T' and n == 'backWall' and Rwall:
            s = (f"type externalWallHeatFluxTemperature; mode coefficient; Ta constant {Text}; h uniform {1/Rwall:.5f};"
                 f" kappaMethod fluidThermo; {'qr qr; qrRelaxation 0.5; ' if RAD else ''}value uniform {Ta};")
        elif f == 'T' and n == 'reflector' and Rwall:
            s = (f"type externalWallHeatFluxTemperature; mode coefficient; Ta constant {Text}; h uniform {1/(Rwall+Rfoam):.5f};"
                 f" kappaMethod fluidThermo; {'qr qr; qrRelaxation 0.5; ' if RAD else ''}value uniform {Ta};")
        elif f == 'T' and n in ('backWall', 'floor') and RAD:   # paroi adiabatique : conduction + rayonnement net = 0
            s = f"type externalWallHeatFluxTemperature; mode flux; q uniform 0; kappaMethod fluidThermo; qr qr; qrRelaxation 0.5; value uniform {Ta};"
        elif types[n] == 'patch': s = open_bc[f]
        elif n == 'radiator' and f == 'T': s = Trad
        else: s = wall_bc[f]
        bcs.append(f"    {n}\n    {{\n        {s}\n    }}")
    W(f"0/{f}", cls, f, f"dimensions {dim};\ninternalField uniform {iv};\nboundaryField\n{{\n" + "\n".join(bcs) + "\n}\n")

if RAD:
    I0 = 5.670e-8*Ta**4/3.141593   # luminance d'équilibre d'une pièce à Tamb (évite le refroidissement parasite au démarrage)
    bcs = []
    for n in patches:
        if types[n] == 'symmetryPlane': s = f"type specularRadiation; patchType symmetryPlane; interpolate true; value uniform {I0:.2f};"
        else: s = f"type greyDiffusiveRadiation; value uniform {I0:.2f};"
        bcs.append(f"    {n}\n    {{\n        {s}\n    }}")
    W("0/IDefault", 'volScalarField', 'IDefault', f"dimensions [1 0 -3 0 0 0 0];\ninternalField uniform {I0:.2f};" + "\nboundaryField\n{\n" + "\n".join(bcs) + "\n}\n")
    W("constant/radiationProperties", 'dictionary', 'radiationProperties', f"""radiation on;
radiationModel fvDOM;
fvDOMCoeffs {{ nPhi {os.environ.get('NPHI', 3)}; nTheta {os.environ.get('NTHETA', 4)}; tolerance 1e-3; maxIter 3; }}
solverFreq 20;
absorptionEmissionModel none;
scatterModel none;
sootModel none;
""")
    em = lambda e: f"{{ type opaqueDiffusive; wallAbsorptionEmissionModel {{ type constantAbsorption; absorptivity {e}; emissivity {e}; }} }}"
    refl_bc = f"reflector {em(EPS_REFL)}\n" if REFL else ""
    W("constant/boundaryRadiationProperties", 'dictionary', 'boundaryRadiationProperties',
      f"radiator {em(EPS)}\nbackWall {em(0.9)}\n{refl_bc}floor {em(0.9)}\n\"(front|top)\" {em(1.0)}\n\"sym.*\" {em(0.0)}\n")
else:
    W("constant/radiationProperties", 'dictionary', 'radiationProperties', "radiation off;\nradiationModel none;\n")
W("constant/g", 'uniformDimensionedVectorField', 'g', "dimensions [0 1 -2 0 0 0 0];\nvalue (0 0 -9.81);\n")
W("constant/turbulenceProperties", 'dictionary', 'turbulenceProperties', "simulationType laminar;\n")
W("constant/thermophysicalProperties", 'dictionary', 'thermophysicalProperties', """thermoType
{
    type heRhoThermo; mixture pureMixture; transport const; thermo hConst;
    equationOfState perfectGas; specie specie; energy sensibleEnthalpy;
}
mixture   // air sec ~25 °C
{
    specie { molWeight 28.96; }
    thermodynamics { Cp 1006; Hf 0; }
    transport { mu 1.84e-05; Pr 0.71; }
}
""")
W("system/controlDict", 'dictionary', 'controlDict', f"""application buoyantSimpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime {os.environ.get('ENDTIME', 4000)};
deltaT 1; writeControl timeStep; writeInterval 100; purgeWrite 2;
writeFormat binary; writePrecision 8; timeFormat general; runTimeModifiable true;
functions
{{
    wallHeatFlux
    {{
        type wallHeatFlux; libs (fieldFunctionObjects);
        patches (radiator backWall floor{(' reflector' if REFL else '')}); writeControl timeStep; writeInterval 500;
        log true;
    }}
    radiatorFlux   // intégrale du flux pariétal [W] sur la demi-tranche
    {{
        type surfaceFieldValue; libs (fieldFunctionObjects);
        regionType patch; name radiator; fields (wallHeatFlux);
        writeFields false; writeControl timeStep; writeInterval 10; log false;
        operation areaIntegrate;
    }}
    wallFlux   // flux pariétal total sur le mur et le sol [W, demi-tranche]
    {{
        type surfaceFieldValue; libs (fieldFunctionObjects);
        regionType patch; name backWall; fields (wallHeatFlux);
        writeFields false; writeControl timeStep; writeInterval 10; log false;
        operation areaIntegrate;
    }}
    {('reflectorFlux { type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name reflector; fields (wallHeatFlux); writeFields false; writeControl timeStep; writeInterval 10; log false; operation areaIntegrate; }' if REFL else '')}
    floorFlux
    {{
        type surfaceFieldValue; libs (fieldFunctionObjects);
        regionType patch; name floor; fields (wallHeatFlux);
        writeFields false; writeControl timeStep; writeInterval 10; log false;
        operation areaIntegrate;
    }}
    {'qrRad { type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name radiator; fields (qr); writeFields false; writeControl timeStep; writeInterval 10; log false; operation areaIntegrate; }' if RAD else ''}
    {'qrWall { type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name backWall; fields (qr); writeFields false; writeControl timeStep; writeInterval 10; log false; operation areaIntegrate; }' if RAD else ''}
    {'qrReflector { type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name reflector; fields (qr); writeFields false; writeControl timeStep; writeInterval 10; log false; operation areaIntegrate; }' if (RAD and REFL) else ''}
    massOut
    {{
        type surfaceFieldValue; libs (fieldFunctionObjects);
        regionType patch; name top; operation sum; fields (phi);
        writeFields false; writeControl timeStep; writeInterval 10; log false;
    }}
}}
""")
W("system/fvSchemes", 'dictionary', 'fvSchemes', """ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div(phi,h) bounded Gauss linearUpwind grad(h);
    div(phi,K) bounded Gauss linear;
    div(Ji,Ii_h) bounded Gauss upwind;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes { default corrected; }
""")
W("system/fvSolution", 'dictionary', 'fvSolution', """solvers
{
    p_rgh { solver GAMG; smoother DICGaussSeidel; tolerance 1e-8; relTol 0.01; }
    "(U|h)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-9; relTol 0.1; }
    "Ii.*" { solver GAMG; smoother symGaussSeidel; tolerance 1e-4; relTol 0; maxIter 5; nPostSweeps 1; }
}
SIMPLE
{
    momentumPredictor yes; nNonOrthogonalCorrectors 0; pRefCell 0; pRefValue 1e5;
    residualControl { p_rgh 1e-6; U 1e-6; h 1e-7; }
}
relaxationFactors
{
    fields { rho 1.0; p_rgh 0.7; }
    equations { U 0.5; h 0.7; }
}
""")
W("system/decomposeParDict", 'dictionary', 'decomposeParDict', f"numberOfSubdomains {NP};\nmethod scotch;\n")
