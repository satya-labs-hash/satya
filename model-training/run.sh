#!/bin/bash
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "Usage: bash run.sh UPSTREAM_CHECKOUT LOCAL_BASE_MODEL NEW_RUN_DIRECTORY" >&2
  exit 2
fi

here="$(cd "$(dirname "$0")" && pwd)"
upstream="$1"
model="$2"
run="$3"
python="${SATYA_PYTHON:-python3}"

mkdir -p "$(dirname "$run")"
mkdir "$run"

"$python" "$here/prepare.py" "$upstream" "$run/data"
"$python" -m mlx_lm lora \
  --model "$model" --data "$run/data" --train --mask-prompt \
  --adapter-path "$run/adapter" --seed 17 --num-layers 8 \
  --batch-size 4 --max-seq-length 640 --iters "${SATYA_ITERS:-384}" \
  --learning-rate 0.0001 --steps-per-report 10 --steps-per-eval 50 \
  --val-batches 16 --save-every 50

"$python" "$here/evaluate.py" "$model" "$run/data" "$run/adapter" "$run/eval"
