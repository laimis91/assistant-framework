#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
SOURCE_DIR="${OPERATING_GUIDANCE_SOURCE_DIR:-$REPO_ROOT/tools/progress}"
SKILLS_DIR="${OPERATING_GUIDANCE_SKILLS_DIR:-$REPO_ROOT/skills}"
ALWAYS_ON=always-on.md
START_MARKER='<!-- always-on:start -->'
END_MARKER='<!-- always-on:end -->'
SHARED_FILES=(decision-stops.md unattended-runs.md operating-guidance.md request-alignment.md repeated-work.md wire-boundary.md)

# The shared files a skill gets in references/. Add a file only to a skill whose text says when to open it.
files_for() {
    local files="decision-stops.md unattended-runs.md operating-guidance.md"
    case "$1" in
        assistant-workflow) files+=" request-alignment.md repeated-work.md wire-boundary.md" ;;
        assistant-research|assistant-review) files+=" request-alignment.md repeated-work.md" ;;
        assistant-docs|assistant-product-spec) files+=" request-alignment.md" ;;
        assistant-debugging|assistant-skill-creator|assistant-tdd) files+=" repeated-work.md" ;;
    esac
    printf '%s' "$files"
}

usage() {
    cat <<'USAGE'
Usage: sync-operating-guidance.sh --apply|--check

Keep the shared rules in every skill the same as the canonical files in tools/progress/:
- the text of always-on.md, its heading included, stands between the always-on markers near the top of each SKILL.md;
- the files that files_for names for a skill are copied to its references/, and no others stay there.
Edit only the canonical files, then run --apply.
USAGE
}

die() {
    echo "Error: $1" >&2
    exit 1
}

for name in "$ALWAYS_ON" "${SHARED_FILES[@]}"; do
    grep -q '[^[:space:]]' "$SOURCE_DIR/$name" 2>/dev/null \
        || die "canonical file is missing, unreadable or empty: $SOURCE_DIR/$name"
done
[[ -d "$SKILLS_DIR" ]] || die "skills directory is missing: $SKILLS_DIR"

skill_dirs=()
for skill_file in "$SKILLS_DIR"/*/SKILL.md; do
    [[ -f "$skill_file" ]] && skill_dirs+=("$(dirname "$skill_file")")
done
[[ ${#skill_dirs[@]} -gt 0 ]] || die "no skills found under $SKILLS_DIR"

# Exactly one start marker, then exactly one end marker, each alone on its line.
has_markers() {
    awk -v start="$START_MARKER" -v end="$END_MARKER" '
        $0 == start { starts++; if (ends) bad = 1 }
        $0 == end { ends++; if (!starts) bad = 1 }
        END { exit !(starts == 1 && ends == 1 && !bad) }
    ' "$1"
}

with_always_on() {
    awk -v start="$START_MARKER" -v end="$END_MARKER" -v source="$SOURCE_DIR/$ALWAYS_ON" '
        $0 == start { print; while ((got = (getline line < source)) > 0) print line; if (got < 0) exit 1; close(source); inside = 1; next }
        $0 == end { inside = 0 }
        !inside { print }
    ' "$1"
}

for skill_dir in "${skill_dirs[@]}"; do
    for name in $(files_for "$(basename "$skill_dir")"); do
        [[ " ${SHARED_FILES[*]} " == *" $name "* ]] || die "files_for names $name, which is not in SHARED_FILES"
    done
done

unmarked=()
for skill_dir in "${skill_dirs[@]}"; do
    has_markers "$skill_dir/SKILL.md" || unmarked+=("${skill_dir#"$SKILLS_DIR"/}/SKILL.md")
done

stop_on_unmarked() {
    [[ ${#unmarked[@]} -eq 0 ]] && return
    printf 'no always-on markers: %s\n' "${unmarked[@]}" >&2
    die "put $START_MARKER and $END_MARKER, each on its own line, under the title of these skills, then run --apply"
}

work_file="$(mktemp)"
trap 'rm -f "$work_file"' EXIT

case "${1:-}" in
    --apply)
        stop_on_unmarked
        for skill_dir in "${skill_dirs[@]}"; do
            with_always_on "$skill_dir/SKILL.md" >"$work_file"
            cmp -s "$work_file" "$skill_dir/SKILL.md" || cat "$work_file" >"$skill_dir/SKILL.md"
            mkdir -p "$skill_dir/references"
            wanted=" $(files_for "$(basename "$skill_dir")") "
            for name in "${SHARED_FILES[@]}"; do
                if [[ "$wanted" == *" $name "* ]]; then
                    cp "$SOURCE_DIR/$name" "$skill_dir/references/$name"
                else
                    rm -f "$skill_dir/references/$name"
                fi
            done
        done
        echo "synced shared rules into ${#skill_dirs[@]} skills"
        ;;
    --check)
        stop_on_unmarked
        drifted=()
        for skill_dir in "${skill_dirs[@]}"; do
            with_always_on "$skill_dir/SKILL.md" >"$work_file"
            cmp -s "$work_file" "$skill_dir/SKILL.md" || drifted+=("${skill_dir#"$SKILLS_DIR"/}/SKILL.md (always-on text)")
            wanted=" $(files_for "$(basename "$skill_dir")") "
            for name in "${SHARED_FILES[@]}"; do
                target="$skill_dir/references/$name"
                if [[ "$wanted" == *" $name "* ]]; then
                    cmp -s "$SOURCE_DIR/$name" "$target" || drifted+=("${target#"$SKILLS_DIR"/}")
                elif [[ -e "$target" ]]; then
                    drifted+=("${target#"$SKILLS_DIR"/} (not on this skill's list)")
                fi
            done
        done
        if [[ ${#drifted[@]} -gt 0 ]]; then
            printf 'missing, drifted or left over: %s\n' "${drifted[@]}" >&2
            die "shared rules are out of date. --apply overwrites every copy, so first move an edit you made in a skill to tools/progress/, then run tools/skills/sync-operating-guidance.sh --apply"
        fi
        echo "checked shared rules in ${#skill_dirs[@]} skills"
        ;;
    -h|--help)
        usage
        ;;
    *)
        usage >&2
        exit 2
        ;;
esac
