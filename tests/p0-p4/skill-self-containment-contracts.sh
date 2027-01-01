#!/usr/bin/env bash
# Self-contained skill folders: docs/specs/self-contained-skills.md slice A (R-SC-1 to R-SC-4).

if [[ -z "${P0P4_HARNESS_LOADED:-}" ]]; then
    source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/p0p4-harness.sh"
fi
p0p4_bootstrap_suite "${BASH_SOURCE[0]}"

guidance_sync_tool="$FRAMEWORK_DIR/tools/skills/sync-operating-guidance.sh"
containment_tool="$FRAMEWORK_DIR/tools/skills/check-skill-containment.py"

test_start "every skill carries the always-on text and exact copies of the shared rule files on its list"
guidance_check_out="$(mktemp)"
p0p4_register_cleanup "$guidance_check_out"
# The tool's own message says how to keep an edit that was made in a copy, so show that one.
if "$guidance_sync_tool" --check >"$guidance_check_out" 2>&1; then
    pass
else
    fail "$(cat "$guidance_check_out")"
fi

test_start "shared rules sync fails closed on drift, missing, leftover and unmarked copies, and apply restores parity"
fixture_root="$(mktemp -d)"
p0p4_register_cleanup "$fixture_root"
mkdir -p "$fixture_root/source"
for shared_file in always-on operating-guidance decision-stops unattended-runs request-alignment repeated-work wire-boundary; do
    printf 'canonical %s\nsecond line & \\1\n' "$shared_file" >"$fixture_root/source/$shared_file.md"
done
# One skill that is not on any list (it gets the default files) and the one with every file.
for fixture_skill in example-skill assistant-workflow; do
    mkdir -p "$fixture_root/skills/$fixture_skill/references"
    printf -- '---\nname: %s\n---\n# Title\n\n<!-- always-on:start -->\nold\n<!-- always-on:end -->\n\n## Rest\nown text\n' \
        "$fixture_skill" >"$fixture_root/skills/$fixture_skill/SKILL.md"
done
fixture_env=(OPERATING_GUIDANCE_SOURCE_DIR="$fixture_root/source" OPERATING_GUIDANCE_SKILLS_DIR="$fixture_root/skills")
fixture_skill_dir="$fixture_root/skills/example-skill"
fixture_refs="$fixture_skill_dir/references"
sync_failures=()
sync_apply() { env "${fixture_env[@]}" "$guidance_sync_tool" --apply >/dev/null 2>&1; }
sync_check() { env "${fixture_env[@]}" "$guidance_sync_tool" --check >/dev/null 2>&1; }
sync_apply || sync_failures+=("apply failed for the isolated fixture")
sync_check || sync_failures+=("check failed right after apply")
expected_skill="$(printf -- '---\nname: example-skill\n---\n# Title\n\n<!-- always-on:start -->\ncanonical always-on\nsecond line & \\1\n<!-- always-on:end -->\n\n## Rest\nown text')"
[[ "$(cat "$fixture_skill_dir/SKILL.md")" == "$expected_skill" ]] || sync_failures+=("apply changed text outside the markers or wrote the always-on text wrongly")
[[ "$(ls "$fixture_refs" | tr '\n' ' ')" == "decision-stops.md operating-guidance.md unattended-runs.md " ]] \
    || sync_failures+=("an unlisted skill did not get exactly the default files")
[[ "$(ls "$fixture_root/skills/assistant-workflow/references" | wc -l | tr -d ' ')" == 6 ]] \
    || sync_failures+=("workflow did not get all six files")
for shared_file in decision-stops operating-guidance unattended-runs; do
    printf 'drifted\n' >"$fixture_refs/$shared_file.md"
    if sync_check; then sync_failures+=("check accepted a drifted $shared_file copy"); fi
    sync_apply
    rm -f "$fixture_refs/$shared_file.md"
    if sync_check; then sync_failures+=("check accepted a missing $shared_file copy"); fi
    sync_apply
    cmp -s "$fixture_root/source/$shared_file.md" "$fixture_refs/$shared_file.md" || sync_failures+=("apply did not restore $shared_file")
