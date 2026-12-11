#!/usr/bin/env python3
"""Cas OpenFOAM « demi-motif ventilateur » : 5 éléments (5 pas = 150 mm) entre 2 plans de symétrie,
x=0 au centre d'un ventilateur, x=5p à mi-distance entre deux ventilateurs (3 ventilateurs / 900 mm).
Turbulence k-omega SST (bas Reynolds). Usage: FAN=1|0 make_fan_case.py <cas>
Étapes ensuite : blockMesh, topoSet, createBaffles -overwrite, cp -r 0.orig 0, decomposePar, solveur."""
import sys, os, math
case = sys.argv[1]; FAN = os.environ.get('FAN', '1') == '1'
NP = int(os.environ.get('NP', 18))
RES = float(os.environ.get('RES', 1.0))   # facteur de finesse du maillage (1 = fin, 0.55 = rapide)
r = lambda n: max(2, round(n*RES))
E = lambda k, d: float(os.environ.get(k, d))
p, t = E('pitch', 0.030), E('t', 0.010)   # pas 30 mm à l'axe, épaisseur 10 mm
yb = E('gapWall', 0.040)                  # 40 mm entre le mur et l'arrière des ailettes
yf = yb + E('depth', 0.113)               # profondeur des ailettes 113 mm
zb, zt = 0.12, 0.92            # bas / haut des éléments
zc, hw = 0.75, 0.081           # centre ventilateur, demi-largeur du boîtier (162 mm)
yh = yf + 0.025                # face avant du boîtier (25 mm d'épaisseur)
Ro, Ri, Uf = 0.065, 0.0225, 1.4  # ouverture annulaire mesurée et vitesse mesurée
Tin, Tout, Ta = 313.15, 308.15, 293.15
# --- points de coupe et cellules par tranche
X, NX, GX, solidX = [0.0], [], [], []
for k in range(6):
    c = k*p
    segs = []
    if k == 0: segs = [(c+t/2, r(3), '1', True)]
    else:
        segs = [(c-t/2, r(20), '((0.5 0.5 4)(0.5 0.5 0.25))', False)]
        segs += [(c+t/2, r(6), '1', True)] if k < 5 else [(c, r(3), '1', True)]
    for xe, n, g, s in segs:
        X.append(xe); NX.append(n); GX.append(g); solidX.append(s)
Y = [0, yb, yf, yh, 0.8]; NY = [r(n) for n in (16, 36, 10, 45)]
GY = ['((0.5 0.5 3)(0.5 0.5 0.333))', '((0.5 0.5 4)(0.5 0.5 0.25))', '1', '20']
Z = [0, zb, zc-hw, zc+hw, zt, 2.0]; NZ = [r(n) for n in (14, 80, 40, 16, 55)]
GZ = ['0.2', '((0.5 0.5 2)(0.5 0.5 1))', '1', '1', '12']
nx, ny, nz = len(X), len(Y), len(Z)
def vid(i, j, k): return i + nx*(j + ny*k)
def solid(i, j, k): return solidX[i] and j == 1 and k in (1, 2, 3)
def inside(i, j, k): return 0 <= i < nx-1 and 0 <= j < ny-1 and 0 <= k < nz-1 and not solid(i, j, k)
verts = [(X[i], Y[j], Z[k]) for k in range(nz) for j in range(ny) for i in range(nx)]
blocks = []; pt = {n: [] for n in ['radiator', 'backWall', 'floor', 'top', 'front', 'symFan', 'symMid']}
for k in range(nz-1):
    for j in range(ny-1):
        for i in range(nx-1):
            if solid(i, j, k): continue
            v = [vid(i,j,k), vid(i+1,j,k), vid(i+1,j+1,k), vid(i,j+1,k), vid(i,j,k+1), vid(i+1,j,k+1), vid(i+1,j+1,k+1), vid(i,j+1,k+1)]
            blocks.append(f"hex ({' '.join(map(str, v))}) ({NX[i]} {NY[j]} {NZ[k]}) simpleGrading ({GX[i]} {GY[j]} {GZ[k]})")
            F = {(-1,0,0): (v[0],v[4],v[7],v[3]), (1,0,0): (v[1],v[2],v[6],v[5]), (0,-1,0): (v[0],v[1],v[5],v[4]),
                 (0,1,0): (v[3],v[7],v[6],v[2]), (0,0,-1): (v[0],v[3],v[2],v[1]), (0,0,1): (v[4],v[5],v[6],v[7])}
            for (di, dj, dk), f in F.items():
                a, b, c = i+di, j+dj, k+dk
                if inside(a, b, c): continue
                if 0 <= a < nx-1 and 0 <= b < ny-1 and 0 <= c < nz-1: n = 'radiator'
                elif di == -1: n = 'symFan'
                elif di == 1: n = 'symMid'
                elif dj == -1: n = 'backWall'
                elif dj == 1: n = 'front'
                elif dk == -1: n = 'floor'
                else: n = 'top'
                pt[n].append(f)
