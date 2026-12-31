#!/bin/bash
set -eu
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
exec timeout -k 5s 180s python3.12 -I -B "$(dirname "$0")/proof.py" "$@"