done
printf 'leftover\n' >"$fixture_refs/wire-boundary.md"
if sync_check; then sync_failures+=("check accepted a copy that is not on the skill's list"); fi
sync_apply
[[ ! -e "$fixture_refs/wire-boundary.md" ]] || sync_failures+=("apply kept a copy that is not on the skill's list")
sed 's/canonical always-on/edited by hand/' "$fixture_skill_dir/SKILL.md" >"$fixture_root/edited" && cp "$fixture_root/edited" "$fixture_skill_dir/SKILL.md"
if sync_check; then sync_failures+=("check accepted a hand-edited always-on text"); fi
sync_apply
sync_check || sync_failures+=("check failed after the final apply")
grep -v 'always-on:end' "$fixture_skill_dir/SKILL.md" >"$fixture_root/edited" && cp "$fixture_root/edited" "$fixture_skill_dir/SKILL.md"
if sync_check; then sync_failures+=("check accepted a skill without both markers"); fi
if sync_apply; then sync_failures+=("apply accepted a skill without both markers"); fi
cmp -s "$fixture_root/edited" "$fixture_skill_dir/SKILL.md" || sync_failures+=("apply changed a skill whose markers are broken")
cp "$fixture_root/skills/assistant-workflow/SKILL.md" "$fixture_root/kept"
for shared_file in always-on decision-stops; do
    cp "$fixture_root/source/$shared_file.md" "$fixture_root/canonical"
    : >"$fixture_root/source/$shared_file.md"
    printf '%s\n' "$expected_skill" >"$fixture_skill_dir/SKILL.md"
    empty_error="$(env "${fixture_env[@]}" "$guidance_sync_tool" --apply 2>&1)" && sync_failures+=("apply accepted an empty $shared_file")
    [[ "$empty_error" == *"missing, unreadable or empty"* ]] || sync_failures+=("apply gave no reason for an empty $shared_file")
    if sync_check; then sync_failures+=("check accepted an empty $shared_file"); fi
    cmp -s "$fixture_root/kept" "$fixture_root/skills/assistant-workflow/SKILL.md" || sync_failures+=("an empty $shared_file wiped the rules from a skill")
    cp "$fixture_root/canonical" "$fixture_root/source/$shared_file.md"
