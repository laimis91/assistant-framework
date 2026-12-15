#!/usr/bin/env bash
set -euo pipefail

harness="$1"
original_home="$2"
override_home="$3"
cleanup_path="$4"

export CODEX_HOME="$original_home"
source "$harness"
export CODEX_HOME="$override_home"
p0p4_register_cleanup "$cleanup_path"
rm() { return 1; }
:
