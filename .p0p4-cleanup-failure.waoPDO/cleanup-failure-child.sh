#!/usr/bin/env bash
set -euo pipefail

harness="$1"
original_home="$2"
override_home="$3"
state_file="$4"
rm_log="$5"
shift 5

export CODEX_HOME="$original_home"
source "$harness"
export CODEX_HOME="$override_home"
p0p4_register_cleanup "$@"
rm_calls=0
rm() {
    local path="${!#}"
    rm_calls=$((rm_calls + 1))
    printf '%s\n' "$path" >>"$rm_log"
    [[ "$rm_calls" -ne 1 ]]
}
trap 'if [[ -n "${CODEX_HOME+x}" ]]; then printf "set:%s\\n" "$CODEX_HOME" >"$state_file"; else printf "unset\\n" >"$state_file"; fi' EXIT
p0p4_cleanup
