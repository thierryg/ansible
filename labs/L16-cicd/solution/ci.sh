#!/usr/bin/env bash
# One entry point for the CI system and for the engineer.
set -euo pipefail
cd "$(dirname "$0")"
out=${CI_OUTPUT_DIR:-/tmp/lab16}
mkdir -p "$out"

case ${1:-} in
lint)
  yamllint --strict -d '{extends: default, rules: {line-length: {max: 140}}}' site.yml
  ansible-lint --offline --profile production site.yml
  ansible-playbook --syntax-check site.yml
  ;;
plan)
  ansible-playbook --check --diff site.yml | tee "$out/plan.txt"
  ;;
apply)
  ansible-playbook --diff site.yml
  ansible-playbook site.yml | tee "$out/second-run.txt"
  if grep -E 'changed=[1-9]' "$out/second-run.txt"; then
    echo "apply: the second run changed something" >&2
    exit 1
  fi
  ;;
drift)
  export ANSIBLE_CALLBACK_RESULT_FORMAT=json ANSIBLE_STDOUT_CALLBACK=ansible.posix.json
  ansible-playbook --check --diff site.yml > "$out/drift.json"
  drifted=$(jq '[.stats[].changed] | add' "$out/drift.json")
  echo "drift: $drifted task(s) out of the declared state"
  [ "$drifted" -eq 0 ] || exit 2
  ;;
*)
  echo "usage: ci.sh lint|plan|apply|drift" >&2
  exit 64
  ;;
esac