types = dict(radiator='wall', backWall='wall', floor='wall', top='patch', front='patch', symFan='symmetry', symMid='symmetry')
def W(path, obj, body, cls='dictionary'):
    os.makedirs(os.path.dirname(f'{case}/{path}'), exist_ok=True)
    open(f'{case}/{path}', 'w').write(f'FoamFile {{ version 2.0; format ascii; class {cls}; object {obj}; }}\n' + body)
W('system/blockMeshDict', 'blockMeshDict', 'scale 1;\nvertices\n(\n' + '\n'.join(f'({a:.6f} {b:.6f} {c:.6f})' for a, b, c in verts)
  + '\n);\nblocks\n(\n' + '\n'.join(blocks) + '\n);\nedges ();\nboundary\n(\n'
  + ''.join(f'{n}\n{{\ntype {types[n]};\nfaces\n(\n' + '\n'.join('(' + ' '.join(map(str, f)) + ')' for f in fl) + '\n);\n}\n' for n, fl in pt.items())
  + ');\nmergePatchPairs ();\n')
e = 2e-4
W('system/topoSetDict', 'topoSetDict', f"""actions
(
 {{ name hs; type faceSet; action new; source boxToFace; box (-1 {yh-e} {zc-hw-e}) ({hw+e} {yh+e} {zc+hw+e}); }}
 {{ name hs; type faceSet; action subtract; source cylinderAnnulusToFace; point1 (0 {yh-e} {zc}); point2 (0 {yh+e} {zc}); outerRadius {Ro}; innerRadius {Ri}; }}
 {{ name hs; type faceSet; action add; source boxToFace; box ({hw-e} {yf-e} {zc-hw-e}) ({hw+e} {yh+e} {zc+hw+e}); }}
 {{ name hs; type faceSet; action add; source boxToFace; box (-1 {yf-e} {zc-hw-e}) ({hw+e} {yh+e} {zc-hw+e}); }}
 {{ name hs; type faceSet; action add; source boxToFace; box (-1 {yf-e} {zc+hw-e}) ({hw+e} {yh+e} {zc+hw+e}); }}
 {{ name housingFaces; type faceZoneSet; action new; source setToFaceZone; faceSet hs; }}
 {{ name fs; type cellSet; action new; source cylinderAnnulusToCell; point1 (0 {yf+0.004} {zc}); point2 (0 {yh-0.002} {zc}); outerRadius {Ro}; innerRadius {Ri}; }}
 {{ name fanZone; type cellZoneSet; action new; source setToCellZone; set fs; }}
);
""")
W('system/createBafflesDict', 'createBafflesDict', """internalFacesOnly true;
baffles
{
    housing
    {
        type faceZone; zoneName housingFaces;
        patches { master { name housing; type wall; } slave { name housing; type wall; } }
    }
}
""")
grad = (Tin-Tout)/(zt-zb)
wallT = {'radiator': f'type exprFixedValue; value uniform {(Tin+Tout)/2}; valueExpr #{{ {Tout} + {grad:.6f}*(pos().z() - {zb}) #}};'}
openbc = dict(U='type pressureInletOutletVelocity; value uniform (0 0 0);', T=f'type inletOutlet; inletValue uniform {Ta}; value uniform {Ta};',
              p='type calculated; value uniform 1e5;', p_rgh='type totalPressure; p0 uniform 1e5; rho rho; value uniform 1e5;',
              k='type inletOutlet; inletValue uniform 1e-4; value uniform 1e-4;', omega='type inletOutlet; inletValue uniform 1; value uniform 1;',
              nut='type calculated; value uniform 0;', alphat='type calculated; value uniform 0;')
wallbc = dict(U='type noSlip;', T='type zeroGradient;', p='type calculated; value uniform 1e5;', p_rgh='type fixedFluxPressure; value uniform 1e5;',
              k='type kLowReWallFunction; value uniform 1e-10;', omega='type omegaWallFunction; value uniform 1;',
              nut='type nutLowReWallFunction; value uniform 0;', alphat='type compressible::alphatWallFunction; Prt 0.85; value uniform 0;')
