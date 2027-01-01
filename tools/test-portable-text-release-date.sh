#!/usr/bin/env bash
#
# Tests the Released-line checks (G1 and G2) in
# tools/check-portable-text-sync.sh, its 29000-character label on the
# generated full file (case 10), its last check, of the release notes of
# the skill's version (case 11), and what --update requires before it records
# the source hash (case 12).
#
# G1: the skill must carry a well-formed "Released: YYYY-MM-DD" line directly
# after its Version line when its version sorts above the undated baseline
# (tools/skill-release-date.py --baseline), and may omit it at or below it.
# G2: every portable rendering carries the same Released value as the skill, or
# none when the skill has none. The gate reads the extractor only
# through tools/skill-release-date-client.py, so an extractor that passes the
# probe but breaks its --json contract is reported as unavailable, never as a
# malformed line or a rejected version.
#
# Every case but 2f runs a copy of the CHECKOUT gate: fresh copies
# tools/check-portable-text-sync.sh and the files it reads from the repository
# into a throwaway directory, and the case runs that copy there with bash, or,
# in case 2g, with bash -O inherit_errexit and with bash -o posix, so nothing
# in the repository is changed. No case changes the copy of the gate; cases
# 2b to 2e and 2g replace or break the copy's extractor or client. Case 2f
# runs no gate: it compares the lines that name the extractor or the client
# in the checkout gate, and in a scratch file that holds the checkout gate
# with 1 launch form appended, once per form, with the lines it allows, and
# counts the client launches in the checkout gate. Every fixture regenerates
# the generated files and sets 1 Version in the skill, every rendering and the
# short skill of the plugin, which --update reads and the check does not.
#
# A case that expects the gate to fail (expect_fail, expect_fail_without or
# expect_fail_line) runs no record on its copy, which keeps the checkout's
# recorded source hash. The case fails when the gate exits 0, when the
# gate's output does not hold the text that the case pins from the message of
# the check it targets, or when the last line of that output does not hold
# the text that the case pins for it, by default the same text;
# expect_fail_without also fails when the output holds the text that the case
# names as absent, expect_fail_line pins its text as the whole last line, and
# expect_notes_fail, for the notes cases, also pins the checker's reason as
# the whole line before it.
# The gate stops at the first check that fails and prints nothing after that
# check's message, and it compares the source hash after
# build-portable-text.py --check and check_common, with a message of several
# lines when the hash differs, then checks the release notes, with a message
# line when they fail and a closing line when they pass. So if the
# targeted check printed its message but did not stop the gate, a later
# check's message, the hash message or the closing line would follow it, and
# the case would fail.
#
# A case that expects the gate to pass first records the source hash with
# --update --force inside the copy, after writing the release notes of the
# fixture's version (record), which also regenerates the site pages with
# tools/build-site.py, so the copy carries the generator's inputs and a
# site-src/release.json that names the fixture's version; its "records" result
# fails when that update exits non-zero. expect_pass then fails when the gate
# exits non-zero. Every fixture sets its own Version and Released lines
# explicitly (an undated fixture strips them), so the suite gives the same
# verdicts on an undated checkout and on a dated one.
#
# Case 12 runs --update without --force, which asks git whether each
# hand-maintained file and the short skill differs from HEAD, so each of its
# fixtures makes the copy a git repository of its own with 1 commit, and no
# GIT_ variable of the caller that names a repository reaches those runs. A
# case that expects --update to fail also fails when the recorded hash of the
# copy is no longer the checkout's.
#
# It runs offline.
#
# Usage:
#   tools/test-portable-text-release-date.sh   Run; exit non-zero on any failure.

set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

fails=0
pass() { printf 'ok   - %s\n' "$1"; }
fail() { printf 'FAIL - %s\n' "$1" >&2; fails=$((fails + 1)); }

scratch="$(mktemp -d)"
trap 'rm -rf "${scratch}"' EXIT
work="${scratch}/work"
skill="cleanlanguage/skills/cleanlanguage/SKILL.md"
eleven="site/downloads/cleanlanguage-instructions-11k.md"
eight="site/downloads/cleanlanguage-instructions-8k.md"
short="cleanlanguage/skills/cleanlanguage-8k/SKILL.md"

