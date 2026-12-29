#!/usr/bin/env bash
# Drive the lab platform. "make help" shows the matching targets.
set -euo pipefail
cd "$(dirname "$0")"
LAB_UID=$(id -u)
export LAB_UID
state=.state
nodes=(bastion web1 web2 web3 lb1 iso1 db1 edge1 edge2 edge3)

compose() { docker compose --progress quiet -f compose.yml "$@"; }
on_control() { compose exec -T control "$@"; }

# Generate one user key, and one host key for each node. Git ignores .state/.
keys() {
  [ -e "$state/ssh/known_hosts" ] && return
  umask 077
  mkdir -p "$state/ssh"
  ssh-keygen -q -t ed25519 -N '' -C lab -f "$state/ssh/id_ed25519"
  for host in "${nodes[@]}"; do
    mkdir -p "$state/hosts/$host"
    ssh-keygen -q -t ed25519 -N '' -C "$host" -f "$state/hosts/$host/hostkey"
    cp "$state/ssh/id_ed25519.pub" "$state/hosts/$host/authorized_keys"
    touch "$state/hosts/$host/ready"
    echo "$host $(cut -d' ' -f1,2 "$state/hosts/$host/hostkey.pub")"
  done > "$state/known_hosts.new"
  mv "$state/known_hosts.new" "$state/ssh/known_hosts"
}

# Stream the keys to the nodes given as arguments.
push_keys() {
  for host in "$@"; do
    # The file "ready" is last: the node starts when it appears.
    tar -C "$state/hosts/$host" -c hostkey hostkey.pub authorized_keys ready \
      | compose exec -T -u 0 "$host" tar -C /lab --no-same-owner -x &
  done
  wait
}

# Copy the labs and the examples to the control node, and delete what left the repository.
sync() {
  tar -C ../.. --exclude=.state --exclude=__pycache__ -c labs examples .ansible-lint .ansible-lint-ignore .yamllint \
    | on_control sh -c 'rm -rf /course/labs /course/examples && tar -C /course -x'
}

# Compose sometimes recreates the bastion with one of its two networks only: attach the other.
attach_bastion() {
  local id net name
  id=$(compose ps -q bastion)
  for net in mgmt isolated; do
    name=$(docker network ls --format '{{.Name}}' \
      --filter "label=com.docker.compose.project=${COMPOSE_PROJECT_NAME:-ansible-course}" \
      --filter "label=com.docker.compose.network=$net")
    docker inspect "$id" --format '{{range $n, $_ := .NetworkSettings.Networks}}{{$n}} {{end}}' \
      | grep -qw -- "$name" || docker network connect --alias bastion "$name" "$id"
  done
}

wait_ready() {
  # shellcheck disable=SC2016  # the variables belong to the control node
  on_control sh -c '
    for n in $(seq 25); do
      ansible "linux:!isolated" -m ansible.builtin.ping >/dev/null 2>&1 &&
      ansible edge -m ansible.builtin.raw -a true >/dev/null 2>&1 && exit 0
      sleep 1
    done
    echo "lab: some nodes do not answer:" >&2
    ansible "linux:edge:!isolated" -m ansible.builtin.raw -a true
    echo "lab: a node that refuses connections can mean that fs.inotify.max_user_instances is too low" >&2
    exit 1'
}

up() {
  keys
  compose up -d --quiet-pull
  attach_bastion
  tar -C "$state/ssh" -c id_ed25519 id_ed25519.pub known_hosts | on_control tar -C /lab/ssh -x
  push_keys "${nodes[@]}"
  sync
  wait_ready
  echo "lab: ready. Open a shell with: make lab-shell"
}

lab_dir() {
  local found
  found=$(cd .. && ls -d "L$1"-* 2>/dev/null) || { echo "lab: no lab '$1'" >&2; exit 2; }
  echo "$found"
}

# Recreate the targets, then run the preparation of the lab, if it has one.
reset() {
  local dir
  dir=$(lab_dir "$1")
  compose up -d --force-recreate --timeout 1 "${nodes[@]}" bao
  attach_bastion
  push_keys "${nodes[@]}"
  on_control sh -c 'rm -rf ~/.ansible /tmp/lab* /tmp/ansible*'
  sync
  wait_ready
  on_control sh -c "cd /course/labs/$dir && if [ -x prepare.sh ]; then ./prepare.sh; fi"
  echo "lab: $dir is ready"
}

verify() {
  local dir
  dir=$(lab_dir "$1")
  sync
  on_control sh -c "cd /course/labs/$dir && ansible-playbook verify.yml -e work=${2:-start}"
}

# For the trainer: verify.yml must fail before the solution, and pass after it.
test_lab() {
  local dir
  dir=$(lab_dir "$1")
  reset "$1"
  if on_control sh -c "cd /course/labs/$dir && ansible-playbook verify.yml -e work=start" > "$state/L$1-start.log" 2>&1; then
    echo "L$1: FAIL, verify.yml passes on the start state" >&2
    return 1
  fi
  on_control sh -c "cd /course/labs/$dir/solution && if [ -x run.sh ]; then ./run.sh; else ansible-playbook site.yml; fi"
  on_control sh -c "cd /course/labs/$dir && ansible-playbook verify.yml -e work=solution"
  echo "L$1: PASS"
}

case ${1:-} in
  up) up ;;
  sync) sync ;;
  reset) reset "${2:?lab number, for example 05}" ;;
  verify) verify "${2:?lab number, for example 05}" ;;
  test) test_lab "${2:?lab number, for example 05}" ;;
  shell) sync; docker compose -f compose.yml exec control bash ;;
  build) compose build ;;
  down) compose down --volumes ;;
  clean) compose down --volumes --rmi all; rm -rf "$state" ;;
  *) echo "usage: lab.sh up|sync|shell|reset NN|verify NN|test NN|build|down|clean" >&2; exit 2 ;;
esac
