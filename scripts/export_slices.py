# Coupes CSV d'un calcul terminé (ParaView) : pvpython scripts/export_slices.py <runs/cas> <dossier_csv>
import os, sys
from paraview.simple import *
case, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True); open(case + '/case.foam', 'a').close()
r = OpenFOAMReader(FileName=case + '/case.foam'); r.MeshRegions = ['internalMesh']
r.CellArrays = ['T', 'U']; r.UpdatePipelineInformation(); t = max(r.TimestepValues)
def cut(x, name):
    sl = Slice(Input=r); sl.SliceType.Origin = [x, 0, 0]; sl.SliceType.Normal = [1, 0, 0]
    cc = CellCenters(Input=sl); cc.UpdatePipeline(t)
    SaveData(f'{out}/{name}.csv', proxy=cc, PointDataArrays=['T', 'U'])
if os.path.isdir(case + '/0.orig'):      # cas ventilateur
    cut(0.0145, 'yz_centre'); cut(0.1305, 'yz_entre')
else:
    cut(0.0100, 'yz_canal')              # milieu du canal entre deux ailettes