fresh() {
  rm -rf "${work}"
  mkdir -p "${work}/tools" "${work}/cleanlanguage/skills" "${work}/site/downloads" "${work}/.baseline"
  local t
  for t in check-portable-text-sync.sh build-portable-text.py skill-version.py skill-release-date.py skill-release-date-client.py \
      portable-text-skill-source.sha256 build-site.py check-install-page.py sitemap-config.json release-notes-text.py; do
    cp -p "${repo_root}/tools/${t}" "${work}/tools/${t}"
  done
  # tools/build-site.py, which --update runs, reads the noindex pages with the vendored HTML5 parser of the root it
  # builds, so the copy carries tools/vendor as a checkout does.
  cp -R "${repo_root}/tools/vendor" "${work}/tools/vendor"
  cp -R "${repo_root}/cleanlanguage/skills/cleanlanguage" "${work}/cleanlanguage/skills/cleanlanguage"
  # --update, which record runs, requires the short skill of the plugin.
  cp -R "${repo_root}/cleanlanguage/skills/cleanlanguage-8k" "${work}/cleanlanguage/skills/cleanlanguage-8k"
  cp -p "${repo_root}"/site/downloads/*.md "${work}/site/downloads/"
  cp -R "${repo_root}/site-src" "${work}/site-src"
  cp -p "${repo_root}/.baseline/pin.toml" "${work}/.baseline/pin.toml"
}

# release_matches_skill: set site-src/release.json to the fixture skill's version,
# so tools/build-site.py, which --update runs, accepts the copy.
release_matches_skill() {
  python3 -I - "${work}" <<'PYREL'
import json, subprocess, sys
work = sys.argv[1]
version = subprocess.run([sys.executable, "-I", work + "/tools/skill-version.py", work + "/cleanlanguage/skills/cleanlanguage/SKILL.md"],
                         capture_output=True, text=True, check=True).stdout.strip()
path = work + "/site-src/release.json"
release = json.load(open(path, encoding="utf-8"))
release.update(version=version, tag="v" + version)
open(path, "w", encoding="utf-8").write(json.dumps(release, indent=2) + "\n")
PYREL
}

# set_meta FILE KEY VALUE SUFFIX: set the Version number, or insert or replace
# the Released line directly after Version, keeping each line ending.
# KEY "Version" replaces the number; KEY "Released" sets the line after
# Version; KEY "Released-after-Author" places it after the Author line instead;
# KEY "Released-drop" removes it; KEY "GitHub-drop" removes the GitHub line.
set_meta() {
  python3 -I - "${work}/$1" "$2" "$3" "$4" <<'PYSET'
import re, sys
path, key, value, suffix = sys.argv[1:5]
lines = open(path, encoding="utf-8", newline="").read().split("\n")
vi = next(i for i, l in enumerate(lines) if l.startswith("Version:"))
if key == "Version":
    lines[vi] = re.sub(r"^(Version:[ \t]*)[0-9.]+", lambda m: m.group(1) + value, lines[vi])
elif key == "Released":
    if lines[vi + 1].startswith("Released:"):
        lines[vi + 1] = "Released: " + value + suffix
    else:
        lines.insert(vi + 1, "Released: " + value + suffix)
elif key == "Released-after-Author":
    ai = next(i for i, l in enumerate(lines) if l.startswith("Author:"))
    lines.insert(ai + 1, "Released: " + value + suffix)
elif key == "Released-drop":
    lines = [l for l in lines if not l.startswith("Released:")]
elif key == "GitHub-drop":
    lines = [l for l in lines if not l.startswith("GitHub:")]
else:
    sys.exit("set_meta: unknown key " + key)
open(path, "w", encoding="utf-8", newline="").write("\n".join(lines))
PYSET
}

drop_released_everywhere() {
  set_meta "${skill}" Released-drop "" ""
  set_meta "${eleven}" Released-drop "" ""
  set_meta "${eight}" Released-drop "" ""
  set_meta "${short}" Released-drop "" ""
}

set_version_everywhere() {
  set_meta "${skill}" Version "$1" ""
  set_meta "${eleven}" Version "$1" ""
  set_meta "${eight}" Version "$1" ""
  set_meta "${short}" Version "$1" ""
}

regen() {
  (cd "${work}" && python3 -I tools/build-portable-text.py >/dev/null)
}

# notes_match_skill: write release-notes/<version>.md for the fixture skill's
# version, so the gate's last check, of the release notes, passes.
notes_match_skill() {
  local version
  version="$(cd "${work}" && python3 -I tools/skill-version.py "${skill}")"
  mkdir -p "${work}/release-notes"
  printf -- '<!-- Release notes of version %s -->\n- Updated the skill.\n' "${version}" > "${work}/release-notes/${version}.md"
}

# record_without_notes: record the source hash, writing no release notes.
record_without_notes() {
  release_matches_skill
  (cd "${work}" && tools/check-portable-text-sync.sh --update --force >/dev/null 2>&1)
}

record() {
  notes_match_skill
  record_without_notes
}

# An undated fixture at version $1: every Released line is stripped, whatever
# the checkout carries, and the generated files are regenerated.
undated_fixture() {
  fresh
  drop_released_everywhere
  set_version_everywhere "$1"
  regen
}

# A dated 1.0.15 fixture in which every file agrees. The 11k file drops its
# GitHub line (the condensed-budget choice for the bump), so it stays within
# its 11000-character label with the new line.
dated_fixture() {
  fresh
  set_version_everywhere 1.0.15
  set_meta "${skill}" Released 2026-11-15 "  "
  regen
  set_meta "${eleven}" GitHub-drop "" ""
  set_meta "${eleven}" Released 2026-11-15 ""
  set_meta "${eight}" Released 2026-11-15 ""
  set_meta "${short}" Released 2026-11-15 ""
}

gate_out="${scratch}/gate.out"
# The options passed to the bash that runs the gate (none by default).
gate_bash=()
run_gate() {
  local code=0
  (cd "${work}" && bash "${gate_bash[@]}" tools/check-portable-text-sync.sh) >"${gate_out}" 2>&1 || code=$?
  return "${code}"
}

expect_pass() { # label
  local code=0
  run_gate || code=$?
  if [ "${code}" -eq 0 ]; then pass "$1"; else
    fail "$1 (expected exit 0, got ${code}: $(cat "${gate_out}"))"
  fi
}

# last_line_holds TEXT: the last line of the gate's output holds TEXT.
last_line_holds() {
  local last
  last="$(tail -n 1 "${gate_out}")"
  [[ "${last}" == *"$1"* ]]
}

expect_fail() { # label fragment: the last line holds last_pin when a case set it, by default fragment; clears last_pin
  local code=0 last="${last_pin:-$2}"; last_pin=""
  run_gate || code=$?
  if [ "${code}" -eq 0 ]; then
    fail "$1 (expected a failure, the gate passed)"
  elif ! grep -Fq -- "$2" "${gate_out}"; then
    fail "$1 (failed, but not with [$2]: $(cat "${gate_out}"))"
  elif ! last_line_holds "${last}"; then
    fail "$1 (failed, but its last line does not hold [${last}]: $(cat "${gate_out}"))"
  else
    pass "$1"
  fi
}

expect_fail_without() { # label fragment absent-fragment: the last line holds fragment
  local code=0
  run_gate || code=$?
  if [ "${code}" -eq 0 ]; then
    fail "$1 (expected a failure, the gate passed)"
  elif ! grep -Fq -- "$2" "${gate_out}"; then
    fail "$1 (failed, but not with [$2]: $(cat "${gate_out}"))"
  elif grep -Fq -- "$3" "${gate_out}"; then
    fail "$1 (failed, but also with [$3]: $(cat "${gate_out}"))"
  elif ! last_line_holds "$2"; then
    fail "$1 (failed, but its last line does not hold [$2]: $(cat "${gate_out}"))"
  else
    pass "$1"
  fi
}

expect_fail_line() { # label line: the gate fails and prints line as its whole last line
  local code=0
  run_gate || code=$?
  if [ "${code}" -eq 0 ]; then
    fail "$1 (expected a failure, the gate passed)"
  elif ! grep -Fxq -- "$2" "${gate_out}"; then
    fail "$1 (failed, but no line is exactly [$2]: $(cat "${gate_out}"))"
  elif [ "$(tail -n 1 "${gate_out}")" != "$2" ]; then
    fail "$1 (failed, but its last line is not [$2]: $(cat "${gate_out}"))"
  else
    pass "$1"
  fi
}

# break_extractor OP MODE: make the copy of the extractor answer the --json op
# OP in the way MODE names, while every other op still answers and the probe
# passes, and make its CLI content modes exit 1.
break_extractor() {
  python3 -I - "${work}/tools/skill-release-date.py" "$1" "$2" <<"PYBREAK"
import sys
path, op, mode = sys.argv[1:4]
bodies = {
    "exit1": "    raise SystemExit(1)",
    "notjson": "    print(\"not json\")\n    return 0",
    "otherop": "    print(json.dumps({\"op\": \"baseline\", \"outcome\": \"value\", \"value\": \"1.0.14\"}))\n    return 0",
    "badvalue": "    print(json.dumps({\"op\": request[\"op\"], \"outcome\": \"value\", \"value\": \"2026-11-15 \"}))\n    return 0",
    "refused": "    print(json.dumps({\"op\": request[\"op\"], \"outcome\": \"refused\", \"message\": \"x\"}))\n    return 0",
}
hook = (
    "\n_real_json_main = json_main\n"
    "def json_main():\n"
    "    data = sys.stdin.buffer.read()\n"
    "    request = json.loads(data.decode(\"utf-8\"))\n"
    "    if request[\"op\"] != " + repr(op) + ":\n"
    "        sys.stdin = io.TextIOWrapper(io.BytesIO(data), encoding=\"utf-8\")\n"
    "        return _real_json_main()\n"
    + bodies[mode] + "\n"
    "_real_main = main\n"
    "def main(argv):\n"
    "    if argv[1:] in ([\"--baseline\"], [\"--json\"]):\n"
    "        return _real_main(argv)\n"
    "    return 1\n"
)
text = open(path, encoding="utf-8").read()
guard = "\nif __name__ == \"__main__\":\n"
if text.count(guard) != 1:
    sys.exit("main guard not unique in " + path)
open(path, "w", encoding="utf-8").write(text.replace(guard, hook + guard))
PYBREAK
}

# 1. The undated baseline passes.
undated_fixture 1.0.14
if record; then pass "undated 1.0.14 fixture records"; else fail "undated 1.0.14 fixture records"; fi
expect_pass "baseline 1.0.14 without a Released line passes"

# 2. G1: above the baseline, the line is required.
undated_fixture 1.0.15
expect_fail "1.0.15 without a Released line fails" "above the undated baseline 1.0.14"

# 2a. G1 compares versions numerically, by the extractor rule: at or below
#     the baseline an undated skill passes, above it it fails.
for v in 1.0.9 1.00.14; do
  undated_fixture "${v}"
  if record; then pass "undated ${v} fixture records"; else fail "undated ${v} fixture records"; fi
  expect_pass "undated ${v} (not above the baseline) passes"
done
for v in 1.0.100 1.1.0; do
  undated_fixture "${v}"
  expect_fail "undated ${v} (above the baseline) fails" "is version ${v}, above the undated baseline 1.0.14"
done

# 2a2. G1: client exit 11 at requires-date can rest on any reason the
#      extractor gives, so the gate names the version as malformed and relays
#      the reason the client printed. A part 1 digit longer than the default
#      integer-string limit of 4300 digits is bare X.Y.Z, so only the relayed
#      reason says why it was rejected.
long_version="1.0.$(python3 -I -c 'print("1" * 4301)')"
undated_fixture "${long_version}"
expect_fail_line "an undated version with a 4301-digit part relays the extractor reason" \
  "tools/skill-release-date.py rejected the version ${long_version} as malformed: skill-release-date: a part of the version has more than 4300 digits: '${long_version}'"

# 2b. A missing or broken extractor is reported as unavailable, never as a
#     malformed line.
undated_fixture 1.0.14
rm -f "${work}/tools/skill-release-date.py"
expect_fail "a missing extractor is reported as unavailable" "tools/skill-release-date.py is unavailable or broken"
undated_fixture 1.0.14
printf 'def broken(:\n' > "${work}/tools/skill-release-date.py"
expect_fail "a broken extractor is reported as unavailable" "tools/skill-release-date.py is unavailable or broken"

# 2c. An internal error of the extractor (its exit 6, the client exit 16) is
#     reported as the extractor crashing, never as an unreadable file or a
#     malformed line. The copy is made to crash inside extract, after the
#     probe has passed.
undated_fixture 1.0.14
python3 -I - "${work}/tools/skill-release-date.py" <<"PYCRASH"
import sys
path = sys.argv[1]
text = open(path, encoding="utf-8").read()
anchor = "from pathlib import Path\n"
if text.count(anchor) != 1:
    sys.exit("crash anchor not unique in " + path)
hook = "import unicodedata as _crash_mod\ndef _crash(*args, **kwargs):\n    raise RuntimeError(\"injected internal error\")\n_crash_mod.category = _crash\n"
open(path, "w", encoding="utf-8").write(text.replace(anchor, anchor + hook))
PYCRASH
expect_fail "an extractor internal error is reported as a crash" "tools/skill-release-date.py is unavailable or crashed (exit 16)"

# 2d. An extractor that passes the probe but breaks its --json
#     contract for one op is reported as unavailable at that call, never as a
#     malformed line or a rejected version.
for mode in exit1 notjson otherop badvalue refused; do
  undated_fixture 1.0.14
  break_extractor extract "${mode}"
  expect_fail_without "a broken extract reply (${mode}) is reported as unavailable" \
    "tools/skill-release-date.py is unavailable or crashed (exit 16) reading ${skill}, so its Released line could not be checked." \
    "Malformed Released"
  undated_fixture 1.0.14
  break_extractor requires_release_date "${mode}"
  expect_fail_without "a broken requires_release_date reply (${mode}) is reported as unavailable" \
    "tools/skill-release-date.py is unavailable or crashed (exit 16) deciding whether 1.0.14 needs a Released line." \
    "rejected the version"
done

# 2d2. At each call of the gate, the line in which the client names
#      its reason is relayed before the message of the gate, which is the
#      last line.
for op in baseline extract requires_release_date; do
  undated_fixture 1.0.14
  break_extractor "${op}" exit1
  last_pin="is unavailable or"
  expect_fail "the client reason is relayed at the ${op} call" \
    "skill-release-date-client: skill-release-date.py exited 1 in ${op}, so the extractor is unavailable"
done

# 2d3. An exit 0 whose output is not a bare day (which the client
#      never gives) fails as an unexpected answer, never as a Released date.
#      The message quotes both lines of that output, so its last line opens
#      with the second.
undated_fixture 1.0.14
mv "${work}/tools/skill-release-date-client.py" "${work}/tools/real-client.py"
cat > "${work}/tools/skill-release-date-client.py" <<'PYCLIENT'
import os, sys
if sys.argv[1:2] == ["extract-file"]:
    print("2026-11-15")
    print("noise")
    raise SystemExit(0)
real = os.path.join(os.path.dirname(os.path.abspath(__file__)), "real-client.py")
os.execv(sys.executable, [sys.executable, "-I", real, *sys.argv[1:]])
PYCLIENT
last_pin="noise) for the Released line of ${skill}."
expect_fail "a value that is not a bare day is not used" \
  "tools/skill-release-date.py gave an unexpected answer (2026-11-15"

# 2g. With errexit inherited by command substitutions (shopt -s
#     inherit_errexit, or POSIX mode), the gate gives the same verdicts.
for mode in "-O inherit_errexit" "-o posix"; do
  read -r -a gate_bash <<< "${mode}"
  undated_fixture 1.0.14
  if record; then pass "undated 1.0.14 fixture records (${mode})"; else fail "undated 1.0.14 fixture records (${mode})"; fi
  expect_pass "baseline 1.0.14 without a Released line passes (${mode})"
  undated_fixture 1.0.15
  expect_fail "1.0.15 without a Released line fails (${mode})" "above the undated baseline 1.0.14"
  undated_fixture 1.0.14
  break_extractor extract exit1
  expect_fail_without "a broken extract reply is reported as unavailable (${mode})" \
    "tools/skill-release-date.py is unavailable or crashed (exit 16) reading ${skill}, so its Released line could not be checked." \
    "Malformed Released"
  undated_fixture 1.0.15
  set_meta "${skill}" Released 2026-02-30 "  "
  regen
  expect_fail "an impossible date fails (${mode})" "Malformed Released: line in ${skill}: skill-release-date: not a real calendar date"
done
gate_bash=()

# 2e. A missing client fails the probe.
undated_fixture 1.0.14
rm -f "${work}/tools/skill-release-date-client.py"
expect_fail "a missing client is reported as unavailable" "tools/skill-release-date.py is unavailable or broken (probe exit 2)"

# 2f. Every launch in the gate goes through the client, whose name
#     does not contain the extractor file name. The lines of the gate that
#     name skill-release-date.py are only the messages and the comment listed
#     here, so any other line that names it, a launch in any form among them
#     (any interpreter, quoted or not, any options, a continuation line, or
#     the script run by its shebang), fails. Residual: a launch that builds
#     the name from parts or reads it from a variable is not seen.
allowed_mentions="${scratch}/allowed-mentions.txt"
cat > "${allowed_mentions}" <<'ALLOWED'
# return 1. The one shared strict extractor, tools/skill-release-date.py, does
        echo "tools/skill-release-date.py gave an unexpected answer (${out:-nothing}) for the Released line of $1." >&2
      echo "tools/skill-release-date.py is unavailable or crashed (exit ${rc}) reading $1, so its Released line could not be checked." >&2
    echo "tools/skill-release-date.py is unavailable or broken (probe exit ${prc}), so the Released lines could not be checked." >&2
      11) echo "tools/skill-release-date.py rejected the version ${sv} as malformed: ${requirement}" >&2; return 1 ;;
        echo "tools/skill-release-date.py is unavailable or crashed (exit ${prc}) deciding whether ${sv} needs a Released line." >&2
      echo "tools/skill-release-date.py gave an unexpected answer (${requirement:-nothing}) for whether ${sv} needs a Released line." >&2
ALLOWED
mentions_match() { # file: its lines that name the extractor are exactly the allowed ones
  grep -F -- "skill-release-date.py" "$1" | cmp -s - "${allowed_mentions}"
}
# The forms a direct launch could take, each ended by a PROBE-END line; each
# appended to a copy of the gate must fail the check.
launch_probes="${scratch}/launch-probes.txt"
cat > "${launch_probes}" <<'PROBES'
python3 -X utf8 tools/skill-release-date.py --baseline
PROBE-END
python3 -I \
  tools/skill-release-date.py --baseline
PROBE-END
tools/skill-release-date.py --baseline
PROBE-END
"${PYTHON:-python3}" tools/skill-release-date.py --baseline
PROBE-END
"python3" tools/skill-release-date.py --baseline
PROBE-END
PROBES
probe_copy="${scratch}/sync-probe.sh"
probes_seen=0
probes_caught=0
probe_text=""
while IFS= read -r probe_line; do
  if [ "${probe_line}" = "PROBE-END" ]; then
    probes_seen=$((probes_seen + 1))
    { cat "${repo_root}/tools/check-portable-text-sync.sh"; printf '%s' "${probe_text}"; } > "${probe_copy}"
    if ! mentions_match "${probe_copy}"; then probes_caught=$((probes_caught + 1)); fi
    probe_text=""
  else
    probe_text="${probe_text}${probe_line}
"
  fi
done < "${launch_probes}"
if [ "${probes_seen}" -eq 5 ] && [ "${probes_caught}" -eq 5 ]; then
  pass "each direct launch form fails the launch check (${probes_caught} of ${probes_seen})"
else
  fail "each direct launch form fails the launch check (${probes_caught} of ${probes_seen} caught, 5 expected)"
fi
# The client file name, checked the same way: the lines of the gate that
# name skill-release-date-client.py are only the comment and the launches
# listed here, each exactly "python3 -I tools/skill-release-date-client.py"
# and its arguments, so any other line that names it fails, one more launch
# in the listed form among them.
allowed_client="${scratch}/allowed-client.txt"
cat > "${allowed_client}" <<'ALLOWEDCLIENT'
# the reading, run in its --json mode by tools/skill-release-date-client.py
  out="$(python3 -I tools/skill-release-date-client.py extract-file "$1" 2>&1)" || rc=$?
      echo "Malformed Released: line in $1: $(python3 -I tools/skill-release-date-client.py extract-file "$1" 2>&1 >/dev/null || true)" >&2
      echo "Could not read $1 for its Released line: $(python3 -I tools/skill-release-date-client.py extract-file "$1" 2>&1 >/dev/null || true)" >&2
  baseline="$(python3 -I tools/skill-release-date-client.py baseline 2>&1)" || prc=$?
    requirement="$(python3 -I tools/skill-release-date-client.py requires-date "${sv}" 2>&1)" || prc=$?
ALLOWEDCLIENT
client_mentions_match() { # file: its lines that name the client are exactly the allowed ones
  grep -F -- "skill-release-date-client.py" "$1" | cmp -s - "${allowed_client}"
}
client_probes="${scratch}/client-probes.txt"
cat > "${client_probes}" <<'CLIENTPROBES'
python3 tools/skill-release-date-client.py baseline
PROBE-END
"python3" -I tools/skill-release-date-client.py baseline
PROBE-END
python3 -X utf8 tools/skill-release-date-client.py baseline
PROBE-END
python3 -I \
  tools/skill-release-date-client.py baseline
PROBE-END
tools/skill-release-date-client.py baseline
PROBE-END
"${PYTHON:-python3}" -I tools/skill-release-date-client.py baseline
PROBE-END
python3 -I tools/skill-release-date-client.py baseline
PROBE-END
CLIENTPROBES
probes_seen=0
probes_caught=0
probe_text=""
while IFS= read -r probe_line; do
  if [ "${probe_line}" = "PROBE-END" ]; then
    probes_seen=$((probes_seen + 1))
    { cat "${repo_root}/tools/check-portable-text-sync.sh"; printf '%s' "${probe_text}"; } > "${probe_copy}"
    if ! client_mentions_match "${probe_copy}"; then probes_caught=$((probes_caught + 1)); fi
    probe_text=""
  else
    probe_text="${probe_text}${probe_line}
"
  fi
done < "${client_probes}"
if [ "${probes_seen}" -eq 7 ] && [ "${probes_caught}" -eq 7 ]; then
  pass "each other client launch form fails the client check (${probes_caught} of ${probes_seen})"
else
  fail "each other client launch form fails the client check (${probes_caught} of ${probes_seen} caught, 7 expected)"
fi
if mentions_match "${repo_root}/tools/check-portable-text-sync.sh" \
    && client_mentions_match "${repo_root}/tools/check-portable-text-sync.sh" \
    && [ "$(grep -Fo "python3 -I tools/skill-release-date-client.py" "${repo_root}/tools/check-portable-text-sync.sh" | wc -l)" -eq 5 ]; then
  pass "every extractor launch in the gate goes through the client"
else
  fail "every extractor launch in the gate goes through the client"
fi

# 3. A consistent dated release above the baseline passes.
dated_fixture
if record; then pass "dated 1.0.15 fixture records"; else fail "dated 1.0.15 fixture records"; fi
expect_pass "1.0.15 with the same Released line everywhere passes"

# 4. G2: a rendering with a different date fails.
dated_fixture
set_meta "${eight}" Released 2026-11-16 ""
expect_fail "a rendering with a different date fails" "Released disagreement: SKILL.md=2026-11-15, ${eight}=2026-11-16"

# 5. G2: a rendering missing the date fails.
dated_fixture
set_meta "${eleven}" Released-drop "" ""
expect_fail "a rendering missing the date fails" "Released disagreement: SKILL.md=2026-11-15, ${eleven}=absent"

# 6. G1: an impossible date in the skill fails, whatever the renderings say.
undated_fixture 1.0.15
set_meta "${skill}" Released 2026-02-30 "  "
regen
expect_fail "an impossible date fails" "Malformed Released: line in ${skill}: skill-release-date: not a real calendar date"

# 7. G1: the date on the wrong line fails.
undated_fixture 1.0.15
set_meta "${skill}" Released-after-Author 2026-11-15 "  "
regen
expect_fail "the date on the wrong line fails" "is not the line directly after"

# 8. G2: a malformed line in a rendering fails.
dated_fixture
set_meta "${eleven}" Released soon ""
expect_fail "a malformed rendering line fails" "Malformed Released: line in ${eleven}: skill-release-date: the first Released line is not a bare YYYY-MM-DD date"

# 9. G2 at the baseline: a rendering dated while the skill is not fails.
undated_fixture 1.0.14
set_meta "${eight}" Released 2026-11-15 ""
expect_fail "a dated rendering beside an undated skill fails" "Released disagreement: SKILL.md=absent, ${eight}=2026-11-15"

# 10. The 29k label: the generated full file, and so its byte-equal twin, may
#     hold at most 29000 characters by wc -m. pad_full TARGET adds a line
#     of U+00E9 (e with an acute accent, 1 character and 2 bytes in UTF-8)
#     and a blank line to the fixture skill, before the heading line of the
#     section that tools/build-portable-text.py leaves out, its
#     LEFT_OUT_HEADING, written out below: a line after that heading would be
#     left out with the section, and pad_full fails the case unless the
#     fixture skill holds that heading line exactly once. The line adds its
#     length plus 2 characters to the full file; pad_full regenerates, and
#     fails the case unless the full file then holds exactly TARGET
#     characters. The
#     padded file then holds more bytes than characters, so a gate that
#     counted bytes would refuse it at 29000 and print another count at 29001.
#     At 29000 the case expects record to succeed and the gate to pass; at
#     29001 it expects the gate to fail with the label line as its whole last
#     line, so a label check that printed the line but did not stop the gate
#     fails the case. The case needs a wc -m that gives the characters of the
#     full file, not its bytes: where wc -m gives bytes, the count after
#     padding exceeds TARGET, so pad_full fails the case. On a UTF-8 file,
#     GNU coreutils 9.7 wc -m gave its bytes in the C and POSIX locales and
#     its characters in the C.UTF-8 and en_US.UTF-8 locales; uutils
#     coreutils 0.10.0 wc -m gave its characters in all 4.
full="site/downloads/cleanlanguage-instructions.md"
pad_full() { # target
  local before after
  before="$(wc -m < "${work}/${full}")"
  python3 -I - "${work}/${skill}" "$(( $1 - before - 2 ))" <<'PYPAD'
import sys
path, count = sys.argv[1], int(sys.argv[2])
if count < 1:
    sys.exit("pad_full: the full file is already too long to pad to the target")
heading = "\n## Offer automatic updates\n"
with open(path, encoding="utf-8", newline="") as fh:
    text = fh.read()
if text.count(heading) != 1:
    sys.exit("pad_full: the fixture skill does not hold the heading line of the left-out section once")
with open(path, "w", encoding="utf-8", newline="") as fh:
    fh.write(text.replace(heading, "\n" + chr(0xE9) * count + "\n" + heading))
PYPAD
  regen
  after="$(wc -m < "${work}/${full}")"
  if [ "${after}" -ne "$1" ]; then
    fail "the full file was padded to $1 characters (it holds ${after})"
    return 1
  fi
}
undated_fixture 1.0.14
if pad_full 29000; then
  if record; then pass "a full file of 29000 characters records"; else fail "a full file of 29000 characters records"; fi
  expect_pass "a full file of 29000 characters is within its label"
fi
undated_fixture 1.0.14
if pad_full 29001; then
  expect_fail_line "a full file of 29001 characters is over its label" \
    "${full} is 29001 chars, over its 29000 label."
fi

# 11. The release notes of the skill's version, the gate's last check, after
#     the source hash: release-notes/<version>.md must pass the release notes
#     checker. record writes the notes of the fixture's version, so each case
#     above that expects a pass has them, at the versions 1.0.14, 1.0.9,
#     1.00.14 and 1.0.15, and a notes path written out for 1 version fails
#     the others. Each case below records first and then changes only the
#     notes or the checker, so only the notes check can fail, and its message
#     must be the whole last line of the output. Where the checker runs, the
#     line before it must be exactly the reason the checker gives, so a gate
#     that hid that reason, which its message points to, fails too.
notes_line() { # version
  printf '%s' "SKILL.md names version $1, but its release notes file release-notes/$1.md is missing, is not a regular file, or does not follow the release notes format, whose first line names version $1 (see the reason above). Commit the high-level notes of version $1 as release-notes/$1.md with the version bump: the release workflow publishes that file as the notes of v$1 and refuses to publish without it."
}
notes="${work}/release-notes/1.0.15.md"

# expect_notes_fail LABEL REASON: the gate fails with the notes line of 1.0.15
# as its whole last line, and the line before it is exactly REASON.
expect_notes_fail() {
  local before
  expect_fail_line "$1" "$(notes_line 1.0.15)"
  before="$(tail -n 2 "${gate_out}" | sed -n 1p)"
  if [ "${before}" = "$2" ]; then pass "$1 (with the reason)"; else
    fail "$1 (the line before the last is not [$2]: $(cat "${gate_out}"))"
  fi
}

# 11a. --update records a bump whose notes are not written yet, and the gate
#      then fails on the missing notes.
dated_fixture
if record_without_notes; then pass "a bump without notes records"; else fail "a bump without notes records"; fi
expect_notes_fail "missing release notes fail" "release-notes-text: release-notes does not exist"

# 11b. Notes of white space alone, Unicode white space included, fail.
dated_fixture
if record; then
  printf '<!-- Release notes of version 1.0.15 -->\n \n\302\240\n\t\n' > "${notes}"
  expect_notes_fail "release notes of white space alone fail" \
    "release-notes-text: release-notes/1.0.15.md line 2 is neither empty nor a bullet line ('- ' and then text)"
else
  fail "dated 1.0.15 fixture records (blank notes)"
fi

# 11c. The notes of another version do not stand in for the notes of the
#      skill's version.
dated_fixture
if record; then
  mv "${notes}" "${work}/release-notes/1.0.14.md"
  expect_notes_fail "the release notes of another version do not count" \
    "release-notes-text: release-notes/1.0.15.md does not exist"
else
  fail "dated 1.0.15 fixture records (other notes)"
fi

# 11d. The notes of another version under the name of the skill's version
#      fail: the first line names 1.0.14, not 1.0.15.
dated_fixture
if record; then
  printf -- '<!-- Release notes of version 1.0.14 -->\n- Updated the skill.\n' > "${notes}"
  expect_notes_fail "the release notes of another version under its name fail" \
    "release-notes-text: release-notes/1.0.15.md line 1 is not '<!-- Release notes of version 1.0.15 -->', so the file does not name version 1.0.15 as its own"
else
  fail "dated 1.0.15 fixture records (notes of another version)"
fi

# 11e. Notes with markup that can hide text fail on its first character
#      outside the closed set of the format.
dated_fixture
if record; then
  printf -- '<!-- Release notes of version 1.0.15 -->\n- Updated the skill.\n- Fixed [notes](https://example.com/notes)\n' > "${notes}"
  expect_notes_fail "release notes with markup fail" \
    "release-notes-text: release-notes/1.0.15.md line 3 holds '[' (U+005B), which is not one of the characters release notes may hold"
else
  fail "dated 1.0.15 fixture records (notes with markup)"
fi

# 11f. Notes reached through a symbolic link fail.
dated_fixture
if record; then
  mv "${notes}" "${work}/release-notes/elsewhere.md"
  ln -s elsewhere.md "${notes}"
  expect_notes_fail "release notes through a symbolic link fail" \
    "release-notes-text: release-notes/1.0.15.md is a symbolic link"
else
  fail "dated 1.0.15 fixture records (linked notes)"
fi

# 11g. A missing checker fails the gate; it is never read as a pass.
dated_fixture
if record; then
  rm -f "${work}/tools/release-notes-text.py"
  expect_fail_line "a missing release notes checker fails" "$(notes_line 1.0.15)"
else
  fail "dated 1.0.15 fixture records (no checker)"
fi

# 11h. A passing gate names the notes of the skill's version, at a version
#      other than 1.0.15, in its closing line.
undated_fixture 1.0.14
if record && run_gate && last_line_holds "the release notes of version 1.0.14 are in release-notes/1.0.14.md."; then
  pass "a passing gate names the release notes of version 1.0.14"
else
  fail "a passing gate names the release notes of version 1.0.14 ($(cat "${gate_out}"))"
fi

# 12. What --update requires before it records the source hash. bumped_fixture
#     commits a dated 1.0.15 fixture whole as the only commit of a new
#     repository in the copy, then moves the skill, the generated files and
#     both hand-maintained files to 1.0.16. The source hash then differs from
#     the recorded one, which is the checkout's, so --update without --force
#     asks git whether the 2 hand-maintained files and the short skill differ
#     from HEAD; the 2 files do, and each case decides for the short skill.
#     run_update runs the copy's gate with --update and the options given,
#     with GIT_CEILING_DIRECTORIES naming the scratch folder, so that git
#     finds no repository above a copy that has lost its own.
#     expect_update_fail LABEL LINE LAST OPTION... fails the case when
#     --update exits 0, when no line of its output is exactly LINE, when its
#     last line is not exactly LAST, or when the recorded hash of the copy is
#     no longer the checkout's. The git commands below change only the
#     repository of the copy.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_COMMON_DIR GIT_NAMESPACE
git_id=(-c user.email=t@t -c user.name=t -c commit.gpgsign=false)
recorded="tools/portable-text-skill-source.sha256"

bumped_fixture() {
  dated_fixture
  git init -q "${work}"
  git -C "${work}" "${git_id[@]}" add -A
  git -C "${work}" "${git_id[@]}" commit -qm fixture >/dev/null
  set_meta "${skill}" Version 1.0.16 ""
  regen
  set_meta "${eleven}" Version 1.0.16 ""
  set_meta "${eight}" Version 1.0.16 ""
  release_matches_skill
}

run_update() { # option...
  local code=0
  (cd "${work}" && GIT_CEILING_DIRECTORIES="${scratch}" bash tools/check-portable-text-sync.sh --update "$@") >"${gate_out}" 2>&1 || code=$?
  return "${code}"
}

hash_kept() {
  cmp -s "${work}/${recorded}" "${repo_root}/${recorded}"
}

expect_update_fail() { # label line last option...
  local label="$1" line="$2" last="$3" code=0
  shift 3
  run_update "$@" || code=$?
  if [ "${code}" -eq 0 ]; then
    fail "${label} (expected a failure, --update exited 0: $(cat "${gate_out}"))"
  elif ! grep -Fxq -- "${line}" "${gate_out}"; then
    fail "${label} (failed, but no line is exactly [${line}]: $(cat "${gate_out}"))"
  elif [ "$(tail -n 1 "${gate_out}")" != "${last}" ]; then
    fail "${label} (failed, but its last line is not [${last}]: $(cat "${gate_out}"))"
  elif ! hash_kept; then
    fail "${label} (failed, but the recorded hash changed)"
  else
    pass "${label}"
  fi
}

refusing="Refusing to record: the portable files or the short skill failed a common check."
no_commit() { # the status of git rev-parse; the gate names the copy as pwd gives it
  printf '%s' "The skill source changed but $(cd "${work}" && pwd) is not in a git work tree whose HEAD names a commit (git rev-parse exited $1), so git cannot say whether the hand-maintained files and the short skill were modified; nothing was recorded. Run --update in a work tree of the repository, or pass --force if no change is needed."
}

# 12a. git diff exits 0 for the short skill, which is as HEAD holds it, so
#      --update refuses, and names it.
bumped_fixture
unmodified="The skill source changed but ${short} was not modified; reconcile it, or pass --force if no change is needed."
expect_update_fail "an unchanged short skill refuses the update" "${unmodified}" "${unmodified}"

# 12b. git diff exits 1 for each of the 3 files, which all differ from HEAD,
#      and the short skill carries the Version and the Released value of the
#      skill, so --update goes on and records the new hash.
bumped_fixture
set_meta "${short}" Version 1.0.16 ""
if run_update && ! hash_kept && [ "$(tail -n 1 "${gate_out}")" = "Recorded skill-source hash $(cat "${work}/${recorded}"). Reconcile the condensed files and the short skill with the skill before committing." ]; then
  pass "3 changed files and an agreeing short skill record"
else
  fail "3 changed files and an agreeing short skill record ($(cat "${gate_out}"))"
fi

# 12c. With no repository, git diff would compare 2 paths and exit 1, as for
#      a file that differs, so --update asks git rev-parse first and fails on
#      its status, here 128.
bumped_fixture
set_meta "${short}" Version 1.0.16 ""
rm -rf "${work}/.git"
expect_update_fail "a copy with no repository fails the update" "$(no_commit 128)" "$(no_commit 128)"

# 12d. In a repository whose HEAD names a branch with no commit, --update
#      fails in the same way.
bumped_fixture
set_meta "${short}" Version 1.0.16 ""
git -C "${work}" symbolic-ref HEAD refs/heads/no-commit
expect_update_fail "a HEAD that names no commit fails the update" "$(no_commit 128)" "$(no_commit 128)"

# 12e. With an index that git cannot read, git rev-parse still finds the
#      commit and git diff exits 128, which --update reports as that and does
#      not read as a difference. The 11k file is the first that it asks about.
bumped_fixture
set_meta "${short}" Version 1.0.16 ""
printf 'not an index\n' > "${work}/.git/index"
no_answer="The skill source changed but git diff exited 128, neither 0 nor 1, so it did not say whether ${eleven} was modified; nothing was recorded."
expect_update_fail "a git diff that exits 128 fails the update" "${no_answer}" "${no_answer}"

# 12f. A missing short skill fails, with --force and without it. Without it,
#      git diff exits 1 for the removed file, so only the check that it exists
#      stands in the way.
bumped_fixture
rm -f "${work}/${short}"
expect_update_fail "a missing short skill fails the update" "Missing ${short}." "${refusing}"
expect_update_fail "a missing short skill fails the update (--force)" "Missing ${short}." "${refusing}" --force

# 12g. A short skill with another Version fails, with --force and without it.
bumped_fixture
set_meta "${short}" Version 1.0.17 ""
expect_update_fail "a short skill with another Version fails the update" \
  "Version disagreement: SKILL.md=1.0.16, ${short}=1.0.17." "${refusing}"
expect_update_fail "a short skill with another Version fails the update (--force)" \
  "Version disagreement: SKILL.md=1.0.16, ${short}=1.0.17." "${refusing}" --force

# 12h. A short skill with another Released value fails, with --force and
#      without it.
bumped_fixture
set_meta "${short}" Version 1.0.16 ""
set_meta "${short}" Released 2026-11-16 ""
expect_update_fail "a short skill with another Released value fails the update" \
  "Released disagreement: SKILL.md=2026-11-15, ${short}=2026-11-16." "${refusing}"
expect_update_fail "a short skill with another Released value fails the update (--force)" \
  "Released disagreement: SKILL.md=2026-11-15, ${short}=2026-11-16." "${refusing}" --force

if [ "${fails}" -ne 0 ]; then
  printf '%d failure(s).\n' "${fails}" >&2
  exit 1
fi
echo "All Released-line sync gate cases passed."
