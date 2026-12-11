#!/bin/bash
# Lance une commande OpenFOAM dans le dossier courant : installation native si elle est
# chargée dans l'environnement, sinon image Docker OpenFOAM v2606.
# Variables : OF_IMAGE (image Docker), CPUSET (cœurs réservés, ex. 0-7)
if command -v buoyantSimpleFoam >/dev/null; then exec bash -c "$*"; fi
exec docker run --rm ${CPUSET:+--cpuset-cpus=$CPUSET} -u "$(id -u):$(id -g)" -v "$PWD":/work -w /work \
  "${OF_IMAGE:-opencfd/openfoam-run:2606}" \
  bash -c "source /usr/lib/openfoam/openfoam*/etc/bashrc; cd /work; $*"
