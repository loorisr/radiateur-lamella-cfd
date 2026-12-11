# Flux par face du radiateur et coupes horizontales (ParaView), cas à rayonnement couplé :
#   pvpython scripts/export_radiator.py <runs/cas> <dossier_csv>
import json, os, sys
from paraview.simple import *
case, out = sys.argv[1], sys.argv[2]
g = json.load(open(case + '/geom.json'))
os.makedirs(out, exist_ok=True); open(case + '/case.foam', 'a').close()
r = OpenFOAMReader(FileName=case + '/case.foam'); r.UpdatePipelineInformation()
t = max(r.TimestepValues)
r.MeshRegions = ['internalMesh', 'patch/radiator']; r.CellArrays = ['T', 'U', 'wallHeatFlux', 'qr']
r.UpdatePipeline(t)
def save(src, name, arrays):
    size = CellSize(Input=src); size.ComputeArea = 1
    cc = CellCenters(Input=size); cc.UpdatePipeline(t)
    SaveData(f'{out}/{name}.csv', proxy=cc, PointDataArrays=arrays + ['Area'])
wall = ExtractBlock(Input=r); wall.Selectors = ['/Root/boundary/radiator']
save(wall, 'radiateur', ['wallHeatFlux', 'qr'])
vol = ExtractBlock(Input=r); vol.Selectors = ['/Root/internalMesh']
for z, name in ((g['zb'] + g['H']/2 + 1e-4, 'mi_hauteur'), (g['zb'] + g['H'] - 0.02 + 1e-4, 'sortie')):
    sl = Slice(Input=vol); sl.SliceType.Origin = [0, 0, z]; sl.SliceType.Normal = [0, 0, 1]
    sl.Triangulatetheslice = 0
    save(sl, name, ['T', 'U'])