dims = dict(U=('volVectorField', '[0 1 -1 0 0 0 0]', '(0 0 0)'), T=('volScalarField', '[0 0 0 1 0 0 0]', Ta), p=('volScalarField', '[1 -1 -2 0 0 0 0]', '1e5'),
            p_rgh=('volScalarField', '[1 -1 -2 0 0 0 0]', '1e5'), k=('volScalarField', '[0 2 -2 0 0 0 0]', '1e-4'),
            omega=('volScalarField', '[0 0 -1 0 0 0 0]', '1'), nut=('volScalarField', '[0 2 -1 0 0 0 0]', '0'), alphat=('volScalarField', '[1 -1 -1 0 0 0 0]', '0'))
allp = list(pt) + ['housing']
for f, (cls, dim, iv) in dims.items():
    b = []
    for n in allp:
        typ = types.get(n, 'wall')
        s = 'type symmetry;' if typ == 'symmetry' else openbc[f] if typ == 'patch' else (wallT[n] if (f == 'T' and n in wallT) else wallbc[f])
        b.append(f'    {n} {{ {s} }}')
    W(f'0.orig/{f}', f, f'dimensions {dim};\ninternalField uniform {iv};\nboundaryField\n{{\n' + '\n'.join(b) + '\n}\n', cls)
W('constant/g', 'g', 'dimensions [0 1 -2 0 0 0 0];\nvalue (0 0 -9.81);\n', 'uniformDimensionedVectorField')
W('constant/turbulenceProperties', 'turbulenceProperties', 'simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }\n')
W('constant/thermophysicalProperties', 'thermophysicalProperties', """thermoType { type heRhoThermo; mixture pureMixture; transport const; thermo hConst;
    equationOfState perfectGas; specie specie; energy sensibleEnthalpy; }
mixture { specie { molWeight 28.96; } thermodynamics { Cp 1006; Hf 0; } transport { mu 1.84e-05; Pr 0.71; } }
""")
if FAN:
    W('constant/fvOptions', 'fvOptions', f"""fan   // air aspiré entre les ailettes et soufflé vers la pièce, {Uf} m/s mesurés sur l'anneau {2*Ro*1000:.0f}/{2*Ri*1000:.0f} mm
{{
    type meanVelocityForce; selectionMode cellZone; cellZone fanZone; fields (U);
    Ubar (0 {Uf} 0);
}}
""")
W('system/controlDict', 'controlDict', f"""application buoyantSimpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime {os.environ.get('ENDTIME', 3000)};
deltaT 1; writeControl timeStep; writeInterval 100; purgeWrite 2; writeFormat binary; writePrecision 8; timeFormat general; runTimeModifiable true;
functions
{{
    wallHeatFlux {{ type wallHeatFlux; libs (fieldFunctionObjects); patches (radiator); writeControl timeStep; writeInterval 500; }}
    radiatorFlux {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name radiator; operation areaIntegrate;
        fields (wallHeatFlux); writeFields false; writeControl timeStep; writeInterval 10; log false; }}
    fanU {{ type volFieldValue; libs (fieldFunctionObjects); regionType all; operation max; fields (U); writeFields false;
        writeControl timeStep; writeInterval 10; log false; }}
}}
""")
W('system/fvSchemes', 'fvSchemes', """ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div(phi,h) bounded Gauss linearUpwind default;
    div(phi,K) bounded Gauss linear;
    div(phi,k) bounded Gauss upwind;
    div(phi,omega) bounded Gauss upwind;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes { default corrected; }
wallDist { method meshWave; }
""")
W('system/fvSolution', 'fvSolution', """solvers
{
    p_rgh { solver GAMG; smoother DICGaussSeidel; tolerance 1e-8; relTol 0.01; }
    "(U|h|k|omega)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-9; relTol 0.1; }
}
SIMPLE { momentumPredictor yes; nNonOrthogonalCorrectors 0; pRefCell 0; pRefValue 1e5; residualControl { p_rgh 1e-7; U 1e-7; h 1e-8; } }
relaxationFactors { fields { rho 1.0; p_rgh 0.7; } equations { U 0.5; h 0.7; "(k|omega)" 0.5; } }
""")
W('system/decomposeParDict', 'decomposeParDict', f'numberOfSubdomains {NP};\nmethod scotch;\n')
W('system/postDict', 'postDict', """functions
{
    chanFlow { type surfaceFieldValue; libs (fieldFunctionObjects); regionType sampledSurface; name chan; writeFields false;
        sampledSurfaceDict { type cuttingPlane; planeType pointAndNormal; pointAndNormalDict { point (0 0 0.90); normal (0 0 1); }
            bounds (-1 %.4f 0.85) (1 %.4f 0.95); interpolate true; }
        operation areaNormalIntegrate; fields (U); }
}
""" % (yb-1e-3, yf+1e-3))
open(f'{case}/case.foam', 'w').close()
print('blocs', len(blocks), 'cellules ~', sum(NX[b] for b in range(nx-1)) * sum(NY) * sum(NZ))