done
if [[ ${#sync_failures[@]} -eq 0 ]]; then pass; else fail "shared rules sync: ${sync_failures[*]}"; fi

test_start "skill links and runtime paths stay inside each skill and its requires"
containment_out="/tmp/p0p4-skill-containment.out"
if python3 -I "$containment_tool" >"$containment_out" 2>&1; then
    pass
else
    fail "skill containment check failed; see $containment_out"
fi

test_start "containment check rejects framework paths, undeclared cross-skill links and stale allowlist entries"
bad_root="$(mktemp -d)"
p0p4_register_cleanup "$bad_root"
mkdir -p "$bad_root/skills/needs-tools" "$bad_root/skills/other-skill/references" "$bad_root/skills/assistant-docs"
printf -- '---\nname: other-skill\n---\n' >"$bad_root/skills/other-skill/SKILL.md"
printf 'other\n' >"$bad_root/skills/other-skill/references/note.md"
printf -- '---\nname: assistant-docs\n---\n' >"$bad_root/skills/assistant-docs/SKILL.md"
printf 'No API docs directory here.\n' >"$bad_root/skills/assistant-docs/api-docs.md"
cat >"$bad_root/skills/needs-tools/SKILL.md" <<'FIXTURE'
---
name: needs-tools
---
Load [guidance](../../tools/progress/operating-guidance.md).
See [note](../other-skill/references/note.md).
Run `<framework-tools>/example/run.sh`.
Run `{agent_state_dir}/tools/example/run.sh`.
Run `tools/example/run.sh` and read `docs/example/guide.md`.
Run `~/.codex/tools/example/run.sh`.
Run `/home/alice/.claude/tools/example/run.sh` and `${HOME}/.agents/tools/example/run.sh`.
Write the reference under `docs/api/`.
Edit `tools/skills/sync-example.sh` as a maintainer.
FIXTURE
printf 'helper = Path(__file__).parents[3] / "tools/example/helper.py"\n' >"$bad_root/skills/needs-tools/helper.py"
bad_out="/tmp/p0p4-skill-containment-negative.out"
containment_failures=()
if python3 -I "$containment_tool" --skills-dir "$bad_root/skills" >"$bad_out" 2>&1; then
    containment_failures+=("accepted links and paths that leave the skill")
fi
for expected in \
    "link leaves the skill and its requires: ../../tools/progress/operating-guidance.md" \
    "link leaves the skill and its requires: ../other-skill/references/note.md" \
    "runtime path leaves the skill folder: <framework-tools>/example/run.sh" \
    "runtime path leaves the skill folder: {agent_state_dir}/tools/example/run.sh" \
    "runtime path leaves the skill folder: tools/example/run.sh" \
    "runtime path leaves the skill folder: docs/example/guide.md" \
    "runtime path leaves the skill folder: ~/.codex/tools/example/run.sh" \
    "runtime path leaves the skill folder: /home/alice/.claude/tools/example/run.sh" \
    "runtime path leaves the skill folder: \${HOME}/.agents/tools/example/run.sh" \
    "runtime path leaves the skill folder: docs/api/" \
    'runtime path leaves the skill folder: parents[3] / "tools/example/helper.py"' \
    "allowlist entry no longer matches; remove it: docs/api/"; do
    grep -Fq -- "$expected" "$bad_out" || containment_failures+=("missing report: $expected")
done
if grep -Fq "tools/skills/sync-example.sh" "$bad_out"; then
    containment_failures+=("reported a maintainer sync note")
fi
printf -- '---\nname: needs-tools\nrequires:\n  - other-skill\n---\nSee [note](../other-skill/references/note.md).\n' \
    >"$bad_root/skills/needs-tools/SKILL.md"
rm -f "$bad_root/skills/needs-tools/helper.py" "$bad_root/skills/assistant-docs/api-docs.md"
if ! python3 -I "$containment_tool" --skills-dir "$bad_root/skills" >"$bad_out" 2>&1; then
    containment_failures+=("rejected a link into a declared requires skill")
fi
if [[ ${#containment_failures[@]} -eq 0 ]]; then pass; else fail "containment check: ${containment_failures[*]}; see $bad_out"; fi

test_start "containment check resolves backtick reference paths (contract test cleanup D-TC-2)"
ref_root="$(mktemp -d)"
p0p4_register_cleanup "$ref_root"
mkdir -p "$ref_root/skills/assistant-workflow/references" "$ref_root/skills/assistant-workflow/scripts" \
    "$ref_root/skills/needs-refs/references" "$ref_root/skills/needs-refs/contracts"
printf -- '---\nname: assistant-workflow\n---\n' >"$ref_root/skills/assistant-workflow/SKILL.md"
printf 'p\n' >"$ref_root/skills/assistant-workflow/references/protocol.md"
printf 'print(1)\n' >"$ref_root/skills/assistant-workflow/scripts/helper.py"
printf 'x\n' >"$ref_root/skills/needs-refs/references/present.md"
printf 'version: 1\n' >"$ref_root/skills/needs-refs/contracts/index.yaml"
printf 'Sibling `present.md` and nested `contracts/index.yaml`.\n' >"$ref_root/skills/needs-refs/references/inner.md"
cat >"$ref_root/skills/needs-refs/SKILL.md" <<'FIXTURE'
---
name: needs-refs
---
Load `references/present.md` and `contracts/index.yaml#entry`.
Load `references/missing.md` and `evals/cases.json`.
Load workflow's `references/protocol.md` and Workflow's `scripts/helper.py`.
Load workflow's `references/absent.md`.
Load the skill's `references/gone.md` and Review's `references/elsewhere.md`.
FIXTURE
ref_out="/tmp/p0p4-skill-containment-refs.out"
ref_failures=()
if python3 -I "$containment_tool" --skills-dir "$ref_root/skills" >"$ref_out" 2>&1; then
    ref_failures+=("accepted missing backtick reference paths")
fi
for expected in \
    "needs-refs/SKILL.md:5: reference path does not exist: references/missing.md" \
    "needs-refs/SKILL.md:5: reference path does not exist: evals/cases.json" \
    "needs-refs/SKILL.md:7: reference path does not exist: references/absent.md" \
    "needs-refs/SKILL.md:8: reference path does not exist: references/gone.md"; do
    grep -Fq -- "$expected" "$ref_out" || ref_failures+=("missing report: $expected")
done
# Review's file is not checked: assistant-review is a framework skill absent from this copy.
for unexpected in "references/present.md" "contracts/index.yaml" "references/protocol.md" "scripts/helper.py" "inner.md" "references/elsewhere.md"; do
    grep -Fq -- "$unexpected" "$ref_out" && ref_failures+=("reported a resolvable path: $unexpected")
done
if [[ ${#ref_failures[@]} -eq 0 ]]; then pass; else fail "backtick reference paths: ${ref_failures[*]}; see $ref_out"; fi

test_start "each skill copied alone with its requires closure resolves every link"
closure_failures=()
for skill_file in "$FRAMEWORK_DIR"/skills/*/SKILL.md; do
    skill="$(basename "$(dirname "$skill_file")")"
    isolated="$(mktemp -d)"
    p0p4_register_cleanup "$isolated"
    pending=("$skill")
    copied=" "
    while [[ ${#pending[@]} -gt 0 ]]; do
        current="${pending[0]}"
        pending=("${pending[@]:1}")
        [[ "$copied" == *" $current "* ]] && continue
        copied+="$current "
        cp -R "$FRAMEWORK_DIR/skills/$current" "$isolated/$current"
        while IFS= read -r dep; do
            [[ -n "$dep" ]] && pending+=("$dep")
        done < <(awk '/^---$/{n++; next} n==1 && /^requires:/{r=1; next} n==1 && r && /^  - /{print substr($0,5); next} {r=0}' "$FRAMEWORK_DIR/skills/$current/SKILL.md")
    done
    if ! python3 -I "$containment_tool" --skills-dir "$isolated" >/dev/null 2>&1; then
        closure_failures+=("$skill")
    fi
done
if [[ ${#closure_failures[@]} -eq 0 ]]; then
    pass
else
    fail "skills not self-contained with their requires closure: ${closure_failures[*]}"
fi

test_start "workflow admission helper loads its stagnation helper from a lone skill copy"
admission_root="$(mktemp -d)"
p0p4_register_cleanup "$admission_root"
cp -R "$FRAMEWORK_DIR/skills/assistant-workflow" "$admission_root/assistant-workflow"
admission_out="/tmp/p0p4-skill-admission-import.out"
if [[ -e "$FRAMEWORK_DIR/tools/progress/stagnation.py" ]]; then
    fail "tools/progress/stagnation.py still exists; it belongs in skills/assistant-workflow/scripts/"
elif (cd "$admission_root" && python3 -I -B -c '
import importlib.util, sys
path = "assistant-workflow/scripts/task-packet-admission.py"
spec = importlib.util.spec_from_file_location("admission_probe", path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
assert hasattr(module.PROGRESS, "ProgressState"), "stagnation helper lacks ProgressState"
') >"$admission_out" 2>&1; then
    pass
else
    fail "admission helper did not load from a lone workflow copy; see $admission_out"
fi

test_start "every skill that writes {agent_state_dir} defines it in its SKILL.md (plugin packaging R-MP-1)"
token_failures=()
while IFS= read -r token_skill; do
    token_text="$(tr '\n' ' ' <"$FRAMEWORK_DIR/skills/$token_skill/SKILL.md" | tr -s ' ')"
    [[ "$token_text" == *'`{agent_state_dir}` means `.claude` on Claude Code and `.codex` on Codex'* ]] \
        || token_failures+=("$token_skill uses {agent_state_dir} but its SKILL.md does not say what it means on both hosts")
done < <(grep -rlF '{agent_state_dir}' "$FRAMEWORK_DIR/skills" | sed -e "s|^$FRAMEWORK_DIR/skills/||" -e 's|/.*||' | LC_ALL=C sort -u)
if [[ "${#token_failures[@]}" -eq 0 ]]; then
    pass
else
    fail "${token_failures[*]}"
fi

test_start "no skill or role prompt sends a reader to the old shared file, which only says where the rules went"
# Outside instruction files that were pasted long ago still name it, so the file itself stays.
old_file_uses="$(grep -rn 'operating-guidance' "$FRAMEWORK_DIR/skills" "$FRAMEWORK_DIR/agents" --include='*.md' --include='*.yaml' --include='*.toml' --include='*.json' \
    | grep -v '/references/operating-guidance\.md:' | sed "s|^$FRAMEWORK_DIR/||" | cut -c1-160 || true)"
if [[ -z "$old_file_uses" ]] && ! grep -q '^## ' "$FRAMEWORK_DIR/tools/progress/operating-guidance.md"; then
    pass
else
    fail "name the file that holds the rule instead: $(head -5 <<<"$old_file_uses" | tr '\n' ';')"
fi

p0p4_finish_suite "${BASH_SOURCE[0]}"
