#!/bin/bash
# Maille et calcule un ou plusieurs cas, l'un après l'autre.
#   NP=8 ./scripts/run_case.sh murR4_40-35 [autre_cas ...]
# cases/<cas> n'est jamais modifié : le calcul se fait dans runs/<cas>.
# Variables : NP (processus MPI, défaut 8), ENDTIME (itérations, défaut : valeur du cas)
set -eu
cd "$(dirname "$0")/.."
ROOT=$PWD; NP=${NP:-8}
[ $# -gt 0 ] || { echo "Usage : $0 <cas> [...]"; echo "Cas :"; ls cases; exit 1; }
for name in "$@"; do
  SRC=$ROOT/cases/$name; C=$ROOT/runs/$name
  [ -d "$SRC" ] || { echo "Cas inconnu : $name"; exit 1; }
  [ ! -e "$C" ] || { echo "$C existe déjà : le supprimer ou le renommer pour relancer."; exit 1; }
  mkdir -p "$ROOT/runs"; cp -r "$SRC" "$C"; cd "$C"
  sed -i "s/numberOfSubdomains [0-9]*;/numberOfSubdomains $NP;/" system/decomposeParDict
  if [ -n "${ENDTIME:-}" ]; then   # champs écrits à la dernière itération
    sed -i "s/ endTime [0-9]*;/ endTime $ENDTIME;/; s/writeInterval 100; purgeWrite/writeInterval $ENDTIME; purgeWrite/" system/controlDict
  fi
  echo "$(date +%T) $name : maillage"
  "$ROOT/scripts/of.sh" "blockMesh > log.blockMesh 2>&1"
  if [ "$name" = ventilateur_avec ]; then   # boîtier du ventilateur = parois internes
    "$ROOT/scripts/of.sh" "topoSet > log.topoSet 2>&1 && createBaffles -overwrite > log.createBaffles 2>&1"
  fi
  [ -d 0 ] || cp -r 0.orig 0
  "$ROOT/scripts/of.sh" "decomposePar > log.decomposePar 2>&1"
  echo "$(date +%T) $name : calcul sur $NP processus (suivi : tail -f runs/$name/log.solver)"
  "$ROOT/scripts/of.sh" "mpirun -np $NP buoyantSimpleFoam -parallel > log.solver 2>&1"
  "$ROOT/scripts/of.sh" "reconstructPar -latestTime -fields '(T U p p_rgh wallHeatFlux qr)' > log.reconstructPar 2>&1"
  echo "$(date +%T) $name : terminé, $(grep -a '^Time =' log.solver | tail -1)"
  cd "$ROOT"
done
