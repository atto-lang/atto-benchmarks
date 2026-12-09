#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
command -v z3 >/dev/null || { echo 'NOT_EXECUTED: z3 unavailable' >&2; exit 2; }
for model in graph arithmetic; do
  output=$(z3 -T:15 "$root/$model.smt2")
  if [[ "$model" == graph ]]; then
    expected=$(printf 'unsat\nunsat\nunsat\nsat\nsat\n')
  else
    expected=$(printf 'unsat\nunsat\nunsat\nunsat\nsat\nsat\n')
  fi
  [[ "$output" == "$expected" ]] || { printf 'FAIL %s\n%s\n' "$model" "$output" >&2; exit 1; }
  printf 'PASS %s\n%s\n' "$model" "$output"
done
