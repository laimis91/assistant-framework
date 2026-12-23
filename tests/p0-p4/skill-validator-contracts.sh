if [[ -z "${P0P4_HARNESS_LOADED:-}" ]]; then
    source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/p0p4-harness.sh"
fi
p0p4_bootstrap_suite "${BASH_SOURCE[0]}"

skill_validator="$FRAMEWORK_DIR/tools/skills/validate-skills.sh"

p0p4_write_valid_skill_fixture() {
    local skill_dir="$1"
    local skill_name

    skill_name="$(basename "$skill_dir")"
    mkdir -p "$skill_dir/contracts"
    cat >"$skill_dir/SKILL.md" <<EOF
---
name: $skill_name
description: "Fixture skill used by the validator contract tests."
---

# Fixture Skill

## Contracts

| File | Purpose |
|---|---|
| \`contracts/input.yaml\` | fixture input |
| \`contracts/output.yaml\` | fixture output |
EOF

    cat >"$skill_dir/contracts/input.yaml" <<EOF
schema_version: "1.0"
contract: input
skill: $skill_name

fields:
  - name: request
    type: string
    required: true
    description: "Fixture request"
    validation: "Non-empty request"
    on_missing: ask
EOF

    cat >"$skill_dir/contracts/output.yaml" <<EOF
schema_version: "1.0"
contract: output
skill: $skill_name

artifacts:
  - name: result
    type: string
    required: true
    description: "Fixture result"
    validation: "Non-empty result"
    on_fail: "Re-run the fixture skill and provide a result"
EOF
}

test_start "skill validator exists and is executable"
if [[ -x "$skill_validator" ]]; then
    pass
else
    fail "missing or non-executable validator: $skill_validator"
fi

test_start "skill validator default repo validation passes"
if "$skill_validator" >/dev/null; then
    pass
else
    fail "default validator run failed"
fi

test_start "skill validator fails fast when Ruby Psych YAML support is unavailable"
runtime_prerequisite_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-runtime-prerequisite.XXXXXX")"
p0p4_register_cleanup "$runtime_prerequisite_root"
mkdir -p "$runtime_prerequisite_root/bin"
cat >"$runtime_prerequisite_root/bin/ruby" <<'EOF'
#!/usr/bin/env bash
exit 1
EOF
chmod +x "$runtime_prerequisite_root/bin/ruby"
runtime_prerequisite_err="$runtime_prerequisite_root/stderr"
if PATH="$runtime_prerequisite_root/bin:$PATH" "$skill_validator" >/dev/null 2>"$runtime_prerequisite_err"; then
    fail "validator accepted an unusable Ruby Psych/YAML runtime"
elif grep -Fq "PREREQUISITE_RUBY_YAML" "$runtime_prerequisite_err" \
    && grep -Fq "Ruby with Psych/YAML support is required" "$runtime_prerequisite_err"; then
    pass
else
    fail "validator did not emit the Ruby Psych/YAML prerequisite diagnostic, stderr=$(cat "$runtime_prerequisite_err")"
fi

test_start "skill validator default list includes assistant skills and excludes local custom skills"
list_fixture_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-list.XXXXXX")"
p0p4_register_cleanup "$list_fixture_root"
custom_fixture_dir="$(mktemp -d "$FRAMEWORK_DIR/skills/custom-validator-local.XXXXXX")"
custom_fixture_name="$(basename "$custom_fixture_dir")"
p0p4_register_cleanup "$custom_fixture_dir"
p0p4_write_valid_skill_fixture "$custom_fixture_dir"
list_output="$("$skill_validator" --list)"
if printf '%s\n' "$list_output" | grep -Fq "assistant-workflow" \
    && ! printf '%s\n' "$list_output" | grep -Fq "$custom_fixture_name"; then
    pass
else
    fail "default skill list should include assistant skills and exclude local custom skills"
fi

test_start "skill validator targeted custom skill path works"
custom_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-custom.XXXXXX")"
p0p4_register_cleanup "$custom_root"
p0p4_write_valid_skill_fixture "$custom_root/custom-validator-skill"
if "$skill_validator" --skill "$custom_root/custom-validator-skill" >/dev/null; then
    pass
else
    fail "targeted custom skill path did not validate"
fi

test_start "skill validator accepts instruction-only skills without contract references"
optional_contract_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-optional-contracts.XXXXXX")"
p0p4_register_cleanup "$optional_contract_root"
optional_skill="$optional_contract_root/instruction-only-skill"
mkdir -p "$optional_skill"
cat >"$optional_skill/SKILL.md" <<'EOF'
---
name: instruction-only-skill
description: "Rewrite a supplied sentence in plain language."
---

Rewrite the supplied sentence. Preserve its meaning and return the revised sentence.
Consult assistant-verification/contracts/output.yaml only for a carried verification result.
EOF
if "$skill_validator" --skill "$optional_skill" >/dev/null; then
    pass
else
    fail "validator rejected an instruction-only skill without local contract references"
fi

test_start "skill validator rejects an explicitly referenced missing local contract"
printf '\nRead [the result contract](contracts/output.yaml#artifacts).\n' >>"$optional_skill/SKILL.md"
optional_contract_err="$optional_contract_root/missing.err"
if "$skill_validator" --skill "$optional_skill" >/dev/null 2>"$optional_contract_err"; then
    fail "validator accepted an explicitly referenced missing output contract"
elif grep -Fq "CONTRACT_MISSING" "$optional_contract_err" && grep -Fq "output.yaml" "$optional_contract_err"; then
    pass
else
    fail "missing explicit contract lacked CONTRACT_MISSING diagnostic"
fi

# The harness exports RUBYOPT=-Ku, which would hide a locale-dependent read; unset it too.
test_start "skill validator rejects a missing contract referenced by a non-ASCII SKILL.md without a UTF-8 locale"
non_ascii_skill="$optional_contract_root/non-ascii-missing-contract-skill"
p0p4_write_valid_skill_fixture "$non_ascii_skill"
rm "$non_ascii_skill/contracts/output.yaml"
printf '\nRoute the request — then return the result.\n' >>"$non_ascii_skill/SKILL.md"
non_ascii_err="$optional_contract_root/non-ascii-missing.err"
if env -u LANG -u LC_ALL -u LC_CTYPE -u RUBYOPT "$skill_validator" --skill "$non_ascii_skill" >/dev/null 2>"$non_ascii_err"; then
    fail "validator accepted a missing contract referenced by a non-ASCII SKILL.md without a UTF-8 locale, stderr=$(cat "$non_ascii_err")"
elif grep -Fq "CONTRACT_MISSING" "$non_ascii_err" \
    && grep -Fq "output.yaml" "$non_ascii_err" \
    && ! grep -Fq "invalid byte sequence" "$non_ascii_err"; then
    pass
else
    fail "missing contract in a non-ASCII SKILL.md lacked a clean CONTRACT_MISSING diagnostic, stderr=$(cat "$non_ascii_err")"
fi

test_start "skill validator validates supplied contracts even without a root reference"
p0p4_write_valid_skill_fixture "$optional_contract_root/supplied-contract-skill"
sed '/## Contracts/,$d' "$optional_contract_root/supplied-contract-skill/SKILL.md" >"$optional_contract_root/skill.tmp"
mv "$optional_contract_root/skill.tmp" "$optional_contract_root/supplied-contract-skill/SKILL.md"
printf '\n  - name: mode\n    type: enum\n    required: false\n' >>"$optional_contract_root/supplied-contract-skill/contracts/input.yaml"
if "$skill_validator" --skill "$optional_contract_root/supplied-contract-skill" >/dev/null 2>"$optional_contract_err"; then
    fail "validator accepted a malformed supplied contract without a root reference"
elif grep -Fq "ENUM_VALUES" "$optional_contract_err"; then
    pass
else
    fail "malformed supplied contract lacked ENUM_VALUES diagnostic"
fi

test_start "skill validator rejects explicitly referenced unsupported yml contracts"
p0p4_write_valid_skill_fixture "$optional_contract_root/yml-contract-skill"
yml_contract_skill="$optional_contract_root/yml-contract-skill"
sed 's|contracts/input.yaml|contracts/input.yml|' "$yml_contract_skill/SKILL.md" >"$optional_contract_root/skill.tmp"
mv "$optional_contract_root/skill.tmp" "$yml_contract_skill/SKILL.md"
mv "$yml_contract_skill/contracts/input.yaml" "$yml_contract_skill/contracts/input.yml"
printf 'fields: [\n' >"$yml_contract_skill/contracts/input.yml"
if "$skill_validator" --skill "$yml_contract_skill" >/dev/null 2>"$optional_contract_err"; then
    fail "validator accepted a malformed explicitly referenced input.yml without validation"
elif grep -Fq "CONTRACT_EXTENSION" "$optional_contract_err" && grep -Fq "input.yml" "$optional_contract_err"; then
    pass
else
    fail "unsupported yml contract lacked an explicit extension diagnostic"
fi

test_start "skill validator rejects semantically empty, non-string, and unsupported plain descriptions"
description_scalar_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-description-scalars.XXXXXX")"
p0p4_register_cleanup "$description_scalar_root"
description_scalar_failures=()
for description_scalar_case in empty_single empty_double quoted_whitespace null_word null_tilde boolean number collection malformed_quote block_scalar sequence_entry mapping_entry mapping_pair reserved_at hex_number binary_number separator_number comma_number signed_comma_number comma_decimal_number leading_decimal iso_date loose_iso_date iso_timestamp; do
    case "$description_scalar_case" in
        empty_single) description_line="description: ''" ;;
        empty_double) description_line='description: ""' ;;
        quoted_whitespace) description_line='description: "   "' ;;
        null_word) description_line='description: null' ;;
        null_tilde) description_line='description: ~' ;;
        boolean) description_line='description: true' ;;
        number) description_line='description: 42' ;;
        collection) description_line='description: [fixture]' ;;
        malformed_quote) description_line='description: "unterminated' ;;
        block_scalar) description_line='description: >' ;;
        sequence_entry) description_line='description: - item' ;;
        mapping_entry) description_line='description: ? item' ;;
        mapping_pair) description_line='description: foo: bar' ;;
        reserved_at) description_line='description: @item' ;;
        hex_number) description_line='description: 0x10' ;;
        binary_number) description_line='description: 0b10' ;;
        separator_number) description_line='description: 1_000' ;;
        comma_number) description_line='description: 1,000' ;;
        signed_comma_number) description_line='description: +1,000' ;;
        comma_decimal_number) description_line='description: 1,000.5' ;;
        leading_decimal) description_line='description: .5' ;;
        iso_date) description_line='description: 2026-08-15' ;;
        loose_iso_date) description_line='description: 2026-8-15' ;;
        iso_timestamp) description_line='description: 2026-08-15T09:30:00Z' ;;
    esac
    description_skill="$description_scalar_root/$description_scalar_case-validator-skill"
    description_err="$description_scalar_root/$description_scalar_case.err"
    p0p4_write_valid_skill_fixture "$description_skill"
    awk -v line="$description_line" 'NR == 3 { print line; next } { print }' "$description_skill/SKILL.md" >"$description_skill/skill.tmp"
    mv "$description_skill/skill.tmp" "$description_skill/SKILL.md"
    if "$skill_validator" --skill "$description_skill" >/dev/null 2>"$description_err" \
        || ! grep -Fq "FRONTMATTER_DESCRIPTION" "$description_err"; then
        description_scalar_failures+=("$description_scalar_case")
    fi
done
if [[ ${#description_scalar_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator accepted invalid description scalars: ${description_scalar_failures[*]}"
fi

test_start "skill validator accepts a representative plain description"
plain_description_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-plain-description.XXXXXX")"
p0p4_register_cleanup "$plain_description_root"
p0p4_write_valid_skill_fixture "$plain_description_root/plain-description-validator-skill"
awk 'NR == 3 { print "description: Fixture validates ordinary plain-language routing."; next } { print }' "$plain_description_root/plain-description-validator-skill/SKILL.md" >"$plain_description_root/skill.tmp"
mv "$plain_description_root/skill.tmp" "$plain_description_root/plain-description-validator-skill/SKILL.md"
if "$skill_validator" --skill "$plain_description_root/plain-description-validator-skill" >/dev/null; then
    pass
else
    fail "validator rejected representative plain description"
fi

test_start "skill validator rejects duplicate parsed top-level keys and preserves nested and multiline metadata"
duplicate_frontmatter_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-duplicate-frontmatter.XXXXXX")"
p0p4_register_cleanup "$duplicate_frontmatter_root"
duplicate_frontmatter_failures=()
for duplicate_frontmatter_case in unquoted_then_quoted quoted_then_unquoted; do
    duplicate_skill="$duplicate_frontmatter_root/$duplicate_frontmatter_case-validator-skill"
    duplicate_err="$duplicate_frontmatter_root/$duplicate_frontmatter_case.err"
    p0p4_write_valid_skill_fixture "$duplicate_skill"
    if [[ "$duplicate_frontmatter_case" == "unquoted_then_quoted" ]]; then
        duplicate_description='description: "First usable description."'
        duplicate_key='"description": null'
    else
        duplicate_description='"description": "First usable description."'
        duplicate_key='description: { unusable: value }'
    fi
    cat >"$duplicate_skill/SKILL.md" <<EOF
---
name: $duplicate_frontmatter_case-validator-skill
$duplicate_description
$duplicate_key
metadata:
  description: "Nested description remains supported."
---

# Multiline body remains supported

The body contains ordinary paragraphs and more than one line.
EOF
    if "$skill_validator" --skill "$duplicate_skill" >/dev/null 2>"$duplicate_err" \
        || ! grep -Fq "FRONTMATTER_DUPLICATE_KEY" "$duplicate_err"; then
        duplicate_frontmatter_failures+=("$duplicate_frontmatter_case")
    fi
done
nested_metadata_skill="$duplicate_frontmatter_root/nested-metadata-validator-skill"
p0p4_write_valid_skill_fixture "$nested_metadata_skill"
cat >"$nested_metadata_skill/SKILL.md" <<'EOF'
---
name: nested-metadata-validator-skill
description: A plain ordinary description with a supported nested metadata field.
metadata:
  description: "Nested description remains supported."
---

# Multiline body remains supported

The body contains ordinary paragraphs and more than one line.
EOF
if ! "$skill_validator" --skill "$nested_metadata_skill" >/dev/null; then
    duplicate_frontmatter_failures+=("nested_metadata_or_multiline_positive")
fi
if [[ ${#duplicate_frontmatter_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator did not preserve parsed top-level metadata authority: ${duplicate_frontmatter_failures[*]}"
fi

p0p4_write_standard_metadata_fixture() {
    local skill_dir="$1"
    local description="$2"
    local metadata="${3:-}"
    local skill_name

    skill_name="$(basename "$skill_dir")"
    p0p4_write_valid_skill_fixture "$skill_dir"
    cat >"$skill_dir/SKILL.md" <<EOF
---
name: $skill_name
description: "$description"
$metadata
---

# Fixture Skill
EOF
}

p0p4_repeat_character() {
    local character="$1"
    local count="$2"
    local target="$3"
    local repeated=""
    local index

    for ((index = 0; index < count; index++)); do
        repeated+="$character"
    done
    printf -v "$target" '%s' "$repeated"
}

test_start "skill validator enforces standard frontmatter names and Unicode character limits"
standard_metadata_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-standard-metadata.XXXXXX")"
p0p4_register_cleanup "$standard_metadata_root"
standard_metadata_failures=()
name_64="$(printf '%064d' 0 | tr '0' 'a')"
name_65="$(printf '%065d' 0 | tr '0' 'a')"
p0p4_write_standard_metadata_fixture "$standard_metadata_root/$name_64" "Valid skill description."
if ! "$skill_validator" --skill "$standard_metadata_root/$name_64" >/dev/null; then
    standard_metadata_failures+=("name_64_boundary")
fi
for invalid_name in Uppercase -leading trailing- double--hyphen underscore_name "$name_65"; do
    invalid_name_skill="$standard_metadata_root/$invalid_name"
    invalid_name_err="$standard_metadata_root/$(printf '%s' "$invalid_name" | tr -cd '[:alnum:]').err"
    p0p4_write_standard_metadata_fixture "$invalid_name_skill" "Valid skill description."
    if "$skill_validator" --skill "$invalid_name_skill" >/dev/null 2>"$invalid_name_err" \
        || ! grep -Fq "FRONTMATTER_NAME" "$invalid_name_err"; then
        standard_metadata_failures+=("invalid_name:$invalid_name")
    fi
done

description_1024="$(printf '%1024s' '' | tr ' ' 'a')"
description_1025="$(printf '%1025s' '' | tr ' ' 'a')"
p0p4_repeat_character 'é' 1024 unicode_description_1024
p0p4_repeat_character 'é' 1025 unicode_description_1025
p0p4_write_standard_metadata_fixture "$standard_metadata_root/description-1024" "$description_1024"
p0p4_write_standard_metadata_fixture "$standard_metadata_root/unicode-description-1024" "$unicode_description_1024"
for valid_description_case in description-1024 unicode-description-1024; do
    if ! "$skill_validator" --skill "$standard_metadata_root/$valid_description_case" >/dev/null; then
        standard_metadata_failures+=("$valid_description_case")
    fi
done
for overlong_description_case in description-1025 unicode-description-1025; do
    case "$overlong_description_case" in
        description-1025) overlong_description="$description_1025" ;;
        unicode-description-1025) overlong_description="$unicode_description_1025" ;;
    esac
    overlong_description_err="$standard_metadata_root/$overlong_description_case.err"
    p0p4_write_standard_metadata_fixture "$standard_metadata_root/$overlong_description_case" "$overlong_description"
    if "$skill_validator" --skill "$standard_metadata_root/$overlong_description_case" >/dev/null 2>"$overlong_description_err" \
        || ! grep -Fq "FRONTMATTER_DESCRIPTION_LENGTH" "$overlong_description_err"; then
        standard_metadata_failures+=("$overlong_description_case")
    fi
done

p0p4_repeat_character 'é' 500 unicode_compatibility_500
p0p4_repeat_character 'é' 501 unicode_compatibility_501
portable_metadata="compatibility: \"$unicode_compatibility_500\"
license: Apache-2.0
metadata:
  author: example-org
  version: \"1.0\"
allowed-tools: \"Read Bash(git:*)\"
requires:
  - assistant-review"
p0p4_write_standard_metadata_fixture "$standard_metadata_root/portable-metadata" "Valid skill description." "$portable_metadata"
if ! "$skill_validator" --skill "$standard_metadata_root/portable-metadata" >/dev/null; then
    standard_metadata_failures+=("optional_metadata_or_requires")
fi

for compatibility_case in overlong unicode-overlong empty non-string; do
    case "$compatibility_case" in
        overlong) compatibility_value="$(printf '%501s' '' | tr ' ' 'a')"; compatibility_line="compatibility: \"$compatibility_value\"" ;;
        unicode-overlong) compatibility_line="compatibility: \"$unicode_compatibility_501\"" ;;
        empty) compatibility_line='compatibility: ""' ;;
        non-string) compatibility_line='compatibility: [fixture]' ;;
    esac
    compatibility_err="$standard_metadata_root/$compatibility_case-compatibility.err"
    p0p4_write_standard_metadata_fixture "$standard_metadata_root/$compatibility_case-compatibility" "Valid skill description." "$compatibility_line"
    if "$skill_validator" --skill "$standard_metadata_root/$compatibility_case-compatibility" >/dev/null 2>"$compatibility_err" \
        || ! grep -Fq "FRONTMATTER_COMPATIBILITY" "$compatibility_err"; then
        standard_metadata_failures+=("compatibility:$compatibility_case")
    fi
done

malformed_compatibility_skill="$standard_metadata_root/Uppercase"
malformed_compatibility_err="$standard_metadata_root/malformed-compatibility.err"
p0p4_write_standard_metadata_fixture "$malformed_compatibility_skill" "Valid skill description." 'compatibility: "unterminated'
if "$skill_validator" --skill "$malformed_compatibility_skill" >/dev/null 2>"$malformed_compatibility_err" \
    || ! grep -Fq "FRONTMATTER_STANDARD_METADATA_PARSE" "$malformed_compatibility_err"; then
    standard_metadata_failures+=("malformed_compatibility_invalid_name")
fi

if [[ ${#standard_metadata_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator did not enforce standard metadata names and Unicode character limits: ${standard_metadata_failures[*]}"
fi

test_start "skill validator accepts quoted and escaped required top-level keys"
quoted_required_keys_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-quoted-required-keys.XXXXXX")"
p0p4_register_cleanup "$quoted_required_keys_root"
quoted_required_key_failures=()
for quoted_required_key_case in double single escaped; do
    quoted_required_key_skill="$quoted_required_keys_root/$quoted_required_key_case-required-key-validator-skill"
    quoted_required_key_name="$(basename "$quoted_required_key_skill")"
    p0p4_write_valid_skill_fixture "$quoted_required_key_skill"
    case "$quoted_required_key_case" in
        double)
            awk -v skill_name="$quoted_required_key_name" '
                NR == 2 { print "\"name\": " skill_name; next }
                NR == 3 { print "\"description\": \"Fixture skill used by the validator contract tests.\""; next }
                { print }
            ' "$quoted_required_key_skill/SKILL.md" >"$quoted_required_key_skill/skill.tmp"
            ;;
        single)
            awk -v skill_name="$quoted_required_key_name" '
                NR == 2 { print "\047name\047: " skill_name; next }
                NR == 3 { print "\047description\047: \047Fixture skill used by the validator contract tests.\047"; next }
                { print }
            ' "$quoted_required_key_skill/SKILL.md" >"$quoted_required_key_skill/skill.tmp"
            ;;
        escaped)
            awk -v skill_name="$quoted_required_key_name" '
                NR == 2 { print "\"n\\u0061me\": " skill_name; next }
                NR == 3 { print "\"descr\\u0069ption\": \"Fixture skill used by the validator contract tests.\""; next }
                { print }
            ' "$quoted_required_key_skill/SKILL.md" >"$quoted_required_key_skill/skill.tmp"
            ;;
    esac
    mv "$quoted_required_key_skill/skill.tmp" "$quoted_required_key_skill/SKILL.md"
    if ! "$skill_validator" --skill "$quoted_required_key_skill" >/dev/null; then
        quoted_required_key_failures+=("$quoted_required_key_case")
    fi
done
if [[ ${#quoted_required_key_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator rejected quoted required top-level keys: ${quoted_required_key_failures[*]}"
fi

test_start "skill validator accepts single- and double-quoted descriptions containing hash and trailing comments"
quoted_description_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-quoted-description.XXXXXX")"
p0p4_register_cleanup "$quoted_description_root"
quoted_description_failures=()
for quoted_description_case in double single; do
    quoted_description_skill="$quoted_description_root/$quoted_description_case-description-validator-skill"
    p0p4_write_valid_skill_fixture "$quoted_description_skill"
    case "$quoted_description_case" in
        double)
            quoted_description_line='description: "Fixture: routing # details." # routing note'
            ;;
        single)
            quoted_description_line="description: 'Fixture: routing # details.' # routing note"
            ;;
    esac
    awk -v line="$quoted_description_line" 'NR == 3 { print line; next } { print }' "$quoted_description_skill/SKILL.md" >"$quoted_description_skill/skill.tmp"
    mv "$quoted_description_skill/skill.tmp" "$quoted_description_skill/SKILL.md"
    if ! "$skill_validator" --skill "$quoted_description_skill" >/dev/null; then
        quoted_description_failures+=("$quoted_description_case")
    fi
done
if [[ ${#quoted_description_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator rejected quoted descriptions containing hash and trailing comments: ${quoted_description_failures[*]}"
fi

test_start "skill validator accepts raw multibyte Unicode in quoted descriptions"
raw_unicode_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-raw-unicode.XXXXXX")"
p0p4_register_cleanup "$raw_unicode_root"
raw_unicode_failures=()
for raw_unicode_case in double single; do
    raw_unicode_skill="$raw_unicode_root/$raw_unicode_case-unicode-validator-skill"
    p0p4_write_valid_skill_fixture "$raw_unicode_skill"
    case "$raw_unicode_case" in
        double) raw_unicode_line='description: "Fixture — routing"' ;;
        single) raw_unicode_line="description: 'Fixture — routing'" ;;
    esac
    awk -v line="$raw_unicode_line" 'NR == 3 { print line; next } { print }' "$raw_unicode_skill/SKILL.md" >"$raw_unicode_skill/skill.tmp"
    mv "$raw_unicode_skill/skill.tmp" "$raw_unicode_skill/SKILL.md"
    if ! "$skill_validator" --skill "$raw_unicode_skill" >/dev/null; then
        raw_unicode_failures+=("$raw_unicode_case")
    fi
done
if [[ ${#raw_unicode_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator rejected raw multibyte Unicode quoted descriptions: ${raw_unicode_failures[*]}"
fi

test_start "skill validator reports a failed description helper instead of an invalid description"
description_helper_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-description-helper.XXXXXX")"
p0p4_register_cleanup "$description_helper_root"
p0p4_write_valid_skill_fixture "$description_helper_root/description-helper-validator-skill"
mkdir -p "$description_helper_root/od_fails" "$description_helper_root/awk_killed"
printf '#!/bin/sh\nexit 1\n' >"$description_helper_root/od_fails/od"
cat >"$description_helper_root/awk_killed/awk" <<EOF
#!/bin/sh
# Dies only while decoding the description; every other awk call works.
case "\$*" in *decode_description*) kill -KILL \$\$ ;; esac
exec "$(command -v awk)" "\$@"
EOF
chmod +x "$description_helper_root/od_fails/od" "$description_helper_root/awk_killed/awk"
description_helper_failures=()
for description_helper_case in od_fails awk_killed; do
    description_helper_err="$description_helper_root/$description_helper_case.err"
    if PATH="$description_helper_root/$description_helper_case:$PATH" "$skill_validator" --skill "$description_helper_root/description-helper-validator-skill" >/dev/null 2>"$description_helper_err" \
        || ! grep -Fq "cannot check the frontmatter description" "$description_helper_err" \
        || grep -Fq "must be a nonblank single-line string" "$description_helper_err"; then
        description_helper_failures+=("$description_helper_case")
    fi
done
if [[ ${#description_helper_failures[@]} -eq 0 ]]; then
    pass
else
    fail "a failed description helper was not reported as a helper failure: ${description_helper_failures[*]}"
fi

test_start "skill validator rejects raw Unicode format controls in quoted descriptions"
raw_format_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-raw-format.XXXXXX")"
p0p4_register_cleanup "$raw_format_root"
raw_format_failures=()
for raw_format_case in double_u200b single_u200b double_u202e single_u202e; do
    raw_format_skill="$raw_format_root/$raw_format_case-validator-skill"
    p0p4_write_valid_skill_fixture "$raw_format_skill"
    case "$raw_format_case" in
        *_u200b) printf -v raw_format_character '\342\200\213' ;;
        *_u202e) printf -v raw_format_character '\342\200\256' ;;
    esac
    case "$raw_format_case" in
        double_*) printf -v raw_format_line 'description: "Fixture %s routing"' "$raw_format_character" ;;
        single_*) printf -v raw_format_line "description: 'Fixture %s routing'" "$raw_format_character" ;;
    esac
    awk -v line="$raw_format_line" 'NR == 3 { print line; next } { print }' "$raw_format_skill/SKILL.md" >"$raw_format_skill/skill.tmp"
    mv "$raw_format_skill/skill.tmp" "$raw_format_skill/SKILL.md"
    if "$skill_validator" --skill "$raw_format_skill" >/dev/null 2>&1; then
        raw_format_failures+=("$raw_format_case")
    fi
done
if [[ ${#raw_format_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator accepted raw Unicode format controls: ${raw_format_failures[*]}"
fi

test_start "skill validator rejects whitespace-only raw Unicode descriptions"
raw_whitespace_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-raw-whitespace.XXXXXX")"
p0p4_register_cleanup "$raw_whitespace_root"
raw_whitespace_failures=()
# Each separately listed Unicode whitespace codepoint, plus both ends of the U+2000..U+200A range.
for raw_whitespace_case in u00a0 u1680 u2000 u200a u202f u205f u3000; do
    case "$raw_whitespace_case" in
        u00a0) printf -v raw_whitespace_character '\302\240' ;;
        u1680) printf -v raw_whitespace_character '\341\232\200' ;;
        u2000) printf -v raw_whitespace_character '\342\200\200' ;;
        u200a) printf -v raw_whitespace_character '\342\200\212' ;;
        u202f) printf -v raw_whitespace_character '\342\200\257' ;;
        u205f) printf -v raw_whitespace_character '\342\201\237' ;;
        u3000) printf -v raw_whitespace_character '\343\200\200' ;;
    esac
    for quote_style in double single; do
        raw_whitespace_skill="$raw_whitespace_root/$raw_whitespace_case-$quote_style-validator-skill"
        p0p4_write_valid_skill_fixture "$raw_whitespace_skill"
        case "$quote_style" in
            double) printf -v raw_whitespace_line 'description: "%s"' "$raw_whitespace_character" ;;
            single) printf -v raw_whitespace_line "description: '%s'" "$raw_whitespace_character" ;;
        esac
        awk -v line="$raw_whitespace_line" 'NR == 3 { print line; next } { print }' "$raw_whitespace_skill/SKILL.md" >"$raw_whitespace_skill/skill.tmp"
        mv "$raw_whitespace_skill/skill.tmp" "$raw_whitespace_skill/SKILL.md"
        if "$skill_validator" --skill "$raw_whitespace_skill" >/dev/null 2>&1; then
            raw_whitespace_failures+=("$raw_whitespace_case-$quote_style")
        fi
    done
done
if [[ ${#raw_whitespace_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator accepted whitespace-only raw Unicode descriptions: ${raw_whitespace_failures[*]}"
fi

test_start "skill validator accepts mixed-content Unicode whitespace descriptions"
mixed_whitespace_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-mixed-whitespace.XXXXXX")"
p0p4_register_cleanup "$mixed_whitespace_root"
mixed_whitespace_failures=()
for mixed_whitespace_case in raw_double raw_single escaped_double; do
    mixed_whitespace_skill="$mixed_whitespace_root/${mixed_whitespace_case//_/-}-validator-skill"
    p0p4_write_valid_skill_fixture "$mixed_whitespace_skill"
    case "$mixed_whitespace_case" in
        raw_double)
            printf -v mixed_whitespace_character '\342\200\200'
            printf -v mixed_whitespace_line 'description: "Fixture%s routing"' "$mixed_whitespace_character"
            ;;
        raw_single)
            printf -v mixed_whitespace_character '\342\200\200'
            printf -v mixed_whitespace_line "description: 'Fixture%s routing'" "$mixed_whitespace_character"
            ;;
        escaped_double) mixed_whitespace_line='description: "Fixture\u2000 routing"' ;;
    esac
    awk -v line="$mixed_whitespace_line" 'NR == 3 { print line; next } { print }' "$mixed_whitespace_skill/SKILL.md" >"$mixed_whitespace_skill/skill.tmp"
    mv "$mixed_whitespace_skill/skill.tmp" "$mixed_whitespace_skill/SKILL.md"
    if ! "$skill_validator" --skill "$mixed_whitespace_skill" >/dev/null; then
        mixed_whitespace_failures+=("$mixed_whitespace_case")
    fi
done
if [[ ${#mixed_whitespace_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator rejected mixed-content Unicode whitespace descriptions: ${mixed_whitespace_failures[*]}"
fi

test_start "skill validator rejects raw Unicode noncharacters in quoted descriptions"
raw_noncharacter_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-raw-noncharacter.XXXXXX")"
p0p4_register_cleanup "$raw_noncharacter_root"
raw_noncharacter_failures=()
for raw_noncharacter_case in ufffe uffff; do
    case "$raw_noncharacter_case" in
        ufffe) printf -v raw_noncharacter_character '\357\277\276' ;;
        uffff) printf -v raw_noncharacter_character '\357\277\277' ;;
    esac
    for quote_style in double single; do
        raw_noncharacter_skill="$raw_noncharacter_root/$raw_noncharacter_case-$quote_style-validator-skill"
        p0p4_write_valid_skill_fixture "$raw_noncharacter_skill"
        case "$quote_style" in
            double) printf -v raw_noncharacter_line 'description: "Fixture %s routing"' "$raw_noncharacter_character" ;;
            single) printf -v raw_noncharacter_line "description: 'Fixture %s routing'" "$raw_noncharacter_character" ;;
        esac
        awk -v line="$raw_noncharacter_line" 'NR == 3 { print line; next } { print }' "$raw_noncharacter_skill/SKILL.md" >"$raw_noncharacter_skill/skill.tmp"
        mv "$raw_noncharacter_skill/skill.tmp" "$raw_noncharacter_skill/SKILL.md"
        if "$skill_validator" --skill "$raw_noncharacter_skill" >/dev/null 2>&1; then
            raw_noncharacter_failures+=("$raw_noncharacter_case-$quote_style")
        fi
    done
done
if [[ ${#raw_noncharacter_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator accepted raw Unicode noncharacters: ${raw_noncharacter_failures[*]}"
fi

test_start "skill validator accepts quoted numeric and date-like descriptions"
quoted_scalar_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-quoted-scalars.XXXXXX")"
p0p4_register_cleanup "$quoted_scalar_root"
quoted_scalar_failures=()
for quoted_scalar_case in '1,000' '+1,000' '1,000.5' '2026-8-15'; do
    quoted_scalar_slug="$(printf '%s' "$quoted_scalar_case" | tr -cd '[:alnum:]')"
    quoted_scalar_skill="$quoted_scalar_root/$quoted_scalar_slug-validator-skill"
    p0p4_write_valid_skill_fixture "$quoted_scalar_skill"
    awk -v value="$quoted_scalar_case" 'NR == 3 { print "description: \"" value "\""; next } { print }' "$quoted_scalar_skill/SKILL.md" >"$quoted_scalar_skill/skill.tmp"
    mv "$quoted_scalar_skill/skill.tmp" "$quoted_scalar_skill/SKILL.md"
    if ! "$skill_validator" --skill "$quoted_scalar_skill" >/dev/null; then
        quoted_scalar_failures+=("$quoted_scalar_case")
    fi
done
if [[ ${#quoted_scalar_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator rejected quoted numeric or date-like descriptions: ${quoted_scalar_failures[*]}"
fi

test_start "skill validator decodes printable YAML escapes and rejects decoded controls"
escaped_description_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-escaped-description.XXXXXX")"
p0p4_register_cleanup "$escaped_description_root"
p0p4_write_valid_skill_fixture "$escaped_description_root/printable-escape-validator-skill"
awk 'NR == 3 { print "description: \"Fixture \\u2014 routing\""; next } { print }' "$escaped_description_root/printable-escape-validator-skill/SKILL.md" >"$escaped_description_root/skill.tmp"
mv "$escaped_description_root/skill.tmp" "$escaped_description_root/printable-escape-validator-skill/SKILL.md"
escaped_description_failures=()
if ! "$skill_validator" --skill "$escaped_description_root/printable-escape-validator-skill" >/dev/null; then
    escaped_description_failures+=("printable_unicode_escape")
fi
for escaped_printable_case in escaped_space escaped_nbsp escaped_hex; do
    case "$escaped_printable_case" in
        escaped_space) escaped_printable_line='description: "Fixture\\ routing"' ;;
        escaped_nbsp) escaped_printable_line='description: "Fixture\\_routing"' ;;
        escaped_hex) escaped_printable_line='description: "Fixture\\x41 routing"' ;;
    esac
    escaped_printable_skill="$escaped_description_root/${escaped_printable_case//_/-}-validator-skill"
    p0p4_write_valid_skill_fixture "$escaped_printable_skill"
    awk -v line="$escaped_printable_line" 'NR == 3 { print line; next } { print }' "$escaped_printable_skill/SKILL.md" >"$escaped_printable_skill/skill.tmp"
    mv "$escaped_printable_skill/skill.tmp" "$escaped_printable_skill/SKILL.md"
    if ! "$skill_validator" --skill "$escaped_printable_skill" >/dev/null; then
        escaped_description_failures+=("$escaped_printable_case")
    fi
done
for escaped_description_case in escaped_lf escaped_cr escaped_tab escaped_bel escaped_backspace escaped_vertical_tab escaped_form_feed escaped_escape escaped_nel escaped_ls escaped_ps escaped_space_only escaped_nbsp_only u000a u000d u0009 u0000 u0020 U00000020 u0085 u200b u2028 u2029 u202e ufffe uffff U00013439 U0001343F surrogate malformed_hex malformed_length out_of_range; do
    case "$escaped_description_case" in
        escaped_lf) escaped_description_line='description: "Fixture\\n routing"' ;;
        escaped_cr) escaped_description_line='description: "Fixture\\r routing"' ;;
        escaped_tab) escaped_description_line='description: "Fixture\\t routing"' ;;
        escaped_bel) escaped_description_line='description: "Fixture\\a routing"' ;;
        escaped_backspace) escaped_description_line='description: "Fixture\\b routing"' ;;
        escaped_vertical_tab) escaped_description_line='description: "Fixture\\v routing"' ;;
        escaped_form_feed) escaped_description_line='description: "Fixture\\f routing"' ;;
        escaped_escape) escaped_description_line='description: "Fixture\\e routing"' ;;
        escaped_nel) escaped_description_line='description: "Fixture\\N routing"' ;;
        escaped_ls) escaped_description_line='description: "Fixture\\L routing"' ;;
        escaped_ps) escaped_description_line='description: "Fixture\\P routing"' ;;
        escaped_space_only) escaped_description_line='description: "\\ "' ;;
        escaped_nbsp_only) escaped_description_line='description: "\\_"' ;;
        u000a) escaped_description_line='description: "Fixture\\u000A routing"' ;;
        u000d) escaped_description_line='description: "Fixture\\u000D routing"' ;;
        u0009) escaped_description_line='description: "Fixture\\u0009 routing"' ;;
        u0000) escaped_description_line='description: "Fixture\\u0000 routing"' ;;
        u0020) escaped_description_line='description: "\\u0020"' ;;
        U00000020) escaped_description_line='description: "\\U00000020"' ;;
        u0085) escaped_description_line='description: "Fixture\\u0085 routing"' ;;
        u200b) escaped_description_line='description: "Fixture\\u200B routing"' ;;
        u2028) escaped_description_line='description: "Fixture\\u2028 routing"' ;;
        u2029) escaped_description_line='description: "Fixture\\u2029 routing"' ;;
        u202e) escaped_description_line='description: "Fixture\\u202E routing"' ;;
        ufffe) escaped_description_line='description: "Fixture\\uFFFE routing"' ;;
        uffff) escaped_description_line='description: "Fixture\\uFFFF routing"' ;;
        U00013439) escaped_description_line='description: "Fixture\\U00013439 routing"' ;;
        U0001343F) escaped_description_line='description: "Fixture\\U0001343F routing"' ;;
        surrogate) escaped_description_line='description: "Fixture\\uD800 routing"' ;;
        malformed_hex) escaped_description_line='description: "Fixture\\u20G4 routing"' ;;
        malformed_length) escaped_description_line='description: "Fixture\\u201 routing"' ;;
        out_of_range) escaped_description_line='description: "Fixture\\U00110000 routing"' ;;
    esac
    escaped_description_skill="$escaped_description_root/$escaped_description_case-validator-skill"
    escaped_description_err="$escaped_description_root/$escaped_description_case.err"
    p0p4_write_valid_skill_fixture "$escaped_description_skill"
    awk -v line="$escaped_description_line" 'NR == 3 { print line; next } { print }' "$escaped_description_skill/SKILL.md" >"$escaped_description_skill/skill.tmp"
    mv "$escaped_description_skill/skill.tmp" "$escaped_description_skill/SKILL.md"
    if "$skill_validator" --skill "$escaped_description_skill" >/dev/null 2>"$escaped_description_err" \
        || ! grep -Fq "FRONTMATTER_DESCRIPTION" "$escaped_description_err"; then
        escaped_description_failures+=("$escaped_description_case")
    fi
done
if [[ ${#escaped_description_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator did not enforce decoded YAML escape safety: ${escaped_description_failures[*]}"
fi

test_start "skill validator rejects literal control characters in quoted descriptions"
literal_control_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-literal-controls.XXXXXX")"
p0p4_register_cleanup "$literal_control_root"
literal_control_failures=()
for literal_control_case in tab del; do
    literal_control_skill="$literal_control_root/$literal_control_case-validator-skill"
    literal_control_err="$literal_control_root/$literal_control_case.err"
    literal_control_line="$literal_control_root/$literal_control_case.line"
    p0p4_write_valid_skill_fixture "$literal_control_skill"
    case "$literal_control_case" in
        tab) printf 'description: "Fixture\t routing"\n' >"$literal_control_line" ;;
        del) printf 'description: "Fixture\177 routing"\n' >"$literal_control_line" ;;
    esac
    awk -v replacement="$literal_control_line" 'NR == 3 { getline line < replacement; print line; next } { print }' "$literal_control_skill/SKILL.md" >"$literal_control_skill/skill.tmp"
    mv "$literal_control_skill/skill.tmp" "$literal_control_skill/SKILL.md"
    if "$skill_validator" --skill "$literal_control_skill" >/dev/null 2>"$literal_control_err" \
        || ! grep -Fq "FRONTMATTER_DESCRIPTION" "$literal_control_err"; then
        literal_control_failures+=("$literal_control_case")
    fi
done
if [[ ${#literal_control_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator accepted literal quoted controls: ${literal_control_failures[*]}"
fi

test_start "skill validator rejects top-level legacy effort metadata"
legacy_effort_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-legacy-effort.XXXXXX")"
legacy_effort_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-legacy-effort-err.XXXXXX")"
p0p4_register_cleanup "$legacy_effort_root" "$legacy_effort_err"
p0p4_write_valid_skill_fixture "$legacy_effort_root/legacy-effort-skill"
awk 'NR == 3 { print "effort: low" } { print }' "$legacy_effort_root/legacy-effort-skill/SKILL.md" >"$legacy_effort_root/skill.tmp"
mv "$legacy_effort_root/skill.tmp" "$legacy_effort_root/legacy-effort-skill/SKILL.md"
if "$skill_validator" --skill "$legacy_effort_root/legacy-effort-skill" >/dev/null 2>"$legacy_effort_err"; then
    fail "validator accepted top-level legacy effort metadata"
elif grep -Fq "FRONTMATTER_LEGACY_EFFORT" "$legacy_effort_err"; then
    pass
else
    fail "legacy effort rejection did not include FRONTMATTER_LEGACY_EFFORT, stderr=$(cat "$legacy_effort_err")"
fi

test_start "skill validator rejects top-level legacy triggers metadata"
legacy_triggers_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-legacy-triggers.XXXXXX")"
legacy_triggers_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-legacy-triggers-err.XXXXXX")"
p0p4_register_cleanup "$legacy_triggers_root" "$legacy_triggers_err"
p0p4_write_valid_skill_fixture "$legacy_triggers_root/legacy-triggers-skill"
awk 'NR == 3 { print "triggers:"; print "  - pattern: \\\"fixture skill\\\"" } { print }' "$legacy_triggers_root/legacy-triggers-skill/SKILL.md" >"$legacy_triggers_root/skill.tmp"
mv "$legacy_triggers_root/skill.tmp" "$legacy_triggers_root/legacy-triggers-skill/SKILL.md"
if "$skill_validator" --skill "$legacy_triggers_root/legacy-triggers-skill" >/dev/null 2>"$legacy_triggers_err"; then
    fail "validator accepted top-level legacy triggers metadata"
elif grep -Fq "FRONTMATTER_LEGACY_TRIGGERS" "$legacy_triggers_err"; then
    pass
else
    fail "legacy triggers rejection did not include FRONTMATTER_LEGACY_TRIGGERS, stderr=$(cat "$legacy_triggers_err")"
fi

test_start "skill validator rejects spaced and quoted top-level legacy keys"
legacy_key_forms_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-legacy-key-forms.XXXXXX")"
p0p4_register_cleanup "$legacy_key_forms_root"
legacy_key_form_failures=()
for legacy_key_form in \
    'effort : low::FRONTMATTER_LEGACY_EFFORT' \
    '"effort": low::FRONTMATTER_LEGACY_EFFORT' \
    "'effort' : low::FRONTMATTER_LEGACY_EFFORT" \
    'triggers : []::FRONTMATTER_LEGACY_TRIGGERS' \
    '"triggers": []::FRONTMATTER_LEGACY_TRIGGERS' \
    "'triggers' : []::FRONTMATTER_LEGACY_TRIGGERS"; do
    legacy_line="${legacy_key_form%%::*}"
    expected_error="${legacy_key_form##*::}"
    legacy_slug="$(printf '%s' "$legacy_line" | tr -cd '[:alnum:]' | tr '[:upper:]' '[:lower:]')"
    legacy_skill="$legacy_key_forms_root/$legacy_slug"
    legacy_err="$legacy_key_forms_root/$legacy_slug.err"
    p0p4_write_valid_skill_fixture "$legacy_skill"
    awk -v line="$legacy_line" 'NR == 3 { print line } { print }' "$legacy_skill/SKILL.md" >"$legacy_skill/skill.tmp"
    mv "$legacy_skill/skill.tmp" "$legacy_skill/SKILL.md"
    if "$skill_validator" --skill "$legacy_skill" >/dev/null 2>"$legacy_err" \
        || ! grep -Fq "$expected_error" "$legacy_err"; then
        legacy_key_form_failures+=("$legacy_line")
    fi
done
if [[ ${#legacy_key_form_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator did not reject legacy key forms: ${legacy_key_form_failures[*]}"
fi

test_start "skill validator decodes escaped quoted reserved top-level keys"
escaped_key_forms_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-escaped-key-forms.XXXXXX")"
p0p4_register_cleanup "$escaped_key_forms_root"
escaped_key_form_failures=()
for escaped_key_form in \
    '"eff\\u006frt": low|FRONTMATTER_LEGACY_EFFORT' \
    '"trigg\\u0065rs": []|FRONTMATTER_LEGACY_TRIGGERS' \
    '"requ\\u0069res":|FRONTMATTER_REQUIRES_FORMAT'; do
    escaped_key_line="${escaped_key_form%%|*}"
    expected_error="${escaped_key_form##*|}"
    escaped_key_slug="$(printf '%s' "$expected_error" | tr '[:upper:]_' '[:lower:]-')"
    escaped_key_skill="$escaped_key_forms_root/$escaped_key_slug"
    escaped_key_err="$escaped_key_forms_root/$escaped_key_slug.err"
    p0p4_write_valid_skill_fixture "$escaped_key_skill"
    if [[ "$expected_error" == "FRONTMATTER_REQUIRES_FORMAT" ]]; then
        awk -v line="$escaped_key_line" 'NR == 3 { print line; print "  - assistant-review" } { print }' \
            "$escaped_key_skill/SKILL.md" >"$escaped_key_skill/skill.tmp"
    else
        awk -v line="$escaped_key_line" 'NR == 3 { print line } { print }' \
            "$escaped_key_skill/SKILL.md" >"$escaped_key_skill/skill.tmp"
    fi
    mv "$escaped_key_skill/skill.tmp" "$escaped_key_skill/SKILL.md"
    if "$skill_validator" --skill "$escaped_key_skill" >/dev/null 2>"$escaped_key_err" \
        || ! grep -Fq "$expected_error" "$escaped_key_err"; then
        escaped_key_form_failures+=("$escaped_key_line")
    fi
done
if [[ ${#escaped_key_form_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator did not reject escaped quoted reserved keys: ${escaped_key_form_failures[*]}"
fi

test_start "skill validator rejects unsupported top-level YAML key syntax"
unsupported_key_syntax_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-unsupported-key-syntax.XXXXXX")"
p0p4_register_cleanup "$unsupported_key_syntax_root"
unsupported_key_syntax_failures=()
for unsupported_key_syntax_case in \
    tagged_effort \
    anchored_triggers \
    explicit_requires \
    merged_effort_alias \
    double_quoted_merge_alias \
    single_quoted_merge_alias \
    hex_escaped_merge_aliases \
    unicode_escaped_merge_aliases; do
    unsupported_key_syntax_skill="$unsupported_key_syntax_root/${unsupported_key_syntax_case//_/-}-skill"
    unsupported_key_syntax_err="$unsupported_key_syntax_root/$unsupported_key_syntax_case.err"
    p0p4_write_valid_skill_fixture "$unsupported_key_syntax_skill"
    case "$unsupported_key_syntax_case" in
        tagged_effort)
            awk 'NR == 3 { print "!!str \"eff\\u006frt\": low" } { print }' \
                "$unsupported_key_syntax_skill/SKILL.md" >"$unsupported_key_syntax_skill/skill.tmp"
            ;;
        anchored_triggers)
            awk 'NR == 3 { print "&legacy-key \"trigg\\u0065rs\": []" } { print }' \
                "$unsupported_key_syntax_skill/SKILL.md" >"$unsupported_key_syntax_skill/skill.tmp"
            ;;
        explicit_requires)
            awk 'NR == 3 { print "? \"requ\\u0069res\""; print ":"; print "  - assistant-review" } { print }' \
                "$unsupported_key_syntax_skill/SKILL.md" >"$unsupported_key_syntax_skill/skill.tmp"
            ;;
        merged_effort_alias)
            awk 'NR == 3 { print "defaults: &legacy"; print "  effort: low"; print "<<: *legacy" } { print }' \
                "$unsupported_key_syntax_skill/SKILL.md" >"$unsupported_key_syntax_skill/skill.tmp"
            ;;
        double_quoted_merge_alias)
            awk 'NR == 3 { print "defaults: &legacy"; print "  effort: low"; print "\"<<\": *legacy" } { print }' \
                "$unsupported_key_syntax_skill/SKILL.md" >"$unsupported_key_syntax_skill/skill.tmp"
            ;;
        single_quoted_merge_alias)
            awk 'NR == 3 { print "defaults: &legacy"; print "  effort: low"; print "\047<<\047: *legacy" } { print }' \
                "$unsupported_key_syntax_skill/SKILL.md" >"$unsupported_key_syntax_skill/skill.tmp"
            ;;
        hex_escaped_merge_aliases)
            awk 'NR == 3 { print "defaults: &legacy"; print "  effort: low"; print "extras: &extras"; print "  triggers: []"; print "\"\\x3c\\x3c\": [*legacy, *extras]" } { print }' \
                "$unsupported_key_syntax_skill/SKILL.md" >"$unsupported_key_syntax_skill/skill.tmp"
            ;;
        unicode_escaped_merge_aliases)
            awk 'NR == 3 { print "defaults: &legacy"; print "  effort: low"; print "extras: &extras"; print "  triggers: []"; print "\"\\u003c\\u003c\":"; print "  - *legacy"; print "  - *extras" } { print }' \
                "$unsupported_key_syntax_skill/SKILL.md" >"$unsupported_key_syntax_skill/skill.tmp"
            ;;
    esac
    mv "$unsupported_key_syntax_skill/skill.tmp" "$unsupported_key_syntax_skill/SKILL.md"
    if "$skill_validator" --skill "$unsupported_key_syntax_skill" >/dev/null 2>"$unsupported_key_syntax_err" \
        || ! grep -Fq "FRONTMATTER_KEY_FORMAT" "$unsupported_key_syntax_err"; then
        unsupported_key_syntax_failures+=("$unsupported_key_syntax_case")
    fi
done
if [[ ${#unsupported_key_syntax_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator accepted unsupported top-level YAML key syntax: ${unsupported_key_syntax_failures[*]}"
fi

test_start "skill validator allows canonical block-sequence top-level requires metadata"
requires_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-requires.XXXXXX")"
p0p4_register_cleanup "$requires_root"
p0p4_write_valid_skill_fixture "$requires_root/requires-validator-skill"
awk 'NR == 3 { print "requires:"; print "  - assistant-review"; print "  - assistant-tdd" } { print }' "$requires_root/requires-validator-skill/SKILL.md" >"$requires_root/skill.tmp"
mv "$requires_root/skill.tmp" "$requires_root/requires-validator-skill/SKILL.md"
if "$skill_validator" --skill "$requires_root/requires-validator-skill" >/dev/null; then
    pass
else
    fail "validator rejected canonical block-sequence requires metadata"
fi

test_start "skill validator rejects repeated top-level requires blocks"
repeated_requires_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-repeated-requires.XXXXXX")"
p0p4_register_cleanup "$repeated_requires_root"
repeated_requires_failures=()
for repeated_requires_case in same_dependency different_dependency; do
    repeated_requires_skill="$repeated_requires_root/${repeated_requires_case//_/-}-validator-skill"
    repeated_requires_err="$repeated_requires_root/$repeated_requires_case.err"
    p0p4_write_valid_skill_fixture "$repeated_requires_skill"
    case "$repeated_requires_case" in
        same_dependency)
            awk 'NR == 3 { print "requires:"; print "  - assistant-review"; print "requires:"; print "  - assistant-review" } { print }' "$repeated_requires_skill/SKILL.md" >"$repeated_requires_skill/skill.tmp"
            ;;
        different_dependency)
            awk 'NR == 3 { print "requires:"; print "  - assistant-review"; print "requires:"; print "  - assistant-tdd" } { print }' "$repeated_requires_skill/SKILL.md" >"$repeated_requires_skill/skill.tmp"
            ;;
    esac
    mv "$repeated_requires_skill/skill.tmp" "$repeated_requires_skill/SKILL.md"
    if "$skill_validator" --skill "$repeated_requires_skill" >/dev/null 2>"$repeated_requires_err" \
        || ! grep -Fq "FRONTMATTER_REQUIRES_DUPLICATE" "$repeated_requires_err"; then
        repeated_requires_failures+=("$repeated_requires_case")
    fi
done
if [[ ${#repeated_requires_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator did not reject repeated requires blocks: ${repeated_requires_failures[*]}"
fi

test_start "skill validator rejects inline and empty top-level requires metadata"
invalid_requires_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-invalid-requires.XXXXXX")"
p0p4_register_cleanup "$invalid_requires_root"
invalid_requires_failures=()
for invalid_requires_line in \
    'requires: [assistant-review, assistant-tdd]' \
    'requires: []' \
    'requires:'; do
    invalid_requires_slug="$(printf '%s' "$invalid_requires_line" | tr -cd '[:alnum:]' | tr '[:upper:]' '[:lower:]')"
    invalid_requires_skill="$invalid_requires_root/$invalid_requires_slug"
    invalid_requires_err="$invalid_requires_root/$invalid_requires_slug.err"
    p0p4_write_valid_skill_fixture "$invalid_requires_skill"
    awk -v line="$invalid_requires_line" 'NR == 3 { print line } { print }' "$invalid_requires_skill/SKILL.md" >"$invalid_requires_skill/skill.tmp"
    mv "$invalid_requires_skill/skill.tmp" "$invalid_requires_skill/SKILL.md"
    if "$skill_validator" --skill "$invalid_requires_skill" >/dev/null 2>"$invalid_requires_err" \
        || ! grep -Fq "FRONTMATTER_REQUIRES_FORMAT" "$invalid_requires_err"; then
        invalid_requires_failures+=("$invalid_requires_line")
    fi
done
if [[ ${#invalid_requires_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator did not reject unsupported requires forms: ${invalid_requires_failures[*]}"
fi

test_start "skill validator rejects noncanonical requires items and interrupted block sequences"
requires_semantics_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-requires-semantics.XXXXXX")"
p0p4_register_cleanup "$requires_semantics_root"
requires_semantics_failures=()
for requires_case in quoted_item self_dependency duplicate_dependency interrupted_sequence; do
    requires_case_slug="${requires_case//_/-}"
    requires_skill="$requires_semantics_root/$requires_case_slug-validator-skill"
    requires_err="$requires_semantics_root/$requires_case.err"
    p0p4_write_valid_skill_fixture "$requires_skill"
    case "$requires_case" in
        quoted_item)
            expected_error="FRONTMATTER_REQUIRES_ITEM"
            awk 'NR == 3 { print "requires:"; print "  - \"assistant-review\"" } { print }' "$requires_skill/SKILL.md" >"$requires_skill/skill.tmp"
            ;;
        self_dependency)
            expected_error="FRONTMATTER_REQUIRES_SELF"
            awk -v skill_name="$(basename "$requires_skill")" 'NR == 3 { print "requires:"; print "  - " skill_name } { print }' "$requires_skill/SKILL.md" >"$requires_skill/skill.tmp"
            ;;
        duplicate_dependency)
            expected_error="FRONTMATTER_REQUIRES_DUPLICATE"
            awk 'NR == 3 { print "requires:"; print "  - assistant-review"; print "  - assistant-review" } { print }' "$requires_skill/SKILL.md" >"$requires_skill/skill.tmp"
            ;;
        interrupted_sequence)
            expected_error="FRONTMATTER_REQUIRES_FORMAT"
            awk 'NR == 3 { print "requires:"; print "  - assistant-review"; print ""; print "  - assistant-tdd" } { print }' "$requires_skill/SKILL.md" >"$requires_skill/skill.tmp"
            ;;
    esac
    mv "$requires_skill/skill.tmp" "$requires_skill/SKILL.md"
    if "$skill_validator" --skill "$requires_skill" >/dev/null 2>"$requires_err" \
        || ! grep -Fq "$expected_error" "$requires_err"; then
        requires_semantics_failures+=("$requires_case")
    fi
done
if [[ ${#requires_semantics_failures[@]} -eq 0 ]]; then
    pass
else
    fail "validator did not reject invalid requires semantics: ${requires_semantics_failures[*]}"
fi

test_start "skill validator allows nested semantic effort and trigger keys"
nested_metadata_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-nested-metadata.XXXXXX")"
p0p4_register_cleanup "$nested_metadata_root"
p0p4_write_valid_skill_fixture "$nested_metadata_root/nested-metadata-skill"
awk 'NR == 3 { print "execution:"; print "  effort: bounded"; print "  triggers:"; print "    - validation failure" } { print }' "$nested_metadata_root/nested-metadata-skill/SKILL.md" >"$nested_metadata_root/skill.tmp"
mv "$nested_metadata_root/skill.tmp" "$nested_metadata_root/nested-metadata-skill/SKILL.md"
if "$skill_validator" --skill "$nested_metadata_root/nested-metadata-skill" >/dev/null; then
    pass
else
    fail "validator rejected nested semantic effort or trigger keys"
fi

test_start "skill validator supports a valid contracts index"
indexed_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-indexed.XXXXXX")"
p0p4_register_cleanup "$indexed_root"
p0p4_write_valid_skill_fixture "$indexed_root/indexed-validator-skill"
cat >"$indexed_root/indexed-validator-skill/contracts/index.yaml" <<'EOF'
schema_version: "1.0"
contract: index
skill: indexed-validator-skill

authoritative_contracts:
  - path: contracts/input.yaml
    contract: input
  - path: contracts/output.yaml
    contract: output

load_sets:
  entry:
    selectors:
      - id: fixture-entry-fields
        path: contracts/input.yaml
        section: fields
        key: name
        names: [request]
  completion:
    selectors:
      - id: fixture-completion-artifacts
        path: contracts/output.yaml
        section: artifacts
        key: name
        names: [result]

fallback:
  on_missing_selector: load_full_authoritative_file
  on_invalid_selector: load_full_authoritative_file
EOF
if "$skill_validator" --skill "$indexed_root/indexed-validator-skill" >/dev/null; then
    pass
else
    fail "validator rejected a valid contracts/index.yaml"
fi

test_start "skill validator reports CONTRACT_INDEX diagnostics for malformed indexes"
malformed_index_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-malformed-index.XXXXXX")"
malformed_index_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-malformed-index-err.XXXXXX")"
p0p4_register_cleanup "$malformed_index_root" "$malformed_index_err"
p0p4_write_valid_skill_fixture "$malformed_index_root/malformed-index-skill"
cat >"$malformed_index_root/malformed-index-skill/contracts/index.yaml" <<'EOF'
schema_version: "1.0"
contract: malformed
skill: malformed-index-skill

authoritative_contracts:
  - path: contracts/input.yaml
    contract: input
  - path: contracts/output.yaml
    contract: output

load_sets:
  entry:
    selectors: []

fallback:
  on_missing_selector: ignore
EOF
if "$skill_validator" --skill "$malformed_index_root/malformed-index-skill" >/dev/null 2>"$malformed_index_err"; then
    fail "validator accepted a malformed contracts index"
elif grep -Fq "CONTRACT_INDEX_" "$malformed_index_err"; then
    pass
else
    fail "malformed index failure did not include CONTRACT_INDEX diagnostics, stderr=$(cat "$malformed_index_err")"
fi

test_start "skill validator rejects missing contract headers"
missing_header_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-missing-header.XXXXXX")"
missing_header_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-missing-header-err.XXXXXX")"
p0p4_register_cleanup "$missing_header_root" "$missing_header_err"
p0p4_write_valid_skill_fixture "$missing_header_root/missing-header-skill"
awk 'NR != 2 && NR != 3 { print }' "$missing_header_root/missing-header-skill/contracts/input.yaml" >"$missing_header_root/input.tmp"
mv "$missing_header_root/input.tmp" "$missing_header_root/missing-header-skill/contracts/input.yaml"
if "$skill_validator" --skill "$missing_header_root/missing-header-skill" >/dev/null 2>"$missing_header_err"; then
    fail "validator accepted missing contract header"
elif grep -Fq "CONTRACT_HEADER" "$missing_header_err"; then
    pass
else
    fail "missing contract header failure did not include CONTRACT_HEADER, stderr=$(cat "$missing_header_err")"
fi

test_start "skill validator rejects required input fields without on_missing"
missing_on_missing_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-missing-on-missing.XXXXXX")"
missing_on_missing_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-missing-on-missing-err.XXXXXX")"
p0p4_register_cleanup "$missing_on_missing_root" "$missing_on_missing_err"
p0p4_write_valid_skill_fixture "$missing_on_missing_root/missing-on-missing-skill"
grep -v 'on_missing:' "$missing_on_missing_root/missing-on-missing-skill/contracts/input.yaml" >"$missing_on_missing_root/input.tmp"
mv "$missing_on_missing_root/input.tmp" "$missing_on_missing_root/missing-on-missing-skill/contracts/input.yaml"
if "$skill_validator" --skill "$missing_on_missing_root/missing-on-missing-skill" >/dev/null 2>"$missing_on_missing_err"; then
    fail "validator accepted required input without on_missing"
elif grep -Fq "INPUT_REQUIRED_ON_MISSING" "$missing_on_missing_err"; then
    pass
else
    fail "missing on_missing failure did not include INPUT_REQUIRED_ON_MISSING, stderr=$(cat "$missing_on_missing_err")"
fi

test_start "skill validator rejects enum fields without enum_values"
missing_enum_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-missing-enum.XXXXXX")"
missing_enum_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-missing-enum-err.XXXXXX")"
p0p4_register_cleanup "$missing_enum_root" "$missing_enum_err"
p0p4_write_valid_skill_fixture "$missing_enum_root/missing-enum-skill"
cat >"$missing_enum_root/missing-enum-skill/contracts/input.yaml" <<'EOF'
schema_version: "1.0"
contract: input
skill: missing-enum-skill

fields:
  - name: mode
    type: enum
    required: true
    description: "Fixture mode"
    validation: "Must be a supported mode"
    on_missing: ask
EOF
if "$skill_validator" --skill "$missing_enum_root/missing-enum-skill" >/dev/null 2>"$missing_enum_err"; then
    fail "validator accepted enum field without enum_values"
elif grep -Fq "ENUM_VALUES" "$missing_enum_err"; then
    pass
else
    fail "missing enum_values failure did not include ENUM_VALUES, stderr=$(cat "$missing_enum_err")"
fi

test_start "skill validator accepts supported contract field types and rejects enum[]"
field_type_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-field-types.XXXXXX")"
field_type_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-field-types-err.XXXXXX")"
p0p4_register_cleanup "$field_type_root" "$field_type_err"
p0p4_write_valid_skill_fixture "$field_type_root/field-types-skill"
cat >"$field_type_root/field-types-skill/contracts/input.yaml" <<'EOF'
schema_version: "1.0"
contract: input
skill: field-types-skill

fields:
  - name: text
    type: string
    required: true
    description: "Fixture text"
    validation: "Non-empty"
    on_missing: ask
  - name: count
    type: int
    required: false
  - name: ratio
    type: float
    required: false
  - name: enabled
    type: boolean
    required: false
  - name: mode
    type: enum
    required: false
    enum_values: [one, two]
  - name: labels
    type: string[]
    required: false
  - name: metadata
    type: object
    required: false
  - name: records
    type: object[]
    required: false
  - name: report
    type: file
    required: false
  - name: journal_line
    type: jsonl_line
    required: false
EOF
if ! "$skill_validator" --skill "$field_type_root/field-types-skill" >/dev/null; then
    fail "validator rejected supported contract field types"
else
    sed -i.bak 's/type: string\[\]/type: enum[]/' "$field_type_root/field-types-skill/contracts/input.yaml"
    rm -f "$field_type_root/field-types-skill/contracts/input.yaml.bak"
    if "$skill_validator" --skill "$field_type_root/field-types-skill" >/dev/null 2>"$field_type_err"; then
        fail "validator accepted unsupported enum[] contract field type"
    elif grep -Fq "CONTRACT_FIELD_TYPE" "$field_type_err"; then
        sed -i.bak 's/type: enum\[\]/type: unsupported_type/' "$field_type_root/field-types-skill/contracts/input.yaml"
        rm -f "$field_type_root/field-types-skill/contracts/input.yaml.bak"
        if "$skill_validator" --skill "$field_type_root/field-types-skill" >/dev/null 2>"$field_type_err"; then
            fail "validator accepted an unknown contract field type"
        elif grep -Fq "CONTRACT_FIELD_TYPE" "$field_type_err"; then
            pass
        else
            fail "unknown contract field type failure lacked CONTRACT_FIELD_TYPE, stderr=$(cat "$field_type_err")"
        fi
    else
        fail "unsupported contract field type failure lacked CONTRACT_FIELD_TYPE, stderr=$(cat "$field_type_err")"
    fi
fi

test_start "skill validator rejects unsupported inline contract field types"
inline_type_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-inline-field-types.XXXXXX")"
inline_type_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-inline-field-types-err.XXXXXX")"
p0p4_register_cleanup "$inline_type_root" "$inline_type_err"
p0p4_write_valid_skill_fixture "$inline_type_root/inline-field-types-skill"
cat >"$inline_type_root/inline-field-types-skill/contracts/input.yaml" <<'EOF'
schema_version: "1.0"
contract: input
skill: inline-field-types-skill

fields:
  - {name: request, type: string, required: true, description: "Fixture request", validation: "Non-empty", on_missing: ask}
  - {name: nested, "type": object, required: false, object_fields: [{name: bad, "type": "enum[]"}, {name: valid, type: string}]}
EOF
if "$skill_validator" --skill "$inline_type_root/inline-field-types-skill" >/dev/null 2>"$inline_type_err"; then
    fail "validator accepted unsupported inline enum[] contract field type"
elif grep -Fq "CONTRACT_FIELD_TYPE" "$inline_type_err"; then
    sed -i.bak 's/"type": "enum\[\]"/"type": string/; s/type: string}]}/type: unsupported_type}]}/' "$inline_type_root/inline-field-types-skill/contracts/input.yaml"
    rm -f "$inline_type_root/inline-field-types-skill/contracts/input.yaml.bak"
    if "$skill_validator" --skill "$inline_type_root/inline-field-types-skill" >/dev/null 2>"$inline_type_err"; then
        fail "validator accepted reversed-order unsupported inline field type"
    elif grep -Fq "unsupported_type" "$inline_type_err"; then
        pass
    else
        fail "reversed-order inline failure did not identify unsupported_type, stderr=$(cat "$inline_type_err")"
    fi
else
    fail "inline unsupported contract field type failure lacked CONTRACT_FIELD_TYPE, stderr=$(cat "$inline_type_err")"
fi

test_start "skill validator validates nested field types in input, output artifacts, and handoffs without reading metadata types"
schema_traversal_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-schema-traversal.XXXXXX")"
schema_traversal_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-schema-traversal-err.XXXXXX")"
p0p4_register_cleanup "$schema_traversal_root" "$schema_traversal_err"
p0p4_write_valid_skill_fixture "$schema_traversal_root/schema-traversal-skill"
cat >>"$schema_traversal_root/schema-traversal-skill/SKILL.md" <<'EOF'
| `contracts/phase-gates.yaml` | fixture phase gates |
| `contracts/handoffs.yaml` | fixture handoffs |
EOF
cat >"$schema_traversal_root/schema-traversal-skill/contracts/input.yaml" <<'EOF'
schema_version: "1.0"
contract: input
skill: schema-traversal-skill

fields:
  - name: request
    type: object
    required: true
    description: "Fixture request"
    validation: "Non-empty"
    on_missing: ask
    object_fields:
      - name: options
        type: object
        required: true
        object_fields:
          - name: labels
            type: string[]
            required: true
EOF
cat >"$schema_traversal_root/schema-traversal-skill/contracts/output.yaml" <<'EOF'
schema_version: "1.0"
contract: output
skill: schema-traversal-skill

metadata:
  type: unsupported_metadata_type

artifacts:
  - name: result
    type: object
    required: true
    description: "Fixture result"
    validation: "Non-empty"
    on_fail: "Re-run the fixture skill and provide a result"
    object_fields:
      - name: details
        type: object
        required: true
        object_fields:
          - name: status
            type: enum
            required: true
            enum_values: [ready]
EOF
cat >"$schema_traversal_root/schema-traversal-skill/contracts/phase-gates.yaml" <<'EOF'
schema_version: "1.0"
contract: phase-gates
skill: schema-traversal-skill

gates:
  - phase: FIXTURE
    checkpoint_start: "--- PHASE: FIXTURE ---"
    checkpoint_end: "--- PHASE: FIXTURE COMPLETE ---"
    exit_assertions:
      - id: F1
        check: "Fixture phase completed"
        on_fail: "Complete the fixture phase"
EOF
cat >"$schema_traversal_root/schema-traversal-skill/contracts/handoffs.yaml" <<'EOF'
schema_version: "1.0"
contract: handoffs
skill: schema-traversal-skill

worker_status_protocol:
  type: unsupported_metadata_type

handoffs:
  - name: orchestrator_to_worker
    from: Orchestrator
    to: Worker
    phase: FIXTURE
    context_fields:
      - name: context
        type: object
        required: true
        object_fields:
          - name: source
            type: string
            required: true
    return_fields:
      - name: result
        type: object
        required: true
        object_fields:
          - name: summary
            type: string
            required: true
EOF
if ! "$skill_validator" --skill "$schema_traversal_root/schema-traversal-skill" >/dev/null; then
    fail "validator rejected valid nested input, output, and handoff field types or treated metadata type as a field type"
else
    sed -i.bak 's/type: enum/type: enum[]/' "$schema_traversal_root/schema-traversal-skill/contracts/output.yaml"
    rm -f "$schema_traversal_root/schema-traversal-skill/contracts/output.yaml.bak"
    if "$skill_validator" --skill "$schema_traversal_root/schema-traversal-skill" >/dev/null 2>"$schema_traversal_err"; then
        fail "validator accepted unsupported nested output artifact field type"
    elif ! grep -Fq "CONTRACT_FIELD_TYPE" "$schema_traversal_err"; then
        fail "nested output artifact failure lacked CONTRACT_FIELD_TYPE, stderr=$(cat "$schema_traversal_err")"
    else
        sed -i.bak 's/type: enum\[\]/type: enum/' "$schema_traversal_root/schema-traversal-skill/contracts/output.yaml"
        rm -f "$schema_traversal_root/schema-traversal-skill/contracts/output.yaml.bak"
        sed -i.bak 's/type: string/type: unsupported_type/' "$schema_traversal_root/schema-traversal-skill/contracts/handoffs.yaml"
        rm -f "$schema_traversal_root/schema-traversal-skill/contracts/handoffs.yaml.bak"
        if "$skill_validator" --skill "$schema_traversal_root/schema-traversal-skill" >/dev/null 2>"$schema_traversal_err"; then
            fail "validator accepted unsupported nested handoff field type"
        elif grep -Fq "CONTRACT_FIELD_TYPE" "$schema_traversal_err"; then
            sed -i.bak 's/type: unsupported_type/type: string/' "$schema_traversal_root/schema-traversal-skill/contracts/handoffs.yaml"
            rm -f "$schema_traversal_root/schema-traversal-skill/contracts/handoffs.yaml.bak"
            nonstring_type_failures=()
            for nonstring_type_case in boolean number null array object; do
                case "$nonstring_type_case" in
                    boolean) nonstring_type_value=true ;;
                    number) nonstring_type_value=7 ;;
                    null) nonstring_type_value=null ;;
                    array) nonstring_type_value='[string]' ;;
                    object) nonstring_type_value='{kind: string}' ;;
                esac
                sed -i.bak "s/type: enum/type: $nonstring_type_value/" "$schema_traversal_root/schema-traversal-skill/contracts/output.yaml"
                rm -f "$schema_traversal_root/schema-traversal-skill/contracts/output.yaml.bak"
                if "$skill_validator" --skill "$schema_traversal_root/schema-traversal-skill" >/dev/null 2>"$schema_traversal_err" \
                    || ! grep -Fq "CONTRACT_FIELD_TYPE" "$schema_traversal_err" \
                    || grep -Fq "line 0" "$schema_traversal_err"; then
                    nonstring_type_failures+=("$nonstring_type_case")
                fi
                sed -i.bak "s/type: $nonstring_type_value/type: enum/" "$schema_traversal_root/schema-traversal-skill/contracts/output.yaml"
                rm -f "$schema_traversal_root/schema-traversal-skill/contracts/output.yaml.bak"
            done
            if [[ ${#nonstring_type_failures[@]} -eq 0 ]]; then
                pass
            else
                fail "validator did not reject non-string nested contract field types with a real or omitted locus: ${nonstring_type_failures[*]}"
            fi
        else
            fail "nested handoff failure lacked CONTRACT_FIELD_TYPE, stderr=$(cat "$schema_traversal_err")"
        fi
    fi
fi

test_start "contract guide and validator share the canonical field-type vocabulary"
canonical_types='string, int, boolean, enum, string[], object, object[], float, file, jsonl_line'
if grep -Fq "Field types: \`string\`, \`int\`, \`boolean\`, \`enum\`, \`string[]\`, \`object\`, \`object[]\`, \`float\`, \`file\`, \`jsonl_line\`" "$FRAMEWORK_DIR/docs/skill-contract-design-guide.md" \
    && grep -Fq 'string|int|float|boolean|enum' "$skill_validator" \
    && grep -Fq 'file|jsonl_line' "$skill_validator"; then
    pass
else
    fail "contract guide and validator do not share the canonical field-type vocabulary"
fi

test_start "skill validator rejects analysis skills missing phase gates contract"
missing_phase_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-missing-phase.XXXXXX")"
missing_phase_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-missing-phase-err.XXXXXX")"
p0p4_register_cleanup "$missing_phase_root" "$missing_phase_err"
p0p4_write_valid_skill_fixture "$missing_phase_root/missing-phase-skill"
cat >>"$missing_phase_root/missing-phase-skill/SKILL.md" <<'EOF'
| `contracts/phase-gates.yaml` | fixture phase gates |
EOF
if "$skill_validator" --skill "$missing_phase_root/missing-phase-skill" >/dev/null 2>"$missing_phase_err"; then
    fail "validator accepted analysis skill missing phase-gates contract"
elif grep -Fq "CONTRACT_MISSING" "$missing_phase_err" \
    && grep -Fq "phase-gates.yaml" "$missing_phase_err"; then
    pass
else
    fail "missing phase-gates failure did not include CONTRACT_MISSING, stderr=$(cat "$missing_phase_err")"
fi

test_start "skill validator rejects process skills missing handoffs contract"
missing_handoffs_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-missing-handoffs.XXXXXX")"
missing_handoffs_err="$(mktemp "${TMPDIR:-/tmp}/skill-validator-missing-handoffs-err.XXXXXX")"
p0p4_register_cleanup "$missing_handoffs_root" "$missing_handoffs_err"
p0p4_write_valid_skill_fixture "$missing_handoffs_root/missing-handoffs-skill"
cat >>"$missing_handoffs_root/missing-handoffs-skill/SKILL.md" <<'EOF'
| `contracts/phase-gates.yaml` | fixture phase gates |
| `contracts/handoffs.yaml` | fixture handoffs |
EOF
cat >"$missing_handoffs_root/missing-handoffs-skill/contracts/phase-gates.yaml" <<'EOF'
schema_version: "1.0"
contract: phase-gates
skill: missing-handoffs-skill

gates:
  - phase: FIXTURE
    checkpoint_start: "--- PHASE: FIXTURE ---"
    checkpoint_end: "--- PHASE: FIXTURE COMPLETE ---"
    exit_assertions:
      - id: F1
        check: "Fixture phase completed"
        on_fail: "Complete the fixture phase"
EOF
if "$skill_validator" --skill "$missing_handoffs_root/missing-handoffs-skill" >/dev/null 2>"$missing_handoffs_err"; then
    fail "validator accepted process skill missing handoffs contract"
elif grep -Fq "CONTRACT_MISSING" "$missing_handoffs_err" \
    && grep -Fq "handoffs.yaml" "$missing_handoffs_err"; then
    pass
else
    fail "missing handoffs failure did not include CONTRACT_MISSING, stderr=$(cat "$missing_handoffs_err")"
fi

test_start "skill validator treats contract YAML aliases and Ruby object tags as invalid passive data"
safe_contract_yaml_root="$(mktemp -d "${TMPDIR:-/tmp}/skill-validator-safe-contract-yaml.XXXXXX")"
p0p4_register_cleanup "$safe_contract_yaml_root"
safe_contract_yaml_failures=()
ordinary_contract_skill="$safe_contract_yaml_root/ordinary-contract-skill"
p0p4_write_valid_skill_fixture "$ordinary_contract_skill"
cat >>"$ordinary_contract_skill/contracts/output.yaml" <<'EOF'
metadata:
  note: ordinary passive contract metadata
EOF
if ! "$skill_validator" --skill "$ordinary_contract_skill" >/dev/null; then
    safe_contract_yaml_failures+=("ordinary_contract_rejected")
fi
for safe_contract_yaml_case in alias object-tag; do
    safe_contract_yaml_skill="$safe_contract_yaml_root/$safe_contract_yaml_case-contract-skill"
    safe_contract_yaml_err="$safe_contract_yaml_root/$safe_contract_yaml_case.err"
    p0p4_write_valid_skill_fixture "$safe_contract_yaml_skill"
    if [[ "$safe_contract_yaml_case" == "alias" ]]; then
        cat >>"$safe_contract_yaml_skill/contracts/output.yaml" <<'EOF'
metadata:
  note: &ordinary_note ordinary
  copied_note: *ordinary_note
EOF
    else
        cat >>"$safe_contract_yaml_skill/contracts/output.yaml" <<'EOF'
metadata:
  note: !ruby/object:Object {}
EOF
    fi
    if "$skill_validator" --skill "$safe_contract_yaml_skill" >/dev/null 2>"$safe_contract_yaml_err"; then
        safe_contract_yaml_failures+=("$safe_contract_yaml_case accepted")
    elif ! grep -Fq "CONTRACT_FIELD_TYPE" "$safe_contract_yaml_err"; then
        safe_contract_yaml_failures+=("$safe_contract_yaml_case lacked CONTRACT_FIELD_TYPE")
    fi
done
if [[ ${#safe_contract_yaml_failures[@]} -eq 0 ]]; then
    pass
else
    fail "contract YAML trust controls failed: ${safe_contract_yaml_failures[*]}"
fi

p0p4_finish_suite "${BASH_SOURCE[0]}"
