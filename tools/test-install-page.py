#!/usr/bin/env python3
"""Tests for tools/check-install-page.py: the install page's contract and the site-wide policy.

Each case copies the gate and the files it reads into a temporary repository
(under $TMPDIR) and, the copy with no edit aside, applies 1 fault there: it
changes or removes the install page, site/_headers,
site/_redirects, .baseline/pin.toml, the copy of the gate,
tools/check-headers.py or tools/check-inline-code.py (in 2 cases as another
user and 1 as root, adding a cached file of it too), or
adds a file that Cloudflare Pages may run or read: package.json,
functions/_middleware.js, site/_worker.js, site/_worker.js/index.js,
wrangler.json, wrangler.jsonc, wrangler.toml, runtime.txt, requirements.txt,
Pipfile or Gemfile. The copy holds the 3 stylesheets, the outline, the
release record, the full instruction file, the 2 shorter ones and, where the
committed tree holds it, the skill zip of the record's version too. A case
named with "the outline following" changes the page and the outline together,
so that the comparison with the outline passes: it expects exit 1 where 1 of
the gate's 10 rules of what the content means, or another check, refuses the
edit, and exit 0 where the gate passes it. Its
site/_redirects and site/_headers, and the whole site/ that some cases copy,
are put into the unhosted state (no hosted zip but that skill zip, whose size
the page states, no .zip.sha256 sidecar, no
SHA256SUMS, and those 2 files as unhosted_text() gives them),
so the line numbers the cases expect hold in both states. For check 7,
cases add a page or a folder named as a source, a file, a folder or a link
under site/assets/, copy the whole committed site/ over the copy, or add a
rule to
site/_redirects, among them a line that holds a character other than the
line feed at which a reading may end a line or a field, and assert that such
a line fails, that a rule whose source lies under /assets/ passes only when
its source is an exact path that no file occupies or lies above, in any
letter case, and it sends that source with the status 301 to a file under
/assets/baseline/logos/ that tools/check-baseline-pin.py pins, with no
query, fragment or further field, with a case for each of those
conditions, the statuses 200, 201, 300 and 302 to 308, 404, 0301, 3010,
301.0, +301 and 301! each in a case of its own, a placeholder :d, :x or :zz
or the splat ** as the 3rd segment, and a splat * that ends a segment of 21
characters, in place of part of the path of the font that the install page
loads, each in a case of its own, and that a header rule
for such a path still fails; in this process it also calls the gate's redirect_break()
on characters of each class that it refuses or allows
(BREAK_CHARACTERS), the line feed among
them, which no run of the gate gives it. These cases of check 7 are
examples of its contract. They do not show that no weakening of check 7
passes them, which no finite set of inputs can show; check 7's code is
held by the 2 layers below.

The test holds the code of the gate by 2 layers.

1. The digest of the gate's bytes. At the top of this file, before the test
   runs any code of the gate or of a sibling tool, gate_bytes() reads the
   bytes of tools/check-install-page.py once and stops the test with exit 1
   unless their sha256 is GATE_SHA256, a digest written in this file, which
   the gate cannot write. Its message names the file and both digests, or,
   where the bytes cannot be read, the file, the error and the digest that
   GATE_SHA256 records. Every load of the gate in this process, through
   load_gate(), then compiles and runs exactly those bytes, GATE_BYTES, as
   a new module, never through the import system, so that no cached
   bytecode stands in for them.
   make_root() writes those bytes as the copy of the gate that each case
   runs in a separate process. LOCK_PROBE and SORTED_PROBE, which load that
   copy in such a process, start with CHECKED_LOAD, the same check: they
   read its bytes once, stop with exit 1 unless their sha256 is
   GATE_SHA256, with a message that names the file in the same way, and
   compile and run exactly those bytes as a new module.
   checked_load_problems() fails unless gate_bytes() and CHECKED_LOAD each
   stop on a copy of the gate with 1 byte added, naming the file and both
   digests, and on a copy that is missing or is a folder, naming the file,
   the error that reading it raises and the digest that GATE_SHA256
   records, and unless CHECKED_LOAD loads a copy of GATE_BYTES. Every
   other case, and version_problems(), runs the copy as a script or
   through runpy, which compile its source, with no digest check, since
   some of them change the copy on purpose. What this layer adds: until a
   reviewer records a new GATE_SHA256, any change to the gate, a comment
   included, stops the test before any case and before any code of the gate
   runs in its process, whatever route the change takes, such as a helper
   reached through an alias, functools.partial or a class, a rebinding through
   globals() while the gate loads, the gate's main(), or code at its top level
   that rewrites this test's own values.
2. The reader pin, reader_pin_problems(). From GATE_BYTES, by the gate's
   syntax tree and the symbol table that Python's compiler builds for it,
   reader_names() derives READER_NAMES, which are redirect_problems() and each
   function that a def at the top level of the gate binds and that it reads by
   name, and each that those read in turn, and READER_GLOBALS, which are the
   other names of the gate that those functions read and that a statement of
   the gate binds: its constants and imports. reader_pin_problems() runs the
   code of those bytes through load_gate() and fails unless the derived names
   are exactly those written; unless each is bound exactly once in the whole
   gate, at the line of a statement at its top level, so that a later binding
   of it, a
   local one, a parameter, a global statement or a star import fails; unless
   the gate as loaded binds each function, under its wrappers
   (__wrapped__), to the function that its def makes, with that def's
   own code object, the gate's globals and no closure; and
   unless, for each name, the sha256 of its statement, as the syntax tree gives
   it with its docstring left out, and of its value as the loaded gate holds
   it, in the text that reader_pin_text() writes for it, equals READER_SHA256,
   and it names each name that differs. Where reading the bytes or loading the
   gate raises an exception or SystemExit, it gives in place of all of these 1
   problem that names the error, so that a gate that does not load fails. That
   text gives plain data by repr(), a pattern by its text and flags, and a
   module, a class or a path by its name, so another module, class or path of
   the same name gives the same digest. Plain data is a str, bytes, int, float,
   bool or None, or a tuple, a list or a dict that holds only plain data. Each
   kind, plain data included, is matched as the exact type of the value,
   compared by identity with a type that this test captured when it was
   imported (PLAIN_TYPES, PLAIN_CONTAINERS, PIN_KINDS). capture_problems()
   holds the capture: with re.Pattern, types.ModuleType, this test's REPO_ROOT,
   str, bytes, int, float, bool, tuple, list or dict rebound to a stand-in,
   pin_value() still writes a real value of that kind as before and refuses an
   instance of the stand-in. The exact type of a value, and type(None), are
   read with the builtin type(), which a rebinding of a builtin can change, a
   class that the reader pin does not see (residual 2). For a value of no such
   type, pin_value() raises UnpinnableValue, and the reader pin fails, naming
   the name, the reviewed gate included; reader_pin_text() gives pin_value() a
   value with __wrapped__ that a def does not bind. pin_value_problems() holds
   these refusals for each kind of PLAIN_TYPES, PLAIN_CONTAINERS and PIN_KINDS,
   for an instance of a subclass, for each kind but those of FINAL_KINDS, which
   Python lets no class subclass, and an object whose class gives the kind as
   its __class__, so that each kind test of pin_value() and plain_data() must
   match the exact type, and for a class with its own metaclass, an object
   whose type compares equal to every type and the other values that its
   docstring names. It also holds that the reader pin fails on a gate whose
   REQUESTED_FILES is a subclass of tuple, on the committed gate and on 2 gates
   built from it by the syntax tree: 1 gate in which that statement shares its
   line with LOADED_SEGMENTS and REDIRECT_TARGETS and a comment, and 1 gate in
   which it spans 3 lines with a comment after it, each comment kept, and each
   built gate in that layout, each part of it checked apart; that
   binding_sites() finds a 2nd binding by each source of SECOND_BINDINGS, a
   name inside each kind of unpacking target included, and finds each binding
   of each source of LINE_BINDINGS at its line, for each kind of node that
   binds or declares a name a source that binds it 2 or 3 times on 1 line
   included; and that, on the committed gate, the reader pin fails by its
   binding check for each source of GATE_BINDINGS, a 2nd binding of
   REQUESTED_FILES on the line of its statement or by a later statement that
   leaves 1 statement that top_statements() gives for it and its value as they
   were. binding_form_problems() fails unless, on the committed gate with each
   name of READER_NAMES and READER_GLOBALS bound by each form of BINDING_FORMS
   at each depth of BINDING_DEPTHS at which Python compiles it, the reader pin
   gives exactly 1 problem, which names exactly the line of the name's
   statement and the line of each such binding, so that a binding check that
   skips any 1 such binding for any 1 name fails. binding_forms() makes
   the 98 forms of BINDING_FORMS as the product of each binding node and each
   parent node that holds it, sync and async, with the global and the nonlocal
   statement; binding_depths() makes the 13 depths of BINDING_DEPTHS: the top
   level, the body of a def, of an async def and of a class, and each nesting
   of 2 of those 3 kinds of scope; 1170 placements in all, and 1217 bindings of
   each name. It fails, too, unless the binding nodes that ast.walk finds
   across the placements, each as its parent node class, field, node class and
   async flag, are exactly the 74 that remain of the 80 that
   binding_inventory() reads from the ast node classes and their fields apart
   from BINDING_FORMS, once the 6 that Python compiles nowhere
   (INVENTORY_REFUSED) are taken away; unless each placement that BINDING_NEEDS
   leaves out fails to compile; and unless binding_form_gate() places exactly
   the pairs of form and depth of binding_pairs(), read from the tables apart
   from binding_placements(). It fails, too, unless binding_pin_problems() finds
   that the generator makes exactly the forms of BINDING_PIN_FORMS, each with
   the text that BINDING_PIN_TEXTS pins beside its words, and the depths of
   BINDING_PIN_DEPTHS, in their order, and gives BINDING_PIN_PLACEMENTS
   placements and BINDING_PIN_BINDINGS bindings of each name, that
   binding_inventory() less INVENTORY_REFUSED holds BINDING_PIN_INVENTORY
   members and INVENTORY_REFUSED holds BINDING_PIN_REFUSED, literals written
   apart from the generator, and that the counts of forms, depths, placements,
   bindings, inventory members and refused members above are those that the
   literals give, and that the docstring of binding_depths() points to this
   docstring for the count of depths. control_problems() fails unless each rule
   of capture_problems(), pin_value_problems(), scope_sentence_problems(),
   reader_pin_problems(), binding_form_problems() and name_site_problems() that
   its docstring lists makes its check fail on a stand-in that breaks that
   rule; the rules of the span and of the restore are held by those checks as
   they run. each_name_control_problems() fails unless each rule that
   reader_pin_problems() states for each name, those of the binding of a
   function included, makes it fail on a stand-in that breaks the rule for 1
   name, each name of READER_NAMES and READER_GLOBALS in turn; unless layout()
   fails with 0 and with 2 statements of each name that it reads; unless the
   reader pin gives exactly 1 problem, the problem that names the error, for a
   source that does not parse and for a gate that raises an exception or
   SystemExit when it loads, and the problem of a star import for 1 inside a
   true conditional; and unless binding_sites() finds each name of READER_NAMES
   and READER_GLOBALS in each source of SECOND_BINDINGS and LINE_BINDINGS as
   pin_value_problems() requires it to find REQUESTED_FILES
   (name_site_problems()). So a check narrowed to the names that
   control_problems() uses fails. The pin holds the values that a reviewed gate
   defines in ordinary code. A value built to pose as another kind in a way
   that pin_value() does not refuse, and code at the gate's top level that
   changes this test's functions or values, are held only by the reviewer who
   reads the gate's diff, since the gate's code runs in this process before the
   pin reads any value. The 1st layer is the control that makes every such gate
   need that review. What this layer adds to the 1st: a change to the gate
   whose new GATE_SHA256 is recorded still fails, naming the function or value,
   where it changes a statement that this layer holds, until its own digest is
   renewed too, so that a change to check 7 does not pass unnamed inside a
   change elsewhere in the gate. It follows only names read directly: a helper
   that a pinned function reaches in any other way than by reading the name
   that a def at the gate's top level binds is not derived, and its code is in
   no digest here. Examples of that class, not a complete list, are a helper
   reached through a class or getattr(), or through an attribute of a module or
   a path that a pinned name holds. A helper reached through the value of a
   pinned name for which pin_value() raises UnpinnableValue, such as an alias
   of a function, a lambda assigned at the top level, functools.partial, a dict
   or a list of functions or of classes, a subclass of dict or tuple, or a set
   of functions, is in that class too, but there the test fails closed: the
   reader pin fails on such a gate, the reviewed one included. Its binding
   check does not see a rebinding made while the gate loads that leaves each
   pinned statement and the text of each pinned value as they were. Examples of
   that class, not a complete list, are a rebinding through globals(), setattr
   or exec of a builtin, of a module by another module of the same name, of
   __file__, of a pinned value by another module, class or path of the same
   name, of load_tool by an lru_cache wrapper of its own function, or of a
   function of a sibling tool, rebound and restored around a call.

A reviewer records a new digest of either layer only after reading the
change. The residuals, stated once:

1. Renewing a digest accepts whatever the diff holds. A change that edits
   the gate and records the new GATE_SHA256, and the new READER_SHA256
   digests where it changes a statement of the reader pin, passes. The test
   then guarantees that the bytes of the gate that run are those that a
   reviewer accepted, not that they are right or that no weakening of
   check 7 can pass.
2. Once a new GATE_SHA256 is recorded, a change that alters what the reader
   does by a route that the reader pin does not follow passes the test and
   is held only by review of the gate's diff. Examples of such routes, not
   a complete list: a helper of the class that the reader pin does not
   derive (above), other than one reached through a value on which the
   test fails closed, such as one reached through a class or getattr(), or
   through an attribute of a module or a path that a pinned name holds; a
   value built to pose as another kind in a way that pin_value() does not
   refuse (above); a rebinding through globals(), setattr or exec, while
   the gate loads, of the class that its binding check does not see
   (above), or when the gate runs as a command; the gate's main(), which
   reads site/_redirects and gives it to redirect_problems() and is not
   pinned; and code at the gate's top level that changes this test's
   functions or values, pin_value() among them, once gate_bytes() has
   checked the bytes.
3. Code outside the gate is pinned by neither layer and can change what the
   gate or this test does. Examples, not a complete list:
   tools/check-baseline-pin.py, which load_tool() runs and whose load_pin()
   pinned_files() reuses; the 2 sibling tools that this test loads in its
   own process through the import system, tools/check-baseline-pin.py in
   pinned_baseline() and tools/check-inline-code.py in version_problems(),
   where a cached bytecode file of either can stand in for its source,
   though both loads run only after gate_bytes() has checked the gate; and
   Python's own modules, such as re, held only by the version guard.
4. An edit to tools/test-install-page.py itself is held only by review. An
   edit that also changes GATE_SHA256, gate_bytes(), CHECKED_LOAD or the reader
   pin passes, as does an edit that makes main() run the cases, or read those
   it left unrun, with another loop or look, in main() or before
   main_call_problems() runs, and an edit that removes a rule from 1 of the
   checks that control_problems() or each_name_control_problems() holds and
   from that control function too. So does an edit that removes or weakens a
   control of a check in control_problems() or each_name_control_problems(),
   other than a rule of their control helpers. The grids of
   wanted_grid_problems(), place_grid_problems() and exact_grid_problems(), and
   the grid of zero_controls(), hold the rules of the control helpers: the n
   times rule and the raise path of both expect() and of rebound_problems(),
   the place rule of exactly(), the rule of exact_problems() of exactly 1
   problem, the guard of zero_controls() of exactly 1 statement, and what the 2
   wrappers of each_name_control_problems() pass on; each grid holds its count
   of cells to a literal written apart from its variables, so that a grid
   narrowed or widened alone fails. The controls that the docstring of
   control_problems() states hold the calls half of each grid's check of its
   counts; its cells half rests on review, since no control varies the count of
   the cells that the grid runs. An edit that changes a helper together with
   its grid, its oracle and the literal of its count of cells, and an edit that
   weakens a comparison of a grid's oracle alone, so that it accepts more than
   the count that it holds, since the real helpers give exactly that count,
   still rest on review. So does an edit that makes the binding check of the
   reader pin skip a binding by a trait of it that binding_form_problems() does
   not vary, such as its line, its text, its place among the targets or names
   of its statement, the statement that holds it other than a scope, or a
   nesting of 3 scopes or more, which BINDING_DEPTHS does not hold, since it
   nests only 2; so does a binding node in a parent that the ast module of the
   Python that runs the test does not give, or a name node in a target field
   that TARGET_FIELDS, listed from the language reference since the ast module
   gives no context for a field, does not name; so does a change to the
   literals of binding_pin_problems() made together with the same change to the
   generator; so does a call of a check of main() made through another name, or
   whose result main() does not add to its failures, which
   check_call_problems() does not read, and a change to MAIN_CALL_PIN made
   together with the same change to main() and MAIN_CHECKS, such as a check
   removed from all 3 and its words from the pass line; and an edit that makes
   the reader pin give more than 1 problem for an error other than those that
   each_name_control_problems() raises: no finite set of gates holds every such
   trait or error. An edit that changes a pinned literal, such as
   MAIN_CALL_PIN, BINDING_PIN_TEXTS or BINDING_PIN_INVENTORY, together with the
   code that it pins passes; that is a visible change, held by review. The test
   cannot hold itself against its own edits.
5. The residuals of the gate's own guarantee, which its module docstring
   accepts, are unchanged, including how Pages really matches `:name` and a
   splat across `/`, which has not been observed (an inference, made with
   no network).
6. Every edit of the gate, a comment or a docstring included, stops the test
   before any case until GATE_SHA256 is renewed. Docstrings are left out of
   the digests of the reader pin, and `ast` drops comments, so a prose fix
   of the gate needs no new digest in READER_SHA256; a refactor of the
   reader needs both.

Each case runs the gate in its temporary repository as a separate process
and asserts its exit code and, where a case gives them as (code, words),
that its output holds those words, so that a crash, which also exits 1,
does not pass for a
refusal. A case that gives its words as a tuple states its whole set of
problems: its output must hold each of those words, and each line by which
the gate writes a problem must hold 1 of them (run_gate()), which
problem_set_problems() holds on a stand-in for the gate. A case that gives
1 string, or a code alone, passes whatever other problems its fault sets
off. Words that a case gives as a Whole are a whole message of the gate
(holds_words()): the case of the copy with no edit holds the pass message,
all that the gate writes when it passes; problem_set_problems() holds that
reading too, and the reading of 1 whole problem, a line of the output after
its start. 1 case, of LOCKED_CASES, runs the gate through LOCK_PROBE in place
of the gate alone: the probe loads the copy of the gate, wraps its
occupied() to record each folder it could not list, sets the folder
LOCKED_FOLDER to mode 000 and runs the gate's main(). It exits 4 unless
occupied() recorded the refusal that names that folder, and otherwise with
main()'s code, and the case expects exit 1 and the refusal that names its
redirect source and that folder. Root lists a folder whatever its mode, so
under root that case is not run, and main() names it as skipped, as it names
the 2 mode-000 load cases. 2 cases, of CASE_FOLDER_CASES, run the gate
through SORTED_PROBE, which loads the copy of the gate, wraps its
list_folder() to give the entries of each folder sorted by name, so that
site/assets/QZM is listed before site/assets/qzm, and exits with main()'s
code; the file that occupies their source lies in the folder listed last in
1 case and in the folder listed first in the other, so occupied() must enter
each folder whose name matches a segment in any letter case. They need 2
folders whose names differ only in letter case, which a file system that
treats such names as 1 cannot hold, so main() first probes the scratch
folder of each of them (folds_letter_case()), not the platform's name, and
where the file system there treats such names as 1, it does not run the
case and names it as skipped with the reason FOLDED (letter_case_skip()).
main() runs the cases in case_run_problems(), which runs them in run_cases()
and fails unless it ran each case and
each residual, or left it unrun with a reason, exactly once, each case it
did not run is of CASE_FOLDER_CASES with FOLDED, and, for each such case,
a folder made as qzcase in a new scratch folder is found as QZCASE
(folds_on_second_look(), read by unrun_problems()); its count of the cases
run is of those it ran. second_look_problems() fails unless
folds_on_second_look() gives the answer of a new stand-in folder that treats
such names as 1 and of 1 that does not, having made qzcase there alone, lets
through the PermissionError of a stand-in folder that refuses to make it,
and on this file system gives what folds_letter_case() gives, unless
unrun_problems(), given stand-ins for the look, fails each unrun case but a
case of CASE_FOLDER_CASES with FOLDED whose look gives True, a look that
raises an OSError included, and unless case_run_problems(), given stand-ins
for run_cases() and the look, gives the failures of the loop, fails a case
run twice or neither run nor left unrun and fails a case left unrun with
FOLDED unless the look gives True. main_call_problems() fails unless
case_run_problems() takes run_cases() and folds_on_second_look() by default
and main() calls it exactly once, as case_run_problems(run, wanted,
run_cases, folds_on_second_look), calls none of run_cases(),
unrun_problems() and folds_on_second_look() itself, binds none of the names
of those 4 functions by a name node or by the asname, or else the whole
dotted name, of an import (import run_cases.y, which binds run_cases, passes),
declares no name global or nonlocal and sets or deletes no attribute. It reads
only those forms in the syntax tree, so an edit to main() that runs the cases
another way, as through globals() or under another name, or an edit that changes
those functions before main_call_problems() runs, rests on review. No case holds
main()'s own use of what case_run_problems() returns, as none holds its use of
any check it calls. check_call_problems() reads main()'s pass line from the
syntax tree and fails unless each phrase of it is a phrase of MAIN_CHECKS, and
unless main() makes each call that MAIN_CHECKS ties to those phrases, and
the statement failures += looped, exactly 1 time, as the syntax tree
writes it; and unless MAIN_CALL_PIN, a literal written apart from
MAIN_CHECKS, equals both the set of calls of checks that main() makes
and the set of calls that MAIN_CHECKS ties to its phrases, each entry of
MAIN_CHECKS ties at least 1 call or statement, and main() makes each
call that it pins exactly 1 time; main_call_problems() holds the call of
check_call_problems(), and check_call_problems() that of
main_call_problems().
Where the file system holds both names, a case whose copy
holds 2 names in 1 folder that differ only in letter case, 2 folders, 2
files or a folder and a file (case_twins()), fails unless it is of
CASE_FOLDER_CASES, a case of CASE_FOLDER_CASES whose copy holds none fails
(twin_problems()), and a case whose copy holds a folder that case_twins()
cannot list fails, so that no other case relies on such names unnoticed.
letter_case_problems() fails unless folds_letter_case() gives the answer
of a stand-in folder that treats such names as 1 and of 1 that does not,
lets through the PermissionError of a stand-in folder that refuses to make
QZCASE with it, and on the scratch folder the answer that a 2nd look at its
names gives,
letter_case_skip() skips exactly the cases of CASE_FOLDER_CASES whose
probe finds folding, with FOLDED, and probes no other case, case_twins()
finds folder, file and mixed twins and raises an OSError for a folder that
it cannot list, and twin_problems() rejects twins outside
CASE_FOLDER_CASES and a case of it without twins. case_loop_problems()
fails unless run_cases(), given stand-ins for the probe, the copy, the
reading of twins and the gate, skips exactly as the stand-in probe finds,
runs every other case, fails a case outside CASE_FOLDER_CASES whose copy
holds twins or a folder that cannot be listed and a case of it whose copy
holds none, so that main()'s reading of the skip and of twins is held
where main() makes it. 3 cases put
a ``</ script>``, markup in a ``title`` and a comment
ended by ``--!>`` on the page, and 3 run a copy of the gate that expects
the other reading of 1 of its ``READING_PROBES``, expecting exit 3 and the
probe's name, as the gate gives them on a Python that reads that probe's
fragment otherwise. 2 more each run a copy in which the probe of a
``</ script>`` inside a ``script`` or the probe of markup in a ``title`` reads
its ``h1`` inside an open ``div``, as on a Python whose html.parser opens
elements inside a ``script`` or a ``title``, with
``tools/check-inline-code.py`` removed, expecting exit 3 and the probe's name,
which the copy cannot give if that probe tries to read that file. The probe of
a comment ended by ``--!>`` has no ``</br>``, and its only start tag is its
``h1``'s, with only the comment before it, so no reading of it meets a start
tag or a ``</br>`` while an element is open, and parse() reads that file only
at a start tag, a self-closing one included, or a ``</br>`` end tag that it
meets while it holds an element open. probe_name_problems() fails unless
PROBE_NAMES holds the names of the gate's ``READING_PROBES`` in their order, so
that each probe has its copy. 1 more check asserts that the gate's
docstring names the scripts in ``ALLOWED_SCRIPTS``, and 1 that this
file's own source carries no ``?v=`` token starting with a digit apart from
those KEPT_TOKENS names, since a case writes the current baseline version as
BASELINE, read from ``.baseline/pin.toml``, and 1 is
version_binding_problems(), whose docstring states what it reports and what it
passes. A further check, hidden_link_problems(), runs the gate's parse() in
this process on the 8 fragments of HIDDEN_LINKS and fails if parse() reads no
link of a fragment as hidden, if a link it reads as hidden has visible text on
a fragment that parse() does not hide as a whole, if a fragment that parse()
hides as a whole has no h1 or an h1 that does not read as hidden, or if loading
the gate or reading the fragments raises an exception. It reads only the
anchors, h1 elements and page_hidden of the parser that parse() returns.
hidden_link_exit_problems() fails
unless hidden_link_problems(), given a stand-in for the gate whose parse()
raises SystemExit(3), as the gate's die() does, returns the problem that names
SystemExit(3). gate_exit_problems(), copy_exit_problems(),
in_process_run_problems() and run_rule_case_problems() are for this test's own
catches: a SystemExit raised in this process by a load or run of the gate or a
sibling, as the gate's die() raises it, and an OSError from a scratch copy are
to be named failures, not an exit with no failure line or a traceback. The
cases of RUN_RULE_CASES give the start of each problem that
in_process_run_problems() is to return on their planted sources. Exit 0 when
every case passes; 1 otherwise, naming each failing case. Each of RESIDUALS is
a fault the gate passes, such as markup in which a browser may hide or empty
what the gate checks; it must exit 0, and the gate's docstring must name it, so
that what the gate says it checks cannot outgrow its code unnoticed.

It also fails unless the gate's INSTALL_HEADERS (check 7) holds exactly the
headers and values that the committed site/_headers sets under each URL
pattern that the gate's reaches_page() reads as able to match an install page
or a file the page loads, and unless the gate's HEAD_PIN (check 9) holds
exactly the meta, link and base elements that the committed page carries, by
the gate's head_key(), each with its attributes and their values, None only
where FREE_HEAD_VALUES below leaves a value free. It also fails unless the
gate's PAGE_ATTRIBUTES (check 8) holds exactly the attributes that the committed
page, anywhere on it, or an element line of the outline, in either release
state, gives an element of each tag, and its PAGE_TAGS (check 8) exactly the
tags of the committed page's elements; unless its LOADED_SEGMENTS (checks
6 and 7) holds exactly the first path segments of every file it loads (each
src, each href of a link other than the canonical link, and each url() of
the 3 stylesheets, read from the stylesheet's address), its load_path()
reads each of those as 1 of the files that tools/check-baseline-pin.py pins
or as 1 of its ICON_FILES, and its ICON_FILES holds exactly the files that
the committed page loads from images/ (check 6); unless its
has_visible_text(), run in this process, reads U+034F, U+0000 and U+200B
before U+034F as not visible, and its load_path() refuses a . or .. segment
(reading_problems()); and unless
its P_PARENTS, IMPLIED_ENDS, TABLE_PARTS and SVG_SHAPES hold exactly what
this test states and its parse(), run in this process on fragments, reads no
misnested end tag where a fragment leaves out an end tag that its IMPLIED_ENDS
holds in a parent that counts as opened, and 1 where a browser may keep open an
element that the parser closes, where a table part sits outside the parents of
its TABLE_PARTS, where a table start tag ends the table around it, where a
self-closing div, p or rect is in an svg or a self-closing path is in a b in
an svg or in a div, or, in 5 fragments, where the parser keeps an element whose
end tag a fragment omits before a sibling open around that sibling
(check 8). It also fails unless the outline, tools/install-page-outline.txt,
is byte for byte what ``python3 -I tools/test-install-page.py
--print-outline`` prints (outline_print_problems()): the record lines of the
committed outline, then the node lines that the gate's outline_lines() gives
for the install page as tools/build-site.py builds it in memory in each of
the 2 release states, merged into 1 list (outline_print()). To update the
outline after a deliberate change to the page, run that command, write its
output to tools/install-page-outline.txt, and review the diff of that file in
the same pull request. And it fails unless
each of the 2 path lists of .github/workflows/install-page.yml covers every
file the gate, this test and that workflow read (site_read_paths() among
them: every file under site/, the path of each committed source of
site/_redirects, which occupied() of check 7 lists, and a new file or entry
anywhere under site/; and builder_read_paths(): tools/build-site.py and the
files and folders of BUILDER_READS) and each path of the gate's SERVER_ENTRIES
(check 10), as a file and at any depth under a directory, and holds no
negative pattern (1 that starts with !, which GitHub reads in order as
excluding what the patterns before it include; this check reads no order, so
it refuses every one) and no line that it cannot read (it reads only an item
written - "PATTERN" or - 'PATTERN', with no backslash or quote of that kind in
it and nothing after the closing quote but spaces and a comment, so any other
form fails, as does a workflow in which it reads fewer than 2 path lists),
and unless that check refuses the workflow with
site/_redirects and site/** removed from 1 list or from both, with site/**
alone removed from 1 list or from both, with functions/** narrowed
to functions/* in 1 list or in both, or with !functions/** after
functions/** in 1 list or in both, double-quoted, single-quoted, escaped as
\\x21functions/** or followed by a comment, refuses those other forms, and
passes it with a blank line and a comment line after functions/** in both, or
with functions/** or site/** single-quoted or followed by a comment.

It also pins the stylesheets the install page loads (fonts.css,
palettes.css and baseline.css under site/assets/baseline/; the site has no
stylesheet of its own, and the gate refuses one): it fails unless
the rules that rule_pins() holds are exactly those of RULE_PIN
(tools/install-page-rules.txt), in its order, naming each rule added, changed,
moved or removed. rule_pins() holds every rule whose selector can match an
element with a name and the classes of pinned_classes(), the classes that the
committed page, anywhere on it, or an element line of the outline, in either
release state, gives an element of that name (any element may carry no
class), read by can_match() from the last compound selector of each selector
in its list, inside an at-rule or not: a type selector, or ``*``, and the class
selectors decide, and what it does not read by names and classes (a combinator
and what comes before it, an attribute selector, an id, a pseudo-class with or
without arguments, :has(), :is() and :not() among them, and a pseudo-element)
counts as matching, as does a last compound selector that holds a ``|``
outside brackets and parentheses, a namespace, whatever its classes
(``svg|section.zz``; ``svg|section .zz`` is read by ``.zz``); a class name, a
bracket or a comma in a string counts for
nothing. By that reading it holds a keyframe written ``from``, ``to`` or
``50%``, and 1 written ``12.5%`` only where an element named ``12`` may carry
the class ``5``. It also holds every at-rule whose block holds a declaration of
its own, a lone ``;`` included (an @font-face, or a bare declaration in @media
or @supports), and every
rule that sets a custom property that a rule it holds names after ``var(`` in
lower case, compared with regard to case, as CSS compares them, until no more is
added. Each rule is held verbatim, by the first 16 hexadecimal
digits of the sha256 of its text with the preludes of the at-rules around it,
beside its file name and preludes, which name it (pin_lines()), after
css_rules() normalizes only CSS whitespace and comments: each
run of CSS whitespace (space, tab, line feed, carriage return and form feed,
and no other character) outside a string and an unquoted ``url()`` reads as 1
space, a comment reads as nothing where deleting it joins no 2 tokens (beside
CSS whitespace, at either end of a prelude or a declaration, or beside a
parenthesis, a bracket, a brace, a comma, a colon or a semicolon, but a ``(``
after a character of names), and elsewhere as an empty comment, ``/**/``, so
that the boundary it keeps stays (``var/**/(--pad)``, which CSS reads as an
invalid value, does not read as ``var(--pad)``), and a string and an unquoted
``url()`` stay as written. So
``.fresh { --PAD: 9999px; padding: 0 var(--PAD); }`` passes here, and the
gate refuses ``<h1 class="fresh">``, while ``.btn { writing-mode:
vertical-rl; }`` fails here. It judges no value: what a pinned rule does is
what a reviewer accepted when it was pinned.

To update the pin after a deliberate change to the 3 stylesheets (a baseline
update re-pinned by tools/check-baseline-pin.py, say): read each rule this test
names and confirm that it hides, clips, zeroes the opacity of and moves no
element of the page's content, then run
``python3 -I tools/test-install-page.py --print-rule-pin``, which prints the
pin of the rules rule_pins() holds, 1 per line, write its output to
tools/install-page-rules.txt, and review the diff of that file in the same pull
request. A new class on an element of the committed page or of the outline
widens the rule pin in turn.

The reader is deliberately small. It reads comments and strings as CSS does,
a backslash in a string escaping the character after it (a quote after an odd
run of backslashes ends no string), so a brace, a ``;``, a comma, a bracket or
a comment opener in a string, or a brace or a quote in a comment, delimits
nothing, and it fails when a stylesheet cannot be read, holds
no rule, or holds what it does not model: an unclosed comment, a comment
between 2 characters of names in a selector, where CSS reads no space
(``.a/**/b`` is not ``.a b``), or a run of adjacent comments there
(``.a/**//**/b``), a string that a line break, escaped or not, or its end leaves
open, a backslash, ``<!--`` or ``-->`` outside a string, a comment and an
unquoted ``url()``, an unquoted ``url()`` holding a quote, a ``(``, a brace, a
backslash or a line break, a brace inside brackets or parentheses, unbalanced
braces, brackets or parentheses, a rule inside a rule, or an at-rule other than
those of AT_RULES (``@container``, ``@font-face``, ``@keyframes``, ``@media``
and ``@supports``) that starts a prelude, or a statement that ends at a ``;`` or
at the end of the stylesheet. Before it reads them, it fails
unless sheet_problems() reads each of SHEET_CASES as that case expects, and
unless stylesheet_problems(), which compares the committed stylesheets with
RULE_PIN, gives each of PIN_CASES, on a copy of the 3 stylesheets and RULE_PIN
with its fault, the problems that case expects: the copy as committed passes,
and a pinned rule changed, removed or moved, a rule the pin must hold added
to baseline.css, 1 of them ``.where { display: none; }``,
a comment between ``var`` and its ``(`` in a pinned rule (``.wrap``),
a pin entry with another digest, and 4 rules that the pin must hold only
because a string is read as CSS reads it (``h1[title="].fresh"]``,
``h1[title="\\"].fresh"]``, ``[title="\\\\"] .fresh, h1`` and a used custom
property set after ``content: "\\\\";``) each fail, naming the rule.

It also fails unless the gate's SUPPORTED_PYTHONS is exactly 3.14 and each of
its versions is in SUPPORTED_PYTHONS of tools/check-inline-code.py, and runs the
gate under 2 faked Python versions outside that set, 3.13 and 3.15, expecting
for each exit 3, no result line, and exactly the one-line refusal of the gate's
own guard (OWN_REFUSAL below), which its catch of UnsupportedPython does not
print, so it fails when that guard is gone or admits either. A last run reaches
the version check of tools/check-inline-code.py: with a copy of that gate whose
SUPPORTED_PYTHONS leaves out this version, so that it raises UnsupportedPython,
it expects exit 3, no result line, and a one-line message from the gate that
names tools/check-inline-code.py.
"""

from __future__ import annotations

import ast
import builtins
import collections
import copy
import difflib
import hashlib
import importlib.util
import io
import json
import os
import py_compile
import re
import shutil
import subprocess
import symtable
import sys
import tempfile
import tokenize
import types
import urllib.parse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
GATE = REPO_ROOT / "tools" / "check-install-page.py"
# The sha256 of the bytes of tools/check-install-page.py, recorded after a reviewer read them. gate_bytes() compares the
# gate's bytes with it before this test runs any code of the gate. Record a new digest only after reading the diff of
# the gate since the bytes that this digest names; a new digest accepts whatever that diff holds.
GATE_SHA256 = "09eda05e0dfc88a974ecb7e8895d5490c82f8faf47bc203435b6c943695d7ded"


def gate_bytes(path: Path = GATE, digest: str = GATE_SHA256) -> bytes:
    """The bytes of the gate at path, read once, if their sha256 is digest. Otherwise it raises SystemExit with a
    message that names the file and both digests, or, where the bytes cannot be read, the file, the error and digest,
    so that the test stops with exit 1 before any code of the gate runs in its process."""
    try:
        source = path.read_bytes()
    except OSError as error:
        raise SystemExit(f"test-install-page: tools/{path.name} could not be read, so its sha256 could not be compared "
                         f"with {digest}, the digest that GATE_SHA256 records; no code of it has run: {error}")
    found = hashlib.sha256(source).hexdigest()
    if found != digest:
        raise SystemExit(f"test-install-page: tools/{path.name} has the sha256 {found}, not {digest}, the digest that "
                         f"GATE_SHA256 records; no code of it has run. Record a new digest only after reading the "
                         f"diff of tools/{path.name}.")
    return source


# The bytes of the gate that every load of it in this process runs, read and checked here, before the test runs any
# code of the gate or of a sibling tool.
GATE_BYTES = gate_bytes()


def pinned_baseline() -> str:
    """The baseline version in .baseline/pin.toml, read by the load_pin() of tools/check-baseline-pin.py, the reader
    the gate uses."""
    spec = importlib.util.spec_from_file_location("check_baseline_pin", REPO_ROOT / "tools" / "check-baseline-pin.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    return reader.load_pin(REPO_ROOT)[0]


# The version that the pages' ?v= tokens carry. A case that writes the current version writes this one, so a move of
# the baseline needs no edit here; a pin that cannot be read fails this test with exit 1, rather than with a traceback.
try:
    BASELINE = pinned_baseline()
except (Exception, SystemExit) as error:
    print(f"test-install-page: failures:\n  - the baseline version could not be read from .baseline/pin.toml: {error!r}")
    raise SystemExit(1)
# The names that hold the version read from the pin. version_binding_problems() reads this file's syntax tree for
# them; its docstring states what it reports and what it passes.
VERSION_NAMES = ("BASELINE",)
# The ?v= tokens that start with a digit and that this file keeps as literals on purpose, each with its reason;
# version_literal_problems() refuses any other, so that no case carries a baseline version that goes stale at a move.
KEPT_TOKENS = {
    "?v=20260101-1": "the retired install script's own token, which its case refuses for the path, not the version",
    "?v=0123456789ab": "the stand-in content token of a site.css, which the gate refuses and which is not a baseline "
                       "version",
}
VERSION_LITERAL = re.compile(r"\?v=[0-9][^\"'\s<>]*")
PAGE = "site/install/index.html"
HEADERS = "site/_headers"
REDIRECTS = "site/_redirects"
OUTLINE = "tools/install-page-outline.txt"
RELEASE_JSON = "site-src/release.json"
# The version of the committed release record, and the skill zip of that version under site/downloads/, which the
# committed tree holds only while it hosts the release.
SITE_VERSION = json.loads((REPO_ROOT / RELEASE_JSON).read_bytes().decode("utf-8"))["version"]
HOSTED_ZIP = f"site/downloads/cleanlanguage-{SITE_VERSION}.zip"
# The 11k and the 8k instruction file.
MD_FILES = ("site/downloads/cleanlanguage-instructions-11k.md", "site/downloads/cleanlanguage-instructions-8k.md")
# The 3 stylesheets are copied too, so that occupied() of check 7 finds them. The gate does not read their url(), and
# a stylesheet that the page links and the copy lacks does not fail it.
FILES = [PAGE, HEADERS, REDIRECTS, RELEASE_JSON, OUTLINE, "tools/check-headers.py",
         "tools/check-inline-code.py", "tools/check-baseline-pin.py", ".baseline/pin.toml",
         "site/assets/baseline/fonts.css", "site/assets/baseline/palettes.css", "site/assets/baseline/baseline.css",
         # The full instruction file, whose size the page states, and the hosted skill zip, where the committed tree
         # holds it, whose size the page states too: the gate's outline_values() asks the size of the full file and,
         # while the record holds a published checksum, reads the zip. The 11k and the 8k instruction file, which the
         # page links and whose limits it states: the gate's link_problems() asks os.lstat() for the kind of the 3
         # files, and size_problems() reads them and, while the record holds a published checksum, the zip.
         "site/downloads/cleanlanguage-instructions.md", MD_FILES[0], MD_FILES[1],
         *(name for name in (HOSTED_ZIP,) if (REPO_ROOT / name).is_file())]
# The meta and link elements, by the gate's head_key(), whose attribute here the gate's HEAD_PIN leaves free (None):
# the page's own text, address and dates, which the gate treats as metadata only and which change with each page and
# release, and the address of a stylesheet, which check 6 holds to its exact form. Any other value is pinned.
FREE_HEAD_VALUES = {
    ("meta", "name", "description"): "content",
    ("link", "rel", "canonical"): "href",
    ("meta", "property", "og:title"): "content",
    ("meta", "property", "og:description"): "content",
    ("meta", "property", "og:url"): "content",
    ("meta", "property", "article:published_time"): "content",
    ("meta", "property", "article:modified_time"): "content",
    ("meta", "name", "twitter:title"): "content",
    ("meta", "name", "twitter:description"): "content",
    ("link", "rel", "stylesheet"): "href",
}
SHARED_CSP = (
    "default-src 'none'; script-src 'self' 'unsafe-inline' https://ajax.cloudflare.com "
    "https://static.cloudflareinsights.com; connect-src 'self' https://cloudflareinsights.com; "
    "style-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'"
)
NEXT_RULE = "\n\n/downloads/cleanlanguage-instructions.md"
SITE_LINE = "/*\n  X-Frame-Options: DENY"
SITE_CSP = f"  Content-Security-Policy: {SHARED_CSP}" + NEXT_RULE
DRAFT_RULE = f"\n/draft/*\n  ! Content-Security-Policy\n  Content-Security-Policy: {SHARED_CSP}\n  X-Robots-Tag: noindex\n"
SELECT = f"/assets/baseline/select.js?v={BASELINE}"
# The hero's heading, which the committed install page holds, and a parent link and a label that the page does not
# hold, for the cases that add 1.
HERO = "<h1>Install CleanLanguage</h1>"
# The start tag of header.mast, which stands before main and outside div.doc.
MAST = '<header class="mast">'
UP_LINK = '<p class="up"><a href="/">Home</a></p>'
NOTE_LABEL = '<p class="lbl blk">Note</p>'
MAIN = '<main id="main-content">\n'
# The gate's messages for a later html or body start tag with attributes, and for a stylesheet other than those the
# rule pin reads.
LATER_TAG = "a later html or body start tag carries attributes"
OTHER_SHEET = "the only stylesheets that the rule pin reads"
# The gate's words for a place at which the page's content differs from the outline (its outline_problems()), for
# what stands around that content (its opening_problems()): the elements of the body, of main and of div.wrap, with
# the first node line of the outline, which a page that gives no div.doc that check 1 pins does not give, a 2nd
# element with the class doc, the attributes of the elements around div.doc, and text directly in the body, main
# or div.wrap.
OUTLINED = "of tools/install-page-outline.txt expects"
AROUND = "what stands around the page's content is not"
NO_DOC = 'line 5 of tools/install-page-outline.txt expects 0 div class="doc"; the page gives no further node.'
DOC_COUNT = "2 elements of the page carry the class doc; only the div.doc that check 1 pins may carry it"
ANCESTORS = "the elements around div.doc are"
BODY_TEXT = "text other than whitespace sits directly in the body, main or div.wrap"
# The gate's words for each of its 10 rules of what the content means, which hold whatever the outline says: a zip
# link that is not the skill zip of the release record, and a link under /downloads/ to no regular file or linked
# more than once (its link_problems()); a row whose link does not go where its words say, the rows that offer the
# instruction file, a page that does not hold 1 table, a tr that has none of the 3 forms of a row, rows whose names
# are equal without regard to letter case, and a further zip under
# site/downloads/ (its row_kind_problems()); a plugin
# line and the order of the 2 (its plugin_line_problems()); a Copy button (its copy_problems()); the 2 blocks, a card
# of 1 in another shape than the 1 of the rule and an h3 outside such a card (its block_problems()); the size on the button, the hosted zip that gives it, the size or limit beside a link to an
# instruction file, a file over its limit and a file that gives no size (its size_problems()); a hash command, a
# .sha256 link in the placeholder state or to another file, and a checksum value or the class sum (its
# hash_fold_problems()); the folds, a fold outside div.doc and an id on 1 (its fold_problems()); a kept id that is
# missing, a retired id, an in-page link to no id and the places of the copilot id and of the instruction-file id
# (its id_problems()); and an element that hides in div.doc outside MAY_HIDE, a part outside div.doc, a part that
# shows no text, a character that may show nothing or reorder letters, a Copy button without hidden, the address of
# the download button and the fold of the 3 instruction files (its shown_problems()).
OTHER_ZIP = "not the skill zip of release v"
NO_FILE = "names no regular file under site/"
LINKED_TWICE = "2 times, not once."
ROW_LINK = ", but its link goes to "
ROW_WORDS = "(ROW_KINDS)"
FILE_ROWS = "the rows that offer the instruction file are"
TABLE_COUNT = "the page holds {} table elements, not 1; rule b holds the rows of 1 table."
NO_FORM = "the tr that holds {} directly and says {} has none of the 3 forms of a row (ROW_FORMS): the head row, "
ROW_ALIKE = "{} rows are named {}; no 2 rows of the table may have names that are equal without regard to letter case."
FURTHER_ZIP = "it may hold no zip but the skill, plugin and flat zips of a version (HOSTED_ZIP)"
PLUGIN_LINE = " does not stand once, or is not exactly `/plugin "
PLUGIN_ORDER = "code#plugin-add and code#plugin-get do not stand in that order"
COPY_TEXT = "the text of the pre that holds it"
COPY_TWICE = "each must name an id of its own"
COPY_NO_ID = ("the id {}, which a Copy button names, stands on {} of the page's elements, each inside an element "
              "of INERT_ELEMENTS counted too; it must stand on exactly 1, and that 1 outside every element of "
              "INERT_ELEMENTS.")
BLOCK_SIZE = "say-chat holds 1,501 characters, more than 1,500."
BLOCK_LINE = ("say-code differs from say-chat on line {}, or has no line 3 that ends with the plugin sentence; only "
              "line 3 may differ")
BLOCK_SAME = "line 3 of say-code is the same as line 3 of say-chat; it must end with the plugin sentence"
CARD_SHAPE = ("directly in a pre whose direct elements are exactly code, button, that button with exactly the "
              "attributes that BLOCK_BUTTONS gives the block, each once (class copy, type button, data-copy with the "
              "block's id, its aria-label, and hidden with no value), that pre directly in an li "
              "whose direct elements are exactly h3, p, pre")
H3_BOX = ("the h3 that says {!r} is 1 too many: the page may hold an h3 only directly in the li of a block (say-chat "
          f"or say-code) that it holds once and that stands {CARD_SHAPE}.")
OTHER_SHAPE = ("the card of {0} has another shape than the 1 that rule e takes: {0} " + CARD_SHAPE
               + ", that h3 with no element in it and with text directly in it that is more than whitespace and "
               "characters of UNSEEN.")
BUTTON_SIZE = "the button says "
NO_BUTTON = "a elements with the id get, not 1, the download button"
HOSTED = "the hosted zip of release"
FILE_SIZE = "the line of the link /downloads/"
OVER_LIMIT = " characters, more than "
NO_SIZE = "; this gate reads its size."
HASH_COMMAND = "pre#{} does not stand once, or is not `"
SUM_LINK = "the page links a .sha256 file"
OTHER_SUM = "not the checksum file of the skill zip of release v"
SUM_CLASS = "site/install/index.html: the page holds an element with the class sum."
SUM_VALUE = "site/install/index.html: the text of the page holds a 64 digit value."
FOLDS = "it must hold 2 (FOLD_COUNT), each closed, with its summary first"
FOLD_OUTSIDE = "the div.doc that check 1 pins does not hold 1 of the page's details"
FOLD_ID = "no details or summary may carry an id"
KEPT = ("is missing outside every element of INERT_ELEMENTS; tools/install-page-outline.txt keeps it for existing "
        "links (kept-ids)")
RETIRED = "the retired id test is back"
NO_ID = " names no id outside every element of INERT_ELEMENTS."
COPILOT = "copilot is not on the row of Microsoft 365 Copilot"
FILE_PLACE = "instruction-file is not on the first p directly in the first details."
HIDES = "> hides; in div.doc nothing may hide but a closed details, as rule h holds it, and the elements of MAY_HIDE"
PART_OUTSIDE = (" stands outside the div.doc that check 1 pins; each part whose text rule j reads must stand in that "
                "div.doc")
# The end of the gate's sentence that HIDES starts, and its sentence, after those words, on the first thing by which
# an element that hides differs from the 1 entry of MAY_HIDE that has its tag, and its sentence on a tag that no
# entry has.
HIDES_END = ", each with exactly its attributes, its place and its text."
DIFFERS = " From the {} of MAY_HIDE it differs by {}."
NO_ENTRY = " MAY_HIDE holds no {}."
NOT_SEEN = " reads as hidden or holds no text that reads as visible."
UNSEEN_CHAR = ", which may show nothing or show the letters around it in another order."
NOT_HIDDEN = " does not carry hidden, which copy.js takes away"
GET_BUTTON = "the download button, a#get,"
GET_ADDRESS = ", not to the skill zip of release v"
COPY_BLOCK = "the pre that holds the Copy button for "
COPY_NAMED = ", which a Copy button names,"
NO_FILES = "no details holds a link to each of the 3 instruction files"
# The gate's words at the start of a problem that 1 of the 10 rules gives only on its 2nd run, on the div.doc that
# check 1 pins alone (its doc_view()), after the path of the page and ": ".
DOC_ALONE = "site/install/index.html: in the div.doc that check 1 pins, read without the rest of the page, "
# The gate's words for inline code, which end each problem that tools/check-inline-code.py gives it (check 5).
INLINE_CODE = "the site's own pages must not use inline code (template specification, section 5)"
# The gate's words for a page that does not hold exactly 3 stylesheet links.
SHEET_COUNT = "stylesheet links, not 3"
# The gate's words for a page whose text holds the address of a stylesheet of the site's own, and for that file.
OWN_SHEET = "the text of the page holds assets/site.css, the address of a stylesheet of the site's own (OWN_SHEET)"
OWN_SHEET_FILE = "site/assets/site.css exists; the site has no stylesheet of its own"
# The gate's words for the block of a hash command on the page while the record holds the placeholder.
PLACEHOLDER_PRE = "the page holds pre#{}, the block of a hash command, while site-src/release.json holds the placeholder."
# The words of the gate's docstring for a residual of RESIDUALS, a link outside div.doc with another address.
OUTSIDE_LINK = "the address of a link in ``header.mast`` or in the footer may change and the gate still passes"
# The words of the gate's docstring for 2 more residuals: a part that an edit takes out of div.doc and out of the
# outline together, where no rule asks for it, and a control character written as a numeric character reference.
UNASKED_PART = ("a part that an edit takes out of ``div.doc`` and out of the outline together passes where no rule asks "
                "for it: each Copy button but those of the 2 blocks (rule e), the help link in the third cell of a row")
UNSEEN_REFERENCE = "written as ``&#x1F;`` or ``&#1;`` the rule does not see it and the page passes"
# Anchors of the committed page: the start tag of its lead paragraph and of the h2 with the "where" id, the end of
# div.doc and div.wrap with the end tag of main, and the address of the skill zip of the committed release record.
LEAD = '<p class="meta">'
WHERE_START = '<h2 id="where">'
DOC_END = "</div></div>\n</main>"
ZIP_URL = (f"https://github.com/jposluns/cleanlanguage/releases/download/v{SITE_VERSION}/"
           f"cleanlanguage-{SITE_VERSION}.zip")
# Whether the committed release record holds a published checksum, not the all-zero placeholder.
PUBLISHED = json.loads((REPO_ROOT / RELEASE_JSON).read_bytes().decode("utf-8"))["checksum"] != "0" * 64
# The gate's messages for a page without the doctype, a Link header in site/_headers, and a header outside
# INSTALL_HEADERS under a URL pattern that the gate reads, failing closed, as able to match the install page or a file
# the install page loads, in the words that only that message holds.
NO_DOCTYPE = "the page does not begin with <!doctype html>"
LINK_SET = "sets a Link header"
INSTALL_HEADER = ("which this gate reads, failing closed, as able to match the install page or a file the install page "
                  "loads")
# The gate's messages for a meta, link or base element outside its HEAD_PIN, and a rule of site/_redirects whose
# source the gate reads, failing closed, as able to match the install page or a file the page loads.
HEAD_PINNED = "(HEAD_PIN)"
REDIRECT = ("which this gate reads, failing closed, as able to match the install page or a file the page loads; "
            "a rule that matches such a path can send the reader away")
# The gate's words, after REDIRECT, for the only rules that pass although reaches_install reads their source as able
# to match an install page: the 301 of each folded family page, with and without its trailing slash, each
# exactly once (INSTALL_REDIRECTS; the gate also requires all 10 and refuses any other rule whose destination
# reaches_install reads as able to reach the install page or a path under it).
ONLY_FOLDED = ('Only the 301 of each folded family page passes, with the fields "/install/<family> /install/ 301" or '
               '"/install/<family>/ /install/ 301" and each exactly once (INSTALL_REDIRECTS)')
# The gate's words for a rule whose source does not reach an install page but whose destination reaches_install
# reads, failing closed, as able to reach the install page or a path under it, in any spelling: no trailing slash,
# a fragment or a query, a subpath, a 200 rewrite of a path under it, a full URL on a host, another letter case and
# a double slash among them (redirect_problems).
DEST = ("which this gate reads, failing closed, as able to reach the install page or a path under it; only the 301 "
        "of each folded family page may send a source there")
# The gate's words, after the destination, for a rule whose source does not reach an install page but whose
# destination dot_segment() reads as holding a dot segment (redirect_problems).
DOT_SEGMENT = 'which holds a dot segment, "." or ".."'
# The gate's words for a source of site/_redirects under LOADED_SEGMENTS that is not an exact path, that a file of the
# tree occupies or lies beneath, and that cannot be evaluated; for a rule there that does not send its source to a
# pinned logo with the status 301, before the reason that target_problem() gives; and the 30 release lines of the
# committed file, the 10 301 lines of the 5 folded family pages among them, before its logo redirects.
NOT_EXACT = REDIRECT + " from the page or serve other content. Under a loaded segment only an exact path passes"
OCCUPIED = "compared in any letter case; under a loaded segment only a path that no file, folder or link"
UNEVALUATED = "which could not be evaluated: "
TARGET = (REDIRECT + " from the page or serve other content. Under a loaded segment a rule passes only when it sends "
          "its source with the status 301 to a file under /assets/baseline/logos/ that tools/check-baseline-pin.py "
          "pins, and ")
# The URL patterns of the site/_headers rules that a tree hosting release zips adds (tools/set-release-links.py):
# a block for each hosted zip and each .zip.sha256 sidecar and 1 for SHA256SUMS, beside the site/_redirects lines
# that name cleanlanguage-plugin or the skill latest zip and the hosted files under site/downloads/.
HOSTED_RULE = re.compile(r"/downloads/(cleanlanguage-[^/\s]*\.zip(\.sha256)?|SHA256SUMS)")
HOSTED_ENTRY = re.compile(r"cleanlanguage-.*\.zip(\.sha256)?|SHA256SUMS")


def unhosted_redirect_lines(lines: list[str], release_zip: str | None = None) -> list[str]:
    """The lines of site/_redirects in the unhosted state, derived from ``lines``, the committed file's: no line
    naming cleanlanguage-plugin or the skill latest zip, and /claude/download and /download sent to the GitHub asset
    that the /download/checksum line names without its .sha256, as redirects_body() of tools/set-release-links.py
    writes them while nothing is hosted. While the /download/checksum line names a hosted sidecar (the paired
    pre-tag window), the 2 are sent to ``release_zip`` (release_zip_url) and that line to its .sha256. On lines
    already in the unhosted state this changes nothing.
    tools/test-release-links.py, tools/test-build-site.py and tools/test-release-checksum-live.py carry the same
    helper for their fixtures."""
    checksum = next((line.split(" ") for line in lines if line.startswith("/download/checksum ")), [])
    zip_url = checksum[1][:-len(".sha256")] if len(checksum) == 3 and checksum[1].endswith(".zip.sha256") else None
    if zip_url is not None and zip_url.startswith("/downloads/"):
        zip_url = release_zip
    kept = []
    for line in lines:
        if "cleanlanguage-plugin" in line or "cleanlanguage-skill-latest" in line:
            continue
        fields = line.split(" ")
        if zip_url is not None and len(fields) == 3 and fields[0] in ("/claude/download", "/download") \
                and fields[1].startswith("/downloads/"):
            line = " ".join((fields[0], zip_url, fields[2]))
        elif zip_url is not None and len(fields) == 3 and fields[0] == "/download/checksum" \
                and fields[1].startswith("/downloads/"):
            line = " ".join((fields[0], zip_url + ".sha256", fields[2]))
        kept.append(line)
    return kept


def unhosted_line_problems() -> list[str]:
    """A problem unless unhosted_redirect_lines() yields, line for line, the same unhosted lines in 3 cases: given
    hosted lines and no release zip, without the 2 lines that name cleanlanguage-plugin or the skill latest zip and
    with /claude/download and /download sent to the GitHub zip that the /download/checksum line names; given the lines
    of the paired pre-tag window, whose /download/checksum line names a hosted sidecar, with those 2 sent to the release
    zip given and that line to its .sha256; and given the unhosted lines themselves."""
    asset = "https://github.com/jposluns/cleanlanguage/releases/download/v9.8.7/cleanlanguage-9.8.7.zip"
    rest = ["/downloads/cleanlanguage.md /downloads/cleanlanguage-instructions.md 302", "/standard /details/ 301", ""]
    latest = ["/downloads/cleanlanguage-skill-latest.zip /downloads/cleanlanguage-9.8.7.zip 302",
              "/downloads/cleanlanguage-plugin-latest.zip /downloads/cleanlanguage-plugin-9.8.7.zip 302"]
    served = ["/claude/download /downloads/cleanlanguage-9.8.7.zip 302",
              "/download /downloads/cleanlanguage-9.8.7.zip 302"]
    unhosted = [f"/claude/download {asset} 302", f"/download {asset} 302", f"/download/checksum {asset}.sha256 302",
                *rest]
    problems: list[str] = []
    for name, lines, release_zip in (
            ("hosted lines", [*served, f"/download/checksum {asset}.sha256 302", *latest, *rest], None),
            ("the lines of the paired pre-tag window",
             [*served, "/download/checksum /downloads/cleanlanguage-9.8.7.zip.sha256 302", *latest, *rest], asset),
            ("unhosted lines", unhosted, None)):
        found = unhosted_redirect_lines(lines, release_zip)
        if found != unhosted:
            problems.append(f"unhosted_redirect_lines(), given {name}, yields {found!r}, not {unhosted!r}")
    return problems


def release_zip_url(root: Path) -> str | None:
    """The GitHub zip of the release that site-src/release.json under ``root`` names, as rewrite() of
    tools/set-release-links.py forms it, or None while that file is absent."""
    path = root / "site-src/release.json"
    if not path.exists():
        return None
    release = json.loads(path.read_bytes().decode("utf-8"))
    return (f"https://github.com/jposluns/cleanlanguage/releases/download/{release['tag']}"
            f"/cleanlanguage-{release['version']}.zip")


def unhosted_text(relative: str) -> str:
    """The committed text of relative, but site/_redirects as unhosted_redirect_lines() derives it.
    site/_headers loses only a block whose first line that is neither blank nor a comment is exactly /downloads/ and
    SHA256SUMS or cleanlanguage-<x>.zip, with or without .sha256, and only where the file ends with a line feed.
    On a committed tree in the unhosted state this is the committed text, byte for
    byte. make_root() and whole_site() write it, so every case reads the line numbers and the release lines of the
    unhosted site/_redirects in either state; tools/test-release-links.py and tools/test-build-site.py build the same
    state with their unhost()."""
    text = (REPO_ROOT / relative).read_bytes().decode("utf-8")
    if relative == REDIRECTS:
        return "\n".join(unhosted_redirect_lines(text.split("\n"), release_zip_url(REPO_ROOT)))
    if relative == HEADERS and text.endswith("\n"):
        kept = [block for block in text[:-1].split("\n\n")
                if not HOSTED_RULE.fullmatch(next((line for line in block.split("\n")
                                                   if line.strip() and not line.strip().startswith("#")), ""))]
        return "\n\n".join(kept) + "\n"
    return text


RELEASE_LINES = "".join(unhosted_text(REDIRECTS).splitlines(keepends=True)[:30])
# The gate's words for a line of site/_redirects that holds a character other than the line feed at which a reading
# may end a line or a field, and each such character, named: str.splitlines() ends a line at each of the first 10, and
# str.split() a field at each but the last 3, which are other control characters and a byte order mark.
BREAK = ("site/_redirects line 53 holds the character U+{:04X}; a line of site/_redirects may hold no control "
         "character, line or paragraph separator, byte order mark or whitespace but the space")
BREAKS = (
    ("a lone carriage return", "\r"), ("a carriage return before a line feed", "\r\n"), ("a vertical tab", "\x0b"),
    ("a form feed", "\x0c"), ("U+001C", "\x1c"), ("U+001D", "\x1d"), ("U+001E", "\x1e"), ("U+0085", "\x85"),
    ("U+2028", chr(0x2028)), ("U+2029", chr(0x2029)), ("a tab", "\t"), ("U+001F", "\x1f"), ("a no-break space", "\xa0"),
    ("an ideographic space", chr(0x3000)), ("U+0000", "\x00"), ("U+007F", "\x7f"), ("a byte order mark", chr(0xFEFF)),
)
# The gate's words for a redirect source whose first segment is favicon.ico, which a browser may request without a link.
REQUESTED = ("which this gate reads, failing closed, as able to match /favicon.ico, a file that a browser may request "
             "from the site's root without a link for any page")
# The gate's messages for an attribute outside its PAGE_ATTRIBUTES, a src outside its LOADED_SEGMENTS and 1 of its
# SERVER_ENTRIES that exists.
NONE_GIVEN = "which the committed page gives no"
OUTSIDE_LOADS = "(LOADED_SEGMENTS)"
SERVER_ENTRY = "exists; Cloudflare Pages may run it, or read it"
PIN_UNREAD = "check-install-page: tools/check-baseline-pin.py could not read the baseline pin"
# The gate's words for a load outside the baseline pin, an element of a tag that the committed page does not use,
# and a switch that is not exactly the template's.
OUTSIDE_PIN = "which is not 1 of the files tools/check-baseline-pin.py pins"
PAGE_TAG = "a tag that the committed page does not use (PAGE_TAGS)"
# The gate's words for a table part whose parent, as its parser holds it, is none that its TABLE_PARTS names for the
# part (check 8), after the start tag of the part without its ">": that parent, as <tag> or as "no element", and the
# parents that TABLE_PARTS names.
TABLE_PART = "> is a table part whose parent, as the parser holds it, is {}, not 1 of {} (TABLE_PARTS)"
ROW_PARENTS = "table, tbody, tfoot, thead"
# The names of the 3 rows that offer the instruction file, the gate's FILE_ROWS, for the rows that a case writes.
FILE_ROW_NAMES = ("Gemini", "Microsoft 365 Copilot", "Perplexity")
SWITCH = "the page carries the light and dark switch 0 times"
MISNESTED = "open inside it; a browser may keep that element open, reopen it or ignore the end tag"
# The gate's words for a </p> that the parser meets while it holds no p open.
STRAY_P = "closes no open p, as the parser holds them; a browser can make an empty p element from such an end tag"
# The start tag of the first fold of the page with that of its summary: the first details that carries no attribute.
FOLD_START = "<details><summary>"
MODIFIED = '<meta property="article:modified_time" content="'
REFRESH = '<meta http-equiv="refresh" content="0; url=/">'
DOCTYPE = "<!doctype html>\n"
HTML = '<html lang="en" class="site-cleanlanguage">\n'
# The scheme.js tag of template specification 7.33, with the pinned baseline version, as the committed pages carry it.
SCHEME = f'<script data-cfasync="false" src="/assets/baseline/scheme.js?v={BASELINE}"></script>'
COPY = f'<script src="/assets/baseline/copy.js?v={BASELINE}" defer></script>'
FONTS = f'<link rel="stylesheet" href="/assets/baseline/fonts.css?v={BASELINE}">'
LATER = f'<link rel="stylesheet" href="/assets/baseline/baseline.css?v={BASELINE}">'
# A link to a stylesheet of the site's own, as tools/build-site.py would write it with a stand-in content token; the
# site has none, and the gate refuses the link and the file.
SITE_LINK = '<link rel="stylesheet" href="/assets/site.css?v=0123456789ab">'
STYLESHEETS = ["site/assets/baseline/fonts.css", "site/assets/baseline/palettes.css", "site/assets/baseline/baseline.css"]
# The rule pin: each rule of STYLESHEETS that rule_pins() keeps, as a digest of its text and its name (pin_lines()),
# 1 per line, in the order the stylesheets give them. Update it only as the docstring says.
PIN_FILE = "tools/install-page-rules.txt"
RULE_PIN = REPO_ROOT / PIN_FILE
# The workflow that runs this test and the gate, and the files it reads besides those of the gate and this test; each of
# its 2 path lists must cover all of them (workflow_path_problems).
WORKFLOW = ".github/workflows/install-page.yml"
WORKFLOW_ALSO = ("tools/check-python-version.py", ".python-version", WORKFLOW)
# The builder, which outline_print() loads, and what it reads besides site/ and .baseline/pin.toml to build the
# pages: the files and folders that WriterTest of tools/test-release-links.py copies for it (builder_read_paths()).
BUILDER = "tools/build-site.py"
BUILDER_READS = ("INSTALL.md", "site-src", "cleanlanguage/skills/cleanlanguage/SKILL.md",
                 "cleanlanguage/skills/cleanlanguage/references", "tools/sitemap-config.json", "tools/vendor")
PRINT_OUTLINE = "--print-outline"
# A url() of a stylesheet, quoted or not, for the files that STYLESHEETS load (loaded_segment_problems).
CSS_URL = re.compile(r"""url\(\s*["']?([^"')\s]+)""", re.I)
PRINT_PIN = "--print-rule-pin"
# CSS whitespace: space, tab, line feed, carriage return and form feed. str.split() and str.strip() also take U+00A0
# and other spaces, which CSS reads as part of a name or a value (.fresh U+00A0 name is 1 class), so the reader
# normalizes with these alone.
CSS_SPACE = " \t\n\r\f"
CSS_WHITESPACE = re.compile(r"[ \t\n\r\f]+")
# A character of a CSS name, number or unit. Without a comment between 2 of them they read as 1 token, so css_rules()
# refuses such a comment in a selector, where CSS reads the selector as invalid (.a/**/b is neither .ab nor .a b), and
# a run of adjacent comments there too (.a/**//**/b).
NAME_CHAR = re.compile(r"[\w\u0080-\U0010ffff-]")
# The characters CSS always reads as a token of their own. A comment beside 1 of them separates no 2 tokens that its
# deletion would join, so css_rules() reads it as nothing, unless a "(" follows a character of names, which CSS reads
# with that name as 1 function (var( is not var/**/( ). Between any other 2 characters other than CSS whitespace it
# reads as an empty comment, /**/, which keeps the boundary: deleted, it could join 2 tokens, and as a space it could
# add 1 (calc(1px/**/-/**/2px) is not calc(1px - 2px)).
OWN_TOKENS = "()[]{},:;"
# A custom property that a var( in lower case names, compared with regard to case, as CSS compares them (--PAD is not
# --pad).
VAR_NAME = re.compile(r"var\([ \t\n\r\f]*(--[\w\u0080-\U0010ffff-]+)")
# The class selectors of a compound selector, and the type selector or * that starts it, once what sits in its
# brackets and parentheses is dropped (can_match); an id, a pseudo-class or a pseudo-element constrains nothing here.
CLASS_NAME = re.compile(r"\.([\w\u0080-\U0010ffff-]+)")
TYPE_NAME = re.compile(r"[\w\u0080-\U0010ffff-]+|\*")
# The at-rules css_rules() reads through: those the stylesheets use, which only say when the rules inside them apply
# or hold no rule for an element. Any other (@import, which loads rules it never sees, or @scope, whose :scope and
# bare declarations apply to an element its prelude names, say) that starts a prelude, or a statement that ends at a
# ";" or at the end of the stylesheet, makes the stylesheet unreadable.
AT_RULES = ("container", "font-face", "keyframes", "media", "supports")
URL_START = re.compile(r"url\(\s*", re.I)
# A string as css_rules() reads it: a backslash escapes the character after it, so a quote after an odd run of
# backslashes ends no string ("\\" holds 1 backslash, and ends at its second quote).
STRING = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'", re.S)
# Stylesheets for sheet_problems() with CASE_CLASSES and the pin of CASE_RULES in place of pinned_classes() and
# RULE_PIN: an h1 that may carry the class x, and a pin of the 3 rules of CASE_SHEET (the second and third set the custom property
# the first uses, and 1 it uses). Each case gives the words that 1 of its problems holds, or "" for none; a brace in a
# string or a comment opens or closes no block as CSS reads it, so only a misreading makes a pinned rule appear there.
CASE_CLASSES = {"h1": {"x"}}
CASE_SHEET = 'h1 { margin: 0 var(--pad); font-family: "a  b", serif; } .y { --pad: var(--q); } .z { --q: 1rem; }'
CASE_RULES = (("the case: h1", 'the case: h1 { margin: 0 var(--pad); font-family: "a  b", serif; }'),
              ("the case: .y", "the case: .y { --pad: var(--q); }"), ("the case: .z", "the case: .z { --q: 1rem; }"))
ADDED = "which the pin does not hold there"
GONE = "do not give the pinned rule"
SHEET_CASES = (
    ("the pinned rules as pinned", CASE_SHEET, ""),
    ("the pinned rules with only whitespace and comments changed", '/* note */ h1  {\n  margin: 0\tvar(--pad); /* } */\n'
        '  font-family: "a  b",\n serif;\n}\n.y{--pad: var(--q);}/* a { b } c */.z { --q: 1rem; }', ""),
    ("a comment in place of a space in a pinned rule", CASE_SHEET.replace("--q: 1rem", "--q:/**/1rem"), GONE),
    # Deleted, a comment between a name and "(" would join them into 1 function, which CSS does not.
    ("a comment between a function's name and its ( in a pinned rule",
        CASE_SHEET.replace("var(--pad)", "var/**/(--pad)"), GONE),
    ("2 adjacent comments between a function's name and its ( in a pinned rule",
        CASE_SHEET.replace("var(--pad)", "var/**//**/(--pad)"), GONE),
    ("a comment after a function's ( in a pinned rule", CASE_SHEET.replace("var(--pad)", "var(/**/--pad)"), ""),
    # A rule whose subject, the last compound selector, can match an h1 that carries only x, or any element that
    # carries no class, is pinned, read conservatively where the selector says more than names and classes.
    ("a rule for an unpinned class", CASE_SHEET + " .fresh { display: none; }", ""),
    ("a rule for a pinned class", CASE_SHEET + " .x { display: none; }", ADDED),
    ("a rule for a pinned element name in upper case", CASE_SHEET + " H1.x { display: none; }", ADDED),
    ("a pinned class in another case", CASE_SHEET + " .X { display: none; }", ""),
    ("a compound selector of pinned names", CASE_SHEET + " h1.x { position: absolute; top: -9999px; }", ADDED),
    ("a compound selector with an unpinned class", CASE_SHEET + " h1.x.fresh { display: none; }", ""),
    ("a descendant selector ending in a pinned name", CASE_SHEET + " .fresh h1 { display: none; }", ADDED),
    ("a child selector without spaces", CASE_SHEET + " .fresh>.x { display: none; }", ADDED),
    ("a sibling selector ending in an unpinned class", CASE_SHEET + " h1 ~ .fresh { display: none; }", ""),
    ("a pseudo-element of a pinned class", CASE_SHEET + ' .x::before { content: "a"; }', ADDED),
    ("a pseudo-class of a pinned name", CASE_SHEET + " h1:hover { opacity: 0; }", ADDED),
    ("a selector of only :has()", CASE_SHEET + " :has(.fresh) { display: none; }", ADDED),
    ("a selector of only an attribute selector", CASE_SHEET + " [class~=fresh] { display: none; }", ADDED),
    ("an id selector", CASE_SHEET + " #main-content { display: none; }", ADDED),
    ("the universal selector", CASE_SHEET + " * { opacity: 0; }", ADDED),
    ("an unpinned class only in :is()", CASE_SHEET + " :is(.fresh) { display: none; }", ADDED),
    ("an element of another name", CASE_SHEET + " section { display: none; }", ADDED),
    ("another element name with a class", CASE_SHEET + " section.x { display: none; }", ""),
    ("a namespace", CASE_SHEET + " svg|section.x { display: none; }", ADDED),
    ("a selector list with a pinned class first", CASE_SHEET + " .x, .fresh { display: none; }", ADDED),
    ("a comma inside :is()", CASE_SHEET + " :is(.fresh, .y) .fresh { display: none; }", ""),
    ("a pinned class in @media", CASE_SHEET + " @media print { .x { display: none; } }", "@media print { .x {"),
    ("a pinned class in @media in @supports",
        CASE_SHEET + " @supports (display: grid) { @media print { .x { display: none; } } }",
        "@supports (display: grid) { @media print { .x {"),
    # A comment keeps 2 names apart; in a selector, where CSS reads it as no space, it is refused.
    ("@media and a comment with no space", CASE_SHEET + " @media/**/screen { .fresh { margin: 0; } }", ""),
    ("@media and a comment with no space, around a pinned class", CASE_SHEET + " @media/**/screen { .x { margin: 0; } }",
        "@media/**/screen { .x {"),
    ("a comment inside a compound selector", CASE_SHEET + " h1/**/.fresh { display: none; }", ""),
    ("a comment between 2 names in a selector", CASE_SHEET + " .fresh/**/h1 { display: none; }", "a comment between"),
    # The character before a comment is read past the empty comments that adjacent comments left.
    ("2 adjacent comments between 2 names in a selector", CASE_SHEET + " .fresh/**//**/h1 { display: none; }",
        "a comment between"),
    ("3 adjacent comments between 2 names in a selector", CASE_SHEET + " .fresh/**//**//**/h1 { display: none; }",
        "a comment between"),
    ("a comment between 2 names in a value", CASE_SHEET + " .fresh { margin: 0/**/auto; }", ""),
    ("a comment between 2 numbers in an @font-face", CASE_SHEET + " @font-face { font-weight: 100/**/900; }", ADDED),
    ("a custom property name in a string", CASE_SHEET + ' .fresh { content: "a; --pad: 1px"; }', ""),
    # A pinned rule changed, moved or removed, and a custom property a pinned rule uses, or 1 that uses, set elsewhere.
    ("a pinned rule changed", CASE_SHEET.replace("serif; }", "serif; display: none; }"), GONE),
    ("a string in a pinned rule respaced", CASE_SHEET.replace('"a  b"', '"a b"'), GONE),
    ("a string in a pinned rule in other quotes", CASE_SHEET.replace('"a  b"', "'a  b'"), GONE),
    ("a pinned rule respaced", CASE_SHEET.replace("margin: 0", "margin:0"), GONE),
    ("a pinned rule removed", CASE_SHEET.replace(".z { --q: 1rem; }", ""), GONE),
    ("pinned rules swapped", CASE_SHEET.replace(" .y { --pad: var(--q); } .z { --q: 1rem; }", "")
        .replace("h1", ".z { --q: 1rem; } .y { --pad: var(--q); } h1", 1), GONE),
    ("a used custom property set in an unpinned rule", CASE_SHEET + " .fresh { --pad: 9999px; }", ADDED),
    ("a custom property that a used 1 uses set in an unpinned rule", CASE_SHEET + " .fresh { --q: 9999px; }", ADDED),
    ("a custom property of another case", CASE_SHEET + " .fresh { --PAD: 9999px; padding: 0 var(--PAD); }", ""),
    ("keyframes", CASE_SHEET + " @keyframes k { to { opacity: 0; } }", ADDED),
    ("an @font-face that shrinks its glyphs", CASE_SHEET + ' @font-face { font-family: "a"; size-adjust: 1%; }', ADDED),
    # Comments and strings delimit nothing.
    ("a rule for a pinned name in a string", CASE_SHEET + ' .fresh { content: "} h1 { display: none; }"; }', ""),
    ("a rule for a pinned name between comment openers in strings",
        CASE_SHEET + ' .fresh { content: "/*"; } .x { display: none; } .fresh { content: "*/"; }', ADDED),
    ("a quote and a rule in a comment", "/* it's } h1 { display: none; } */ " + CASE_SHEET, ""),
    ("brackets in an unquoted url(), as CSS allows", CASE_SHEET + " .fresh { background: url(a[b]); }", ""),
    # Forms the reader does not model are refused.
    ("a string that an escaped line break continues", CASE_SHEET + ' .fresh { content: "a\\\n}"; }', "a line break ends"),
    ("a rule after a string ended by a line break", '.y { content: "a\n} h1 { display: none; } .z { content: "b"; }',
        "a line break ends"),
    ("an unclosed string", '.x { content: "a; }', "its end leaves open"),
    ("an escaped brace in a selector", ".y\\{ { color: red; } h1 { display: none; }", "a backslash outside"),
    ("an escaped class name", ".\\78 { display: none; }", "a backslash outside"),
    ("a brace in brackets", ".x { a: ( } { ); display: none; }", "a brace inside brackets"),
    ("a brace in an attribute selector", '.x[title="a"], [a=b}] { display: none; }', "a brace inside brackets"),
    ("a } in an unquoted url()", ".x { background: url(a}b); display: none; }", "an unquoted url()"),
    ("a quote in an unquoted url()", '.x { background: URL(a"b); display: none; } .y { content: ""; }',
        "an unquoted url()"),
    ("a ( in an unquoted url()", ".x { background: url(a(b); }", "an unquoted url()"),
    ("a line break in an unquoted url()", ".x { background: url(a\nb); }", "an unquoted url()"),
    ("a rule nested in a rule", ".x { display: none; & .y { color: red; } }", "a rule inside a rule"),
    ("@scope", "@scope (.x) { :scope { display: none; } }", "@scope"),
    ("@import", '@import "more.css"; .y { color: red; }', "@import"),
    ("an HTML comment marker", "<!-- .x { display: none; } -->", "<!-- or -->"),
    ("an unclosed comment", ".x { display: none; } /* .y { }", "an unclosed comment"),
    ("an unclosed rule", ".x { display: none;", "unbalanced braces"),
    ("a stray }", ".y { color: red; } } .x { display: none; }", "unbalanced braces"),
    ("a stray )", ".x { a: ); display: none; }", "unbalanced braces"),
    ("an unclosed parenthesis", ".x { display: none; } (", "unbalanced braces"),
    ("an @import at the end without a ;", '.y { color: red; } @import "more.css"', "@import"),
    ("no rule", "/* nothing */", "holds no rule"),
)
# Runs the gate under a faked version tuple outside SUPPORTED_PYTHONS, 1 on each side of 3.14: 3.13.3, the
# Cloudflare Pages image default, and 3.15.0. Only the gate's own guard prints OWN_REFUSAL; the catch of
# UnsupportedPython prints its line after the page is read. The probe leaves the gate's path as the only word of
# sys.argv, as in a run with no argument, since the gate refuses an argument.
FAKED_VERSIONS = ((3, 13, 3), (3, 15, 0))
VERSION_PROBE = (
    "import sys, runpy; "
    "sys.version_info = ({}, {}, {}, 'final', 0); "
    "sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
)
OWN_REFUSAL = "check-install-page: runs only on Python 3.14, the version it is tested on; this is Python {}.{}"
INLINE_GATE = "tools/check-inline-code.py"
# The supported list of tools/check-inline-code.py, whatever it holds, and 1 that leaves this version out, so that
# inline_code_problems raises UnsupportedPython while the gate's own guard passes.
INLINE_LIST = re.compile(r"^SUPPORTED_PYTHONS = .*$", re.M)
INLINE_UNSUPPORTED = "SUPPORTED_PYTHONS = ((2, 7),)"


def make_root(scratch: Path, files: list[str] = FILES) -> Path:
    root = scratch / "repo"
    (root / "tools").mkdir(parents=True)
    (root / "tools" / GATE.name).write_bytes(GATE_BYTES)
    for relative in files:
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / relative, root / relative)
        if relative in (REDIRECTS, HEADERS):
            # The 2 files as unhosted_text() gives them.
            (root / relative).write_bytes(unhosted_text(relative).encode("utf-8"))
    return root


def copy_problems(files: list[str] = FILES) -> list[str]:
    """The problem, named once, if make_root() cannot build a scratch copy of the gate and files, so that a file it
    copies, missing or unreadable, fails this test with exit 1 rather than with a traceback; main() then does not run
    the checks that need the copy."""
    with tempfile.TemporaryDirectory() as scratch:
        try:
            make_root(Path(scratch), files)
        except OSError as error:
            return [f"the scratch copy of make_root() could not be made: {error}"]
    return []


def copy_exit_problems() -> list[str]:
    """A problem unless copy_problems() and pin_case_problems() each return exactly 1 problem that names the file, given
    each file of the loop below to copy; it is for their catches of OSError."""
    problems: list[str] = []
    for copier in (copy_problems, pin_case_problems):
        for source in ("tools/no-such-file.py", "site/install"):
            try:
                found = copier([source])
            except OSError as error:
                problems.append(f"{copier.__name__}(), given {source}, let {error!r} through")
                continue
            if len(found) != 1 or source not in found[0]:
                problems.append(f"{copier.__name__}(), given {source}, returns {found!r}, not 1 problem naming it")
    return problems


def edit(relative: str, old: str, new: str, every: bool = False):
    def apply(root: Path) -> None:
        path = root / relative
        text = path.read_text(encoding="utf-8")
        if old not in text:
            raise AssertionError(f"{old!r} is not in {relative}")
        path.write_text(text.replace(old, new) if every else text.replace(old, new, 1), encoding="utf-8")
    return apply


def append(relative: str, text: str):
    def apply(root: Path) -> None:
        path = root / relative
        path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")
    return apply


def remove(relative: str):
    return lambda root: (root / relative).unlink()


def create(relative: str, text: str):
    """Write a new file, and any directory it needs, that the copy does not hold."""
    def apply(root: Path) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            raise AssertionError(f"{relative} already exists")
        path.write_text(text, encoding="utf-8")
    return apply


def write(relative: str, text: str):
    """Replace a file of the copy with text."""
    def apply(root: Path) -> None:
        (root / relative).write_text(text, encoding="utf-8")
    return apply


def link(relative: str, to: str):
    """Make a link at relative in the copy that points to to, which need not exist, and any folder it needs."""
    def apply(root: Path) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(to)
    return apply


def whole_site(root: Path) -> None:
    """Copy the whole committed site/ over the copy's, then put it into the unhosted state, as make_root() does: no
    hosted zip but HOSTED_ZIP, whose size the page states, no .zip.sha256 sidecar and no SHA256SUMS under
    site/downloads/, and site/_redirects and site/_headers as unhosted_text() gives them. So occupied() of check 7
    lists every file and folder of the committed tree but the hosted files taken out."""
    shutil.copytree(REPO_ROOT / "site", root / "site", dirs_exist_ok=True, symlinks=True)
    downloads = root / "site/downloads"
    if downloads.is_dir():
        for entry in downloads.iterdir():
            if HOSTED_ENTRY.fullmatch(entry.name) and entry.name != Path(HOSTED_ZIP).name:
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
    for relative in (REDIRECTS, HEADERS):
        (root / relative).write_bytes(unhosted_text(relative).encode("utf-8"))


def target(rest: str, source: str = "/assets/baseline/logos/aiqt-zz.svg"):
    """A rule of source followed by rest, after the rules of the copy."""
    return append(REDIRECTS, f"{source} {rest}\n")


def break_cases() -> list[tuple]:
    """A case for each character of BREAKS between a source and a destination: the gate ends a line of
    site/_redirects only at a line feed or at the end of the file and refuses the character, so a destination after it
    cannot go unjudged."""
    return [(f"a redirect whose source and destination {name} separates",
             append(REDIRECTS, f"/foo{char}/assets/baseline/logos/aiqt-card.svg 301\n"),
             (1, BREAK.format(ord(char[0])))) for name, char in BREAKS]


def both(*faults):
    return lambda root: [fault(root) for fault in faults][-1]


def wrap(relative: str, start: str, end: str, before: str, after: str):
    """Put before ahead of the first start and after behind the first end after it, so the markup between sits inside.
    It raises unless the file holds start and an end after it (wrap_problems())."""
    def apply(root: Path) -> None:
        path = root / relative
        head, found, rest = path.read_text(encoding="utf-8").partition(start)
        inside, closed, tail = rest.partition(end)
        if not found or not closed:
            raise AssertionError(f"{start!r}, or {end!r} after it, is not in {relative}")
        path.write_text(head + before + start + inside + end + after + tail, encoding="utf-8")
    return apply


def wrap_problems() -> list[str]:
    """A problem unless wrap(), given the start "a", the end "b", "(" and ")", leaves "b(ab)b" in a file that holds
    "babb", and raises AssertionError, leaving the file as it was, for a file that holds "ba", with no end after the
    start, and for a file that holds "b", with no start."""
    problems: list[str] = []
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        for held, wanted in (("babb", "b(ab)b"), ("ba", None), ("b", None)):
            (root / "qz.txt").write_text(held, encoding="utf-8")
            try:
                wrap("qz.txt", "a", "b", "(", ")")(root)
                found = (root / "qz.txt").read_text(encoding="utf-8")
            except AssertionError:
                found = None
            if found != wanted or (root / "qz.txt").read_text(encoding="utf-8") != (wanted or held):
                problems.append(f"wrap(), given the start 'a' and the end 'b' for a file that holds {held!r}, "
                                + ("raises AssertionError" if found is None else f"leaves {found!r}") + ", and does not "
                                + ("raise it and leave the file as it was" if wanted is None else f"leave {wanted!r}"))
    return problems


def into_body(first: str, before: str = "", after: str = ""):
    """Move the head's lines from first to </head> to the start of the body, in order, between before and after."""
    def apply(root: Path) -> None:
        path = root / PAGE
        text = path.read_text(encoding="utf-8")
        block = text[text.index(first):text.index("</head>")]
        text = text.replace(block, "", 1).replace("<body>\n", "<body>\n" + before + block + after, 1)
        path.write_text(text, encoding="utf-8")
    return apply


def decoy(relative: str):
    """Load baseline.css without its token, and keep the tokened tag only in a comment."""
    def apply(root: Path) -> None:
        path = root / relative
        text = path.read_text(encoding="utf-8")
        tag = re.search(r'<link rel="stylesheet" href="/assets/baseline/baseline\.css\?v=[^"]*">', text).group(0)
        path.write_text(text.replace(tag, tag.replace("?v=", "?x=") + "<!-- " + tag + " -->", 1), encoding="utf-8")
    return apply


def span_of(root: Path, relative: str, start: str, end: str) -> str:
    """The text of a page from the first start to the first end after it, end included, so that a case finds an
    element without the date or the words it holds now (a release restamps the modified date)."""
    text = (root / relative).read_text(encoding="utf-8")
    at = text.index(start)
    return text[at:text.index(end, at + len(start)) + len(end)]


def swap(first: str, second: str):
    """Exchange the contents of 2 pages, so each sits at the other's path."""
    def apply(root: Path) -> None:
        texts = [(root / relative).read_text(encoding="utf-8") for relative in (first, second)]
        (root / first).write_text(texts[1], encoding="utf-8")
        (root / second).write_text(texts[0], encoding="utf-8")
    return apply


def repin(name: str):
    """Change the first digit of the digest of the entry of PIN_FILE that names the rule name, so the entry no longer
    matches that rule."""
    def apply(root: Path) -> None:
        path = root / PIN_FILE
        lines = path.read_text(encoding="utf-8").split("\n")
        at = [line.partition(" ")[2] for line in lines].index(name)
        lines[at] = ("1" if lines[at].startswith("0") else "0") + lines[at][1:]
        path.write_text("\n".join(lines), encoding="utf-8")
    return apply


# The names of the gate's READING_PROBES, each of which flip_probe() turns to the other reading in a copy of the gate;
# probe_name_problems() fails unless they are those names in their order.
PROBE_NAMES = ("a </ script> inside a script", "markup inside a title", "a comment ended by --!>")


def probe_name_problems() -> list[str]:
    """A problem unless PROBE_NAMES holds the names of the gate's READING_PROBES in their order, so that a probe added
    to the gate cannot go without a copy of the gate that expects its other reading."""
    try:
        names = tuple(name for name, _, _ in load_gate().READING_PROBES)
    except (Exception, SystemExit) as error:
        return [f"READING_PROBES could not be read from tools/{GATE.name}: {error!r}"]
    if names != PROBE_NAMES:
        return [f"PROBE_NAMES is {PROBE_NAMES!r}, but the names of the READING_PROBES of tools/{GATE.name} are "
                f"{names!r}, in that order"]
    return []


def flip_probe(name: str):
    """Turn the number of h1 elements that the copy of the gate expects for the probe name in its READING_PROBES from 0
    to 1 or from 1 to 0, so that the copy expects the reading that Python 3.14.4 does not give."""
    def apply(root: Path) -> None:
        path = root / "tools" / GATE.name
        lines = path.read_text(encoding="utf-8").split("\n")
        at = [index for index, line in enumerate(lines)
              if line.startswith(f'    ("{name}", ') and line.endswith((", 0),", ", 1),"))]
        if len(at) != 1:
            raise AssertionError(f"tools/{GATE.name} has {len(at)} lines that start with the probe "
                                 f"{name!r} and end with an expected count of 0 or 1, not exactly 1")
        line = lines[at[0]]
        lines[at[0]] = line[:-3] + ("1" if line[-3] == "0" else "0") + "),"
        path.write_text("\n".join(lines), encoding="utf-8")
    return apply


def unfold_first(root: Path) -> None:
    """Take the first fold of the page away and keep what it holds: its summary becomes a paragraph, and its content
    stands shown, directly in div.doc."""
    path = root / PAGE
    text = path.read_text(encoding="utf-8")
    at = text.index(FOLD_START)
    rest = text[at:].replace(FOLD_START, "<p>", 1).replace("</summary>", "</p>", 1).replace("</details>", "", 1)
    path.write_text(text[:at] + rest, encoding="utf-8")


# A version that neither the committed page nor its record names, and a stand-in for a published checksum.
SUM_VERSION = "1.0.99"
SUM_CHECKSUM = "0123456789abcdef" * 4
# The address of the skill zip of that version, and texts of the committed page that the cases of the 10 rules of
# what the content means change: the 2 plugin lines, the end of line 3 of the chat block, a rule that both blocks
# hold, and the sentence that ends line 3 of the code block.
OTHER_URL = ZIP_URL.replace(SITE_VERSION, SUM_VERSION)
PLUGIN_ADD = "/plugin marketplace add jposluns/plugins"
PLUGIN_GET = "/plugin install cleanlanguage@jposluns"
# The box of the first plugin line on the committed page, with its line end, its 5 lines of the outline, the 2 boxes
# as the page writes them, the start tag of the first paragraph of the first fold, and the heading with the where id.
PLUGIN_BOX = (f'<pre class="oneline"><code id="plugin-add">{PLUGIN_ADD}</code><button class="copy" type="button" '
              'data-copy="plugin-add" aria-label="Copy the first line" hidden>Copy</button></pre>\n')
PLUGIN_BOX_LINES = ('. 3 pre class="oneline"\n. 4 code id="plugin-add"\n' + f'. 5 "{PLUGIN_ADD}"\n'
                    + '. 4 button class="copy" type="button" data-copy="plugin-add" aria-label="Copy the first line" '
                    'hidden\n. 5 "Copy"\n')
PLUGIN_BOXES = PLUGIN_BOX + (f'<pre class="oneline"><code id="plugin-get">{PLUGIN_GET}</code><button class="copy" '
                             'type="button" data-copy="plugin-get" aria-label="Copy the second line" hidden>Copy'
                             "</button></pre>")
FOLD_PARAGRAPH = '<p id="instruction-file">'
# The box of the 2nd plugin line and its 5 lines of the outline; the start tag of the Copy button of the first
# plugin line, without its ">", and its line of the outline; and the words of the help link of the row Claude with
# the span that says that the link opens in a new tab, and their 3 lines of the outline.
GET_BOX = PLUGIN_BOXES[len(PLUGIN_BOX):]
GET_BOX_LINES = ('. 3 pre class="oneline"\n. 4 code id="plugin-get"\n' + f'. 5 "{PLUGIN_GET}"\n'
                 + '. 4 button class="copy" type="button" data-copy="plugin-get" aria-label="Copy the second line" '
                 'hidden\n. 5 "Copy"\n')
COPY_ADD = '<button class="copy" type="button" data-copy="plugin-add" aria-label="Copy the first line" hidden'
COPY_ADD_LINE = '. 4 button class="copy" type="button" data-copy="plugin-add" aria-label="Copy the first line" hidden\n'
HELP_SPAN = 'Claude help<span class="vh"> (opens in a new tab)</span>'
HELP_LINES = '. 7 "Claude help"\n. 7 span class="vh"\n. 8 " (opens in a new tab)"\n'
WHERE_HEADING = WHERE_START + "How and where to add it</h2>"
CHAT_LINE_END = "skill where it is installed."
CHAT_PRE_END = 'data-copy="say-chat" aria-label="Copy the block for your instructions" hidden>Copy</button></pre>'
QUOTED_RULE = "- Quoted text keeps its own dashes and spelling."
PLUGIN_SENTENCE = "Use the CleanLanguage plugin if it is installed; otherwise use the CleanLanguage skill."
# The command for Windows of the hash fold, with {zip} for the name of the skill zip and each brace of the command
# doubled, written out here, not read from the gate, so that a change to the gate's HASH_COMMANDS fails a case; the
# skill zip of the committed release record; and the text line of the outline that holds the command.
WINDOWS_COMMAND = ("if ((Get-FileHash {zip} -Algorithm SHA256).Hash -eq ((Select-String -Path {zip}.sha256 -Pattern "
                   "' {zip}$').Line -split ' ')[0]) {{ '{zip}: OK' }} else {{ '{zip}: FAILED' }}")
SITE_ZIP = f"cleanlanguage-{SITE_VERSION}.zip"
WINDOWS_LINE = WINDOWS_COMMAND.replace("{zip}", "{zip_name}")


# The release record of a case, written over site-src/release.json in the copy, in the shape
# tools/set-release-links.py writes it.
def set_release(version: str, checksum: str):
    def apply(root: Path) -> None:
        (root / RELEASE_JSON).write_text(
            f'{{\n  "version": "{version}",\n  "tag": "v{version}",\n  "checksum": "{checksum}"\n}}\n',
            encoding="utf-8")
    return apply


def strip_install_redirects(root: Path) -> None:
    """Remove the 10 301 lines of the 5 folded family pages from site/_redirects, for the case that all 10 are
    required."""
    path = root / REDIRECTS
    lines = [line for line in path.read_text(encoding="utf-8").split("\n") if " /install/ 301" not in line]
    path.write_text("\n".join(lines), encoding="utf-8")


# The start tags of the links to the 11k and the 8k instruction file, and 2 elements, 1 in the other, in which a
# case puts the line that holds those links.
MD_11K = '<a href="/downloads/cleanlanguage-instructions-11k.md">'
# The size of the full instruction file as the page states it, in brackets.
FULL_KB = f"({round((REPO_ROOT / 'site/downloads/cleanlanguage-instructions.md').stat().st_size / 1000)} KB)"
MD_8K = '<a href="/downloads/cleanlanguage-instructions-8k.md">'
BOX = ('<div class="figure"><div class="stack wide">', "</div></div>")


def change_line(marker: str, change):
    """Write change(line) over the 1 line of the page that holds marker, so that a case finds an element by its
    start tag, whatever words the line holds now. It raises unless exactly 1 line holds marker and change() gives
    another line."""
    def apply(root: Path) -> None:
        path = root / PAGE
        lines = path.read_text(encoding="utf-8").split("\n")
        at = [index for index, line in enumerate(lines) if marker in line]
        if len(at) != 1 or change(lines[at[0]]) == lines[at[0]]:
            raise AssertionError(f"{len(at)} lines of {PAGE} hold {marker!r}, not exactly 1 that the case changes")
        lines[at[0]] = change(lines[at[0]])
        path.write_text("\n".join(lines), encoding="utf-8")
    return apply


def follow(old: str, new: str, line: str, written: str):
    """Change old to new on the page and line to written in the outline, so that the outline holds the page as the
    case leaves it."""
    return both(edit(PAGE, old, new), edit(OUTLINE, line, written))


def button_cases() -> list[tuple]:
    """5 cases for each of the 2 blocks, the outline following each: the start tag of its Copy button with no
    attribute, with the data-copy of the other block, without its type, without its class, and with aria-pressed, 1
    attribute more, which the page gives another button. Then 5 for the chat block alone, the rule being the same
    for both: with another class, with another type, with hidden twice, with another aria-label and with an empty
    value of hidden. Each states its whole set of problems: the 2 of rule e, on the card and on its h3; with the
    data-copy of the other block the 2 of rule d too; without its type or its class, with aria-pressed and with
    another class or type, where the button hides and is not the button of the gate's MAY_HIDE, that of rule j too;
    and with hidden twice that of an attribute twice too. On a gate whose rule e compares each name of the
    attributes once and the value of data-copy, each of the 5 fails. The attributes are written out here, not read from
    the gate, so that a change to the gate's BLOCK_BUTTONS fails a case."""
    cases: list[tuple] = []
    for name, other, block, heading, label in (
            ("say-chat", "say-code", "chat", "In a chat assistant", "Copy the block for your instructions"),
            ("say-code", "say-chat", "code", "In a code project", "Copy the block for CLAUDE.md or AGENTS.md")):
        tag = f'button class="copy" type="button" data-copy="{name}" aria-label="{label}" hidden'
        for words, written, more in (
                ("with no attribute", "button", ()),
                ("with the data-copy of the other block", tag.replace(f'"{name}"', f'"{other}"'),
                 (COPY_TWICE, COPY_TEXT)),
                *((words, written, (f"<{written}" + HIDES,)) for words, written in (
                    ("without its type", tag.replace(' type="button"', "")),
                    ("without its class", tag.replace(' class="copy"', "")),
                    ("with 1 attribute more, aria-pressed", tag + ' aria-pressed="false"'),
                    *((("with another class", tag.replace('"copy"', '"copy wide"')),
                       ("with another type", tag.replace('"button"', '"submit"'))) if block == "chat" else ()))),
                *((("with hidden twice", tag + " hidden", (f"<{tag} hidden> carries an attribute twice",)),
                   ("with another aria-label", tag.replace(label, "Copy"), ()),
                   ("with an empty value of hidden", tag + '=""', ())) if block == "chat" else ())):
            cases.append((f"the Copy button of the {block} block {words}, the outline following",
                          follow(f"<{tag}>", f"<{written}>", f". 4 {tag}\n", f". 4 {written}\n"),
                          (1, (OTHER_SHAPE.format(name), H3_BOX.format(heading), *more))))
    return cases


def respan(relative: str, start: str, end: str, change):
    """Write change(part) over the part of a file of the copy from the first start to the first end after it, end
    included (span_of())."""
    def apply(root: Path) -> None:
        part = span_of(root, relative, start, end)
        edit(relative, part, change(part))(root)
    return apply


def deeper(by: int, lines: str = ""):
    """A change for respan(): lines, then each node line of a part of the outline with by more elements around it."""
    return lambda part: lines + re.sub(r"(?m)^(.) ([0-9]+)", lambda found: f"{found[1]} {int(found[2]) + by}", part)


# A cell that offers the skill zip, with its lines of the outline at the depth of a cell of the table, and the start
# tag of the row Gemini, before which a case writes a row.
ZIP_CELL = f'<td><a href="{ZIP_URL}">Skill zip</a></td>'
ZIP_CELL_LINES = '. 5 td\n. 6 a href="{zip_url}"\n. 7 "Skill zip"\n'
GEMINI_ROW = '<tr id="gemini">'


def row_before_gemini(markup: str, lines: str):
    """Write markup, 1 or more tr, before the row Gemini of the page, and lines before the line of that row in the
    outline (follow())."""
    return follow(GEMINI_ROW, markup + "\n" + GEMINI_ROW, '. 4 tr id="gemini"\n', lines + '. 4 tr id="gemini"\n')


def into_mast(start: str, end: str, first: str, after: str, change, place: str = MAST):
    """Move the part of the page from the first start to the first end after it, end included (span_of()), to the
    start of header.mast, or to after the first place of the page, as change() gives it, and take out of the outline
    the lines from first up to after, so that the outline holds the div.doc that the case leaves. It raises unless
    change() gives another part."""
    def apply(root: Path) -> None:
        part = span_of(root, PAGE, start, end)
        if change(part) == part:
            raise AssertionError(f"the case does not change the part of {PAGE} from {start!r} to {end!r}")
        both(edit(PAGE, part, ""), edit(PAGE, place, place + change(part)))(root)
        outline = (root / OUTLINE).read_text(encoding="ascii")
        at = outline.index(first)
        (root / OUTLINE).write_text(outline[:at] + outline[outline.index(after, at):], encoding="ascii")
    return apply


# The end tag of main with its line end, after which a case writes a part that stands in the body after main, and
# so outside div.doc.
MAIN_END = "</main>\n"


def hidden_copy(tag: str = "span"):
    """What into_mast() writes for a part that a case hides outside div.doc: the code element of the part, or the
    whole part where it holds none, without a Copy button, in an element of tag with the class vh. It needs a part
    with at most 1 code element, since it keeps what stands between the first and the last, a Copy button
    included, and a part that is not already that code element in such an element of tag, which it gives back
    unchanged and into_mast() then refuses."""
    def change(part: str) -> str:
        code = re.search(r"(?s)<code.*</code>", part)
        kept = code.group(0) if code else re.sub(r"<button.*?</button>", "", part.strip())
        return f'<{tag} class="vh">{kept}</{tag}>'
    return change


def cut_each(relative: str, pattern: str):
    """Take each part that pattern reads out of a file of the copy. It raises unless the file holds 1 at least that
    is not empty, so a pattern that reads only empty text there, which would leave the file as it was, fails
    (cut_each_problems())."""
    def apply(root: Path) -> None:
        path = root / relative
        before = path.read_text(encoding="utf-8")
        text, found = re.subn(pattern, "", before)
        if not found or text == before:
            raise AssertionError(f"{pattern!r} reads nothing in {relative}, or only empty text")
        path.write_text(text, encoding="utf-8")
    return apply


def cut_each_problems() -> list[str]:
    """A problem unless cut_each(), on a file that holds "ab", takes out the part that the pattern "a" reads, and
    raises AssertionError, leaving the file as it was, for the pattern "c", which reads nothing there, and for the
    pattern "c*", which reads only empty text there."""
    problems: list[str] = []
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        for pattern, wanted in (("a", "b"), ("c", None), ("c*", None)):
            (root / "qz.txt").write_text("ab", encoding="utf-8")
            try:
                cut_each("qz.txt", pattern)(root)
                found = (root / "qz.txt").read_text(encoding="utf-8")
            except AssertionError:
                found = None
            if found != wanted or (root / "qz.txt").read_text(encoding="utf-8") != (wanted or "ab"):
                problems.append(f"cut_each(), given the pattern {pattern!r} for a file that holds 'ab', "
                                + ("raises AssertionError" if found is None else f"leaves {found!r}") + ", and does not "
                                + ("raise it and leave the file as it was" if wanted is None else f"leave {wanted!r}"))
    return problems


def exchange(relative: str, first: str, second: str):
    """Write second in place of every first of a file of the copy, and first in place of every second."""
    def apply(root: Path) -> None:
        path = root / relative
        text = path.read_text(encoding="utf-8")
        if first not in text or second not in text:
            raise AssertionError(f"{first!r} or {second!r} is not in {relative}")
        path.write_text(text.replace(first, "\0").replace(second, first).replace("\0", second), encoding="utf-8")
    return apply


def edit_last(relative: str, old: str, new: str):
    """Change the last old of a file of the copy to new."""
    def apply(root: Path) -> None:
        path = root / relative
        before, found, after = path.read_text(encoding="utf-8").rpartition(old)
        if not found:
            raise AssertionError(f"{old!r} is not in {relative}")
        path.write_text(before + new + after, encoding="utf-8")
    return apply


def pad(relative: str, characters: int):
    """Add the letter x to the end of a file of the copy until it holds that many characters, read as UTF-8."""
    def apply(root: Path) -> None:
        path = root / relative
        text = path.read_bytes().decode("utf-8")
        if len(text) >= characters:
            raise AssertionError(f"{relative} holds {len(text)} characters already")
        path.write_bytes((text + "x" * (characters - len(text))).encode("utf-8"))
    return apply


def folder_at(relative: str):
    """Put an empty folder in place of a file of the copy."""
    def apply(root: Path) -> None:
        (root / relative).unlink()
        (root / relative).mkdir()
    return apply


def one_state_outline(root: Path) -> None:
    """Write the outline of the copy for the committed page alone: each node line of the release state that the
    committed record names is kept for both states, and each node line of the other state alone is left out. So
    the outline holds the committed page in either state of the copy's record, wherever no line holds a token whose
    value differs between the 2."""
    keep, drop = ("p ", "z ") if PUBLISHED else ("z ", "p ")
    lines = (root / OUTLINE).read_text(encoding="ascii").splitlines(keepends=True)
    (root / OUTLINE).write_text("".join(". " + line[2:] if line.startswith(keep) else line
                                        for line in lines if not line.startswith(drop)), encoding="ascii")


# The words on the download button: what the committed page gives after "Download the skill ", as a pattern, and
# what a case writes there with another size.
BUTTON_WORDS = re.compile(r"(?<=Download the skill )\([^()<]*\)")
OTHER_SIZE = "(zip, 999 KB)"


def button_words(words: str, line: str):
    """Write words after "Download the skill " on the button of the page, and line as the text line of the button
    in the outline."""
    def apply(root: Path) -> None:
        text = (root / PAGE).read_text(encoding="utf-8")
        if len(BUTTON_WORDS.findall(text)) != 1:
            raise AssertionError(f"{PAGE} does not hold the words of the download button once")
        (root / PAGE).write_text(BUTTON_WORDS.sub(words, text), encoding="utf-8")
        edit(OUTLINE, '"Download the skill ({size.zip})"', line)(root)
    return apply


class Whole(str):
    """Words that a case gives as a whole message of the gate, not as a part of its output (holds_words()): with the
    code 0 all that the gate writes but its last line feed, and with any other code 1 whole problem, the line that
    PROBLEM_LINE starts."""


# All that the gate writes when it passes, but its last line feed.
PASS_MESSAGE = Whole("Every check of this gate passes.\nThis gate does not hold every address of a link in the header "
                     "or the footer; tools/build-site.py --check compares the built page with a fresh build.")
CASES = [
    ("the copy in the unhosted state, with no edit", None, (0, PASS_MESSAGE)),
    # The outline compare: the gate names the first place at which the content of div.doc differs from the node lines
    # of tools/install-page-outline.txt for the state of the release record, and nothing after it. Each of these
    # cases states its whole set of problems: the outline compare alone, or, where the case names more, the outline
    # compare and each problem that another check of the gate gives for the same edit.
    ("the class vh added to div.tablewrap",
        edit(PAGE, '<div id="pick" class="tablewrap">', '<div id="pick" class="tablewrap vh">'),
        (1, ('expects 1 div id="pick" class="tablewrap"; the page gives 1 div id="pick" class="tablewrap vh".',
             '<div id="pick" class="tablewrap vh"' + HIDES, "a table" + NOT_SEEN))),
    ("a paragraph added after the h1", edit(PAGE, HERO, HERO + "\n<p>Note.</p>"),
        (1, ('expects 1 div class="rail"; the page gives 1 p.',))),
    ("a line removed from the outline only", edit(OUTLINE, "\n. 1 h1\n", "\n"),
        (1, ('expects 2 "Install CleanLanguage"; the page gives 1 h1.',))),
    ("a line added at the end of the outline only", append(OUTLINE, ". 1 p\n"),
        (1, ("expects 1 p; the page gives no further node.",))),
    ("a paragraph added at the end of div.doc", edit(PAGE, DOC_END, "<p>Note.</p>" + DOC_END),
        (1, ("expects no node after its line",))),
    ("a zero-width space in the h1", edit(PAGE, HERO, "<h1>Install\u200b CleanLanguage</h1>"),
        (1, ('expects 2 "Install CleanLanguage"; the page gives 2 "Install\\u200b CleanLanguage".',
             "the h1 holds the character U+200B" + UNSEEN_CHAR))),
    ("a word changed in a rule of the chat block", edit(PAGE, "- Never invent a fact", "- Never invent a claim"),
        (1, (OUTLINED, BLOCK_LINE.format(6)))),
    ("a line feed added in the chat block", edit(PAGE, "- Never invent a fact", "\n- Never invent a fact"),
        (1, ('the page gives 5 "".', BLOCK_LINE.format(6)))),
    ("open on the first fold", edit(PAGE, "<details><summary>", "<details open><summary>"),
        (1, ("expects 1 details; the page gives 1 details open.",
             "a details carries the attribute 'open', " + NONE_GIVEN, FOLDS))),
    # 3 edits that no rule but the outline compare refuses: the 2 plugin lines and a heading, each moved whole into
    # the first fold, which is closed, and the table without the rows of its development tools; and the summary of
    # the hash fold emptied, which the gate's shown_problems() refuses too.
    ("the 2 plugin lines moved into the first fold",
        both(edit(PAGE, PLUGIN_BOXES, ""), edit(PAGE, FOLD_PARAGRAPH, PLUGIN_BOXES + FOLD_PARAGRAPH)),
        (1, ('expects 3 pre class="oneline"; the page gives 2 li id="skill".',))),
    ("the where heading moved into the first fold",
        both(edit(PAGE, WHERE_HEADING + "\n", ""), edit(PAGE, FOLD_PARAGRAPH, WHERE_HEADING + FOLD_PARAGRAPH)),
        (1, ('expects 1 h2 id="where"; the page gives 1 div id="pick" class="tablewrap".',))),
    ("the summary of the hash fold emptied",
        edit(PAGE, "<summary>If you want to validate the hash of your download</summary>", "<summary></summary>"),
        (1, ('expects 3 "If you want to validate the hash of your download"; the page gives 2 p',
             "a summary" + NOT_SEEN))),
    ("the rows of the development tools removed",
        lambda root: edit(PAGE, span_of(root, PAGE, "<tr><td>Claude Code</td>", "</tr>\n</tbody>\n</table>"),
                          "</tbody>\n</table>")(root),
        (1, ('expects 4 tr; the page gives 1 h2 id="always".',))),
    # The 10 ids that the outline records as kept, each of which the gate's id_problems() names too, and 2 more ids:
    # 1 that an in-page link names, and the id of the download button.
    *[(f"the page without the {gid} id", edit(PAGE, f' id="{gid}"', ""), (1, (OUTLINED, *words)))
      for gid, words in (("chat", (KEPT,)), ("chatgpt", (KEPT,)), ("claude", (KEPT,)), ("copilot", (KEPT, COPILOT)),
                         ("gemini", (KEPT,)),
                         ("instruction-file", (KEPT, "the link #instruction-file" + NO_ID, FILE_PLACE)),
                         ("other-ai", (KEPT,)), ("other-ways", (KEPT,)), ("pick", (KEPT,)), ("technical", (KEPT,)),
                         ("plugin", ("the link #plugin" + NO_ID,)), ("get", (NO_BUTTON,)))],
    # The outline holds what a reader sees, not the bytes of the markup: a character reference for the same letter
    # and an HTML comment give the same lines, so each passes.
    ("a character reference for a letter of the h1", edit(PAGE, HERO, HERO.replace("Install", "Inst&#97;ll")), 0),
    ("an HTML comment after the h1", edit(PAGE, HERO, HERO + "<!-- a note -->"), 0),
    # A token of the outline stands for the release value of the record and for no other text: a link to the zip of
    # another version keeps its address on its line, and the token's own words on the page read with doubled braces.
    ("the download button linking the zip of another version",
        edit(PAGE, f'class="btn inline" href="{ZIP_URL}"',
             'class="btn inline" href="' + ZIP_URL.replace(SITE_VERSION, SUM_VERSION) + '"'),
        (1, ('expects 3 a id="get" class="btn inline" href="{zip_url}" target="_blank" rel="noopener noreferrer"; '
             'the page gives 3 a id="get" class="btn inline" href="' + ZIP_URL.replace(SITE_VERSION, SUM_VERSION) + '"',
             "the link outside the second cell of every assistant's row names "
             + ZIP_URL.replace(SITE_VERSION, SUM_VERSION) + ", " + OTHER_ZIP,
             GET_BUTTON + " leads to " + ZIP_URL.replace(SITE_VERSION, SUM_VERSION) + GET_ADDRESS))),
    ("the download button with the words {zip_url} as its address",
        edit(PAGE, f'class="btn inline" href="{ZIP_URL}"', 'class="btn inline" href="{zip_url}"'),
        (1, ('the page gives 3 a id="get" class="btn inline" href="{{zip_url}}"',
             GET_BUTTON + " leads to {zip_url}" + GET_ADDRESS))),
    ("the button with the word about before its size", edit(PAGE, "Download the skill (", "Download the skill (about "),
        (1, ('expects 4 "Download the skill ({size.zip})"; the page gives 4 "Download the skill (about ',
             BUTTON_SIZE + "Download the skill (about "))),
    ("the full instruction file with 1000 more bytes",
        append("site/downloads/cleanlanguage-instructions.md", "x" * 1000),
        (1, ('expects 4 " ({size.full})"', FILE_SIZE + "cleanlanguage-instructions.md says "))),
    # The record set to the other state with no new build: the outline refuses the page, and so do the rules that
    # hold in 1 state only. With the placeholder, the button may state no size and the page may link no .sha256
    # file; with a published checksum, the hosted zip must have it and the page must hold both hash commands.
    ("the release record in the other state, the page as built",
        set_release(SITE_VERSION, "0" * 64 if PUBLISHED else SUM_CHECKSUM),
        (1, (OUTLINED, BUTTON_SIZE, SUM_LINK, PLACEHOLDER_PRE.format("check"), PLACEHOLDER_PRE.format("check-windows"))
            if PUBLISHED
            else (OUTLINED, HOSTED, HASH_COMMAND.format("check"), HASH_COMMAND.format("check-windows")))),
    *([("the hosted zip with 1 more byte, the page as built",
        lambda root: (root / HOSTED_ZIP).write_bytes((root / HOSTED_ZIP).read_bytes() + b"x"),
        (1, ('expects 4 "Download the skill ({size.zip})"; the page gives 4 "Download the skill (zip, ',
             HOSTED + f" {SITE_VERSION}, {HOSTED_ZIP}, does not have the checksum")))]
      if HOSTED_ZIP in FILES and PUBLISHED else []),
    # The outline itself: the gate exits 3 where the file is missing or is not in its form.
    ("the outline missing", remove(OUTLINE), (3, "tools/install-page-outline.txt cannot be read as a file")),
    ("the outline without its form record", edit(OUTLINE, "! form 1\n", ""),
        (3, 'line 1 is not the record "! form" with its words')),
    ("the outline of another form", edit(OUTLINE, "! form 1\n", "! form 2\n"), (3, 'the first of them "! form 1"')),
    ("the outline with a line that is no node line", append(OUTLINE, "x 1 p\n"), (3, "is not a node line")),
    ("the outline with an empty line", append(OUTLINE, "\n"), (3, "is not a node line")),
    ("the outline with a character outside ASCII", append(OUTLINE, '. 1 "\u00e9"\n'), (3, "could not be read as ASCII")),
    ("the outline without its last line feed", append(OUTLINE, ". 1 p"), (3, "does not end with a line feed")),
    ("the outline with no node line",
        lambda root: (root / OUTLINE).write_text("".join((root / OUTLINE).read_text(encoding="ascii")
                                                         .splitlines(keepends=True)[:4]), encoding="ascii"),
        (3, "holds no node line")),
    ("the outline with an id both kept and retired", edit(OUTLINE, "! retired-ids ", "! retired-ids claude "),
        (3, "names an id twice in them")),
    ("the outline with 2 spaces between 2 kept ids", edit(OUTLINE, "! kept-ids chat ", "! kept-ids chat  "),
        (3, "as ids with 1 space between them")),
    ("the outline with a flat-zip record that names no zip", edit(OUTLINE, "! flat-zip none\n", "! flat-zip a file\n"),
        (3, 'does not give its record "flat-zip" as "none" or as the name of 1 zip file')),
    # The 10 rules of what the content means. In each case that says "the outline following", the outline of the
    # copy is changed with the page, so the outline compare passes and the case states its whole set of problems:
    # those of its rule and, where it names more, each that another rule or check of the gate gives for that edit.
    # link_problems(): a zip link names the skill zip of the release record, and a link under /downloads/ names a
    # regular file, once.
    ("a row's zip link set to the zip of another version, the outline following",
        follow(f'<td>Claude</td><td><a href="{ZIP_URL}"', f'<td>Claude</td><td><a href="{OTHER_URL}"',
               '. 6 a href="{zip_url}"', f'. 6 a href="{OTHER_URL}"'),
        (1, (f"the link of the row Claude names {OTHER_URL}, " + OTHER_ZIP,))),
    ("the 8k instruction file removed", remove(MD_FILES[1]),
        (1, ("the link /downloads/cleanlanguage-instructions-8k.md " + NO_FILE,
             MD_FILES[1] + " could not be read: " ))),
    ("a link to the 11k file in place of the 8k instruction file",
        both(remove(MD_FILES[1]), link(MD_FILES[1], "cleanlanguage-instructions-11k.md")),
        (1, ("the link /downloads/cleanlanguage-instructions-8k.md " + NO_FILE,
             MD_FILES[1] + " is not a regular file" + NO_SIZE))),
    ("the link to the 11k file naming the full instruction file, the outline following",
        follow(MD_11K, '<a href="/downloads/cleanlanguage-instructions.md">',
               '. 4 a href="/downloads/cleanlanguage-instructions-11k.md"',
               '. 4 a href="/downloads/cleanlanguage-instructions.md"'),
        (1, ("the page links /downloads/cleanlanguage-instructions.md " + LINKED_TWICE,
             FILE_SIZE + "cleanlanguage-instructions.md says (at most 11,000 characters), not (", NO_FILES))),
    # 2 edits that no other rule refuses: a 2nd link to a hosted file, with the size that the page states for it,
    # and a link to a file that site/downloads/ does not hold.
    ("a 2nd link to the full instruction file, with its size, at the end of the content, the outline following",
        both(edit(PAGE, DOC_END, f'<p><a href="/downloads/cleanlanguage-instructions.md">x</a> {FULL_KB}</p>' + DOC_END),
             append(OUTLINE, '. 1 p\n. 2 a href="/downloads/cleanlanguage-instructions.md"\n. 3 "x"\n'
                             '. 2 " ({size.full})"\n')),
        (1, ("the page links /downloads/cleanlanguage-instructions.md " + LINKED_TWICE,))),
    ("a link to a file that site/downloads/ does not hold, at the end of the content, the outline following",
        both(edit(PAGE, DOC_END, '<p><a href="/downloads/qz.md">x</a></p>' + DOC_END),
             append(OUTLINE, '. 1 p\n. 2 a href="/downloads/qz.md"\n. 3 "x"\n')),
        (1, ("the link /downloads/qz.md " + NO_FILE,))),
    # row_kind_problems(): the link of a row goes where its words say; while the outline records no flat zip, the
    # 3 rows of FILE_ROWS offer the instruction file, no 2 rows have names that are equal without regard to letter
    # case, and site/downloads/ holds no zip but the skill, plugin and flat zips of a version. With a flat zip
    # recorded, that zip may stand there.
    ("Gemini's link set to the skill zip, the outline following",
        follow('<td>Gemini</td><td><a href="#instruction-file">', f'<td>Gemini</td><td><a href="{ZIP_URL}">',
               '. 6 a href="#instruction-file"', '. 6 a href="{zip_url}"'),
        (1, ("the row Gemini offers Instruction file" + ROW_LINK + ZIP_URL,))),
    ("Perplexity offering the skill zip, in words and address, the outline following",
        follow('<td>Perplexity</td><td><a href="#instruction-file">Instruction file</a>',
               f'<td>Perplexity</td><td><a href="{ZIP_URL}">Skill zip</a>',
               '. 6 "Perplexity"\n. 5 td\n. 6 a href="#instruction-file"\n. 7 "Instruction file"',
               '. 6 "Perplexity"\n. 5 td\n. 6 a href="{zip_url}"\n. 7 "Skill zip"'),
        (1, (FILE_ROWS + " Gemini, Microsoft 365 Copilot, not Gemini, Microsoft 365 Copilot, Perplexity (FILE_ROWS), "
             "while",))),
    ("a 2nd row named Gemini, before the first, offering the skill zip, the outline following",
        follow('<tr id="gemini">', f'<tr><td>Gemini</td><td><a href="{ZIP_URL}">Skill zip</a></td><td></td></tr>\n'
                                   '<tr id="gemini">', '. 4 tr id="gemini"\n',
               '. 4 tr\n. 5 td\n. 6 "Gemini"\n. 5 td\n. 6 a href="{zip_url}"\n. 7 "Skill zip"\n. 5 td\n'
               '. 4 tr id="gemini"\n'),
        (1, (ROW_ALIKE.format(2, "Gemini, Gemini"),))),
    # The form of the table, which holds whatever the outline says: the page holds 1 table, and each tr of it is the
    # head row, a group row or an assistant's row. A 2nd row for Gemini that offers the skill zip fails with its
    # name in a th, in a strong or in a span, with a no-break space or a space after it or in lower case, and as a
    # row of 2 cells, of 4 cells or of 3 th; so do a 2nd row for Microsoft 365 Copilot with 2 spaces together in
    # its name, a 2nd tr in the thead, a 2nd thead, a group row without colspan, a link in a th of the head row or
    # of a group row, and a name with an element after it: a div or a span, with the class sub or without, also
    # with a strong in that span or with text after it. A span with the class sub held the small line on plans of 2
    # rows until the owner took it off; with a note in it, such a span fails as each other element does.
    *[(f"a 2nd row for Gemini {what}, offering the skill zip, the outline following",
       row_before_gemini(f"<tr>{cells}</tr>", ". 4 tr\n" + lines), (1, (words,)))
      for what, cells, lines, words in (
          ("with its name in a th", "<th>Gemini</th>" + ZIP_CELL + "<td></td>",
           '. 5 th\n. 6 "Gemini"\n' + ZIP_CELL_LINES + ". 5 td\n", NO_FORM.format("th, td, td", '"Gemini Skill zip"')),
          ("with its name in a strong", "<td><strong>Gemini</strong></td>" + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 strong\n. 7 "Gemini"\n' + ZIP_CELL_LINES + ". 5 td\n",
           NO_FORM.format("td, td, td", '"Gemini Skill zip"')),
          ("with its name in a span", "<td><span>Gemini</span></td>" + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 span\n. 7 "Gemini"\n' + ZIP_CELL_LINES + ". 5 td\n",
           NO_FORM.format("td, td, td", '"Gemini Skill zip"')),
          ("with a no-break space after its name", "<td>Gemini&nbsp;</td>" + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 "Gemini\\u00a0"\n' + ZIP_CELL_LINES + ". 5 td\n",
           NO_FORM.format("td, td, td", '"Gemini\\u00a0 Skill zip"')),
          ("with a space after its name", "<td>Gemini </td>" + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 "Gemini "\n' + ZIP_CELL_LINES + ". 5 td\n", NO_FORM.format("td, td, td", '"Gemini Skill zip"')),
          ("with its name in lower case", "<td>gemini</td>" + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 "gemini"\n' + ZIP_CELL_LINES + ". 5 td\n", ROW_ALIKE.format(2, "gemini, Gemini")),
          ("of 2 cells", "<td>Gemini</td>" + ZIP_CELL, '. 5 td\n. 6 "Gemini"\n' + ZIP_CELL_LINES,
           NO_FORM.format("td, td", '"Gemini Skill zip"')),
          ("of 4 cells", "<td>Gemini</td>" + ZIP_CELL + "<td></td><td></td>",
           '. 5 td\n. 6 "Gemini"\n' + ZIP_CELL_LINES + ". 5 td\n. 5 td\n",
           NO_FORM.format("td, td, td, td", '"Gemini Skill zip"')),
          ("of 3 th", "<th>Gemini</th>" + ZIP_CELL.replace("td>", "th>") + "<th></th>",
           '. 5 th\n. 6 "Gemini"\n' + ZIP_CELL_LINES.replace("td\n", "th\n") + ". 5 th\n",
           NO_FORM.format("th, th, th", '"Gemini Skill zip"')),
          ("as a group row without colspan", "<th>Gemini</th>", '. 5 th\n. 6 "Gemini"\n',
           NO_FORM.format("th", '"Gemini"')),
          ("as a group row over 3 columns with a link", f'<th colspan="3">Gemini <a href="{ZIP_URL}">Skill zip</a></th>',
           '. 5 th colspan="3"\n. 6 "Gemini "\n. 6 a href="{zip_url}"\n. 7 "Skill zip"\n',
           NO_FORM.format("th", '"Gemini Skill zip"')),
          ("under another name, with the name Gemini in a div with the class sub after it",
           '<td>Qz<div class="sub">Gemini</div></td>' + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 "Qz"\n. 6 div class="sub"\n. 7 "Gemini"\n' + ZIP_CELL_LINES + ". 5 td\n",
           NO_FORM.format("td, td, td", '"Qz Gemini Skill zip"')),
          ("under another name, with the name Gemini in a span without the class sub after it",
           "<td>Qz<span>Gemini</span></td>" + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 "Qz"\n. 6 span\n. 7 "Gemini"\n' + ZIP_CELL_LINES + ". 5 td\n",
           NO_FORM.format("td, td, td", '"Qz Gemini Skill zip"')),
          ("under another name, with a note in a span with the class sub after it",
           '<td>Qz<span class="sub">Pro</span></td>' + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 "Qz"\n. 6 span class="sub"\n. 7 "Pro"\n' + ZIP_CELL_LINES + ". 5 td\n",
           NO_FORM.format("td, td, td", '"Qz Pro Skill zip"')),
          ("under another name, with the name Gemini in a strong in the span with the class sub",
           '<td>Qz<span class="sub"><strong>Gemini</strong></span></td>' + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 "Qz"\n. 6 span class="sub"\n. 7 strong\n. 8 "Gemini"\n' + ZIP_CELL_LINES + ". 5 td\n",
           NO_FORM.format("td, td, td", '"Qz Gemini Skill zip"')),
          ("under another name, with the name Gemini after the span with the class sub",
           '<td>Qz<span class="sub">x</span>Gemini</td>' + ZIP_CELL + "<td></td>",
           '. 5 td\n. 6 "Qz"\n. 6 span class="sub"\n. 7 "x"\n. 6 "Gemini"\n' + ZIP_CELL_LINES + ". 5 td\n",
           NO_FORM.format("td, td, td", '"Qz x Gemini Skill zip"')))],
    ("a 2nd row for Microsoft 365 Copilot with 2 spaces together in its name, offering the skill zip, the outline "
     "following",
        row_before_gemini("<tr><td>Microsoft  365 Copilot</td>" + ZIP_CELL + "<td></td></tr>",
                          '. 4 tr\n. 5 td\n. 6 "Microsoft 365 Copilot"\n' + ZIP_CELL_LINES + ". 5 td\n"),
        (1, (NO_FORM.format("td, td, td", '"Microsoft 365 Copilot Skill zip"'),))),
    ("a 2nd tr in the thead that offers Gemini the skill zip, the outline following",
        follow("</tr></thead>", f'</tr><tr><th>Gemini</th><th><a href="{ZIP_URL}">Skill zip</a></th><th></th></tr></thead>',
               ". 3 tbody\n", '. 4 tr\n. 5 th\n. 6 "Gemini"\n. 5 th\n. 6 a href="{zip_url}"\n. 7 "Skill zip"\n. 5 th\n'
               ". 3 tbody\n"),
        (1, (NO_FORM.format("th, th, th", '"Assistant Use How"'), NO_FORM.format("th, th, th", '"Gemini Skill zip"')))),
    ("a 2nd thead whose row names Gemini, the outline following",
        follow("</thead>", "</thead><thead><tr><th>Gemini</th><th>Skill zip</th><th></th></tr></thead>",
               ". 3 tbody\n", '. 3 thead\n. 4 tr\n. 5 th\n. 6 "Gemini"\n. 5 th\n. 6 "Skill zip"\n. 5 th\n. 3 tbody\n'),
        (1, (NO_FORM.format("th, th, th", '"Assistant Use How"'), NO_FORM.format("th, th, th", '"Gemini Skill zip"')))),
    ("a link to the skill zip in a th of the head row, the outline following",
        follow('<th scope="col">Use</th>', f'<th scope="col">Use <a href="{ZIP_URL}">Skill zip</a></th>',
               '. 6 "Use"\n', '. 6 "Use "\n. 6 a href="{zip_url}"\n. 7 "Skill zip"\n'),
        (1, (NO_FORM.format("th, th, th", '"Assistant Use Skill zip How"'),))),
    # The page holds 1 table: a 2nd table after the folds fails with 3 rows that name the rows of FILE_ROWS in a th,
    # each of which fails too, and with 1 row that has the form of an assistant's row and a name of its own.
    ("a 2nd table after the folds with 3 rows that offer Gemini, Microsoft 365 Copilot and Perplexity the skill zip, "
     "each name in a th, the outline following",
        both(edit(PAGE, DOC_END, "<table>" + "".join(f"<tr><th>{name}</th>{ZIP_CELL}<td></td></tr>"
                                                     for name in FILE_ROW_NAMES) + "</table>" + DOC_END),
             append(OUTLINE, ". 1 table\n" + "".join(
                 f'. 2 tr\n. 3 th\n. 4 "{name}"\n. 3 td\n. 4 a href="{{zip_url}}"\n. 5 "Skill zip"\n. 3 td\n'
                 for name in FILE_ROW_NAMES))),
        (1, (TABLE_COUNT.format(2),
             *(NO_FORM.format("th, td, td", f'"{name} Skill zip"') for name in FILE_ROW_NAMES)))),
    ("a 2nd table after the folds with 1 row of a new name, the outline following",
        both(edit(PAGE, DOC_END, f"<table><tr><td>Qz</td>{ZIP_CELL}<td></td></tr></table>" + DOC_END),
             append(OUTLINE, '. 1 table\n. 2 tr\n. 3 td\n. 4 "Qz"\n. 3 td\n. 4 a href="{zip_url}"\n. 5 "Skill zip"\n'
                             ". 3 td\n")),
        (1, (TABLE_COUNT.format(2),))),
    # 7 right edits of the table, each of which passes: a new assistant's row, alone and with a name that begins
    # like 1 of FILE_ROWS; a 3rd group with its row; a comment in the name of a row; another name for a row that is
    # none of FILE_ROWS and for a group; and another word in the head row.
    ("a new assistant's row, the outline following",
        row_before_gemini(f"<tr><td>Qz</td>{ZIP_CELL}<td></td></tr>", '. 4 tr\n. 5 td\n. 6 "Qz"\n' + ZIP_CELL_LINES
                          + ". 5 td\n"), (0, PASS_MESSAGE)),
    ("a new assistant's row whose name begins with Gemini, the outline following",
        row_before_gemini(f"<tr><td>Gemini in Chrome</td>{ZIP_CELL}<td></td></tr>",
                          '. 4 tr\n. 5 td\n. 6 "Gemini in Chrome"\n' + ZIP_CELL_LINES + ". 5 td\n"), (0, PASS_MESSAGE)),
    ("a 3rd group with its row, the outline following",
        both(edit(PAGE, "</tbody>\n</table>", '</tbody>\n<tbody><tr><th colspan="3" scope="rowgroup">Other tools</th>'
                                              f"</tr><tr><td>Qz</td>{ZIP_CELL}<td></td></tr></tbody>\n</table>"),
             edit(OUTLINE, '. 1 h2 id="always"\n', '. 3 tbody\n. 4 tr\n. 5 th colspan="3" scope="rowgroup"\n'
                           '. 6 "Other tools"\n. 4 tr\n. 5 td\n. 6 "Qz"\n' + ZIP_CELL_LINES + ". 5 td\n"
                           '. 1 h2 id="always"\n')), (0, PASS_MESSAGE)),
    ("an HTML comment in the name of the row Gemini", edit(PAGE, "<td>Gemini</td>", "<td>Gem<!-- a note -->ini</td>"),
        (0, PASS_MESSAGE)),
    ("the row Manus under another name, the outline following",
        follow("<td>Manus</td>", "<td>Manus AI</td>", '. 6 "Manus"\n', '. 6 "Manus AI"\n'), (0, PASS_MESSAGE)),
    ("the group Chat assistants under another name, the outline following",
        follow(">Chat assistants</th>", ">Chat tools</th>", '. 6 "Chat assistants"\n', '. 6 "Chat tools"\n'),
        (0, PASS_MESSAGE)),
    ("another word in the 3rd cell of the head row, the outline following",
        follow('<th scope="col">How</th>', '<th scope="col">Help</th>', '. 6 "How"\n', '. 6 "Help"\n'),
        (0, PASS_MESSAGE)),
    ("a row whose link has other words, the outline following",
        follow('<td>Claude Code</td><td><a href="#plugin">Plugin</a>', '<td>Claude Code</td><td><a href="#plugin">Add-on</a>',
               '. 7 "Plugin"', '. 7 "Add-on"'),
        (1, ("the row Claude Code offers Add-on, which is none of Skill zip, Skill, Instruction file, Plugin "
             + ROW_WORDS,))),
    ("a row with no link in its second cell, the outline following",
        follow('<td>Perplexity</td><td><a href="#instruction-file">Instruction file</a>',
               "<td>Perplexity</td><td>Instruction file",
               '. 6 "Perplexity"\n. 5 td\n. 6 a href="#instruction-file"\n. 7 "Instruction file"',
               '. 6 "Perplexity"\n. 5 td\n. 6 "Instruction file"'),
        (1, ("the row Perplexity holds 0 links in its second cell, not 1.", FILE_ROWS))),
    ("a flat zip under site/downloads", create("site/downloads/cleanlanguage-flat.zip", "x"),
        (1, ("site/downloads holds cleanlanguage-flat.zip; " + FURTHER_ZIP,))),
    ("the flat zip of a version under site/downloads, the outline recording none",
        create("site/downloads/cleanlanguage-flat-1.0.20.zip", "x"), 0),
    ("a flat zip of a version with 2 parts under site/downloads",
        create("site/downloads/cleanlanguage-flat-1.0.zip", "x"),
        (1, ("site/downloads holds cleanlanguage-flat-1.0.zip; " + FURTHER_ZIP,))),
    ("a flat zip of a version under site/downloads, its name with 2 capitals",
        create("site/downloads/Cleanlanguage-Flat-1.0.20.zip", "x"),
        (1, ("site/downloads holds Cleanlanguage-Flat-1.0.20.zip; " + FURTHER_ZIP,))),
    ("a flat zip under site/downloads that the outline records",
        both(create("site/downloads/cleanlanguage-flat.zip", "x"),
             edit(OUTLINE, "! flat-zip none\n", "! flat-zip cleanlanguage-flat.zip\n")), 0),
    ("another zip under site/downloads beside a flat zip that the outline records",
        both(create("site/downloads/cleanlanguage-other.zip", "x"),
             edit(OUTLINE, "! flat-zip none\n", "! flat-zip cleanlanguage-flat.zip\n")),
        (1, ("site/downloads holds cleanlanguage-other.zip; " + FURTHER_ZIP,))),
    ("site/downloads removed", lambda root: shutil.rmtree(root / "site/downloads"),
        (1, "site/downloads could not be listed, so the zips that it holds cannot be read")),
    # plugin_line_problems(): each of the 2 plugin lines is exactly its text, and they stand in their order.
    ("the texts of the 2 plugin lines exchanged, the outline following",
        both(exchange(PAGE, PLUGIN_ADD, PLUGIN_GET), exchange(OUTLINE, PLUGIN_ADD, PLUGIN_GET)),
        (1, ("code#plugin-add" + PLUGIN_LINE, "code#plugin-get" + PLUGIN_LINE))),
    ("the ids of the 2 plugin lines exchanged, the outline following",
        both(exchange(PAGE, "plugin-add", "plugin-get"), exchange(OUTLINE, "plugin-add", "plugin-get")),
        (1, ("code#plugin-add" + PLUGIN_LINE, "code#plugin-get" + PLUGIN_LINE, PLUGIN_ORDER))),
    ("a word added to the first plugin line, the outline following",
        follow(PLUGIN_ADD + "</code>", PLUGIN_ADD + " now</code>", f'"{PLUGIN_ADD}"', f'"{PLUGIN_ADD} now"'),
        (1, ("code#plugin-add" + PLUGIN_LINE,))),
    ("the first plugin line emptied, the outline following",
        follow(PLUGIN_ADD + "</code>", "</code>", f'. 5 "{PLUGIN_ADD}"\n', ""),
        (1, ("code#plugin-add" + PLUGIN_LINE,
             "the Copy button for plugin-add would copy ''; it must copy '', " + COPY_TEXT,
             COPY_BLOCK + "plugin-add" + NOT_SEEN, "the element with the id plugin-add" + COPY_NAMED + NOT_SEEN))),
    ("the first plugin line removed with its box, the outline following",
        follow(PLUGIN_BOX, "", PLUGIN_BOX_LINES, ""), (1, ("code#plugin-add" + PLUGIN_LINE,))),
    # copy_problems(): each Copy button names an id of its own, on 1 element, and would copy the text of the pre
    # that holds it.
    ("the 2nd Copy button naming plugin-add, the outline following",
        follow('data-copy="plugin-get"', 'data-copy="plugin-add"', 'data-copy="plugin-get"', 'data-copy="plugin-add"'),
        (1, ("2 Copy buttons name the id plugin-add; " + COPY_TWICE,
             f"the Copy button for plugin-add would copy {PLUGIN_ADD!r}; it must copy {PLUGIN_GET!r}, " + COPY_TEXT))),
    ("a Copy button naming an id that no element carries, the outline following",
        follow('data-copy="say-code"', 'data-copy="say-gone"', 'data-copy="say-code"', 'data-copy="say-gone"'),
        (1, (COPY_NO_ID.format("say-gone", 0), OTHER_SHAPE.format("say-code"), H3_BOX.format("In a code project")))),
    # The id that a Copy button names stands on exactly 1 element, and that 1 outside every element of INERT_ELEMENTS:
    # here 1 element carries plugin-add, in a noscript, and then 2 do, the page's own and a copy in a noscript.
    ("the first plugin line in a noscript",
        edit(PAGE, f'<code id="plugin-add">{PLUGIN_ADD}</code>',
             f'<noscript><code id="plugin-add">{PLUGIN_ADD}</code></noscript>'),
        (1, ("the page holds a noscript, " + PAGE_TAG, OUTLINED, COPY_NO_ID.format("plugin-add", 1),
             "<noscript" + HIDES,
             COPY_BLOCK + "plugin-add" + NOT_SEEN, "the element with the id plugin-add" + COPY_NAMED + NOT_SEEN))),
    ("a copy of the first plugin line in a noscript at the end of the content",
        edit(PAGE, DOC_END, f'<noscript><code id="plugin-add">{PLUGIN_ADD}</code></noscript>' + DOC_END),
        (1, ("the page holds a noscript, " + PAGE_TAG, "expects no node after its line",
             'the id "plugin-add" appears 2 times.',
             "code#plugin-add" + PLUGIN_LINE, COPY_NO_ID.format("plugin-add", 2),
             "<noscript" + HIDES, "the element with the id plugin-add" + COPY_NAMED + NOT_SEEN))),
    # A Copy button after its pre stands in no pre, and there the list of what may hide refuses it.
    ("a Copy button after its pre, the outline following",
        both(change_line('data-copy="say-code"', lambda line: re.sub(r"(<button .*</button>)</pre>", r"</pre>\1", line)),
             edit(OUTLINE, '. 4 button class="copy" type="button" data-copy="say-code"',
                  '. 3 button class="copy" type="button" data-copy="say-code"'),
             edit(OUTLINE, 'AGENTS.md" hidden\n. 5 "Copy"', 'AGENTS.md" hidden\n. 4 "Copy"')),
        (1, ("the Copy button for say-code stands in no pre.", 'data-copy="say-code" aria-label="Copy the block for '
             'CLAUDE.md or AGENTS.md" hidden' + HIDES, OTHER_SHAPE.format("say-code"),
             H3_BOX.format("In a code project")))),
    # block_problems(): the chat block holds 1,500 characters at most, and the code block differs from it only on
    # line 3, which ends with the plugin sentence. A line 3 that is the same in both and does not end with that
    # sentence has a message of its own.
    ("the chat block at 1,500 characters, the outline following",
        follow(CHAT_LINE_END, CHAT_LINE_END + "x", CHAT_LINE_END, CHAT_LINE_END + "x"), 0),
    ("the chat block at 1,501 characters, the outline following",
        follow(CHAT_LINE_END, CHAT_LINE_END + "xx", CHAT_LINE_END, CHAT_LINE_END + "xx"), (1, (BLOCK_SIZE,))),
    ("a rule deleted from the code block only, the outline following",
        both(edit_last(PAGE, QUOTED_RULE + "\n", ""), edit_last(OUTLINE, f'. 5 "{QUOTED_RULE}"\n', "")),
        (1, (BLOCK_LINE.format(13),))),
    ("line 3 of the code block without the plugin sentence, the outline following",
        follow(PLUGIN_SENTENCE, "Use the CleanLanguage skill.", PLUGIN_SENTENCE, "Use the CleanLanguage skill."),
        (1, (BLOCK_LINE.format(3),))),
    ("line 3 of the code block made the same as line 3 of the chat block, the outline following",
        follow(PLUGIN_SENTENCE, "Use the `cleanlanguage` " + CHAT_LINE_END,
               PLUGIN_SENTENCE, "Use the `cleanlanguage` " + CHAT_LINE_END),
        (1, (BLOCK_SAME,))),
    ("the code block without its id, the outline following",
        follow('<code id="say-code" ', "<code ", '. 4 code id="say-code" ', ". 4 code "),
        (1, ("the page holds 0 elements with the id say-code, not 1.", H3_BOX.format("In a code project"),
             COPY_NO_ID.format("say-code", 0)))),
    # size_problems(): the button states the size of the hosted zip of a published release and no size with the
    # placeholder; each instruction file keeps to the limit that the page states beside its link, and the full
    # file has the size stated there. A file that gives no size fails.
    ("the button stating another size, the outline following",
        button_words(OTHER_SIZE, f'"Download the skill {OTHER_SIZE}"'), (1, (BUTTON_SIZE + "Download the skill " + OTHER_SIZE,))),
    ("the 8k instruction file at 8,000 characters", pad(MD_FILES[1], 8000), 0),
    ("the 8k instruction file at 8,001 characters", pad(MD_FILES[1], 8001),
        (1, (MD_FILES[1] + " holds 8,001" + OVER_LIMIT + "8,000.",))),
    ("the 11k instruction file at 11,001 characters", pad(MD_FILES[0], 11001),
        (1, (MD_FILES[0] + " holds 11,001" + OVER_LIMIT + "11,000.",))),
    ("the 8k instruction file that is not UTF-8", lambda root: (root / MD_FILES[1]).write_bytes(b"\xff"),
        (1, (MD_FILES[1] + " could not be read as UTF-8: ",))),
    ("a folder in place of the 11k instruction file", folder_at(MD_FILES[0]),
        (1, ("the link /downloads/cleanlanguage-instructions-11k.md " + NO_FILE,
             MD_FILES[0] + " is not a regular file" + NO_SIZE))),
    ("the full instruction file removed", remove("site/downloads/cleanlanguage-instructions.md"),
        (1, (OUTLINED, "the link /downloads/cleanlanguage-instructions.md " + NO_FILE,
             "site/downloads/cleanlanguage-instructions.md could not be read: "))),
    ("the limit beside the link to the 8k file stating 9,000 characters, the outline following",
        follow("(at most 8,000 characters)", "(at most 9,000 characters)",
               '" (at most 8,000 characters)"', '" (at most 9,000 characters)"'),
        (1, (FILE_SIZE + "cleanlanguage-instructions-8k.md says (at most 9,000 characters), not (at most 8,000 "
             "characters).",))),
    # The hosted zip is read only while the record holds a published checksum: there the gate fails closed on a
    # zip that is missing or is no regular file, and with the placeholder it passes without the zip.
    *([("the hosted zip removed", remove(HOSTED_ZIP),
        (1, (OUTLINED, HOSTED + f" {SITE_VERSION}, {HOSTED_ZIP}, could not be read: "))),
       ("a folder in place of the hosted zip", folder_at(HOSTED_ZIP),
        (1, (OUTLINED, HOSTED + f" {SITE_VERSION}, {HOSTED_ZIP}, is not a regular file; "))),
       # The page as the builder writes it where the zip gives no size: the outline passes, and the rule alone refuses.
       ("the hosted zip removed, the button stating no size",
        both(remove(HOSTED_ZIP), button_words("(zip)", '"Download the skill ({size.zip})"')),
        (1, (HOSTED + f" {SITE_VERSION}, {HOSTED_ZIP}, could not be read: ",)))]
      if HOSTED_ZIP in FILES and PUBLISHED else []),
    *([("the hosted zip removed, the record holding the placeholder", remove(HOSTED_ZIP), 0)]
      if HOSTED_ZIP in FILES and not PUBLISHED else []),
    # hash_fold_problems(): with a published checksum the 2 hash commands name the zip of the record and the
    # checksum link is that zip's; with the placeholder the page links no .sha256 file; in either state the page
    # shows no checksum value and no element with the class sum. The cases of each state run in that state, 1 of them
    # with the record set to the other state; the case above with the record so set, the page as built, runs in both.
    # The command for Windows names the zip 5 times, reads the first field of the line of the checksum file that ends
    # with a blank and the zip's name, and prints OK or FAILED: a command that names another zip in 1 of the 5 places,
    # takes field [1], drops the $ of the pattern, is the bare Get-FileHash line of the page before baseline 1.20.0,
    # or stands under that page's id check-win, fails by rule g alone where the outline follows.
    *([*((f"the Windows hash command {name}, the outline following",
          follow(WINDOWS_COMMAND.format(zip=SITE_ZIP), change(WINDOWS_COMMAND.format(zip=SITE_ZIP)),
                 f'"{WINDOWS_LINE}"', f'"{change(WINDOWS_LINE)}"'),
          (1, (HASH_COMMAND.format("check-windows") + WINDOWS_COMMAND.format(zip=SITE_ZIP) + "`.",)))
         for name, change in (
             ("hashing another zip", lambda text: text.replace("Get-FileHash ", "Get-FileHash x", 1)),
             ("reading the checksum file of another zip", lambda text: text.replace("-Path ", "-Path x", 1)),
             ("matching the line of another zip", lambda text: text.replace("-Pattern ' ", "-Pattern ' x", 1)),
             ("printing OK for another zip", lambda text: text.replace("{ '", "{ 'x", 1)),
             ("printing FAILED for another zip, after its else",
              lambda text: re.sub(r"else \{+ '", lambda found: found.group(0) + "x", text, count=1)),
             ("taking field [1] of the line, the empty text between its 2 blanks",
              lambda text: text.replace("[0]", "[1]", 1)),
             ("without the $ that ends its pattern at the zip's name", lambda text: text.replace("$'", "'", 1)))),
       ("the bare Get-FileHash line of the page before baseline 1.20.0 as the Windows hash command, the outline "
        "following",
        follow(WINDOWS_COMMAND.format(zip=SITE_ZIP), f"Get-FileHash {SITE_ZIP} -Algorithm SHA256",
               f'"{WINDOWS_LINE}"', '"Get-FileHash {zip_name} -Algorithm SHA256"'),
        (1, (HASH_COMMAND.format("check-windows") + WINDOWS_COMMAND.format(zip=SITE_ZIP) + "`.",))),
       ("the Windows hash command under the id check-win of the page before baseline 1.20.0, the outline following",
        both(edit(PAGE, '"check-windows"', '"check-win"', every=True), edit(OUTLINE, '"check-windows"', '"check-win"', every=True)),
        (1, (HASH_COMMAND.format("check-windows") + WINDOWS_COMMAND.format(zip=SITE_ZIP) + "`.",))),
       ("the shasum command without -c, the outline following",
        follow("shasum -a 256 -c cleanlanguage", "shasum -a 256 cleanlanguage",
               '"shasum -a 256 -c {zip_name}.sha256"', '"shasum -a 256 {zip_name}.sha256"'),
        (1, (HASH_COMMAND.format("check") + f"shasum -a 256 -c cleanlanguage-{SITE_VERSION}.zip.sha256`.",))),
       ("the link to the checksum file of another version, the outline following",
        follow(f'<a href="{ZIP_URL}.sha256"', f'<a href="{OTHER_URL}.sha256"',
               'a href="{sum_url}"', f'a href="{OTHER_URL}.sha256"'),
        (1, (f"the page links {OTHER_URL}.sha256, " + OTHER_SUM,))),
       ("the record set to the placeholder, the page and the outline keeping the published fold",
        both(set_release(SITE_VERSION, "0" * 64), one_state_outline,
             button_words("(zip)", '"Download the skill ({size.zip})"')),
        (1, (SUM_LINK + f" ({ZIP_URL}.sha256) while site-src/release.json holds the placeholder.",
             Whole("site/install/index.html: " + PLACEHOLDER_PRE.format("check")),
             Whole("site/install/index.html: " + PLACEHOLDER_PRE.format("check-windows")))))]
      if PUBLISHED else
      [("a link to a checksum file in the placeholder paragraph, the outline following",
        follow('<p id="check">The checksum file', f'<p id="check"><a href="{ZIP_URL}.sha256">The</a> checksum file',
               'z 3 "The checksum file', 'z 3 a href="{sum_url}"\nz 4 "The"\nz 3 " checksum file'),
        (1, (SUM_LINK + f" ({ZIP_URL}.sha256) while site-src/release.json holds the placeholder.",))),
       # The command for Windows stands on the page only with a published checksum: its block after the placeholder
       # paragraph fails by rule g alone where the outline follows.
       ("the block of the Windows hash command after the placeholder paragraph, the outline following",
        both(edit(PAGE, "site update adds it.</p>", 'site update adds it.</p><pre id="check-windows" class="hascopy">x</pre>'),
             append(OUTLINE, 'z 2 pre id="check-windows" class="hascopy"\nz 3 "x"\n')),
        (1, (Whole("site/install/index.html: " + PLACEHOLDER_PRE.format("check-windows")),))),
       ("the record set to a published checksum, the page and the outline keeping the placeholder fold",
        both(set_release(SITE_VERSION, SUM_CHECKSUM), one_state_outline),
        (1, (HOSTED, HASH_COMMAND.format("check"), HASH_COMMAND.format("check-windows"))))]),
    ("a paragraph with the class sum at the end of the content, the outline following",
        both(edit(PAGE, DOC_END, '<p class="sum">x</p>' + DOC_END), append(OUTLINE, '. 1 p class="sum"\n. 2 "x"\n')),
        (1, (Whole(SUM_CLASS),))),
    ("a 64 digit value at the end of the content, the outline following",
        both(edit(PAGE, DOC_END, f"<p>{SUM_CHECKSUM}</p>" + DOC_END), append(OUTLINE, f'. 1 p\n. 2 "{SUM_CHECKSUM}"\n')),
        (1, (Whole(SUM_VALUE),))),
    # fold_problems(): the page holds 2 folds, each closed, with its summary first, and no fold or summary carries
    # an id. The page attribute pin refuses open and an id on a details too, whatever the outline says, and
    # id_problems() names the instruction-file id where the edit takes it from the first p directly in the first
    # details, or puts a p before that one.
    ("open on the first fold, the outline following",
        follow("<details><summary>", "<details open><summary>", ". 1 details\n", ". 1 details open\n"),
        (1, ("a details carries the attribute 'open', " + NONE_GIVEN, FOLDS))),
    ("the instruction-file id moved to its details, the outline following",
        both(follow("<details><summary>", '<details id="instruction-file"><summary>',
                    ". 1 details\n", '. 1 details id="instruction-file"\n'),
             follow('<p id="instruction-file">', "<p>", '. 2 p id="instruction-file"\n', ". 2 p\n")),
        (1, ("a details carries the attribute 'id', " + NONE_GIVEN,
             "a details carries the id instruction-file; " + FOLD_ID, FILE_PLACE))),
    ("a 3rd fold at the end of the content, the outline following",
        both(edit(PAGE, DOC_END, "<details><summary>More</summary><p>x</p></details>" + DOC_END),
             append(OUTLINE, '. 1 details\n. 2 summary\n. 3 "More"\n. 2 p\n. 3 "x"\n')),
        (1, ("the page holds 3 details, 3 of them closed with 1 summary, first in it; " + FOLDS,))),
    ("a paragraph before the summary of the first fold, the outline following",
        follow("<details><summary>", "<details><p>Note.</p><summary>",
               ". 1 details\n", '. 1 details\n. 2 p\n. 3 "Note."\n'),
        (1, ("the page holds 2 details, 1 of them closed with 1 summary, first in it; " + FOLDS, FILE_PLACE))),
    # Each fold stands in the div.doc that check 1 pins: a details first in header.mast, which the outline does not
    # read, fails as a 3rd fold, as a fold outside that div.doc and as the first details of the page, whose first p
    # does not carry the instruction-file id; rule j names its summary too, as a part outside that div.doc.
    ("a details first in header.mast",
        edit(PAGE, MAST, MAST + "<details><summary>More</summary><p>x</p></details>"),
        (1, ("the page holds 3 details, 3 of them closed with 1 summary, first in it; " + FOLDS, FOLD_OUTSIDE,
             FILE_PLACE, "a summary" + PART_OUTSIDE))),
    # id_problems(): each id that the outline records as kept stands, none that it records as retired is back,
    # each in-page link names an id, the copilot id is on the row of Microsoft 365 Copilot, and the
    # instruction-file id is on the first p directly in the first details.
    ("the claude id removed, the outline following",
        follow('<tr id="claude">', "<tr>", '. 4 tr id="claude"\n', ". 4 tr\n"),
        (1, ("the id claude " + KEPT,))),
    ("the retired id test on the lead paragraph, the outline following",
        follow(LEAD, '<p class="meta" id="test">', '. 1 p class="meta"\n', '. 1 p class="meta" id="test"\n'),
        (1, (RETIRED,))),
    *[(f"the retired id {gid} on the lead paragraph, the outline following",
       follow(LEAD, f'<p class="meta" id="{gid}">', '. 1 p class="meta"\n', f'. 1 p class="meta" id="{gid}"\n'),
       (1, (f"the retired id {gid} is back",)))
      for gid in ("check-linux", "check-mac", "plugin-install", "published-checksum")],
    ("the copilot id moved to the row of Microsoft Copilot Studio, the outline following",
        both(follow('<tr id="copilot">', "<tr>", '. 4 tr id="copilot"\n', ". 4 tr\n"),
             follow("<tr><td>Microsoft Copilot Studio</td>", '<tr id="copilot"><td>Microsoft Copilot Studio</td>',
                    '. 4 tr\n. 5 td\n. 6 "Microsoft Copilot Studio"', '. 4 tr id="copilot"\n. 5 td\n. 6 "Microsoft Copilot Studio"')),
        (1, (COPILOT,))),
    ("an in-page link to an id that no element carries, at the end of the content, the outline following",
        both(edit(PAGE, DOC_END, '<p><a href="#instruction-files">x</a></p>' + DOC_END),
             append(OUTLINE, '. 1 p\n. 2 a href="#instruction-files"\n. 3 "x"\n')),
        (1, ("the link #instruction-files" + NO_ID,))),
    ("the chat id removed, the outline following",
        follow('<th id="chat" colspan="3"', '<th colspan="3"', '. 5 th id="chat" colspan="3"', '. 5 th colspan="3"'),
        (1, ("the id chat " + KEPT,))),
    ("the instruction-file id moved to the first link of the first fold, the outline following",
        both(follow('<p id="instruction-file">', "<p>", '. 2 p id="instruction-file"\n', ". 2 p\n"),
             follow('<ul id="other-ai"><li>', '<ul id="other-ai"><li id="instruction-file">',
                    '. 2 ul id="other-ai"\n. 3 li\n', '. 2 ul id="other-ai"\n. 3 li id="instruction-file"\n')),
        (1, (FILE_PLACE,))),
    # shown_problems(): in div.doc no element hides but those of MAY_HIDE, each with its attributes, its place and
    # its text; the h1, the table, the download button and each summary read as shown and hold visible text, and so
    # do each pre with a Copy button and the element that the button names, in a closed fold too; each of those
    # parts stands in div.doc; none of those texts holds a character that may show nothing or reorder letters; each
    # Copy button carries hidden; the address of the download button is exactly that of the skill zip of the
    # release record; and 1 fold holds, for each of the 3 instruction files, a link whose address is exactly
    # "/downloads/" and its name.
    ("the class vh on the download button, the outline following",
        follow('<a id="get" class="btn inline"', '<a id="get" class="btn inline vh"',
               '. 3 a id="get" class="btn inline"', '. 3 a id="get" class="btn inline vh"'),
        (1, ('<a id="get" class="btn inline vh" href=', HIDES + HIDES_END + NO_ENTRY.format("a"),
             GET_BUTTON + NOT_SEEN))),
    ("the class vh on div.tablewrap, the outline following",
        follow('<div id="pick" class="tablewrap">', '<div id="pick" class="tablewrap vh">',
               '. 1 div id="pick" class="tablewrap"\n', '. 1 div id="pick" class="tablewrap vh"\n'),
        (1, ('<div id="pick" class="tablewrap vh"' + HIDES + HIDES_END + NO_ENTRY.format("div"),
             "a table" + NOT_SEEN))),
    # 5 pages that hide a part beside text that shows. The list of what may hide refuses each: alone for the h1,
    # the summary and the paragraph; the table page fails also as a table that shows no text, and the row page also
    # as a row whose link has no words (row_kind_problems()).
    ("the class vh on the table beside a paragraph in div.tablewrap, the outline following",
        both(follow('<div id="pick" class="tablewrap"><table class="where">',
                    '<div id="pick" class="tablewrap"><p>Note.</p><table class="where vh">',
                    '. 2 table class="where"\n', '. 2 p\n. 3 "Note."\n. 2 table class="where vh"\n')),
        (1, ('<table class="where vh"' + HIDES + HIDES_END + NO_ENTRY.format("table"),
             '<caption class="vh"' + HIDES + HIDES_END + DIFFERS.format("caption", "the element around it"),
             "a table" + NOT_SEEN))),
    ("the words of the h1 in a span with the class vh beside a full stop, the outline following",
        follow(HERO, '<h1><span class="vh">Install CleanLanguage</span>.</h1>', '. 2 "Install CleanLanguage"\n',
               '. 2 span class="vh"\n. 3 "Install CleanLanguage"\n. 2 "."\n'),
        (1, (Whole('site/install/index.html: <span class="vh"' + HIDES + ", each with exactly its attributes, its "
                   "place and its text." + DIFFERS.format("span", "the element around it")),))),
    ("the words of a summary in a span with the class vh beside a full stop, the outline following",
        follow("<summary>If you want to validate the hash of your download</summary>",
               '<summary><span class="vh">If you want to validate the hash of your download</span>.</summary>',
               '. 3 "If you want to validate the hash of your download"\n',
               '. 3 span class="vh"\n. 4 "If you want to validate the hash of your download"\n. 3 "."\n'),
        (1, ('<span class="vh"' + HIDES + HIDES_END + DIFFERS.format("span", "the element around it"),))),
    ("the words of the links of a row in spans with the class vh, the outline following",
        both(follow('<a href="#plugin">Plugin</a>', '<a href="#plugin"><span class="vh">Plugin</span></a>',
                    '. 7 "Plugin"\n', '. 7 span class="vh"\n. 8 "Plugin"\n'),
             follow('rel="noopener noreferrer">Claude Code help<', 'rel="noopener noreferrer"><span class="vh">Claude '
                    'Code help</span><', '. 7 "Claude Code help"\n', '. 7 span class="vh"\n. 8 "Claude Code help"\n')),
        (1, ("the row Claude Code offers , which is none of",
             '<span class="vh"' + HIDES + HIDES_END + DIFFERS.format("span", "the element around it"),
             '<span class="vh"' + HIDES + HIDES_END + DIFFERS.format("span", "its text")))),
    ("the class vh on the paragraph with the instruction-file id, the outline following",
        follow(FOLD_PARAGRAPH, '<p id="instruction-file" class="vh">', '. 2 p id="instruction-file"\n',
               '. 2 p id="instruction-file" class="vh"\n'),
        (1, ('<p id="instruction-file" class="vh"' + HIDES + HIDES_END + NO_ENTRY.format("p"),))),
    # The span that may hide stands last in a link with target="_blank": before the words of its link it fails.
    ("the new tab span of the download button before its words, the outline following",
        both(change_line('<a id="get"', lambda line: re.sub(r">(Download the skill \([^()<]*\))(<span.*</span>)</a>",
                                                            r">\2\1</a>", line)),
             edit(OUTLINE, '. 4 "Download the skill ({size.zip})"\n. 4 span class="vh"\n. 5 " (opens in a new tab)"\n',
                  '. 4 span class="vh"\n. 5 " (opens in a new tab)"\n. 4 "Download the skill ({size.zip})"\n')),
        (1, ('<span class="vh"' + HIDES, DIFFERS.format("span", "its place")))),
    # Each entry of MAY_HIDE holds elements of the committed page: a copy of the gate without it refuses that page.
    *[(f"the gate without the {tag} of MAY_HIDE", edit(f"tools/{GATE.name}", entry, ""), (1, (start, HIDES)))
      for tag, start, entry in (
          ("span", '<span class="vh"',
           '    ("span", {"class": "vh"}, ("a", "target", "_blank"), True, " (opens in a new tab)"),\n'),
          ("caption", '<caption class="vh"',
           '    ("caption", {"class": "vh"}, ("table", "class", "where"), False, "What each assistant uses, and its '
           'help page"),\n'),
          ("button", '<button class="copy" type="button" data-copy=',
           '    ("button", {"class": "copy", "type": "button", "data-copy": None, "aria-label": None, "hidden": ""},\n'
           '     ("pre", None, None), False, "Copy"),\n'))],
    # may_hide(): 1 page for each thing that it compares with an entry of MAY_HIDE, each of which differs from the
    # committed page in that thing alone, on the span of the help link of the row Claude, on the Copy button of the
    # first plugin line or on the link of the row Claude Code: the tag; a further attribute; a missing attribute;
    # the value of an attribute; the tag of the element around it; the attribute of that element; and its text, with
    # other words and with an element in it, which the gate's hide_faults() reports as its text too. The case above,
    # of the span before the words of its link, is the page for its place. Each
    # names what the gate says differs: a tag that no entry has, or the first thing that differs from the entry of
    # its tag.
    ("the new tab span of a help link as a p, the outline following",
        follow(HELP_SPAN, 'Claude help<p class="vh"> (opens in a new tab)</p>', HELP_LINES,
               '. 7 "Claude help"\n. 7 p class="vh"\n. 8 " (opens in a new tab)"\n'),
        (1, ('<p class="vh"' + HIDES, NO_ENTRY.format("p")))),
    ("the new tab span of a help link with a further attribute, the outline following",
        follow(HELP_SPAN, 'Claude help<span class="vh" aria-hidden="false"> (opens in a new tab)</span>', HELP_LINES,
               '. 7 "Claude help"\n. 7 span class="vh" aria-hidden="false"\n. 8 " (opens in a new tab)"\n'),
        (1, ('<span class="vh" aria-hidden="false"' + HIDES, DIFFERS.format("span", "its attributes")))),
    ("a Copy button without type, the outline following",
        follow(COPY_ADD, COPY_ADD.replace(' type="button"', ""), COPY_ADD_LINE, COPY_ADD_LINE.replace(' type="button"', "")),
        (1, ('<button class="copy" data-copy="plugin-add" aria-label="Copy the first line" hidden' + HIDES,
             DIFFERS.format("button", "its attributes")))),
    ("a Copy button with the type submit, the outline following",
        follow(COPY_ADD, COPY_ADD.replace('type="button"', 'type="submit"'),
               COPY_ADD_LINE, COPY_ADD_LINE.replace('type="button"', 'type="submit"')),
        (1, ('<button class="copy" type="submit" data-copy="plugin-add" aria-label="Copy the first line" hidden'
             + HIDES, DIFFERS.format("button", "its attributes")))),
    ("a Copy button in a span in its pre, the outline following",
        follow(COPY_ADD + ">Copy</button>", "<span>" + COPY_ADD + ">Copy</button></span>",
               COPY_ADD_LINE + '. 5 "Copy"\n', ". 4 span\n. 5" + COPY_ADD_LINE[3:] + '. 6 "Copy"\n'),
        (1, (COPY_ADD + HIDES, DIFFERS.format("button", "the element around it")))),
    ("the new tab span in a link without target, the outline following",
        follow('<a href="#plugin">Plugin</a>', '<a href="#plugin">Plugin<span class="vh"> (opens in a new tab)</span></a>',
               '. 7 "Plugin"\n', '. 7 "Plugin"\n. 7 span class="vh"\n. 8 " (opens in a new tab)"\n'),
        (1, ('<span class="vh"' + HIDES, DIFFERS.format("span", "the element around it")))),
    ("the words of a help link moved into its new tab span, the outline following",
        follow(HELP_SPAN, '<span class="vh">Claude help (opens in a new tab)</span>', HELP_LINES,
               '. 7 span class="vh"\n. 8 "Claude help (opens in a new tab)"\n'),
        (1, ('<span class="vh"' + HIDES, DIFFERS.format("span", "its text")))),
    ("an empty span in the new tab span of a help link, the outline following",
        follow(HELP_SPAN, 'Claude help<span class="vh"> (opens in a new tab)<span></span></span>', HELP_LINES,
               HELP_LINES + ". 8 span\n"),
        (1, ('<span class="vh"' + HIDES, DIFFERS.format("span", "its text")))),
    # Texts with no element between them read as 1 text: a comment in the words of the span gives the parser 2 texts
    # and a reader 1, so that page passes; with a base start tag in the comment it fails by check 9, which matches
    # that tag in the raw text of the page, and with an empty span between those 2 texts it fails.
    ("an HTML comment in the new tab span of a help link",
        edit(PAGE, HELP_SPAN, 'Claude help<span class="vh"> (opens in a<!-- a note --> new tab)</span>'),
        (0, PASS_MESSAGE)),
    ("an HTML comment that holds a base start tag in the new tab span of a help link",
        edit(PAGE, HELP_SPAN, 'Claude help<span class="vh"> (opens in a<!-- <base target="x"> --> new tab)</span>'),
        (1, (HEAD_PINNED,))),
    ("an empty span between the words of the new tab span of a help link, the outline following",
        follow(HELP_SPAN, 'Claude help<span class="vh"> (opens in a<span></span> new tab)</span>', HELP_LINES,
               '. 7 "Claude help"\n. 7 span class="vh"\n. 8 " (opens in a"\n. 8 span\n. 8 " new tab)"\n'),
        (1, ('<span class="vh"' + HIDES, DIFFERS.format("span", "its text")))),
    # The gate names the first thing that differs, in the order of its hide_faults(): the attributes before the
    # element around, on a span that differs in both, and the text before the place, on a span that differs in both.
    ("the new tab span with a further attribute in a link without target, the outline following",
        follow('<a href="#plugin">Plugin</a>',
               '<a href="#plugin">Plugin<span class="vh" aria-hidden="false"> (opens in a new tab)</span></a>',
               '. 7 "Plugin"\n',
               '. 7 "Plugin"\n. 7 span class="vh" aria-hidden="false"\n. 8 " (opens in a new tab)"\n'),
        (1, ('<span class="vh" aria-hidden="false"' + HIDES, DIFFERS.format("span", "its attributes")))),
    ("the new tab span of a help link with other words, before the words of its link, the outline following",
        follow(HELP_SPAN, '<span class="vh"> (new tab)</span>Claude help', HELP_LINES,
               '. 7 span class="vh"\n. 8 " (new tab)"\n. 7 "Claude help"\n'),
        (1, ('<span class="vh"' + HIDES, DIFFERS.format("span", "its text")))),
    # Rule j reads div.doc itself for hiding: with the class vh on it the gate names that div, and each part that
    # then shows no text.
    ("the class vh on div.doc, the outline following",
        follow('<div class="doc">', '<div class="doc vh">', '. 0 div class="doc"\n', '. 0 div class="doc vh"\n'),
        (1, ('<div class="doc vh"' + HIDES, NOT_SEEN, NO_FILES))),
    # Each part whose text rule j reads stands in the div.doc that check 1 pins, where the rule holds what hides.
    # Moved to the start of header.mast, which the outline does not read, with words in a span with the class vh,
    # the h1, the table, the download button and the pre of the first plugin line each fail, the pre with the
    # element that its Copy button names; so does a summary written there, for which the outline has no line. The
    # 2nd run of the 10 rules, on that div.doc alone, names too what the table, the button and the plugin line
    # leave missing there.
    ("the h1 moved into header.mast with its words in a span with the class vh beside a full stop, the outline "
     "following",
        into_mast("<h1>", "</h1>", ". 1 h1\n", '. 1 div class="rail"\n',
                  lambda part: part.replace("Install CleanLanguage", '<span class="vh">Install CleanLanguage</span>.')),
        (1, ("the h1" + PART_OUTSIDE,))),
    ("the table moved into header.mast with the name of a row in a span with the class vh, the outline following",
        into_mast('<table class="where">', "</table>", '. 2 table class="where"\n', '. 1 h2 id="always"\n',
                  lambda part: part.replace("<td>Manus</td>", '<td><span class="vh">Manus</span>.</td>')),
        (1, ("a table" + PART_OUTSIDE,
             NO_FORM.format("td, td, td", '"Manus . Skill zip (opens in a new tab) Manus help (opens in a new tab)"'),
             DOC_ALONE + TABLE_COUNT.format(0), DOC_ALONE + FILE_ROWS + " none, not ",
             *(DOC_ALONE + f"the id {gid} " + KEPT
               for gid in ("chat", "chatgpt", "claude", "copilot", "gemini", "other-ways", "technical")),
             DOC_ALONE + COPILOT))),
    ("the download button moved into header.mast with other words in its span with the class vh, the outline "
     "following",
        into_mast('<a id="get"', "</a>", '. 3 a id="get"', '. 1 h2 id="where"\n',
                  lambda part: part.replace(" (opens in a new tab)", " (opens in this tab)")),
        (1, (GET_BUTTON + PART_OUTSIDE, DOC_ALONE + "the page holds 0 " + NO_BUTTON))),
    ("the pre of the first plugin line moved into header.mast with 1 word in a span with the class vh, the outline "
     "following",
        into_mast('<pre class="oneline">', "</pre>", PLUGIN_BOX_LINES, GET_BOX_LINES,
                  lambda part: part.replace("jposluns/plugins", '<span class="vh">jposluns/plugins</span>')),
        (1, (COPY_BLOCK + "plugin-add" + PART_OUTSIDE,
             "the element with the id plugin-add" + COPY_NAMED + PART_OUTSIDE,
             DOC_ALONE + "code#plugin-add" + PLUGIN_LINE))),
    ("a summary first in header.mast with its words in a span with the class vh beside a full stop",
        edit(PAGE, MAST, MAST + '<summary><span class="vh">More</span>.</summary>'),
        (1, ("a summary" + PART_OUTSIDE,))),
    # A table and a summary are read without the text that a closed fold hides: a table in the first fold, which
    # rule b refuses too, as a 2nd table and for its tr, and a 2nd summary in it, which rule h refuses too, each show
    # no text.
    ("a table in the first fold, the outline following",
        follow(FOLD_PARAGRAPH, '<table class="where"><tbody><tr><th>x</th></tr></tbody></table>' + FOLD_PARAGRAPH,
               '. 2 p id="instruction-file"\n',
               '. 2 table class="where"\n. 3 tbody\n. 4 tr\n. 5 th\n. 6 "x"\n. 2 p id="instruction-file"\n'),
        (1, ("a table" + NOT_SEEN, TABLE_COUNT.format(2), NO_FORM.format("th", '"x"')))),
    ("a 2nd summary in the first fold, the outline following",
        follow("</summary>\n" + FOLD_PARAGRAPH, "</summary><summary>More</summary>\n" + FOLD_PARAGRAPH,
               '. 2 p id="instruction-file"\n', '. 2 summary\n. 3 "More"\n. 2 p id="instruction-file"\n'),
        (1, ("the page holds 2 details, 1 of them closed with 1 summary, first in it; " + FOLDS,
             "a summary" + NOT_SEEN))),
    # The element that a Copy button names is read with that text: the 2nd plugin line, moved whole into the first
    # fold, passes.
    ("the 2nd plugin line moved into the first fold, the outline following",
        both(edit(PAGE, GET_BOX, ""), edit(PAGE, FOLD_PARAGRAPH, GET_BOX + FOLD_PARAGRAPH),
             edit(OUTLINE, GET_BOX_LINES, ""),
             edit(OUTLINE, '. 2 p id="instruction-file"\n',
                  re.sub(r"(?m)^\. ([345])", lambda depth: f". {int(depth.group(1)) - 1}", GET_BOX_LINES)
                  + '. 2 p id="instruction-file"\n')),
        (0, PASS_MESSAGE)),
    # The instruction-file id stands in the first details: on the first p of the 2nd it fails.
    ("the instruction-file id moved to a first p of the 2nd fold, the outline following",
        both(follow(FOLD_PARAGRAPH, "<p>", '. 2 p id="instruction-file"\n', ". 2 p\n"),
             follow("<summary>If you want to validate the hash of your download</summary>",
                    "<summary>If you want to validate the hash of your download</summary>" + FOLD_PARAGRAPH + "x</p>",
                    '. 3 "If you want to validate the hash of your download"\n',
                    '. 3 "If you want to validate the hash of your download"\n. 2 p id="instruction-file"\n. 3 "x"\n')),
        (1, (FILE_PLACE,))),
    # The no-break space is the 1 character of UNSEEN that the read texts may hold: between the 2 words of the h1
    # it passes.
    ("a no-break space in the h1, the outline following",
        follow(HERO, "<h1>Install\u00a0CleanLanguage</h1>",
               '. 2 "Install CleanLanguage"', '. 2 "Install\\u00a0CleanLanguage"'),
        (0, PASS_MESSAGE)),
    # A Copy button that does not carry hidden, and a summary that holds no text: the gate names each alone.
    ("a Copy button without hidden, the outline following",
        follow('aria-label="Copy the first line" hidden>', 'aria-label="Copy the first line">',
               'aria-label="Copy the first line" hidden\n', 'aria-label="Copy the first line"\n'),
        (1, ("the Copy button for plugin-add" + NOT_HIDDEN,))),
    ("the summary of the hash fold emptied, the outline following",
        follow("<summary>If you want to validate the hash of your download</summary>", "<summary></summary>",
               '. 3 "If you want to validate the hash of your download"\n', ""),
        (1, ("a summary" + NOT_SEEN,))),
    # An h1 of 1 character that shows nothing: the gate names the h1 as showing no text, and the character.
    *[(f"an h1 that holds only {name}, the outline following",
       follow(HERO, f"<h1>{char}</h1>", '. 2 "Install CleanLanguage"', f'. 2 "\\u{ord(char):04x}"'),
       (1, ("the h1" + NOT_SEEN, f"the h1 holds the character U+{ord(char):04X}" + UNSEEN_CHAR)))
      for name, char in (("a zero-width space", "\u200b"), ("a right-to-left override", "\u202e"),
                         ("an interlinear annotation anchor", "\ufff9"), ("the control character U+0001", "\x01"))],
    # Each control character that str.isspace reads as whitespace and HTML does not fails between the 2 words of
    # the h1; TAB, LF, FF and CR, which HTML reads as whitespace, pass there, and the outline reads them as 1 space.
    # The gate reads the page with its line ends translated, so a carriage return in the file would reach it as a
    # line feed: the case writes it as the reference &#13;, for which html.unescape gives the carriage return.
    *[(f"the control character U+{ord(char):04X} between the 2 words of the h1, the outline following",
       follow(HERO, f"<h1>Install{char}CleanLanguage</h1>",
              '. 2 "Install CleanLanguage"', f'. 2 "Install\\u{ord(char):04x}CleanLanguage"'),
       (1, (f"the h1 holds the character U+{ord(char):04X}" + UNSEEN_CHAR,)))
      for char in "\x0b\x1c\x1d\x1e\x1f\x85"],
    ("a tab, a line feed, a form feed and a carriage return, as the reference &#13;, between the 2 words of the h1",
        edit(PAGE, HERO, "<h1>Install\t\n\f&#13;CleanLanguage</h1>"), (0, PASS_MESSAGE)),
    # Between the words of the h1 or inside 1 of them, the gate names the character alone.
    ("a zero-width space in the h1, the outline following",
        follow(HERO, "<h1>Install\u200b CleanLanguage</h1>",
               '. 2 "Install CleanLanguage"', '. 2 "Install\\u200b CleanLanguage"'),
        (1, ("the h1 holds the character U+200B" + UNSEEN_CHAR,))),
    ("a right-to-left override inside a word of the h1, the outline following",
        follow(HERO, "<h1>Install Clean\u202eLanguage</h1>",
               '. 2 "Install CleanLanguage"', '. 2 "Install Clean\\u202eLanguage"'),
        (1, ("the h1 holds the character U+202E" + UNSEEN_CHAR,))),
    # The rule does not judge where a character of UNSEEN shows, so it refuses 2 that hide nothing where they stand.
    # Rule b refuses the first too, in the name of a row, which is printable ASCII.
    ("a soft hyphen in the name of a row, the outline following",
        follow("<td>Manus</td>", "<td>Ma\u00adnus</td>", '. 6 "Manus"', '. 6 "Ma\\u00adnus"'),
        (1, ("a table holds the character U+00AD" + UNSEEN_CHAR,
             NO_FORM.format("td, td, td", '"Ma\\u00adnus Skill zip (opens in a new tab) Manus help (opens in a new '
                                          'tab)"')))),
    ("a check mark and U+FE0F in the summary of the hash fold, the outline following",
        follow("<summary>If you want to validate", "<summary>\u2714\ufe0f If you want to validate",
               '. 3 "If you want to validate', '. 3 "\\u2714\\ufe0f If you want to validate'),
        (1, ("a summary holds the character U+FE0F" + UNSEEN_CHAR,))),
    # A span with the class vh around the first plugin line, or around 1 word of the chat block: the list of what
    # may hide refuses each, and the first leaves its pre and the element that its Copy button names with no text
    # that shows.
    ("the first plugin line in a span with the class vh, the outline following",
        follow(f'<code id="plugin-add">{PLUGIN_ADD}</code>', f'<span class="vh"><code id="plugin-add">{PLUGIN_ADD}</code></span>',
               f'. 4 code id="plugin-add"\n. 5 "{PLUGIN_ADD}"', f'. 4 span class="vh"\n. 5 code id="plugin-add"\n. 6 "{PLUGIN_ADD}"'),
        (1, ('<span class="vh"' + HIDES, COPY_BLOCK + "plugin-add" + NOT_SEEN,
             "the element with the id plugin-add" + COPY_NAMED + NOT_SEEN))),
    ("1 word of the chat block in a span with the class vh, the outline following",
        follow('your instructions">## CleanLanguage: the', 'your instructions">## <span class="vh">CleanLanguage: </span>the',
               '. 5 "## CleanLanguage: the standard for all writing"',
               '. 5 "## "\n. 5 span class="vh"\n. 6 "CleanLanguage: "\n. 5 "the standard for all writing"'),
        (1, ('<span class="vh"' + HIDES,))),
    # A pre in a closed fold: there too, no word of it may hide.
    *([("the -c of the shasum command in a span with the class vh, the outline following",
        follow("</button>shasum -a 256 -c ", '</button>shasum -a 256 <span class="vh">-c</span> ',
               'p 3 "shasum -a 256 -c {zip_name}.sha256"',
               'p 3 "shasum -a 256 "\np 3 span class="vh"\np 4 "-c"\np 3 " {zip_name}.sha256"'),
        (1, ('<span class="vh"' + HIDES,)))] if PUBLISHED else []),
    # The address of the download button, which the gate names where it is not that of the skill zip; and the fold
    # of the 3 instruction files, which it names where no details holds a link to each, with the list where it hides.
    ("the download button leading to another site, the outline following",
        follow(f'class="btn inline" href="{ZIP_URL}"', 'class="btn inline" href="https://example.org/"',
               '. 3 a id="get" class="btn inline" href="{zip_url}"', '. 3 a id="get" class="btn inline" href="https://example.org/"'),
        (1, (GET_BUTTON + " leads to https://example.org/" + GET_ADDRESS,))),
    ("the download button with an address that only starts with that of the zip, the outline following",
        follow(f'class="btn inline" href="{ZIP_URL}"', f'class="btn inline" href="{ZIP_URL}/x"',
               '. 3 a id="get" class="btn inline" href="{zip_url}"', '. 3 a id="get" class="btn inline" href="{zip_url}/x"'),
        (1, (GET_BUTTON + f" leads to {ZIP_URL}/x" + GET_ADDRESS,))),
    ("the first fold without its 3 links, the outline following",
        both(*(follow(f'<a href="/downloads/cleanlanguage-instructions{size}.md">{words}</a> (', f"{words} (",
                      f'. 4 a href="/downloads/cleanlanguage-instructions{size}.md"\n. 5 "{words}"\n. 4 " (',
                      f'. 4 "{words} (')
               for size, words in (("", "Full"), ("-11k", "11k"), ("-8k", "8k")))),
        (1, (NO_FILES,))),
    ("the link to the 8k file moved into the hash fold, the outline following",
        both(follow(f"<li>{MD_8K}8k</a> (at most 8,000 characters)</li>", "",
                    f'. 3 li\n. 4 a href="/downloads/cleanlanguage-instructions-8k.md"\n. 5 "8k"\n'
                    '. 4 " (at most 8,000 characters)"\n', ""),
             follow("<summary>If you want to validate the hash of your download</summary>",
                    "<summary>If you want to validate the hash of your download</summary>"
                    f"<ul><li>{MD_8K}8k</a> (at most 8,000 characters)</li></ul>",
                    '. 3 "If you want to validate the hash of your download"\n',
                    '. 3 "If you want to validate the hash of your download"\n. 2 ul\n. 3 li\n'
                    '. 4 a href="/downloads/cleanlanguage-instructions-8k.md"\n. 5 "8k"\n'
                    '. 4 " (at most 8,000 characters)"\n')),
        (1, (NO_FILES,))),
    ("the list of the 3 instruction files with the class vh, the outline following",
        follow('<ul id="other-ai">', '<ul id="other-ai" class="vh">', '. 2 ul id="other-ai"\n', '. 2 ul id="other-ai" class="vh"\n'),
        (1, ('<ul id="other-ai" class="vh"' + HIDES, NO_FILES))),
    # The 10 rules run 2 times, on the whole page and on the div.doc that check 1 pins alone (the gate's doc_view()),
    # so what a rule asks to be on the page stands in that div.doc: a copy in header.mast or after main, which the
    # outline does not read, does not stand in for it. A problem that only the 2nd run gives starts with DOC_ALONE.
    # Pages that hide such a copy outside div.doc. The 1st run passes these: the 2 plugin lines in header.mast and
    # after main, the 2 hash commands, a page of the published state only, the chat id with the where and always
    # ids, for which no rule asks, and the plugin id. On the 2 blocks after main the 1st run of rule e names the 2
    # cards that they left. On
    # the other 2, a row that offers Gemini the instruction file and the copilot id on a row, the 1st run of rule b
    # names 2 rows of 1 name, and check 8 the tr, which stands in a span.
    ("the 2 plugin lines, without Copy buttons, in spans with the class vh in header.mast, the outline following",
        both(into_mast('<pre class="oneline"><code id="plugin-get">', "</pre>", GET_BOX_LINES, '. 2 li id="skill"\n',
                       hidden_copy()),
             into_mast('<pre class="oneline"><code id="plugin-add">', "</pre>\n", PLUGIN_BOX_LINES, '. 2 li id="skill"\n',
                       hidden_copy())),
        (1, (DOC_ALONE + "code#plugin-add" + PLUGIN_LINE, DOC_ALONE + "code#plugin-get" + PLUGIN_LINE))),
    ("the 2 plugin lines, without Copy buttons, in divs with the class vh after main, the outline following",
        both(into_mast('<pre class="oneline"><code id="plugin-get">', "</pre>", GET_BOX_LINES, '. 2 li id="skill"\n',
                       hidden_copy("div"), MAIN_END),
             into_mast('<pre class="oneline"><code id="plugin-add">', "</pre>\n", PLUGIN_BOX_LINES, '. 2 li id="skill"\n',
                       hidden_copy("div"), MAIN_END)),
        (1, (DOC_ALONE + "code#plugin-add" + PLUGIN_LINE, DOC_ALONE + "code#plugin-get" + PLUGIN_LINE))),
    ("the 2 blocks, without Copy buttons, in divs with the class vh after main, the outline following",
        both(into_mast('<pre class="asktext"><code id="say-code"', "</pre>",
                       '. 3 pre class="asktext"\n. 4 code id="say-code"', ". 1 details\n", hidden_copy("div"), MAIN_END),
             into_mast('<pre class="asktext"><code id="say-chat"', "</pre>",
                       '. 3 pre class="asktext"\n. 4 code id="say-chat"', ". 2 li\n", hidden_copy("div"), MAIN_END)),
        (1, (DOC_ALONE + "the page holds 0 elements with the id say-chat, not 1.",
             DOC_ALONE + "the page holds 0 elements with the id say-code, not 1.",
             OTHER_SHAPE.format("say-chat"), OTHER_SHAPE.format("say-code"),
             H3_BOX.format("In a chat assistant"), H3_BOX.format("In a code project")))),
    *([("the 2 hash commands, without Copy buttons, in spans with the class vh in header.mast, the outline following",
        both(into_mast('<pre id="check-windows" class="hascopy">', "</pre>\n",
                       'p 2 pre id="check-windows" class="hascopy"\n', "p 2 p\n", hidden_copy()),
             into_mast('<pre id="check" class="hascopy">', "</pre>\n", 'p 2 pre id="check" class="hascopy"\n',
                       "p 2 p\n", hidden_copy())),
        (1, (DOC_ALONE + HASH_COMMAND.format("check") + "shasum -a 256 -c ",
             DOC_ALONE + HASH_COMMAND.format("check-windows") + "if ((Get-FileHash ")))] if PUBLISHED else []),
    ("Gemini offering the skill zip and a row in a span with the class vh in header.mast offering Gemini the "
     "instruction file, the outline following",
        both(follow('<td>Gemini</td><td><a href="#instruction-file">Instruction file</a>',
                    f'<td>Gemini</td><td><a href="{ZIP_URL}">Skill zip</a>',
                    '. 6 "Gemini"\n. 5 td\n. 6 a href="#instruction-file"\n. 7 "Instruction file"',
                    '. 6 "Gemini"\n. 5 td\n. 6 a href="{zip_url}"\n. 7 "Skill zip"'),
             edit(PAGE, MAST, MAST + '<span class="vh"><tr><td>Gemini</td><td><a href="#instruction-file">Instruction '
                                     "file</a></td><td></td></tr></span>")),
        (1, ("<tr" + TABLE_PART.format("<span>", ROW_PARENTS), ROW_ALIKE.format(2, "Gemini, Gemini"),
             DOC_ALONE + FILE_ROWS + " Microsoft 365 Copilot, Perplexity, not Gemini, Microsoft 365 Copilot, "
             "Perplexity (FILE_ROWS), while"))),
    ("the copilot id on a row of Microsoft 365 Copilot in a span with the class vh in header.mast, the outline "
     "following",
        both(follow('<tr id="copilot">', "<tr>", '. 4 tr id="copilot"\n', ". 4 tr\n"),
             edit(PAGE, MAST, MAST + '<span class="vh"><tr id="copilot"><td>Microsoft 365 Copilot</td><td><a '
                                     'href="#plugin">Plugin</a></td><td></td></tr></span>')),
        (1, ('<tr id="copilot"' + TABLE_PART.format("<span>", ROW_PARENTS),
             ROW_ALIKE.format(2, "Microsoft 365 Copilot, Microsoft 365 Copilot"),
             DOC_ALONE + "the id copilot " + KEPT, DOC_ALONE + COPILOT))),
    ("the chat, where and always ids on empty paragraphs with the class vh in header.mast, the outline following",
        both(follow('<th id="chat" colspan="3"', '<th colspan="3"', '. 5 th id="chat" colspan="3"', '. 5 th colspan="3"'),
             follow(WHERE_START, "<h2>", '. 1 h2 id="where"\n', ". 1 h2\n"),
             follow('<h2 id="always">', "<h2>", '. 1 h2 id="always"\n', ". 1 h2\n"),
             edit(PAGE, MAST, MAST + '<p class="vh" id="chat"></p><p class="vh" id="where"></p><p class="vh" '
                                     'id="always"></p>')),
        (1, (DOC_ALONE + "the id chat " + KEPT,))),
    ("the plugin id on an empty paragraph with the class vh in header.mast, the outline following",
        both(follow('<li id="plugin">', "<li>", '. 2 li id="plugin"\n', ". 2 li\n"),
             edit(PAGE, MAST, MAST + '<p class="vh" id="plugin"></p>')),
        (1, (DOC_ALONE + "the link #plugin" + NO_ID,))),
    # 1 page for each rule, a to j, that of rule g in the published state only, whose part stands only outside
    # div.doc. Rule a asks for no link, so the 2nd run
    # adds nothing to it: a zip link of another version in the footer fails by the 1st run, on the whole page. Each
    # other page fails by the 2nd run, and 5 of them by the 1st too: the element that a Copy button names (rule d),
    # the block outside its card and the h3 of the card that it left (e), the download button (f), a fold (h) and the list of
    # the 3 instruction files (j), each as the 1st run names it.
    # The page of rule b fails by check 8 too, as a tr that stands in a div.
    ("rule a, a link to the zip of another version in a span with the class vh in the footer",
        edit(PAGE, '<ul class="tail"', f'<span class="vh"><a href="{OTHER_URL}">x</a></span><ul class="tail"'),
        (1, (f"the link outside the second cell of every assistant's row names {OTHER_URL}, " + OTHER_ZIP,))),
    ("rule b, the row Perplexity in a div with the class vh after main, the outline following",
        into_mast("<tr><td>Perplexity</td>", "</tr>\n", '. 4 tr\n. 5 td\n. 6 "Perplexity"\n',
                  '. 4 tr\n. 5 td\n. 6 "Manus"\n', hidden_copy("div"), MAIN_END),
        (1, ("<tr" + TABLE_PART.format("<div>", ROW_PARENTS),
             DOC_ALONE + FILE_ROWS + " Gemini, Microsoft 365 Copilot, not Gemini, Microsoft 365 Copilot, Perplexity "
             "(FILE_ROWS), while"))),
    ("rule c, the first plugin line, without its Copy button, in a span with the class vh in header.mast, the "
     "outline following",
        into_mast('<pre class="oneline"><code id="plugin-add">', "</pre>\n", PLUGIN_BOX_LINES, GET_BOX_LINES,
                  hidden_copy()),
        (1, (DOC_ALONE + "code#plugin-add" + PLUGIN_LINE,))),
    ("rule d, the code that the first Copy button names in header.mast, its pre and button staying, the outline "
     "following",
        both(follow(f'<code id="plugin-add">{PLUGIN_ADD}</code>', "",
                    f'. 4 code id="plugin-add"\n. 5 "{PLUGIN_ADD}"\n', ""),
             edit(PAGE, MAST, MAST + f'<code id="plugin-add">{PLUGIN_ADD}</code>')),
        (1, (f"the Copy button for plugin-add would copy {PLUGIN_ADD!r}; it must copy '', " + COPY_TEXT,
             COPY_BLOCK + "plugin-add" + NOT_SEEN,
             "the element with the id plugin-add" + COPY_NAMED + PART_OUTSIDE,
             DOC_ALONE + "code#plugin-add" + PLUGIN_LINE, DOC_ALONE + COPY_NO_ID.format("plugin-add", 0)))),
    ("rule e, the code block, without its Copy button, in a div with the class vh after main, the outline following",
        into_mast('<pre class="asktext"><code id="say-code"', "</pre>",
                  '. 3 pre class="asktext"\n. 4 code id="say-code"', ". 1 details\n", hidden_copy("div"), MAIN_END),
        (1, (DOC_ALONE + "the page holds 0 elements with the id say-code, not 1.",
             OTHER_SHAPE.format("say-code"), H3_BOX.format("In a code project")))),
    ("rule f, the download button in a paragraph after main, the outline following",
        into_mast('<a id="get"', "</a>", '. 3 a id="get"', '. 1 h2 id="where"\n', lambda part: f"<p>{part}</p>",
                  MAIN_END),
        (1, (GET_BUTTON + PART_OUTSIDE, DOC_ALONE + "the page holds 0 " + NO_BUTTON))),
    *([("rule g, the Windows hash command, without its Copy button, in a span with the class vh in header.mast, the "
        "outline following",
        into_mast('<pre id="check-windows" class="hascopy">', "</pre>\n",
                  'p 2 pre id="check-windows" class="hascopy"\n', "p 2 p\n", hidden_copy()),
        (1, (DOC_ALONE + HASH_COMMAND.format("check-windows") + "if ((Get-FileHash ",)))] if PUBLISHED else []),
    ("rule h, the first fold in a div in header.mast, the outline following",
        into_mast("<details><summary>If your assistant", "</details>\n", ". 1 details\n",
                  '. 1 details\n. 2 summary\n. 3 "If you want', lambda part: f"<div>{part.strip()}</div>"),
        (1, (FOLD_OUTSIDE, "a summary" + PART_OUTSIDE,
             DOC_ALONE + "the page holds 1 details, 1 of them closed with 1 summary, first in it; " + FOLDS,
             DOC_ALONE + "the id instruction-file " + KEPT,
             DOC_ALONE + "the id other-ai " + KEPT,
             DOC_ALONE + "the link #instruction-file" + NO_ID, DOC_ALONE + FILE_PLACE, DOC_ALONE + NO_FILES))),
    ("rule i, the pick id on an empty paragraph with the class vh after main, the outline following",
        both(follow('<div id="pick" class="tablewrap">', '<div class="tablewrap">',
                    '. 1 div id="pick" class="tablewrap"\n', '. 1 div class="tablewrap"\n'),
             edit(PAGE, MAIN_END, MAIN_END + '<p class="vh" id="pick"></p>\n')),
        (1, (DOC_ALONE + "the id pick " + KEPT,))),
    ("rule j, the list of the 3 instruction files in a div with the class vh after main, the outline following",
        into_mast('<ul id="other-ai">', "</ul>", '. 2 ul id="other-ai"\n', ". 1 details\n", hidden_copy("div"),
                  MAIN_END),
        (1, (NO_FILES, DOC_ALONE + "the id other-ai " + KEPT))),
    # In the 2nd run too, a link inside an element of INERT_ELEMENTS does not count, nor an id there as a kept id or
    # as the target of a link. A link in a noscript in div.doc to main-content, an id outside div.doc, gives no
    # problem of a link that names no id. With the second plugin line in a noscript in its pre and a copy of it first
    # in header.mast, the 1st run counts 2 elements with its id, and the 2nd run 1, which stands in the noscript.
    ("a link to main-content in a noscript before the lead paragraph, the outline following",
        follow(LEAD, '<noscript><a href="#main-content">Top</a></noscript>' + LEAD, '. 1 p class="meta"\n',
               '. 1 noscript\n. 2 a href="#main-content"\n. 3 "Top"\n. 1 p class="meta"\n'),
        (1, ("the page holds a noscript, " + PAGE_TAG, "<noscript" + HIDES))),
    ("the second plugin line in a noscript in its pre and a copy of it first in header.mast, the outline following",
        both(follow(f'<code id="plugin-get">{PLUGIN_GET}</code>',
                    f'<noscript><code id="plugin-get">{PLUGIN_GET}</code></noscript>',
                    f'. 4 code id="plugin-get"\n. 5 "{PLUGIN_GET}"\n',
                    f'. 4 noscript\n. 5 code id="plugin-get"\n. 6 "{PLUGIN_GET}"\n'),
             edit(PAGE, MAST, MAST + f'<code id="plugin-get">{PLUGIN_GET}</code>')),
        (1, ('the id "plugin-get" appears 2 times.', "the page holds a noscript, " + PAGE_TAG,
             "code#plugin-get" + PLUGIN_LINE, PLUGIN_ORDER, COPY_NO_ID.format("plugin-get", 2), "<noscript" + HIDES,
             COPY_BLOCK + "plugin-get" + NOT_SEEN, "the element with the id plugin-get" + COPY_NAMED + PART_OUTSIDE,
             "the element with the id plugin-get" + COPY_NAMED + NOT_SEEN,
             DOC_ALONE + COPY_NO_ID.format("plugin-get", 1)))),
    # What stands around div.doc: the main holds div.wrap alone and that holds div.doc alone, each element around
    # div.doc carries exactly its attributes and values, and no text other than whitespace sits directly in the body,
    # main or div.wrap.
    # The class vh on div.wrap hides all that it holds, so shown_problems() names each part that it reads too.
    ("div.wrap with a further class", edit(PAGE, '<div class="wrap"><div class="doc">',
        '<div class="wrap vh"><div class="doc">'), (1, (ANCESTORS, NOT_SEEN, NO_FILES))),
    # The page holds 1 element with the class doc, the div.doc that check 1 pins, and the outline and rule j read
    # that one: with an empty div of that class first in header.mast, or with that class on a span of the footer,
    # the gate counts 2 such elements and names nothing of the outline; and with that div and the words of the h1 in a
    # span with the class vh, the outline following those words, it names that span too.
    ("an empty div with the class doc first in header.mast", edit(PAGE, MAST, MAST + '<div class="doc"></div>'),
        (1, (DOC_COUNT,))),
    ("the class doc on a span of the footer", edit(PAGE, '<span class="pre">', '<span class="pre doc">'),
        (1, (DOC_COUNT,))),
    ("an empty div with the class doc first in header.mast and the words of the h1 in a span with the class vh, "
     "the outline following",
        both(edit(PAGE, MAST, MAST + '<div class="doc"></div>'),
             follow(HERO, '<h1><span class="vh">Install CleanLanguage</span>.</h1>', '. 2 "Install CleanLanguage"\n',
                    '. 2 span class="vh"\n. 3 "Install CleanLanguage"\n. 2 "."\n')),
        (1, (DOC_COUNT, '<span class="vh"' + HIDES))),
    ("the html element with a further class", edit(PAGE, HTML, HTML.replace("site-cleanlanguage", "site-cleanlanguage fresh")),
        (1, (ANCESTORS,))),
    ("a paragraph after div.doc in div.wrap", edit(PAGE, DOC_END, DOC_END.replace("</div></div>", "</div><p>Note.</p></div>")),
        (1, (AROUND, NO_DOC))),
    ("a paragraph after div.wrap in main", edit(PAGE, DOC_END, DOC_END.replace("\n", "\n<p>Note.</p>\n")),
        (1, (AROUND, NO_DOC))),
    ("bare text in main after div.wrap", edit(PAGE, DOC_END, DOC_END.replace("\n", "\nNote.\n")), (1, (BODY_TEXT,))),
    ("bare text in the body after main", edit(PAGE, "</main>\n", "</main>\nNote.\n"), (1, (BODY_TEXT,))),
    # The rules that hold on the page as a whole, each at a place of the content: the outline compare refuses each
    # edit too, so a case names the problem of its rule and leaves the others unnamed, but the 4 cases of a retired
    # selector attribute, which state their whole set: that attribute, the page attribute pin and the outline
    # compare.
    ("the page with no h1", edit(PAGE, HERO, "<p>Install CleanLanguage</p>"), (1, "0 <h1> elements; exactly 1 is required")),
    ("an h1 after a comment ended by --!>", edit(PAGE, HERO, HERO + '\n<!-- a spacer --!><h1>Again</h1> -->'),
        (1, "2 <h1> elements; exactly 1 is required")),
    ("the where id on a 2nd element", edit(PAGE, LEAD, '<p class="meta" id="where">'), (1, 'the id "where" appears 2 times')),
    ("the main-content id on a 2nd element", edit(PAGE, LEAD, '<p class="meta" id="main-content">'),
        (1, 'the id "main-content" appears 2 times')),
    ("data-picker reintroduced", edit(PAGE, LEAD, '<p data-picker class="meta">'),
        (1, ("the retired selector attribute appears on <p data-picker>",
             "a p carries the attribute 'data-picker', " + NONE_GIVEN, OUTLINED))),
    ("data-family-section reintroduced", edit(PAGE, LEAD, '<p data-family-section="claude" class="meta">'),
        (1, ("the retired selector attribute appears on <p data-family-section>",
             "a p carries the attribute 'data-family-section', " + NONE_GIVEN, OUTLINED))),
    ("data-family-link reintroduced", edit(PAGE, '<a href="#plugin">', '<a data-family-link="claude" href="#plugin">'),
        (1, ("the retired selector attribute appears on <a data-family-link>",
             "an a carries the attribute 'data-family-link', " + NONE_GIVEN, OUTLINED))),
    ("data-picker-status reintroduced", edit(PAGE, LEAD, '<p data-picker-status class="meta">'),
        (1, ("the retired selector attribute appears on <p data-picker-status>",
             "a p carries the attribute 'data-picker-status', " + NONE_GIVEN, OUTLINED))),
    ("a dir attribute on p.meta, right to left", edit(PAGE, LEAD, '<p class="meta" dir="rtl">'),
        (1, "a p carries the attribute 'dir', " + NONE_GIVEN)),
    ("the where heading after <span hidden><div></span>", edit(PAGE, WHERE_START, "<span hidden><div></span>" + WHERE_START),
        (1, "a span carries the attribute 'hidden', " + NONE_GIVEN)),
    ("the where heading after <p><div hidden></p>", edit(PAGE, WHERE_START, "<p><div hidden></p>" + WHERE_START),
        (1, "a div carries the attribute 'hidden', " + NONE_GIVEN)),
    ("the where heading after <br/>", edit(PAGE, WHERE_START, "<br/>" + WHERE_START), (1, "the page holds a br, " + PAGE_TAG)),
    ("a marquee around the h1", edit(PAGE, HERO, "<marquee>" + HERO + "</marquee>"),
        (1, "the page holds a marquee, " + PAGE_TAG)),
    ("a bdi in the h1", edit(PAGE, HERO, HERO.replace("Install CleanLanguage", "<bdi>Install CleanLanguage</bdi>")),
        (1, "the page holds a bdi, " + PAGE_TAG)),
    ("a bdo without dir in the h1", edit(PAGE, HERO, HERO.replace("Install CleanLanguage", "<bdo>Install CleanLanguage</bdo>")),
        (1, "the page holds a bdo, " + PAGE_TAG)),
    ("an ol before the where heading", edit(PAGE, WHERE_START, "<ol><li>a</li></ol>" + WHERE_START),
        (1, "the page holds an ol, " + PAGE_TAG)),
    # The headings of the 2 cards under Keep it on are h3 from baseline 1.20.0, and those of the Plugin and the Skill
    # card stay h2: the outline holds each, PAGE_TAGS holds no h4, and PAGE_ATTRIBUTES gives an h3 no attribute. Rule e
    # holds the 1 shape of a card whole, whatever the outline says: each block that the page holds once stands as
    # CARD_SHAPE says, the h3 of that li holds no element and, directly in it, text
    # that is more than whitespace and characters of UNSEEN, and the page holds no h3 but those of these li. Any other
    # shape fails. OTHER_SHAPE names a block whose
    # card has another shape, and H3_BOX an h3 that is 1 too many.
    ("the heading In a chat assistant back as an h2", edit(PAGE, "<h3>In a chat assistant</h3>", "<h2>In a chat assistant</h2>"),
        (1, ("of tools/install-page-outline.txt expects 3 h3; the page gives 3 h2.", OTHER_SHAPE.format("say-chat")))),
    ("the heading In a code project back as an h2", edit(PAGE, "<h3>In a code project</h3>", "<h2>In a code project</h2>"),
        (1, ("of tools/install-page-outline.txt expects 3 h3; the page gives 3 h2.", OTHER_SHAPE.format("say-code")))),
    ("the heading In a code project back as an h2, the outline following",
        follow("<h3>In a code project</h3>", "<h2>In a code project</h2>",
               '. 3 h3\n. 4 "In a code project"', '. 3 h2\n. 4 "In a code project"'),
        (1, (OTHER_SHAPE.format("say-code"),))),
    ("a 2nd h3 right after the heading In a chat assistant, the outline following",
        follow("<h3>In a chat assistant</h3>", "<h3>In a chat assistant</h3><h3>Second</h3>",
               '. 4 "In a chat assistant"\n', '. 4 "In a chat assistant"\n. 3 h3\n. 4 "Second"\n'),
        (1, (OTHER_SHAPE.format("say-chat"), H3_BOX.format("In a chat assistant"), H3_BOX.format("Second")))),
    ("an h3 after the chat block in its box, the outline following",
        follow('data-copy="say-chat" aria-label="Copy the block for your instructions" hidden>Copy</button></pre>',
               'data-copy="say-chat" aria-label="Copy the block for your instructions" hidden>Copy</button></pre>'
               "<h3>After</h3>", '. 5 "Copy"\n. 2 li\n. 3 h3\n. 4 "In a code project"',
               '. 5 "Copy"\n. 3 h3\n. 4 "After"\n. 2 li\n. 3 h3\n. 4 "In a code project"'),
        (1, (OTHER_SHAPE.format("say-chat"), H3_BOX.format("In a chat assistant"), H3_BOX.format("After")))),
    ("the heading In a chat assistant with no text, the outline following",
        follow("<h3>In a chat assistant</h3>", "<h3></h3>", '. 3 h3\n. 4 "In a chat assistant"\n', ". 3 h3\n"),
        (1, (OTHER_SHAPE.format("say-chat"),))),
    ("the heading In a code project of white space only, the outline following",
        follow("<h3>In a code project</h3>", "<h3> \n</h3>", '. 3 h3\n. 4 "In a code project"\n', ". 3 h3\n"),
        (1, (OTHER_SHAPE.format("say-code"),))),
    ("the heading In a code project of a no-break space only, the outline following",
        follow("<h3>In a code project</h3>", "<h3>&nbsp;</h3>", '. 4 "In a code project"\n', '. 4 "\\u00a0"\n'),
        (1, (OTHER_SHAPE.format("say-code"),))),
    ("the heading In a chat assistant with its text in a span, the outline following",
        follow("<h3>In a chat assistant</h3>", "<h3><span>In a chat assistant</span></h3>",
               '. 3 h3\n. 4 "In a chat assistant"\n', '. 3 h3\n. 4 span\n. 5 "In a chat assistant"\n'),
        (1, (OTHER_SHAPE.format("say-chat"),))),
    ("the heading In a code project after its paragraph, the outline following",
        both(follow("<li><h3>In a code project</h3><p>", "<li><p>", '. 3 h3\n. 4 "In a code project"\n', ""),
             follow("<code>~/.claude/CLAUDE.md</code>.</p>", "<code>~/.claude/CLAUDE.md</code>.</p><h3>In a code project</h3>",
                    '. 5 "~/.claude/CLAUDE.md"\n. 4 "."\n', '. 5 "~/.claude/CLAUDE.md"\n. 4 "."\n. 3 h3\n. 4 "In a code project"\n')),
        (1, (OTHER_SHAPE.format("say-code"), H3_BOX.format("In a code project")))),
    ("an h3 first in an li that stands around the 2 boxes in place of their ul, the outline following",
        both(follow('<ul class="boxes choices measure-full">\n<li><h3>',
                    '<li class="boxes choices measure-full"><h3>Outer</h3>\n<li><h3>',
                    '. 1 ul class="boxes choices measure-full"\n. 2 li\n',
                    '. 1 li class="boxes choices measure-full"\n. 2 h3\n. 3 "Outer"\n. 2 li\n'),
             edit(PAGE, "</pre></li>\n</ul>", "</pre></li>\n</li>")),
        (1, (H3_BOX.format("Outer"),))),
    ("the box of the code block as a div, the outline following",
        both(follow("<li><h3>In a code project</h3>", "<div><h3>In a code project</h3>",
                    '. 2 li\n. 3 h3\n. 4 "In a code project"', '. 2 div\n. 3 h3\n. 4 "In a code project"'),
             edit(PAGE, "</pre></li>\n</ul>", "</pre></div>\n</ul>")),
        (1, (OTHER_SHAPE.format("say-code"), H3_BOX.format("In a code project")))),
    # 11 pages in another shape than the 1 of a card, the outline following each. Before the rule compared that shape
    # whole, the first 2 passed.
    ("the end tag of the heading In a chat assistant after the pre of its block, the outline following",
        both(edit(PAGE, "<h3>In a chat assistant</h3>", "<h3>In a chat assistant"),
             edit(PAGE, CHAT_PRE_END, CHAT_PRE_END + "</h3>"),
             respan(OUTLINE, '. 3 p\n. 4 strong\n. 5 "For every chat:"', '. 5 "Copy"\n', deeper(1))),
        (1, (OTHER_SHAPE.format("say-chat"), H3_BOX.format("In a chat assistant")))),
    ("the 2nd li of the cards taken out with its heading, both blocks in the first, the outline following",
        follow("</li>\n<li><h3>In a code project</h3>", "", '. 2 li\n. 3 h3\n. 4 "In a code project"\n', ""),
        (1, (OTHER_SHAPE.format("say-chat"), OTHER_SHAPE.format("say-code"), H3_BOX.format("In a chat assistant")))),
    ("the code block in a list item of its own inside its card, the outline following",
        both(edit(PAGE, '<pre class="asktext"><code id="say-code"', '<ul><li><pre class="asktext"><code id="say-code"'),
             edit(PAGE, "</pre></li>\n</ul>\n<details>", "</pre></li></ul></li>\n</ul>\n<details>"),
             respan(OUTLINE, '. 3 pre class="asktext"\n. 4 code id="say-code"', '. 5 "Copy"\n',
                    deeper(2, ". 3 ul\n. 4 li\n"))),
        (1, (OTHER_SHAPE.format("say-code"), H3_BOX.format("In a code project")))),
    ("the text of the heading In a chat assistant as a link, the outline following",
        follow("<h3>In a chat assistant</h3>", '<h3><a href="#always">In a chat assistant</a></h3>',
               '. 3 h3\n. 4 "In a chat assistant"\n', '. 3 h3\n. 4 a href="#always"\n. 5 "In a chat assistant"\n'),
        (1, (OTHER_SHAPE.format("say-chat"),))),
    ("1 word of the heading In a code project in a strong, the outline following",
        follow("<h3>In a code project</h3>", "<h3>In a <strong>code</strong> project</h3>",
               '. 4 "In a code project"\n', '. 4 "In a "\n. 4 strong\n. 5 "code"\n. 4 " project"\n'),
        (1, (OTHER_SHAPE.format("say-code"),))),
    ("a 2nd pre in the card of the chat block, the outline following",
        follow(CHAT_PRE_END, CHAT_PRE_END + "<pre>x</pre>", '. 5 "Copy"\n. 2 li\n', '. 5 "Copy"\n. 3 pre\n. 4 "x"\n. 2 li\n'),
        (1, (OTHER_SHAPE.format("say-chat"), H3_BOX.format("In a chat assistant")))),
    ("a paragraph between the heading In a code project and its paragraph, the outline following",
        follow("<h3>In a code project</h3><p>", "<h3>In a code project</h3><p>Note.</p><p>",
               '. 4 "In a code project"\n', '. 4 "In a code project"\n. 3 p\n. 4 "Note."\n'),
        (1, (OTHER_SHAPE.format("say-code"), H3_BOX.format("In a code project")))),
    ("the card of the chat block without its paragraph, the outline following",
        both(respan(PAGE, "<p><strong>For every chat:", "</p>", lambda part: ""),
             respan(OUTLINE, '. 3 p\n. 4 strong\n. 5 "For every chat:"', 'instructions."\n', lambda part: "")),
        (1, (OTHER_SHAPE.format("say-chat"), H3_BOX.format("In a chat assistant")))),
    ("both blocks in the pre of the chat block, the outline following",
        both(respan(PAGE, "</pre></li>\n<li><h3>In a code project", '<pre class="asktext">', lambda part: ""),
             respan(OUTLINE, '. 2 li\n. 3 h3\n. 4 "In a code project"', '. 3 pre class="asktext"\n', lambda part: "")),
        (1, (OTHER_SHAPE.format("say-chat"), OTHER_SHAPE.format("say-code"), H3_BOX.format("In a chat assistant"),
             COPY_TEXT))),
    ("the Copy button of the chat block taken out, the outline following",
        follow('<button class="copy" type="button" ' + CHAT_PRE_END, "</pre>",
               '. 4 button class="copy" type="button" data-copy="say-chat" aria-label="Copy the block for your '
               'instructions" hidden\n. 5 "Copy"\n', ""),
        (1, (OTHER_SHAPE.format("say-chat"), H3_BOX.format("In a chat assistant")))),
    # The id of the code block on the Copy button of the chat block, so that both blocks stand directly in 1 pre whose
    # elements are code, button, in 1 li. Rule e refuses both cards only by the attributes of that button, which
    # carries 1 more, the id: without that comparison rule e passes both cards. The case states its whole set.
    ("the id say-code on the Copy button of the chat block, the outline following",
        both(follow('<code id="say-code" ', "<code ", '. 4 code id="say-code" ', ". 4 code "),
             follow('<button class="copy" type="button" data-copy="say-chat"',
                    '<button id="say-code" class="copy" type="button" data-copy="say-chat"',
                    '. 4 button class="copy" type="button" data-copy="say-chat"',
                    '. 4 button id="say-code" class="copy" type="button" data-copy="say-chat"')),
        (1, ("a button carries the attribute 'id', " + NONE_GIVEN, COPY_TEXT, OTHER_SHAPE.format("say-chat"),
             OTHER_SHAPE.format("say-code"), H3_BOX.format("In a chat assistant"), H3_BOX.format("In a code project"),
             BLOCK_LINE.format(1), '<button id="say-code" class="copy" type="button" data-copy="say-chat" '
             'aria-label="Copy the block for your instructions" hidden' + HIDES,
             "the element with the id say-code" + COPY_NAMED + NOT_SEEN))),
    # The attributes of the Copy button of each block, which rule e compares as a whole: 15 pages, the outline
    # following each (button_cases()). Before the rule compared them, such a button with no attribute passed the gate.
    *button_cases(),
    ("the heading Skill as an h3", edit(PAGE, "<h2>Skill</h2>", "<h3>Skill</h3>"),
        (1, ("of tools/install-page-outline.txt expects 3 h2; the page gives 3 h3.", H3_BOX.format("Skill")))),
    ("the heading Skill as an h3, the outline following",
        follow("<h2>Skill</h2>", "<h3>Skill</h3>", '. 3 h2\n. 4 "Skill"', '. 3 h3\n. 4 "Skill"'),
        (1, (H3_BOX.format("Skill"),))),
    ("the heading Plugin as an h3, the outline following",
        follow("<h2>Plugin</h2>", "<h3>Plugin</h3>", '. 3 h2\n. 4 "Plugin"', '. 3 h3\n. 4 "Plugin"'),
        (1, (H3_BOX.format("Plugin"),))),
    ("the heading Skill as an h3 and the heading In a chat assistant as an h2, the outline following",
        both(follow("<h2>Skill</h2>", "<h3>Skill</h3>", '. 3 h2\n. 4 "Skill"', '. 3 h3\n. 4 "Skill"'),
             follow("<h3>In a chat assistant</h3>", "<h2>In a chat assistant</h2>",
                    '. 3 h3\n. 4 "In a chat assistant"', '. 3 h2\n. 4 "In a chat assistant"')),
        (1, (H3_BOX.format("Skill"), OTHER_SHAPE.format("say-chat")))),
    ("the heading In a code project as an h4", edit(PAGE, "<h3>In a code project</h3>", "<h4>In a code project</h4>"),
        (1, ("of tools/install-page-outline.txt expects 3 h3; the page gives 3 h4.", "the page holds a h4, " + PAGE_TAG,
             OTHER_SHAPE.format("say-code")))),
    ("the heading In a code project as an h4, the outline following",
        follow("<h3>In a code project</h3>", "<h4>In a code project</h4>",
               '. 3 h3\n. 4 "In a code project"', '. 3 h4\n. 4 "In a code project"'),
        (1, ("the page holds a h4, " + PAGE_TAG, OTHER_SHAPE.format("say-code")))),
    ("the heading In a chat assistant with an id, the outline following",
        follow("<h3>In a chat assistant</h3>", '<h3 id="chat-box">In a chat assistant</h3>',
               '. 3 h3\n. 4 "In a chat assistant"', '. 3 h3 id="chat-box"\n. 4 "In a chat assistant"'),
        (1, "a h3 carries the attribute 'id', " + NONE_GIVEN)),
    # The small line on plans that the rows ChatGPT and Microsoft 365 Copilot held until the owner took it off: back on
    # the page, it fails by the outline and by rule b, which gives such a row none of the 3 forms.
    ("the line on plans back in the row ChatGPT",
        edit(PAGE, "<td>ChatGPT</td>", '<td>ChatGPT<span class="sub">Business, Enterprise, Healthcare and Edu plans</span></td>'),
        (1, ('of tools/install-page-outline.txt expects 5 td; the page gives 6 span class="sub".',
             NO_FORM.format("td, td, td", '"ChatGPT Business, Enterprise, Healthcare and Edu plans Skill zip (opens in '
                            'a new tab) ChatGPT help (opens in a new tab)"')))),
    ("the line on plans back in the row Microsoft 365 Copilot",
        edit(PAGE, "<td>Microsoft 365 Copilot</td>", '<td>Microsoft 365 Copilot<span class="sub">Premium</span></td>'),
        (1, 'of tools/install-page-outline.txt expects 5 td; the page gives 6 span class="sub".')),
    # Every src, and every href of a link other than the canonical link, on the page is 1 of the files
    # tools/check-baseline-pin.py pins, read as a path from the site's root with no . or .. segment; no address has
    # an exception, so a link that preloads a site.css fails as an img that loads one does.
    ("an illustration outside the baseline pin", edit(PAGE, LEAD, '<img src="/assets/install-illustration.svg" alt="">' + LEAD),
        (1, "an img may load '/assets/install-illustration.svg', " + OUTSIDE_PIN)),
    ("an img of a build tool that the pin holds", edit(PAGE, LEAD, '<img src="/.baseline/build_card.js" alt="">' + LEAD),
        (1, "an img may load '/.baseline/build_card.js', " + OUTSIDE_PIN)),
    ("an img that loads site.css with its token", edit(PAGE, LEAD, '<img src="/assets/site.css?v=0123456789ab" alt="">' + LEAD),
        (1, "an img may load '/assets/site.css?v=0123456789ab', " + OUTSIDE_PIN)),
    ("a link that preloads site.css with its token", edit(PAGE, "</head>",
        '<link rel="preload" href="/assets/site.css?v=0123456789ab">\n</head>'),
        (1, "a link may load '/assets/site.css?v=0123456789ab', " + OUTSIDE_PIN)),
    # A meta refresh in the content is none of the meta, link and base elements of HEAD_PIN.
    ("a meta refresh before the where heading", edit(PAGE, WHERE_START, REFRESH + WHERE_START),
        (1, "site/install/index.html: " + REFRESH + " is not 1 of the meta, link and base elements")),
    # An end tag that closes an element other than the innermost: a browser may keep the span open after the first, and
    # the div after the second, so each can hide the heading after it.
    ("the where heading after <span class=\"vh\"><div></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><div></span>' + WHERE_START), (1, "</span> closes <span> with <div> " + MISNESTED)),
    ("the where heading after <p><div class=\"vh\"></p>", edit(PAGE, WHERE_START, '<p><div class="vh"></p>' + WHERE_START),
        (1, "</p> closes <p> with <div> " + MISNESTED)),
    # A browser may close <svg/> at once, so the div after it is not in an svg, and keep the span open past </span>.
    ("the where heading after <span class=\"vh\"><svg/><div/></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><svg/><div/></span>' + WHERE_START),
        (1, "</span> closes <span> with <div> " + MISNESTED)),
    # A table part whose parent, as the parser holds it, is none that the gate's TABLE_PARTS names for it fails
    # wherever it stands (check 8): a browser may drop its start tag where html.parser keeps the element. So a kept id
    # on an empty tr, tbody or th after the h1 does not stand in for the id that the row, the group or the heading
    # lost, 3 rows in the first fold, outside every table, do not offer the instruction file for the 3 rows of the
    # table that offer the skill zip, which rule b refuses too, as 2 rows of each name, and an empty tr after the end
    # tag of html, outside every element, fails too. Rule b refuses each empty tr too, which has none of the 3 forms
    # of a row.
    *[(f"the {gid} id on an empty {tag} after the h1, the outline following",
       both(follow(f'<{tag} id="{gid}"', f"<{tag}", f'. {depth} {tag} id="{gid}"', f". {depth} {tag}"),
            follow(HERO, HERO + f'<{tag} id="{gid}"></{tag}>', '. 2 "Install CleanLanguage"\n',
                   f'. 2 "Install CleanLanguage"\n. 1 {tag} id="{gid}"\n')),
       (1, (f'<{tag} id="{gid}"' + TABLE_PART.format("<div>", parents), *more)))
      for gid, tag, depth, parents, more in (
          ("claude", "tr", 4, ROW_PARENTS, (NO_FORM.format("no element", '""'),)),
          ("other-ways", "tbody", 3, "table", ()), ("chat", "th", 5, "tr", ()))],
    ("Gemini, Microsoft 365 Copilot and Perplexity offering the skill zip in the table, and 3 rows in the first "
     "fold, outside every table, offering them the instruction file, the outline following",
        both(edit(PAGE, '<td><a href="#instruction-file">Instruction file</a></td>',
                  f'<td><a href="{ZIP_URL}">Skill zip</a></td>', True),
             edit(OUTLINE, '. 6 a href="#instruction-file"\n. 7 "Instruction file"\n',
                  '. 6 a href="{zip_url}"\n. 7 "Skill zip"\n', True),
             follow("(at most 8,000 characters)</li></ul>", "(at most 8,000 characters)</li></ul>" + "".join(
                        f'<tr><td>{name}</td><td><a href="#instruction-file">Instruction file</a></td><td></td></tr>'
                        for name in FILE_ROW_NAMES),
                    '. 4 " (at most 8,000 characters)"\n', '. 4 " (at most 8,000 characters)"\n' + "".join(
                        f'. 2 tr\n. 3 td\n. 4 "{name}"\n. 3 td\n. 4 a href="#instruction-file"\n'
                        '. 5 "Instruction file"\n. 3 td\n' for name in FILE_ROW_NAMES))),
        (1, ("<tr" + TABLE_PART.format("<details>", ROW_PARENTS),
             *(ROW_ALIKE.format(2, f"{name}, {name}") for name in FILE_ROW_NAMES)))),
    ("an empty tr after the end tag of html", append(PAGE, "<tr></tr>\n"),
        (1, ("the elements ['tr'] sit outside the head and the body",
             "<tr" + TABLE_PART.format("no element", ROW_PARENTS), NO_FORM.format("no element", '""')))),
    # A browser may ignore the start tag of a table part outside a table, so it may open each p in the span and ignore
    # </span> with the p open, and the heading after it can sit in the hiding span (TABLE_PARTS).
    ("the where heading after <span class=\"vh\"><td><p>x</td></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><td><p>x</td></span>' + WHERE_START), (1, "</td> closes <td> with <p> " + MISNESTED)),
    ("the where heading after <span class=\"vh\"><th><p>x</th></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><th><p>x</th></span>' + WHERE_START), (1, "</th> closes <th> with <p> " + MISNESTED)),
    ("the where heading after <span class=\"vh\"><caption><p>x</caption></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><caption><p>x</caption></span>' + WHERE_START),
        (1, "</caption> closes <caption> with <p> " + MISNESTED)),
    ("the where heading after <span class=\"vh\"><tr><td><p>x</tr></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><tr><td><p>x</tr></span>' + WHERE_START), (1, "</tr> closes <tr> with <td> " + MISNESTED)),
    ("the where heading after <span class=\"vh\"><thead><tr><td><p>x</thead></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><thead><tr><td><p>x</thead></span>' + WHERE_START),
        (1, "</thead> closes <thead> with <tr> " + MISNESTED)),
    # A browser may read a table start tag in a table, outside a cell or a caption, as that table's end, so the later
    # cell can be ignored and the p in it can keep the hiding span open past </span>, as above. In a row, the gate
    # refuses that cell only by its rule for a table start tag in a table. The second case puts the cell in a div in
    # the table, after such a start tag: a td whose parent is a div never counts as opened (TABLE_PARTS), so the gate
    # refuses it with or without that start tag.
    ("the where heading after a table start tag in a table row, in a hiding span",
        edit(PAGE, WHERE_START, '<span class="vh"><table><tr><table></table><td><p>x</td></tr></table></span>' + WHERE_START),
        (1, "</td> closes <td> with <p> " + MISNESTED)),
    ("the where heading after a cell in a div in a table, in a hiding span",
        edit(PAGE, WHERE_START, '<span class="vh"><table><div><table></table><td><p>x</td></table></span>' + WHERE_START),
        (1, "</td> closes <td> with <p> " + MISNESTED)),
    ("the where heading after <span class=\"vh\"><li>a<li>b</span>",
        edit(PAGE, WHERE_START, '<span class="vh"><li>a<li>b</span>' + WHERE_START), (1, "</span> closes <span> with <li> " + MISNESTED)),
    # A browser may move a div or a p out of an svg and keep it open, though its tag closes itself, so it may keep the
    # span open past </span>. Check 5 refuses that svg too; these show check 8's own refusal.
    ("the where heading after <span class=\"vh\"><svg><div/></svg></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><svg><div/></svg></span>' + WHERE_START), (1, "</svg> closes <svg> with <div> " + MISNESTED)),
    ("the where heading after <span class=\"vh\"><svg><p/></svg></span>",
        edit(PAGE, WHERE_START, '<span class="vh"><svg><p/></svg></span>' + WHERE_START), (1, "</svg> closes <svg> with <p> " + MISNESTED)),
    ("a later body start tag with hidden, after main", edit(PAGE, "</main>", "</main><body hidden>"),
        (1, LATER_TAG)),
    ("header.mast with a no-break space in its class",
        edit(PAGE, '<header class="mast">', '<header class="mast x">'), 1),
    # The page holds no parent link above its h1, so each form of 1 put there fails the outline compare.
    ("a parent link above the h1", edit(PAGE, HERO, UP_LINK + "\n" + HERO),
        (1, OUTLINED)),
    ("2 parent links above the h1", edit(PAGE, HERO, UP_LINK + UP_LINK + "\n" + HERO),
        (1, OUTLINED)),
    ("a parent link to another page above the h1",
        edit(PAGE, HERO, '<p class="up"><a href="/details/">Details</a></p>\n' + HERO), (1, OUTLINED)),
    ("a parent link above the h1, its p with the classes up and vh",
        edit(PAGE, HERO, '<p class="up vh"><a href="/">Home</a></p>\n' + HERO), (1, OUTLINED)),
    ("a parent link to another site above the h1",
        edit(PAGE, HERO, '<p class="up"><a href="https://example.org/">Home</a></p>\n' + HERO), (1, OUTLINED)),
    ("a parent link with no address and no text above the h1", edit(PAGE, HERO, '<p class="up"><a></a></p>\n' + HERO),
        (1, OUTLINED)),
    ("a parent link to the install page itself above the h1",
        edit(PAGE, HERO, '<p class="up"><a href="/install/">Install</a></p>\n' + HERO), (1, OUTLINED)),
    ("a parent link above the h1 with text beside it in its p",
        edit(PAGE, HERO, '<p class="up">Back to <a href="/">Home</a></p>\n' + HERO), (1, OUTLINED)),
    ("a parent link above the h1 with an element in it",
        edit(PAGE, HERO, '<p class="up"><a href="/"><span>Home</span></a></p>\n' + HERO), (1, OUTLINED)),
    ("a parent link above the h1, hidden alone",
        edit(PAGE, HERO, '<p class="up"><a href="/" hidden>Home</a></p>\n' + HERO), (1, OUTLINED)),
    ("a parent link above the h1, its p hidden",
        edit(PAGE, HERO, '<p class="up" hidden><a href="/">Home</a></p>\n' + HERO), (1, OUTLINED)),
    ("a second label with the class first above the h1", edit(PAGE, HERO, '<p class="lbl first">Scope</p>\n' + HERO), 1),
    ("a callout without a label above the h1", edit(PAGE, HERO, '<div class="callout"><p>Note.</p></div>\n' + HERO), 1),
    ("a paragraph in main before div.wrap", edit(PAGE, MAIN, MAIN + "<p>Note.</p>\n"), 1),
    ("a paragraph between div.wrap and div.doc", edit(PAGE, '<div class="wrap"><div class="doc">',
        '<div class="wrap"><p>Note.</p><div class="doc">'), 1),
    ("a heading inside the meta paragraph", edit(PAGE, '<p class="meta">', '<p class="meta"><h2>Scope</h2>'), 1),
    ("a label inside div.rail", edit(PAGE, '<div class="rail">', '<div class="rail">' + NOTE_LABEL), 1),
    ("a heading above the h1, outside main", edit(PAGE, "<main", "<h2>Install</h2>\n<main"), 1),
    ("main opened after the h1", both(edit(PAGE, MAIN, ""), edit(PAGE, HERO + "\n", HERO + "\n" + MAIN)), 1),
    ("a label above the h1, outside main", edit(PAGE, MAIN, '<p class="lbl">Install</p>\n' + MAIN), 1),
    # The pin reads the body's elements before main, not what header.mast holds, so a hidden span in its nav passes.
    ("a vh span in the nav", edit(PAGE, '<nav class="nav" aria-label="Site">',
        '<nav class="nav" aria-label="Site"><span class="vh">Site</span>'), 0),
    # The committed page gives no h2 a class (PAGE_ATTRIBUTES), so a vh heading fails wherever it sits.
    ("a vh heading in the nav", edit(PAGE, '<nav class="nav" aria-label="Site">',
        '<nav class="nav" aria-label="Site"><h2 class="vh">Site</h2>'), (1, "a h2 carries the attribute 'class', " + NONE_GIVEN)),
    ("the hero's h1 hidden", edit(PAGE, HERO, HERO.replace("<h1>", '<h1 class="vh">')), (1, OUTLINED)),
    ("the hero's h1 emptied", edit(PAGE, HERO, "<h1></h1>"), (1, OUTLINED)),
    ("the hero's h1 with a bdo", edit(PAGE, HERO, HERO.replace("<h1>Install", '<h1><bdo dir="rtl">Install</bdo>')),
        (1, OUTLINED)),
    ("the hero's h1 with a dir attribute", edit(PAGE, HERO, HERO.replace("<h1>", '<h1 dir="rtl">')),
        (1, OUTLINED)),
    ("the hero's h1 with a right-to-left override", edit(PAGE, HERO, HERO.replace("Install Clean", "Install &#x202E;Clean")),
        (1, OUTLINED)),
    ("div.doc with a dir attribute", edit(PAGE, '<div class="doc">', '<div class="doc" dir="rtl">'), (1, OUTLINED)),
    ("div.wrap with dir=auto", edit(PAGE, '<div class="wrap">', '<div class="wrap" dir="auto">'), (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    ("main with a dir attribute", edit(PAGE, MAIN, '<main id="main-content" dir="rtl">\n'), (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    ("the body with a dir attribute", edit(PAGE, "<body>", '<body dir="rtl">'), (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    ("the html element with dir=ltr", edit(PAGE, '<html lang="en"', '<html dir="ltr" lang="en"'), (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    ("a bdo around the body", edit(PAGE, "<body>", "<bdo><body>"), (1, "the page holds a bdo, " + PAGE_TAG)),
    ("the title with a dir attribute", edit(PAGE, "<title>", '<title dir="rtl">'), (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    ("the skip link, hidden, with a dir attribute", edit(PAGE, '<a class="skip"', '<a class="skip" dir="rtl"'), (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    ("header.mast with a dir attribute", edit(PAGE, '<header class="mast">', '<header class="mast" dir="rtl">'),
        (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    ("the site navigation with a dir attribute",
        edit(PAGE, '<nav class="nav" aria-label="Site">', '<nav class="nav" aria-label="Site" dir="rtl">'), (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    ("p.meta with a dir attribute", edit(PAGE, '<p class="meta">', '<p class="meta" dir="rtl">'), (1, OUTLINED)),
    ("the rail image with a dir attribute", edit(PAGE, '<img class="rail-logo"', '<img dir="rtl" class="rail-logo"'),
        (1, OUTLINED)),
    ("a later body start tag with a dir attribute", edit(PAGE, "</main>", '</main><body dir="rtl">'), (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    # A browser may add a later tag's attributes to the page's own html and body, so a later html or body start tag
    # may carry none.
    ("a later body start tag with a class", edit(PAGE, "</main>", '</main><body class="fresh">'), (1, LATER_TAG)),
    ("a later html start tag with a class", edit(PAGE, "</main>", '</main><html class="fresh">'), (1, LATER_TAG)),
    ("a later body start tag with no attribute", edit(PAGE, "</main>", "</main><body>"), 0),
    ("the opening body gone, with a later body start tag with data-preset",
        both(edit(PAGE, "<body>\n", ""), edit(PAGE, "</main>", "</main><body data-preset>")), (1, AROUND)),
    ("the opening body gone, with a later body start tag with a class",
        both(edit(PAGE, "<body>\n", ""), edit(PAGE, "</main>", '</main><body class="fresh">')), (1, AROUND)),
    ("the opening body gone, with a later body start tag with no attribute",
        both(edit(PAGE, "<body>\n", ""), edit(PAGE, "</main>", "</main><body>")),
        (1, AROUND)),
    ("the opening html gone, with a later html start tag with a class",
        both(edit(PAGE, HTML, ""), edit(PAGE, "</main>", '</main><html class="fresh">')), (1, ANCESTORS)),
    # Without the doctype a browser may match class names without regard to case; the outline and the rule pin do not.
    ("the install page without its doctype", edit(PAGE, DOCTYPE, ""), (1, NO_DOCTYPE)),
    ("bare text above the h1", edit(PAGE, HERO, "Note.\n" + HERO), (1, OUTLINED)),
    ("bare text in main before div.wrap", edit(PAGE, MAIN, MAIN + "Note.\n"), (1, BODY_TEXT)),
    ("bare text in the body before main", edit(PAGE, "<main", "Note.\n<main"), (1, BODY_TEXT)),
    # A browser may move into the body, above its first element, what sits between the head and the body, and what
    # follows a start tag a head may not hold; the pin reads only the body's elements, so these are refused apart.
    ("a paragraph between the head and the body", edit(PAGE, "</head>\n<body>", "</head>\n<p>Note.</p>\n<body>"),
        (1, "sit outside the head and the body, or in the head")),
    ("bare text between the head and the body", edit(PAGE, "</head>\n<body>", "</head>\nNote.\n<body>"),
        (1, "text other than whitespace sits outside the head and the body")),
    ("a paragraph at the end of the head", edit(PAGE, "</head>", "<p>Note.</p>\n</head>"),
        (1, "sit outside the head and the body, or in the head")),
    ("a hidden heading at the end of the head", edit(PAGE, "</head>", '<h2 class="vh">Install</h2>\n</head>'),
        (1, "sit outside the head and the body, or in the head")),
    ("bare text at the end of the head", edit(PAGE, "</head>", "Note.\n</head>"),
        (1, "text other than whitespace sits outside the head and the body")),
    ("a paragraph before the html start tag", edit(PAGE, "<html ", "<p>Note.</p>\n<html "),
        (1, "sit outside the head and the body, or in the head")),
    ("bare text before the html start tag", edit(PAGE, "<html ", "Note.\n<html "),
        (1, "text other than whitespace sits outside the head and the body")),
    ("the hero's h1 hidden by a later body start tag", edit(PAGE, "</main>", "</main><body hidden>"),
        (1, LATER_TAG)),
    ("the where table hidden by a later html start tag", edit(PAGE, "</main>", '</main><html class="vh">'),
        (1, LATER_TAG)),
    ("div.doc closed after the h1", edit(PAGE, HERO, HERO + '</div><div class="doc">'),
        (1, AROUND)),
    ("main replaced by a div", both(edit(PAGE, MAIN, '<div id="main-content">\n'), edit(PAGE, "</main>", "</div>")), 1),
    ("a second h1 at the end of main", edit(PAGE, "</main>", "<h1>Again</h1></main>"),
        (1, "2 <h1> elements; exactly 1 is required")),
    ("a picker reset at the end of main", edit(PAGE, "</main>", '<button class="btn" type="button" data-picker-reset hidden>x</button></main>'),
        (1, "the retired selector attribute appears on <button data-picker-reset>")),
    ("the pick id removed", edit(PAGE, 'id="pick"', 'id="pick-gone"'),
        (1, OUTLINED)),
    ("the check id inside a noscript only", both(
        edit(PAGE, ' id="check"', ""),
        edit(PAGE, "</main>", '<noscript><p id="check">Check</p></noscript></main>')),
        (1, OUTLINED)),
    ("the hero's h1 with a class", edit(PAGE, HERO, HERO.replace("<h1>", '<h1 class="fresh">')),
        (1, OUTLINED)),
    ("div.doc with a further class", edit(PAGE, '<div class="doc">', '<div class="doc fresh">'),
        (1, OUTLINED)),
    ("div.doc with data-col-toggles", edit(PAGE, '<div class="doc">', '<div class="doc" data-col-toggles>'),
        (1, OUTLINED)),
    # No element of the page, in div.doc or outside it, may carry an attribute that the committed page gives no
    # element of its tag (the gate's PAGE_ATTRIBUTES): a presentation attribute can size a box that moves the content.
    ("the rail's img with a height", edit(PAGE, '<div class="rail"><img ', '<div class="rail"><img height="3000" '),
        (1, "an img carries the attribute 'height', " + NONE_GIVEN)),
    ("an unknown element with an attribute at the end of main", edit(PAGE, "</main>", '<x-note data-x="1"></x-note></main>'),
        (1, "a x-note carries the attribute 'data-x', " + NONE_GIVEN)),
    ("a nav link with a target, as the committed page gives an a", edit(PAGE, '<a href="/details/"', '<a target="_self" href="/details/"'), 0),
    ("the body with bgcolor", edit(PAGE, "<body>", '<body bgcolor="#f6f4e7">'),
        (1, "a body carries the attribute 'bgcolor', " + NONE_GIVEN)),
    ("div.doc with bgcolor around the hero's h1", edit(PAGE, '<div class="doc">', '<div class="doc" bgcolor="#000">'),
        (1, OUTLINED)),
    ("a later html start tag with a dir attribute", edit(PAGE, "</main>", '</main><html dir="rtl">'),
        (1, "carries the attribute 'dir', " + NONE_GIVEN)),
    # PAGE_ATTRIBUTES and the outline refuse this page too, so the case asks for the words of rule j.
    ("the content inside an inert div.doc", edit(PAGE, '<div class="doc">', '<div class="doc" inert>'),
        (1, '<div class="doc" inert' + HIDES)),
    ("the first fold taken away, its content shown", unfold_first,
        (1, OUTLINED)),
    ("the first fold hidden", edit(PAGE, FOLD_START, '<details class="vh"><summary>'),
        (1, OUTLINED)),
    ("a label before the first fold", edit(PAGE, FOLD_START, NOTE_LABEL + FOLD_START),
        (1, OUTLINED)),
    ("the first fold with a paragraph in place of its summary",
        both(edit(PAGE, FOLD_START, "<details><p>"), edit(PAGE, "</summary>", "</p>")),
        (1, OUTLINED)),
    ("the first fold with its summary hidden", edit(PAGE, FOLD_START, '<details><summary class="vh">'),
        (1, OUTLINED)),
    ("the first fold with an empty summary",
        lambda root: edit(PAGE, span_of(root, PAGE, FOLD_START, "</summary>"), FOLD_START + "</summary>")(root),
        (1, OUTLINED)),
    # The page holds its 2 hash commands only while the release record holds a published checksum. The 2nd details
    # fails as a 3rd fold too, and rule j names its summary, which the hash fold hides, and the pre, which 2 closed
    # details hide.
    *([("a hash command inside a 2nd closed details in the hash fold",
        wrap(PAGE, '<pre id="check-windows"', "</pre>", "<details><summary>Windows</summary>", "</details>"),
        (1, (OUTLINED, "the page holds 3 details, 3 of them closed with 1 summary, first in it; " + FOLDS,
             "a summary" + NOT_SEEN, COPY_BLOCK + "check-windows" + NOT_SEEN))),
       ("a hash command whose zip name a br splits",
        change_line('<pre id="check-windows"', lambda line: line.replace(
            f"cleanlanguage-{SITE_VERSION}.zip", f"cleanlanguage-<br>{SITE_VERSION}.zip")),
        (1, OUTLINED))] if PUBLISHED else []),
    # Other checks refuse each of these 3 pages too (a later tag with attributes, PAGE_ATTRIBUTES, PAGE_TAGS), so each
    # case asks for the words by which rule j reads the h1 as hidden, which only the parser's page_hidden gives here.
    ("the install page with a later hidden body start tag", edit(PAGE, "</main>", "</main><body hidden>"),
        (1, "the h1" + NOT_SEEN)),
    ("a later html start tag with the class vh", edit(PAGE, "</main>", '</main><html class="vh">'),
        (1, "the h1" + NOT_SEEN)),
    ("the install page with a frameset start tag", edit(PAGE, "</head>", "</head><frameset></frameset>"),
        (1, "the h1" + NOT_SEEN)),
    # The 3 readings of html.parser that the gate's READING_PROBES test: on Python 3.14.4 a
    # "</ script>" does not close a script and a title holds its markup as text, so neither h1 counts, while "--!>"
    # ends a comment, so an h1 after it counts and fails as a second h1. The 2 cases that pass stand here; the case
    # of the comment stands above, after the page with no h1.
    ("an h1 after a </ script> in the page's JSON-LD",
        edit(PAGE, '"@type": "WebPage",', '"@type": "WebPage", "x": "</ script><h1>Again</h1>",'), 0),
    ("an h1 in the page's title", edit(PAGE, "<title>", "<title><h1>Again</h1>"), 0),
    # A copy of the gate that expects the other reading of 1 of its READING_PROBES exits 3 before it reads a file,
    # naming that probe, as the gate does on a Python whose html.parser reads that fragment otherwise.
    *[(f"the gate expecting the other reading of {name}", flip_probe(name), (3, f"reads {name} otherwise"))
      for name in PROBE_NAMES],
    # A copy of the gate whose probe of a </ script> inside a script or of markup inside a title reads its h1 inside an
    # open div, as a Python whose html.parser opens elements inside a script or a title would, with
    # tools/check-inline-code.py removed, must exit 3 naming that probe, which it cannot do if that probe tries to read
    # that file. The probe of a comment ended by --!> has no </br>, and its only start tag is its h1's, with only the
    # comment before it, so no reading of it meets a start tag or a </br> while an element is open, and parse() reads
    # that file only at a start tag, a self-closing one included, or a </br> end tag that it meets while it holds an
    # element open.
    ("the gate reading the markup after a </ script> inside a script as elements, without tools/check-inline-code.py",
        both(edit(f"tools/{GATE.name}", '"<script></ script><h1>Probe</h1></script>", 0)',
                  '"<div></ script><h1>Probe</h1></div>", 0)'),
             remove(INLINE_GATE)), (3, "reads a </ script> inside a script otherwise")),
    ("the gate reading markup inside a title as elements, without tools/check-inline-code.py",
        both(edit(f"tools/{GATE.name}", '"<title><h1>Probe</h1></title>", 0)', '"<div><h1>Probe</h1></div>", 0)'),
             remove(INLINE_GATE)), (3, "reads markup inside a title otherwise")),
    ("an inline script", edit(PAGE, "</main>", "<script>alert(1)</script></main>"), 1),
    ("an application/x-javascript script",
        edit(PAGE, "</main>", '<script type="application/x-javascript">alert(1)</script></main>'), 1),
    ("src= inside another attribute's quoted value",
        edit(PAGE, "</main>", "<script title='src=\"/install/\"'>alert(1)</script></main>"), 1),
    ("an event handler after a slash", edit(PAGE, "</main>", '<span/onclick="alert(1)">x</span></main>'), 1),
    ("a handler after a </noscript> inside an attribute", edit(PAGE, "</main>",
        "<noscript><p title=\"</noscript><img src=x title='>' onerror=alert(1)>\"></p></noscript></main>"), 1),
    ("a script from another origin", edit(PAGE, "</head>", '<script src="https://example.com/x.js" defer></script>\n</head>'), 1),
    ("baseline.css without its version token", edit(PAGE, "baseline.css?v=", "baseline.css?x="), 1),
    # A ?v= token of a baseline file is the version of .baseline/pin.toml, so that version with a further 0 fails.
    ("fonts.css with a token that writes the baseline version with a further 0",
        edit(PAGE, f"fonts.css?v={BASELINE}", f"fonts.css?v={BASELINE}0"),
        (1, (f"/assets/baseline/fonts.css carries the token ?v={BASELINE}0, not ?v={BASELINE}, the baseline version",))),
    ("copy.js not loaded", edit(PAGE, "copy.js?v=", "copy-gone.js?v="), 1),
    # The gate does not count a script inside noscript as a load: a browser with scripting on may read it as text,
    # and one with scripting off runs no script.
    ("copy.js loaded only inside a body noscript",
        both(edit(PAGE, COPY + "\n", ""), edit(PAGE, "<body>\n", "<body>\n<noscript>" + COPY + "</noscript>\n")), 1),
    ("select.js loaded", edit(PAGE, "</head>", f'<script src="/assets/baseline/select.js?v={BASELINE}" defer></script>\n</head>'), 1),
    ("a baseline script without its version token", edit(PAGE, "</head>", '<script src="/assets/baseline/rail.js" defer></script>\n</head>'), 1),
    ("a baseline script without defer", edit(PAGE, "</head>", f'<script src="/assets/baseline/rail.js?v={BASELINE}"></script>\n</head>'), 1),
    ("a script from outside the baseline", edit(PAGE, "</head>", f'<script src="/assets/other.js?v={BASELINE}" defer></script>\n</head>'), 1),
    ("the retired install script", edit(PAGE, "</head>", '<script src="/js/install.js?v=20260101-1" defer></script>\n</head>'), 1),
    ("a baseline script under the old draft path", edit(PAGE, "</head>", f'<script src="/draft/assets/baseline/rail.js?v={BASELINE}" defer></script>\n</head>'), 1),
    ("select.js in an upper-case tag", edit(PAGE, "</head>", f'<SCRIPT SRC="{SELECT}" defer></SCRIPT>\n</head>'), 1),
    ("select.js with a space before the =", edit(PAGE, "</head>", f'<script src ="{SELECT}" defer></script>\n</head>'), 1),
    ("select.js after a > in a quoted value", edit(PAGE, "</head>", f'<script title=">" src="{SELECT}" defer></script>\n</head>'), 1),
    ("rail.js without defer in an upper-case tag", edit(PAGE, "</head>", f'<SCRIPT SRC="/assets/baseline/rail.js?v={BASELINE}"></SCRIPT>\n</head>'), 1),
    ("rail.js with its token and defer", edit(PAGE, "</head>", f'<script src="/assets/baseline/rail.js?v={BASELINE}" defer></script>\n</head>'), 0),
    ("the scheme.js tag missing", edit(PAGE, SCHEME + "\n", ""), 1),
    ("the scheme.js tag with defer", edit(PAGE, SCHEME, SCHEME.replace('"></script>', '" defer></script>')), 1),
    ("the scheme.js tag with async", edit(PAGE, SCHEME, SCHEME.replace('"></script>', '" async></script>')), 1),
    ("the scheme.js tag with src before data-cfasync", edit(PAGE, SCHEME,
        f'<script src="/assets/baseline/scheme.js?v={BASELINE}" data-cfasync="false"></script>'), 1),
    ("the scheme.js tag after the first stylesheet", both(edit(PAGE, SCHEME + "\n", ""),
        edit(PAGE, "</head>", SCHEME + "\n</head>")), 1),
    ("the scheme.js tag twice", edit(PAGE, SCHEME, SCHEME + SCHEME), 1),
    ("a second scheme.js with defer", edit(PAGE, "</head>",
        f'<script src="/assets/baseline/scheme.js?v={BASELINE}" defer></script>\n</head>'), 1),
    ("a second scheme.js in upper case with a character reference", edit(PAGE, "</head>",
        f'<SCRIPT SRC="/assets/baseline/sch&#101;me.js?v={BASELINE}" defer></SCRIPT>\n</head>'), 1),
    ("a second scheme.js with spaces around =", edit(PAGE, "</head>",
        f'<script src = "/assets/baseline/scheme.js?v={BASELINE}" defer></script>\n</head>'), 1),
    ("an upper-case stylesheet before the scheme.js tag", edit(PAGE, SCHEME,
        f'<LINK REL="stylesheet" HREF="/assets/baseline/fonts.css?v={BASELINE}">\n' + SCHEME), 1),
    ("a stylesheet before the scheme.js tag as the first of 2 rel attributes", edit(PAGE, SCHEME,
        f'<LINK REL="stylesheet" REL="icon" HREF="/assets/baseline/fonts.css?v={BASELINE}">\n' + SCHEME), 1),
    ("the scheme.js tag and the stylesheets moved into the body, in order", into_body(SCHEME), 1),
    ("the stylesheets moved into the body, after the scheme.js tag", into_body(FONTS), 1),
    ("the scheme.js tag and the stylesheets in a second head inside the body", into_body(SCHEME, "<head>\n", "</head>\n"), 1),
    ("a later stylesheet moved into the body, after the first", into_body(LATER), 1),
    ("a later stylesheet in upper case at the end of the body", edit(PAGE, "</body>",
        f'<LINK REL="stylesheet" HREF="/assets/baseline/baseline.css?v={BASELINE}">\n</body>'), 1),
    ("a later stylesheet in a second head after the body", both(edit(PAGE, LATER + "\n", ""),
        edit(PAGE, "</body>\n", "</body>\n<head>\n" + LATER + "\n</head>\n")), 1),
    # HTML5 ends the head at text other than whitespace, a start tag a head may not hold, or </br>, and keeps a
    # self-closing title open, so all after it is its text; the loads after such a point are not in the head. A
    # comment and whitespace leave it open.
    ("text before the scheme.js tag", edit(PAGE, SCHEME, "x\n" + SCHEME), 1),
    ("a div before the scheme.js tag", edit(PAGE, SCHEME, "<div></div>\n" + SCHEME), 1),
    ("</br> before the scheme.js tag", edit(PAGE, SCHEME, "</br>\n" + SCHEME), 1),
    ("a self-closing title before the scheme.js tag, and no </head>", both(
        edit(PAGE, SCHEME, "<title/>" + SCHEME), edit(PAGE, "</head>\n", "")), 1),
    ("a comment and whitespace before the scheme.js tag", edit(PAGE, SCHEME, "<!-- x -->\n \t\n" + SCHEME), 0),
    ("a self-closing nav.nav before the switch", edit(PAGE, '<button class="scheme"', '<nav class="nav"/><button class="scheme"'), 1),
    ("a second element with data-scheme-toggle, a button in the content", edit(PAGE, "</main>",
        '<p><button class="scheme" type="button" data-scheme-toggle hidden><span class="vh">Dark mode</span></button></p></main>'), 1),
    ("fonts.css loaded only inside a comment", edit(PAGE, FONTS, "<!--" + FONTS + "-->"), 1),
    ("rail.js with another attribute", edit(PAGE, "</head>",
        f'<script src="/assets/baseline/rail.js?v={BASELINE}" type="module" defer></script>\n</head>'), 1),
    # The rule pin reads only the 3 baseline stylesheets, so the page loads no other, and the gate counts the
    # stylesheet links of the page. The site has no stylesheet of its own: the gate refuses the address
    # assets/site.css anywhere in the text of the page, in any letter case, and the file site/assets/site.css, also
    # as a link that leads nowhere, whatever the page holds.
    ("a link to site.css as tools/build-site.py would write it, a 4th stylesheet link",
        edit(PAGE, "</head>", SITE_LINK + "\n</head>"),
        (1, (OWN_SHEET, OTHER_SHEET, SHEET_COUNT, "a link may load '/assets/site.css?v=0123456789ab', " + OUTSIDE_PIN))),
    ("a link to site.css without a content token", edit(PAGE, "</head>", '<link rel="stylesheet" href="/assets/site.css?w=1">\n</head>'),
        (1, (OWN_SHEET, OTHER_SHEET, SHEET_COUNT, "a link may load '/assets/site.css?w=1', " + OUTSIDE_PIN))),
    ("a link to SITE.CSS in upper case", edit(PAGE, "</head>", SITE_LINK.replace("site.css", "SITE.CSS") + "\n</head>"),
        (1, (OWN_SHEET, OTHER_SHEET, SHEET_COUNT, "a link may load '/assets/SITE.CSS?v=0123456789ab', " + OUTSIDE_PIN))),
    ("the link to site.css in place of the link to fonts.css, 3 stylesheet links", edit(PAGE, FONTS, SITE_LINK),
        (1, (OWN_SHEET, OTHER_SHEET, "no stylesheet link starts", "a link may load '/assets/site.css?v=0123456789ab', " + OUTSIDE_PIN))),
    ("the link to site.css only inside a comment", edit(PAGE, "</head>", "<!--" + SITE_LINK + "-->\n</head>"),
        (1, (OWN_SHEET, OTHER_SHEET))),
    ("the address assets/site.css as text in a comment", edit(PAGE, "</head>", "<!-- /assets/site.css -->\n</head>"),
        (1, (Whole("site/install/index.html: " + OWN_SHEET + "; the site has none, and the rule pin reads only the 3 "
                   "baseline stylesheets."),))),
    ("a file site/assets/site.css that no page links", create("site/assets/site.css", ".where { display: none; }\n"),
        (1, (OWN_SHEET_FILE,))),
    ("a link site/assets/site.css that leads nowhere", link("site/assets/site.css", "nowhere.css"),
        (1, (OWN_SHEET_FILE,))),
    ("a 2nd link to fonts.css, as the first is written, a 4th stylesheet link", edit(PAGE, FONTS, FONTS + "\n" + FONTS),
        (1, (SHEET_COUNT,))),
    ("a 4th stylesheet, from /assets/", edit(PAGE, "</head>", '<link rel="stylesheet" href="/assets/extra.css?v=0123456789ab">\n</head>'),
        (1, OTHER_SHEET)),
    ("another baseline stylesheet", edit(PAGE, "</head>",
        f'<link rel="stylesheet" href="/assets/baseline/print.css?v={BASELINE}">\n</head>'), (1, OTHER_SHEET)),
    ("a baseline stylesheet with a media attribute", edit(PAGE, LATER, LATER.replace('">', '" media="all">')),
        (1, OTHER_SHEET)),
    # As for scripts, the text match also finds a tag that the parser reads as a comment or as text.
    ("another stylesheet only inside a comment", edit(PAGE, "</head>",
        '<!--<link rel="stylesheet" href="/assets/extra.css?w=1">-->\n</head>'), (1, (OTHER_SHEET,))),
    ("a link to site.css without a token beside one with a token inside a comment", edit(PAGE, "</head>",
        '<!--<link rel="stylesheet" href="/assets/site.css?v=0123456789ab">--><link rel="stylesheet" href="/assets/site.css?w=1">\n</head>'),
        (1, OWN_SHEET)),
    # Until PR 218 this was a named residual: the gate matched the tag as text, so a tag in a comment counted.
    ("the tokened baseline.css tag only in a comment", decoy(PAGE), 1),
    ("the install page missing", remove(PAGE), 3),
    ("the headers file missing", remove(HEADERS), 3),
    ("a policy on another rule", edit(HEADERS, "/sitemap.xml\n", "/sitemap.xml\n  Content-Security-Policy: default-src 'none'\n"), 1),
    # Under a pattern for which reaches_page() is False, only the branches for X-Content-Security-Policy and for a
    # detached policy refuse these lines.
    ("an X-Content-Security-Policy line on the sitemap only",
        edit(HEADERS, "/sitemap.xml\n", "/sitemap.xml\n  X-Content-Security-Policy: default-src 'none'\n"),
        (1, "names X-Content-Security-Policy under /sitemap.xml; only Content-Security-Policy carries the policy")),
    ("the policy detached on the sitemap only", edit(HEADERS, "/sitemap.xml\n", "/sitemap.xml\n  ! Content-Security-Policy\n"),
        (1, "detaches Content-Security-Policy under /sitemap.xml; only /draft/* may detach it")),
    ("the site-wide policy widened", edit(HEADERS, "frame-ancestors 'none'" + NEXT_RULE, "frame-ancestors 'none'; worker-src *" + NEXT_RULE), 1),
    ("the site-wide policy gaining unsafe-eval", edit(HEADERS,
        "Cross-Origin-Opener-Policy: same-origin\n  Content-Security-Policy: default-src 'none'; script-src 'self' 'unsafe-inline'",
        "Cross-Origin-Opener-Policy: same-origin\n  Content-Security-Policy: default-src 'none'; script-src 'self' 'unsafe-inline' 'unsafe-eval'"), 1),
    ("the site-wide policy allowing data: images", edit(HEADERS, "frame-ancestors 'none'" + NEXT_RULE,
        "frame-ancestors 'none'; img-src 'self' data:" + NEXT_RULE), 1),
    ("a lower-case header name on a wider site-wide policy",
        edit(HEADERS, SITE_CSP, "  content-security-policy: default-src *" + NEXT_RULE), 1),
    ("a comment decoy above a wider site-wide policy", lambda root: (
        edit(HEADERS, SITE_LINE, f"# Content-Security-Policy: {SHARED_CSP}\n" + SITE_LINE)(root),
        edit(HEADERS, SITE_CSP, "  Content-Security-Policy: default-src *" + NEXT_RULE)(root))[-1], 1),
    ("an X-Content-Security-Policy decoy beside a wider site-wide policy",
        edit(HEADERS, SITE_CSP, f"  X-Content-Security-Policy: {SHARED_CSP}\n  Content-Security-Policy: default-src *" + NEXT_RULE), 1),
    ("an X-Content-Security-Policy line beside the shared policy",
        edit(HEADERS, SITE_CSP, f"  X-Content-Security-Policy: {SHARED_CSP}\n" + SITE_CSP), 1),
    ("the site-wide policy set twice", edit(HEADERS, SITE_CSP, f"  Content-Security-Policy: {SHARED_CSP}\n" + SITE_CSP), 1),
    ("the site-wide policy missing", edit(HEADERS, SITE_CSP, NEXT_RULE.lstrip("\n")), 1),
    ("the /* rule detaching its own policy after setting it",
        edit(HEADERS, SITE_CSP, f"  Content-Security-Policy: {SHARED_CSP}\n  ! Content-Security-Policy" + NEXT_RULE), 1),
    ("the headers gate missing", lambda root: (root / "tools/check-headers.py").unlink(), 3),
    ("the inline-code gate missing", lambda root: (root / "tools/check-inline-code.py").unlink(), 3),
    ("/install/* detaching the policy", append(HEADERS, "\n/install/*\n  ! Content-Security-Policy\n"), 1),
    ("a staged /draft/* rule with its own detach", append(HEADERS, DRAFT_RULE), 0),
    # A Link header can load a stylesheet that the rule pin does not read; the gate reads no value, so it refuses all.
    ("a Link header that loads a stylesheet",
        append(HEADERS, "\n/install/*\n  Link: </assets/site.css>; rel=stylesheet\n"), (1, LINK_SET)),
    ("a lower-case link header that only preloads a stylesheet, on every page",
        edit(HEADERS, SITE_LINE, SITE_LINE + "\n  link: </assets/baseline/fonts.css>; rel=preload; as=style"),
        (1, LINK_SET)),
    # Under a URL pattern that the gate reads as able to match an install page, /* included, only the headers and values
    # of INSTALL_HEADERS may appear, and no detach; the gate reads a pattern from its text alone and fails closed
    # (reaches_install).
    ("a Refresh header that sends the reader away from the install page",
        append(HEADERS, "\n/install/*\n  Refresh: 0; url=/\n"), (1, INSTALL_HEADER)),
    ("a Link header under a folded family page's address", append(HEADERS, "\n/install/claude/\n  Link: </>; rel=preload\n"),
        (1, INSTALL_HEADER)),
    ("a Content-Disposition header under /INSTALL/*",
        append(HEADERS, '\n/INSTALL/*\n  Content-Disposition: attachment; filename="install.html"\n'), (1, INSTALL_HEADER)),
    ("a Refresh header on every page", edit(HEADERS, SITE_LINE, SITE_LINE + "\n  Refresh: 0; url=/"), (1, INSTALL_HEADER)),
    ("a Refresh header under a placeholder", append(HEADERS, "\n/:page/*\n  Refresh: 0; url=/\n"), (1, INSTALL_HEADER)),
    ("a Refresh header under /./install/*", append(HEADERS, "\n/./install/*\n  Refresh: 0; url=/\n"),
        (1, INSTALL_HEADER)),
    ("a Refresh header under a full URL", append(HEADERS, "\nhttps://cleanlanguage.ai/install/*\n  Refresh: 0; url=/\n"),
        (1, INSTALL_HEADER)),
    ("X-Frame-Options with another value on every page",
        edit(HEADERS, SITE_LINE, "/*\n  X-Frame-Options: SAMEORIGIN"), (1, INSTALL_HEADER)),
    ("a second /* rule detaching a header", append(HEADERS, "\n/*\n  ! Cross-Origin-Opener-Policy\n"),
        (1, INSTALL_HEADER)),
    ("a Refresh header on the sitemap only", edit(HEADERS, "/sitemap.xml\n", "/sitemap.xml\n  Refresh: 0; url=/\n"), 0),
    ("a Refresh header on a download only, under a full URL",
        append(HEADERS, "\nhttps://cleanlanguage.ai/downloads/cleanlanguage-instructions.md\n  Refresh: 0; url=/\n"), 0),
    # No rule of site/_redirects may have a source that can match an install page, read as reaches_install reads a
    # pattern of site/_headers: a redirect sends the reader away, and a rewrite (200) serves other content there. The
    # only exception is the 301 of each folded family page, "/install/<family> /install/ 301" and
    # "/install/<family>/ /install/ 301", each exactly once (the gate's INSTALL_REDIRECTS), which the committed
    # site/_redirects holds in full; an 11th rule into /install/, from any source, a rewrite of 1 of the 10, a
    # duplicate of 1, a 301 of 1 to another destination and a file without all 10 each fail.
    ("a redirect from every install page to the home page", append(REDIRECTS, "/install/* / 302\n"),
        (1, "site/_redirects line 53 has the source /install/*, " + REDIRECT)),
    ("a rewrite of a folded family page to the home page", append(REDIRECTS, "/install/claude/ / 200\n"), (1, REDIRECT)),
    ("an 11th redirect into /install/", append(REDIRECTS, "/install/perplexity/ /install/ 301\n"),
        (1, "site/_redirects line 53 has the source /install/perplexity/, " + REDIRECT)),
    ("an 11th redirect into /install/, its source without the trailing slash",
        append(REDIRECTS, "/install/perplexity /install/ 301\n"),
        (1, "site/_redirects line 53 has the source /install/perplexity, " + REDIRECT)),
    ("a duplicate of a folded family page's 301 without the trailing slash",
        append(REDIRECTS, "/install/claude /install/ 301\n"),
        (1, "site/_redirects line 53 has the source /install/claude, " + REDIRECT)),
    ("a rewrite of a folded family page without the trailing slash to /install/",
        append(REDIRECTS, "/install/claude /install/ 200\n"), (1, ONLY_FOLDED)),
    ("a rewrite of a folded family page to /install/", append(REDIRECTS, "/install/claude/ /install/ 200\n"),
        (1, ONLY_FOLDED)),
    ("a duplicate of a folded family page's 301", append(REDIRECTS, "/install/claude/ /install/ 301\n"),
        (1, "site/_redirects line 53 has the source /install/claude/, " + REDIRECT)),
    ("a folded family page's 301 to another destination", append(REDIRECTS, "/install/claude/ / 301\n"),
        (1, ONLY_FOLDED)),
    ("a folded family page's 301 with a 4th field", append(REDIRECTS, "/install/claude/ /install/ 301 x\n"),
        (1, ONLY_FOLDED)),
    # Every moved page path gets a 301 kept indefinitely, so each of the 5 folded family pages' 301s is required
    # exactly once in each of its 2 spellings, and no other rule may have a destination that reaches_install reads, failing closed, as able to
    # reach the install page or a path under it, whatever its source and status and in any spelling: no trailing
    # slash, a fragment or a query, a subpath, a 200 rewrite of a path under it, a full URL on a host, another
    # letter case and a double slash among them.
    ("a folded family page's 301 removed", edit(REDIRECTS, "/install/claude/ /install/ 301\n", ""),
        (1, 'site/_redirects does not hold "/install/claude/ /install/ 301"')),
    ("a folded family page's 301 without the trailing slash removed",
        edit(REDIRECTS, "/install/claude /install/ 301\n", ""),
        (1, 'site/_redirects does not hold "/install/claude /install/ 301"')),
    ("the 5 folded family pages' 301s removed", strip_install_redirects,
        (1, 'site/_redirects does not hold "/install/other-ai/ /install/ 301"')),
    ("the 5 folded family pages' 301s removed, read for a spelling without the trailing slash",
        strip_install_redirects, (1, 'site/_redirects does not hold "/install/other-ai /install/ 301"')),
    ("a 301 into /install/ from a source outside it", append(REDIRECTS, "/setup/ /install/ 301\n"),
        (1, "and the destination /install/, " + DEST)),
    ("a rewrite into /install/ from a source outside it", append(REDIRECTS, "/setup/ /install/ 200\n"),
        (1, "and the destination /install/, " + DEST)),
    ("a 301 into /install, the page without its trailing slash", append(REDIRECTS, "/setup/ /install 301\n"),
        (1, "and the destination /install, " + DEST)),
    ("a 301 into /install/#claude, the page with a fragment", append(REDIRECTS, "/setup/ /install/#claude 301\n"),
        (1, "and the destination /install/#claude, " + DEST)),
    ("a 301 into /install/?x=1, the page with a query", append(REDIRECTS, "/setup/ /install/?x=1 301\n"),
        (1, "and the destination /install/?x=1, " + DEST)),
    ("a 301 into /install/claude/, a path under the page", append(REDIRECTS, "/setup/ /install/claude/ 301\n"),
        (1, "and the destination /install/claude/, " + DEST)),
    ("a rewrite into /install/index.html, the page's file", append(REDIRECTS, "/setup/ /install/index.html 200\n"),
        (1, "and the destination /install/index.html, " + DEST)),
    ("a 301 into the page as a full URL on this site",
        append(REDIRECTS, "/setup/ https://cleanlanguage.ai/install/ 301\n"),
        (1, "and the destination https://cleanlanguage.ai/install/, " + DEST)),
    ("a 301 into /INSTALL/, the page in another letter case", append(REDIRECTS, "/setup/ /INSTALL/ 301\n"),
        (1, "and the destination /INSTALL/, " + DEST)),
    ("a 301 into //install/, the page behind a double slash", append(REDIRECTS, "/setup/ //install/ 301\n"),
        (1, "and the destination //install/, " + DEST)),
    ("a redirect under a placeholder", append(REDIRECTS, "/:page/* / 301\n"), (1, REDIRECT)),
    ("a redirect from /INSTALL to the home page, indented", append(REDIRECTS, "  /INSTALL / 302\n"), (1, REDIRECT)),
    ("a redirect from every page", edit(REDIRECTS, "/claude/download ", "/* / 302\n/claude/download "), (1, REDIRECT)),
    ("a redirect between 2 downloads", append(REDIRECTS, "/downloads/old.md /downloads/cleanlanguage-instructions.md 301\n"), 0),
    ("a redirect from the install pages only in a comment", append(REDIRECTS, "# /install/* / 302\n"), 0),
    ("the redirects file missing", remove(REDIRECTS), 3),
    ("the baseline pin missing", remove(".baseline/pin.toml"), (3, PIN_UNREAD)),
    ("the baseline pin malformed", edit(".baseline/pin.toml", 'version = "', 'version = "x'), (3, PIN_UNREAD)),
    # Nor may a source, or a pattern of site/_headers, match a file the install page loads: each sits under a first
    # segment of LOADED_SEGMENTS (assets and images), in any letter case.
    ("a rewrite of baseline.css to fonts.css",
        append(REDIRECTS, "/assets/baseline/baseline.css /assets/baseline/fonts.css 200\n"),
        (1, "site/_redirects line 53 has the source /assets/baseline/baseline.css, " + REDIRECT)),
    ("a redirect of copy.js to rail.js", append(REDIRECTS, "/assets/baseline/copy.js /assets/baseline/rail.js 302\n"),
        (1, REDIRECT)),
    ("a redirect of every asset, in capitals", append(REDIRECTS, "/ASSETS/* / 302\n"), (1, REDIRECT)),
    ("a redirect of a pinned logo under a full URL",
        append(REDIRECTS, "https://cleanlanguage.ai/assets/baseline/logos/cleanlanguage.svg /x.svg 302\n"),
        (1, REDIRECT)),
    ("a redirect of the rail's img under a full URL",
        append(REDIRECTS, "https://cleanlanguage.ai/images/icons/cleanlanguage-medal.webp /x.webp 302\n"),
        (1, REDIRECT)),
    ("a redirect of every icon", append(REDIRECTS, "/images/icons/* /assets/baseline/logos/aiqt.svg 301\n"),
        (1, NOT_EXACT)),
    ("a redirect of the rail's img to the pinned logo, beside the whole unhosted site",
        both(whole_site,
             append(REDIRECTS, "/images/icons/cleanlanguage-medal.webp /assets/baseline/logos/cleanlanguage.svg 301\n")),
        (1, "has the source /images/icons/cleanlanguage-medal.webp, at or above which "
            "site/images/icons/cleanlanguage-medal.webp exists, " + OCCUPIED)),
    # images is 1 of LOADED_SEGMENTS since the page loads its icons from it, so a rule for an unused path there passes
    # only as 1 under assets does.
    ("a redirect of an image the install page does not load, under images",
        append(REDIRECTS, "/images/old.png /images/cleanlanguage-card.png 301\n"),
        (1, "site/_redirects line 53 has the source /images/old.png, " + TARGET
            + "its destination /images/cleanlanguage-card.png is not under /assets/baseline/logos/")),
    ("a Cache-Control header on the icons",
        append(HEADERS, "\n/images/icons/*\n  Cache-Control: public, max-age=604800\n"), (1, INSTALL_HEADER)),
    ("a second header on the earlier link card, under images",
        append(HEADERS, "\n/images/cleanlanguage-card.png\n  X-Robots-Tag: noindex\n"), (1, INSTALL_HEADER)),
    ("a Content-Type header on the stylesheets",
        append(HEADERS, "\n/assets/baseline/*.css\n  Content-Type: text/plain\n"), (1, INSTALL_HEADER)),
    # Under LOADED_SEGMENTS a rule of site/_redirects passes only when its source is an exact path that nothing under
    # site/ occupies and that lies beneath no file, compared in any letter case, and it sends that source with the
    # status 301 to a file under /assets/baseline/logos/ that tools/check-baseline-pin.py pins, as written, with no
    # further field.
    ("1 exact redirect of a dropped logo, after the 30 release lines alone",
        write(REDIRECTS, RELEASE_LINES + "/assets/baseline/logos/aiqt-card.svg /assets/baseline/logos/aiqt.svg 301\n"),
        0),
    ("the unhosted redirects with all 22 logo lines, beside the whole unhosted site", whole_site, 0),
    ("a redirect of every asset", append(REDIRECTS, "/assets/* /assets/baseline/logos/aiqt.svg 302\n"),
        (1, "site/_redirects line 53 has the source /assets/*, " + REDIRECT)),
    ("a redirect of every logo", append(REDIRECTS, "/assets/baseline/logos/* /assets/baseline/logos/aiqt.svg 301\n"),
        (1, NOT_EXACT)),
    ("a redirect of every logo under a placeholder",
        append(REDIRECTS, "/assets/baseline/logos/:name /assets/baseline/logos/aiqt.svg 301\n"), (1, NOT_EXACT)),
    ("a redirect with a wildcard inside a segment",
        append(REDIRECTS, "/assets/baseline/logos/aiqt-*.svg /assets/baseline/logos/aiqt.svg 301\n"), (1, NOT_EXACT)),
    ("a redirect with a splat", append(REDIRECTS, "/assets/baseline/logos/old/* /assets/baseline/logos/:splat 301\n"),
        (1, NOT_EXACT)),
    # A placeholder at the start of a segment that is not the last, which can match baseline.css's own folder.
    ("a redirect of baseline.css under a placeholder in a segment that is not the last",
        append(REDIRECTS, "/assets/:d/baseline.css /assets/baseline/logos/aiqt.svg 301\n"),
        (1, "site/_redirects line 53 has the source /assets/:d/baseline.css, " + NOT_EXACT)),
    # A placeholder as the whole of a segment after a segment of 7 or more characters, and a splat that ends a segment
    # of 21, each in place of 2 or more characters of the path of the font that the install page loads through
    # site/assets/baseline/fonts.css.
    ("a redirect of the loaded font under a placeholder after a segment of 7 or more characters",
        append(REDIRECTS, "/assets/baseline/:d/dancing-script-wght-normal.ttf /assets/baseline/logos/aiqt.svg 301\n"),
        (1, "has the source /assets/baseline/:d/dancing-script-wght-normal.ttf, " + NOT_EXACT)),
    ("a redirect of the loaded font under a splat that ends a segment of 21 characters",
        append(REDIRECTS, "/assets/baseline/fonts/dancing-script-wght-* /assets/baseline/logos/aiqt.svg 301\n"),
        (1, "has the source /assets/baseline/fonts/dancing-script-wght-*, " + NOT_EXACT)),
    # A placeholder whose name no segment under site/assets/ ends in, :x or :zz, and a splat with 1 more, **, each as
    # the whole of a segment after a segment of 7 or more characters, in place of the folder of that font.
    *[(f"a redirect of the loaded font under {text} as the whole of a segment after a segment of 7 or more characters",
       append(REDIRECTS, f"/assets/baseline/{text}/dancing-script-wght-normal.ttf "
                         "/assets/baseline/logos/aiqt.svg 301\n"),
       (1, f"has the source /assets/baseline/{text}/dancing-script-wght-normal.ttf, " + NOT_EXACT))
      for text in (":x", ":zz", "**")],
    ("a redirect of a logo that the copy holds, beside the whole unhosted site",
        both(whole_site,
             append(REDIRECTS, "/assets/baseline/logos/cleanlanguage.svg /assets/baseline/logos/aiqt.svg 301\n")),
        (1, "has the source /assets/baseline/logos/cleanlanguage.svg, at or above which "
            "site/assets/baseline/logos/cleanlanguage.svg exists, " + OCCUPIED)),
    ("a redirect of a logo that the copy holds, in another letter case, beside the whole unhosted site",
        both(whole_site,
             append(REDIRECTS, "/Assets/Baseline/Logos/CleanLanguage.SVG /assets/baseline/logos/aiqt.svg 301\n")),
        (1, "at or above which site/assets/baseline/logos/cleanlanguage.svg exists, " + OCCUPIED)),
    ("a redirect of baseline.css in capitals", append(REDIRECTS, "/ASSETS/BASELINE/BASELINE.CSS / 302\n"),
        (1, TARGET + "its status is 302, not 301")),
    # 12 cases of the 5 conditions on what follows the source (target_problem()), at least 1 for each, each with an
    # exact source that nothing in the copy occupies, so that only its condition fails the rule.
    ("a dropped logo sent to another host", target("https://other.example/x.svg 301"),
        (1, "site/_redirects line 53 has the source /assets/baseline/logos/aiqt-zz.svg, " + TARGET
            + "its destination https://other.example/x.svg is not a path from the site's root")),
    ("a dropped logo sent to a pinned logo under a full URL",
        target("https://cleanlanguage.ai/assets/baseline/logos/aiqt.svg 301"),
        (1, TARGET + "its destination https://cleanlanguage.ai/assets/baseline/logos/aiqt.svg is not a path")),
    ("a dropped logo sent to a pinned file that is not a logo", target("/assets/baseline/select.js 301"),
        (1, TARGET + "its destination /assets/baseline/select.js is not under /assets/baseline/logos/")),
    ("a dropped logo sent to an unpinned logo name", target("/assets/baseline/logos/aiqt-card.svg 301"),
        (1, TARGET + "its destination /assets/baseline/logos/aiqt-card.svg is not 1 of the files that "
            "tools/check-baseline-pin.py pins")),
    ("a dropped logo sent to a pinned logo's name in another letter case", target("/assets/baseline/logos/AIQT.svg 301"),
        (1, TARGET + "its destination /assets/baseline/logos/AIQT.svg is not 1 of the files")),
    ("a dropped logo sent to a pinned logo with a query", target("/assets/baseline/logos/aiqt.svg?x=1 301"),
        (1, TARGET + "its destination /assets/baseline/logos/aiqt.svg?x=1 is not a path from the site's root")),
    ("a dropped logo sent to a pinned logo with a fragment", target("/assets/baseline/logos/aiqt.svg#top 301"),
        (1, TARGET + "its destination /assets/baseline/logos/aiqt.svg#top is not a path from the site's root")),
    ("a dropped logo sent to a pinned logo through a .. segment",
        target("/assets/baseline/logos/../logos/aiqt.svg 301"),
        (1, TARGET + "its destination /assets/baseline/logos/../logos/aiqt.svg is not a path from the site's root")),
    ("a dropped logo sent to a pinned logo with a 4th field", target("/assets/baseline/logos/aiqt.svg 301 x"),
        (1, TARGET + "the number of its fields after its source is 3, not 2")),
    ("a dropped logo sent to a pinned logo with no status", target("/assets/baseline/logos/aiqt.svg"),
        (1, TARGET + "the number of its fields after its source is 1, not 2")),
    ("a dropped logo sent to a pinned logo with the status 302", target("/assets/baseline/logos/aiqt.svg 302"),
        (1, TARGET + "its status is 302, not 301")),
    ("a dropped logo sent to a pinned logo with the status 308", target("/assets/baseline/logos/aiqt.svg 308"),
        (1, TARGET + "its status is 308, not 301")),
    # Every other status of the HTTP redirect class, 300 to 307, the statuses 201 and 404, and texts that a reading of
    # the status as a number, or by its first 3 characters, could take for 301, or that marks 301 as forced, each with
    # an exact source that nothing in the copy occupies, so that only its status fails the rule: the gate passes the
    # text 301 and no other. reader_pin_problems() pins the code of target_problem().
    *[(f"a dropped logo sent to a pinned logo with the status {status}",
       target(f"/assets/baseline/logos/aiqt.svg {status}"), (1, TARGET + f"its status is {status}, not 301"))
      for status in ("300", "303", "304", "305", "306", "307", "201", "404", "0301", "3010", "301.0", "+301", "301!")],
    ("a rewrite of a dropped logo to a pinned logo", target("/assets/baseline/logos/aiqt.svg 200"),
        (1, TARGET + "its status is 200, not 301")),
    ("a dropped logo sent to a pinned logo with the status 301", target("/assets/baseline/logos/aiqt.svg 301"), 0),
    # The check holds no search of the site for the pages that load a source: a page that loads the source of a
    # passing rule is sent to a pinned logo, so it passes.
    ("a dropped logo that another page of the site loads",
        create("site/about/index.html", '<!doctype html>\n<img src="/assets/baseline/logos/AIQT-CARD.svg" alt="">\n'),
        0),
    # What occupies a source: a page there that Pages serves without its .html or .htm, in any letter case, and a folder
    # at its last segment; and a file above it in another letter case.
    ("a redirect of a page's address without its .html",
        both(create("site/assets/qzv.html", "<!doctype html>\n"), target("/assets/baseline/logos/aiqt.svg 301",
                                                                         "/assets/qzv")),
        (1, "at or above which site/assets/qzv.html exists, " + OCCUPIED)),
    ("a redirect of a page's address without its .HTM",
        both(create("site/assets/QZW.HTM", "<!doctype html>\n"), target("/assets/baseline/logos/aiqt.svg 301",
                                                                        "/assets/qzw")),
        (1, "at or above which site/assets/QZW.HTM exists, " + OCCUPIED)),
    ("a redirect of a folder's address",
        both(create("site/assets/qzf/keep.txt", "x\n"), target("/assets/baseline/logos/aiqt.svg 301", "/assets/qzf")),
        (1, "at or above which site/assets/qzf exists, " + OCCUPIED)),
    ("a redirect beneath an existing file in another letter case",
        target("/assets/baseline/logos/aiqt.svg 301", "/assets/baseline/BASELINE.CSS/old.svg"),
        (1, "at or above which site/assets/baseline/baseline.css exists, " + OCCUPIED)),
    # A source with a backslash is not an exact path, so the gate refuses it as that.
    ("a redirect with a backslash", append(REDIRECTS, "/assets/baseline/logos\\aiqt-old.svg /x.svg 301\n"),
        (1, NOT_EXACT)),
    # A file at the source, in its letter case or another, and a file above the source occupy it.
    ("a dropped logo that a file occupies", create("site/assets/baseline/logos/aiqt-card.svg", "<svg></svg>\n"),
        (1, "at or above which site/assets/baseline/logos/aiqt-card.svg exists, " + OCCUPIED)),
    ("a dropped logo that a file occupies in another letter case",
        create("site/assets/baseline/logos/AIQT-Card.svg", "<svg></svg>\n"),
        (1, "at or above which site/assets/baseline/logos/AIQT-Card.svg exists, " + OCCUPIED)),
    ("a redirect beneath an existing file",
        target("/assets/baseline/logos/aiqt.svg 301", "/assets/baseline/baseline.css/old.svg"),
        (1, "at or above which site/assets/baseline/baseline.css exists, " + OCCUPIED)),
    # A link occupies a source: at its path, whatever it points to, and at a leading part of its path, which the check
    # does not follow, even when it points to a folder that holds nothing at the rest of the path.
    ("a redirect beneath a link to a folder",
        both(link("site/assets/qzl", "baseline"), target("/assets/baseline/logos/aiqt.svg 301", "/assets/qzl/old.svg")),
        (1, "at or above which site/assets/qzl exists, " + OCCUPIED)),
    ("a redirect beneath a link that points to nothing",
        both(link("site/assets/qzn", "nothing"), target("/assets/baseline/logos/aiqt.svg 301", "/assets/qzn/old.svg")),
        (1, "at or above which site/assets/qzn exists, " + OCCUPIED)),
    ("a redirect of a link's address in another letter case, the link pointing to nothing",
        both(link("site/assets/qzd.svg", "nothing.svg"),
             target("/assets/baseline/logos/aiqt.svg 301", "/assets/QZD.svg")),
        (1, "at or above which site/assets/qzd.svg exists, " + OCCUPIED)),
    # An exact source may hold each character that the check allows in a segment: a capital, a digit, _ and ~.
    ("a dropped logo whose source holds capitals", target("/assets/baseline/logos/aiqt.svg 301", "/assets/QZ-OLD.svg"),
        0),
    ("a dropped logo whose source holds a digit", target("/assets/baseline/logos/aiqt.svg 301", "/assets/qz-old2.svg"),
        0),
    ("a dropped logo whose source holds _", target("/assets/baseline/logos/aiqt.svg 301", "/assets/qz_old.svg"), 0),
    ("a dropped logo whose source holds ~", target("/assets/baseline/logos/aiqt.svg 301", "/assets/qz~old.svg"), 0),
    # It may hold no other character: not +, which a path may hold, nor a letter or a digit outside ASCII.
    *((f"a dropped logo whose source holds {name}",
       target("/assets/baseline/logos/aiqt.svg 301", f"/assets/qz{char}old.svg"),
       (1, f"its segment qz{char}old.svg holds a character other than ASCII letters, digits"))
      for name, char in (("+", "+"), ("a letter outside ASCII, U+00E9", chr(0xE9)),
                         ("a digit outside ASCII, U+0663", chr(0x663)))),
    ("a redirect of a dropped logo under a full URL",
        append(REDIRECTS, "https://cleanlanguage.ai/assets/baseline/logos/aiqt-old.svg /x.svg 301\n"),
        (1, "it does not start with /, so it can carry a scheme and a host")),
    ("a redirect of a dropped logo with a trailing /",
        append(REDIRECTS, "/assets/baseline/logos/aiqt-old.svg/ /x.svg 301\n"), (1, "an empty segment or a trailing /")),
    ("a redirect with a . segment", append(REDIRECTS, "/assets/baseline/./logos/aiqt-old.svg /x.svg 301\n"),
        (1, 'it has the segment "."')),
    ("a redirect with a .. segment", append(REDIRECTS, "/assets/baseline/logos/../aiqt-old.svg /x.svg 301\n"),
        (1, 'it has the segment ".."')),
    # An interior empty segment fails path_segment() itself, so the source is read, failing closed, as able to
    # match the install page or a file the page loads, before the exact-path reading sees it.
    ("a redirect with an empty segment", append(REDIRECTS, "/assets//baseline/logos/aiqt-old.svg /x.svg 301\n"),
        (1, "able to match the install page or a file the page loads")),
    ("a redirect with a percent sign", append(REDIRECTS, "/assets/baseline/logos/aiqt%2Dold.svg /x.svg 301\n"),
        (1, NOT_EXACT)),
    ("a redirect with a question mark", append(REDIRECTS, "/assets/baseline/logos/aiqt-old.svg?a=1 /x.svg 301\n"),
        (1, NOT_EXACT)),
    ("a redirect with a number sign", append(REDIRECTS, "/assets/baseline/logos/aiqt-old.svg#a /x.svg 301\n"),
        (1, NOT_EXACT)),
    ("a header rule for the source of a committed logo redirect",
        append(HEADERS, "\n/assets/baseline/logos/aiqt-card.svg\n  X-Robots-Tag: noindex\n"), (1, INSTALL_HEADER)),
    # The gate ends a line of site/_redirects only at a line feed or at the end of the file, and a line that holds
    # another character at which a reading may end a line or a field fails, so a destination after such a character
    # cannot go unjudged.
    *break_cases(),
    # U+0080 and U+009F, of the control range U+007F to U+009F, each in a comment line, where no rule is read, so that
    # only the refusal of the character can fail the file.
    ("a comment line of site/_redirects that holds U+0080", append(REDIRECTS, "# note\x80\n"), (1, BREAK.format(0x80))),
    ("a comment line of site/_redirects that holds U+009F", append(REDIRECTS, "# note\x9f\n"), (1, BREAK.format(0x9F))),
    ("the unhosted redirects with a space and no other whitespace between fields",
        append(REDIRECTS, "/downloads/old2.md   /downloads/cleanlanguage-instructions.md   301\n"), 0),
    # A browser may request /favicon.ico from the site's root for any page without a link, so a redirect of that path
    # fails, in any letter case, whatever its destination and status. The gate reads the first segment of the source,
    # after any https:// and host, so a source below the file and a source on the site's own host fail too.
    ("a redirect of /favicon.ico to another host", append(REDIRECTS, "/favicon.ico https://other.example/x.ico 301\n"),
        (1, "site/_redirects line 53 has the source /favicon.ico, " + REQUESTED)),
    ("a rewrite of /FAVICON.ICO to another file", append(REDIRECTS, "/FAVICON.ICO /x.ico 200\n"),
        (1, "site/_redirects line 53 has the source /FAVICON.ICO, " + REQUESTED)),
    ("a redirect of /favicon.ico/x, a path below the file", append(REDIRECTS, "/favicon.ico/x /y 301\n"),
        (1, "site/_redirects line 53 has the source /favicon.ico/x, " + REQUESTED)),
    ("a redirect of https://cleanlanguage.ai/favicon.ico, the file on a host",
        append(REDIRECTS, "https://cleanlanguage.ai/favicon.ico /y 301\n"),
        (1, "site/_redirects line 53 has the source https://cleanlanguage.ai/favicon.ico, " + REQUESTED)),
    # Every src on the page must be a path under LOADED_SEGMENTS, the first segments that check 7 reads in each
    # header and redirect rule.
    ("the rail's img loaded from another first segment",
        edit(PAGE, 'src="/images/icons/cleanlanguage-medal.webp" alt="A document',
             'src="/downloads/cleanlanguage-card.png" alt="A document'), (1, OUTSIDE_LOADS)),
    ("the rail's img loaded from the earlier link card, a file under images that is no icon",
        edit(PAGE, 'src="/images/icons/cleanlanguage-medal.webp" alt="A document',
             'src="/images/cleanlanguage-card.png" alt="A document'), (1, OUTSIDE_PIN)),
    # A picture of the footer, which the outline does not hold, so that only the list of the icons refuses each.
    ("a row picture loaded from a file under images/icons/ that is no icon",
        edit(PAGE, 'src="/images/icons/aiqt-medal-row.png"', 'src="/images/icons/aiqt-medal-art.png"'),
        (1, "an img may load '/images/icons/aiqt-medal-art.png', " + OUTSIDE_PIN)),
    ("a row picture loaded from an icon in another letter case",
        edit(PAGE, 'src="/images/icons/aiqt-medal-row.png"', 'src="/images/icons/AIQT-medal-row.png"'),
        (1, "an img may load '/images/icons/AIQT-medal-row.png', " + OUTSIDE_PIN)),
    ("copy.js loaded by a relative path", edit(PAGE, 'src="/assets/baseline/copy.js', 'src="assets/baseline/copy.js'),
        (1, OUTSIDE_LOADS)),
    # No server entry point that Cloudflare Pages runs may exist (SERVER_ENTRIES).
    ("a Pages Function that redirects",
        create("functions/_middleware.js", 'export const onRequest = () => Response.redirect("https://example.com/", 302);\n'),
        (1, "functions " + SERVER_ENTRY)),
    ("a Worker in the output directory", create("site/_worker.js", "export default { fetch: () => new Response('') };\n"),
        (1, "site/_worker.js " + SERVER_ENTRY)),
    ("a Worker directory in the output directory", create("site/_worker.js/index.js", "export default {};\n"),
        (1, "site/_worker.js " + SERVER_ENTRY)),
    ("a Wrangler configuration in TOML", create("wrangler.toml", 'name = "x"\npages_build_output_dir = "./other"\n'),
        (1, "wrangler.toml " + SERVER_ENTRY)),
    ("a Wrangler configuration in JSON", create("wrangler.json", '{"pages_build_output_dir": "./other"}\n'),
        (1, "wrangler.json " + SERVER_ENTRY)),
    ("a Wrangler configuration in JSONC", create("wrangler.jsonc", '// x\n{"pages_build_output_dir": "./other"}\n'),
        (1, "wrangler.jsonc " + SERVER_ENTRY)),
    ("a root package.json with an install script", create("package.json", '{"scripts": {"install": "touch site/x"}}\n'),
        (1, "package.json " + SERVER_ENTRY)),
    ("a root runtime.txt", create("runtime.txt", "python-3.13.3\n"), (1, "runtime.txt " + SERVER_ENTRY)),
    ("a root requirements.txt", create("requirements.txt", "x==1.0\n"), (1, "requirements.txt " + SERVER_ENTRY)),
    ("a root Pipfile", create("Pipfile", '[packages]\nx = "*"\n'), (1, "Pipfile " + SERVER_ENTRY)),
    ("a root Gemfile", create("Gemfile", 'source "https://rubygems.org"\n'), (1, "Gemfile " + SERVER_ENTRY)),
    # Further cases of checks 1, 6 and 8. A </p> that closes no open p. 4 pieces of markup with an omitted end tag
    # at the end of main, which the end tag rule passes: the gate names what stands around the content and, since
    # the page then gives no div.doc that check 1 pins, the first node line of the outline; rule b refuses each of
    # the 2 tables too, as a 2nd table and for each tr that has none of the 3 forms of a row, the head row of the
    # page among them where the markup brings a 2nd thead. A src that the baseline
    # pin or the outline compare refuses. And a section, which the page tag pin refuses.
    ("a </p> with no p open directly in div.doc before the h1",
        edit(PAGE, HERO, "</p>" + HERO), (1, STRAY_P)),
    ("a one-cell table without </td>", edit(PAGE, "</main>", "<table><tr><td>Cell</tr></table></main>"),
        (1, (AROUND, NO_DOC, TABLE_COUNT.format(2), NO_FORM.format("td", '"Cell"')))),
    ("a table of p elements left open in each part", edit(PAGE, "</main>",
        "<table><caption><p>x</caption><thead><tr><th><p>y</tr></thead><tbody><tr><td><p>z</tr></tbody></table></main>"),
        (1, (AROUND, NO_DOC, TABLE_COUNT.format(2), NO_FORM.format("th, th, th", '"Assistant Use How"'),
             NO_FORM.format("th", '"y"'), NO_FORM.format("td", '"z"')))),
    ("a p left open in a div", edit(PAGE, "</main>", "<div><p>Note</div></main>"), (1, (AROUND, NO_DOC))),
    ("a list written <ul><li>a<li>b</ul>", edit(PAGE, "</main>", "<ul><li>a<li>b</ul></main>"),
        (1, (AROUND, NO_DOC))),
    ("the rail's img loaded through a .. segment",
        edit(PAGE, 'src="/images/icons/cleanlanguage-medal.webp" alt="A document',
             'src="/assets/../images/cleanlanguage-card.png" alt="A document'), (1, OUTSIDE_PIN)),
    ("the rail's img loaded through a . segment",
        edit(PAGE, 'src="/images/icons/cleanlanguage-medal.webp" alt="A document',
             'src="/images/./icons/cleanlanguage-medal.webp" alt="A document'), (1, OUTSIDE_PIN)),
    ("the rail's img loaded through an encoded .. segment",
        edit(PAGE, 'src="/images/icons/cleanlanguage-medal.webp" alt="A document',
             'src="/assets/%2e%2e/images/cleanlanguage-card.png" alt="A document'), (1, OUTSIDE_PIN)),
    ("copy.js loaded from a file outside the baseline pin",
        edit(PAGE, 'src="/assets/baseline/copy.js?v=', 'src="/assets/baseline/copy2.js?v='), (1, OUTSIDE_PIN)),
    ("the rail's img loaded from another pinned file",
        edit(PAGE, 'src="/images/icons/cleanlanguage-medal.webp" alt="A document',
             'src="/assets/baseline/logos/cleanlanguage-favicon.svg" alt="A document'), (1, OUTLINED)),
    ("the rail's img loaded from the logo that the page loaded before",
        edit(PAGE, 'src="/images/icons/cleanlanguage-medal.webp" alt="A document',
             'src="/assets/baseline/logos/cleanlanguage.svg" alt="A document'), (1, OUTLINED)),
    ("the rail's img loaded from another icon",
        edit(PAGE, 'src="/images/icons/cleanlanguage-medal.webp" alt="A document',
             'src="/images/icons/cleanlanguage-medal-row.png" alt="A document'), (1, OUTLINED)),
    ("a section at the end of main", edit(PAGE, "</main>", "<section></section></main>"),
        (1, "the page holds a section, " + PAGE_TAG)),
    ("a section in a hidden span at the end of main",
        edit(PAGE, "</main>", '<span hidden><section></section></span></main>'),
        (1, "the page holds a section, " + PAGE_TAG)),
    # Check 5 allows only the 2 svg elements of the exact light and dark switch, so a larger width on 1 fails.
    ("the switch's moon svg with a larger width",
        edit(PAGE, '<svg class="moon" viewBox="0 0 24 24" width="24"', '<svg class="moon" viewBox="0 0 24 24" width="3000"'),
        (1, SWITCH)),
    # Check 5 by a problem that only tools/check-inline-code.py gives: a javascript: URL in a link of the table.
    ("a javascript: URL as the address of the link of the row Claude Code",
        edit(PAGE, '<a href="#plugin">Plugin</a>', '<a href="javascript:void(0)">Plugin</a>'),
        (1, ("a javascript: URL in the href attribute of <a>; " + INLINE_CODE, OUTLINED,
             "the row Claude Code offers Plugin" + ROW_LINK + "javascript:void(0)"))),
    ("a meta refresh in the head of the install page", edit(PAGE, "</head>", REFRESH + "\n</head>"), (1, HEAD_PINNED)),
    ("a meta refresh in a noscript", edit(PAGE, "</head>", "<noscript>" + REFRESH + "</noscript>\n</head>"),
        (1, HEAD_PINNED)),
    ("a meta refresh only in a comment", edit(PAGE, "</head>", "<!--" + REFRESH + "-->\n</head>"), (1, HEAD_PINNED)),
    ("a meta refresh in capitals", edit(PAGE, "</head>", '<META HTTP-EQUIV="Refresh" CONTENT="0; URL=/">\n</head>'),
        (1, HEAD_PINNED)),
    ("a meta charset that also carries http-equiv refresh", edit(PAGE, '<meta charset="utf-8">',
        '<meta charset="utf-8" http-equiv="refresh" content="0; url=/">'), (1, HEAD_PINNED)),
    # The text match stops at the quoted ">", so only the parsed element shows this meta's http-equiv.
    ("a meta refresh behind a quoted greater-than sign", edit(PAGE, '<meta charset="utf-8">',
        '<meta charset="utf-8" title=">" http-equiv="refresh" content="0; url=/">'), (1, HEAD_PINNED)),
    ("a meta http-equiv default-style", edit(PAGE, "</head>",
        '<meta http-equiv="default-style" content="print">\n</head>'), (1, HEAD_PINNED)),
    ("a meta http-equiv content-security-policy on the install page", edit(PAGE, "</head>",
        '<meta http-equiv="content-security-policy" content="style-src \'none\'">\n</head>'), (1, HEAD_PINNED)),
    ("a base on the install page", edit(PAGE, "</head>", '<base href="/">\n</head>'),
        (1, '<base href="/"> is not 1 of the meta, link and base elements')),
    ("a viewport with another value", edit(PAGE, "width=device-width, initial-scale=1", "width=4000"),
        (1, HEAD_PINNED)),
    ("a meta charset with another value", edit(PAGE, '<meta charset="utf-8">', '<meta charset="windows-1252">'),
        (1, HEAD_PINNED)),
    ("a meta color-scheme on the install page", edit(PAGE, "</head>", '<meta name="color-scheme" content="dark">\n</head>'),
        (1, HEAD_PINNED)),
    ("a link with rel prerender to the home page", edit(PAGE, "</head>", '<link rel="prerender" href="/">\n</head>'),
        (1, HEAD_PINNED)),
    ("a tab icon with a further attribute", edit(PAGE, 'sizes="16x16">', 'sizes="16x16" media="print">'),
        (1, HEAD_PINNED)),
    ("a tab icon with another size", edit(PAGE, 'sizes="16x16">', 'sizes="any">'), (1, HEAD_PINNED)),
    ("a tab icon of 1 size at the address of another",
        edit(PAGE, 'href="/images/icons/cleanlanguage-medal-tab-16.png"', 'href="/images/icons/cleanlanguage-medal-tab-32.png"'),
        (1, HEAD_PINNED)),
    ("a tab icon at the address of the favicon that the page linked before",
        edit(PAGE, 'href="/images/icons/cleanlanguage-medal-tab-16.png"',
             'href="/assets/baseline/logos/cleanlanguage-favicon.svg"'), (1, HEAD_PINNED)),
    # Each of the 2 icon links that the page carried before, in a case of its own, so that each fails by its own line.
    ("the tab icon link that the page carried before", edit(PAGE, "</head>",
        '<link rel="icon" href="/assets/baseline/logos/cleanlanguage-favicon.svg" type="image/svg+xml">\n</head>'),
        (1, '<link rel="icon" href="/assets/baseline/logos/cleanlanguage-favicon.svg" type="image/svg+xml"> is not 1 '
            "of the meta, link and base elements")),
    ("the touch icon link that the page carried before", edit(PAGE, "</head>",
        '<link rel="apple-touch-icon" href="/assets/baseline/logos/cleanlanguage-touch.png">\n</head>'),
        (1, '<link rel="apple-touch-icon" href="/assets/baseline/logos/cleanlanguage-touch.png"> is not 1 of the '
            "meta, link and base elements")),
    ("an icon link to /favicon.ico", edit(PAGE, "</head>", '<link rel="icon" href="/favicon.ico">\n</head>'),
        (1, (HEAD_PINNED, OUTSIDE_PIN))),
    ("the install page with another description and modified date", both(
        edit(PAGE, '<meta name="description" content="', '<meta name="description" content="New. '),
        lambda root: edit(PAGE, span_of(root, PAGE, MODIFIED, '">'), MODIFIED + '2000-01-01">')(root)), 0),
    # The shape rules of release_record(): each malformed site-src/release.json stops the gate with exit 3 before
    # any result line.
    ("site-src/release.json missing", remove(RELEASE_JSON), (3, "site-src/release.json cannot be read as a file")),
    ("site-src/release.json that is not UTF-8",
        lambda root: (root / RELEASE_JSON).write_bytes(b"\xff"), (3, "site-src/release.json could not be read")),
    ("site-src/release.json that is not valid JSON", write(RELEASE_JSON, "{"),
        (3, "site-src/release.json is not valid JSON")),
    ("site-src/release.json that is not a JSON object", write(RELEASE_JSON, '"1.0.99"'),
        (3, "site-src/release.json is not a JSON object")),
    # The first of the 2 members is the added one, so json.loads() alone would keep the committed version after it
    # and the gate would read the committed record.
    ("site-src/release.json with a member name written twice",
        edit(RELEASE_JSON, "{", '{"version": "9.9.9", '),
        (3, "site-src/release.json is not valid JSON with each member name once in its object: the member name "
            "'version' appears twice in 1 object")),
    ("site-src/release.json with a version with a leading zero",
        set_release("01.0.99", "0" * 64), (3, "is not X.Y.Z with no leading zero")),
    ("site-src/release.json with a tag that does not match its version",
        write(RELEASE_JSON, f'{{"version": "{SITE_VERSION}", "tag": "v9.9.9", "checksum": "{"0" * 64}"}}'),
        (3, f"tag 'v9.9.9' is not v{SITE_VERSION}")),
    ("site-src/release.json with an upper-case checksum digit",
        set_release(SITE_VERSION, "A" + "0" * 63), (3, "is not a 64 character lower-case SHA-256")),
    ("site-src/release.json with a near-placeholder checksum",
        set_release(SITE_VERSION, "0" * 63 + "1"), (3, "is not the zero placeholder but has 63")),
    # The normalization rules of path_segment() and decoded_segment(), each read failing closed: a query, a
    # fragment, a scheme-relative destination, a % without 2 hex digits, a byte outside UTF-8, an encoded slash, a
    # dot segment and a climb above the root cannot hide /install/ from check 7.
    ("a redirect whose destination hides /install behind a query",
        append(REDIRECTS, "/qzsetup/ /install?/../about 301\n"), (1, DEST)),
    ("a redirect whose destination hides /install/ behind a fragment",
        append(REDIRECTS, "/qzsetup/ /install/#/../../about 301\n"), (1, DEST)),
    ("a rewrite whose destination hides /install/ behind a query",
        append(REDIRECTS, "/qzsetup/ /install/?/../../about 200\n"), (1, DEST)),
    ("a redirect whose destination is scheme-relative",
        append(REDIRECTS, "/qzsetup/ //../cleanlanguage.ai/install/ 301\n"), (1, DEST)),
    ("a redirect whose source hides /install behind a query",
        append(REDIRECTS, "/install?x /about/ 301\n"), (1, ONLY_FOLDED)),
    ("a redirect whose destination holds a % without 2 hex digits",
        append(REDIRECTS, "/qzsetup/ /install%2 301\n"), (1, DEST)),
    ("a redirect whose destination percent-encodes a byte outside UTF-8",
        append(REDIRECTS, "/qzsetup/ /install%ff 301\n"), (1, DEST)),
    ("a redirect whose destination percent-encodes a slash",
        append(REDIRECTS, "/qzsetup/ /install%2Fdeep 301\n"), (1, DEST)),
    ("a redirect whose destination hides /install/ behind a dot segment",
        append(REDIRECTS, "/qzsetup/ /x/./../install/ 301\n"), (1, DEST)),
    ("a redirect whose destination climbs above the root into /install/",
        append(REDIRECTS, "/qzsetup/ /../install/ 301\n"), (1, DEST)),
    # The gate's dot_segment(): a destination that holds a dot segment fails although it resolves to a path outside
    # /install/, which the reading above passes: a plain . or .., a percent-encoded one in either letter case, one
    # between backslashes, one between percent-encoded slashes, which the reading above refuses too, one beside a
    # piece that cannot be decoded, one that ends the path before a query or a fragment, and one that a segment is
    # once its placeholder is taken out.
    *[(f"a redirect whose destination holds a dot segment: {name}",
       append(REDIRECTS, f"{source} {destination} 301\n"), (1, f"and the destination {destination}, " + DOT_SEGMENT))
      for name, source, destination in (
          ("a .. segment", "/qzsetup/", "/about/../details/"),
          ("a . segment", "/qzsetup/", "/about/./details/"),
          ("a percent-encoded .. segment", "/qzsetup/", "/about/%2e%2e/details/"),
          ("a percent-encoded .. segment in capitals", "/qzsetup/", "/about/%2E%2E/details/"),
          ("a .. segment between backslashes", "/qzsetup/", "/about\\..\\details/"),
          ("a .. segment between percent-encoded slashes", "/qzsetup/", "/about%2f..%2fdetails/"),
          ("a .. segment between backslashes after a host that cannot be decoded", "/qzsetup/",
           "https://qz%zz.example\\about\\..\\details/"),
          ("a .. segment that ends the path before a query", "/qzsetup/", "/about/details/..?x=1"),
          ("a .. segment that ends the path before a fragment", "/qzsetup/", "/about/details/..#x"),
          ("a .. segment after a splat placeholder", "/go/*", "/:splat/../index.html"),
          ("a .. segment once its splat placeholder is taken out", "/go/x*", "/abc/..:splat"),
          ("a . segment once its named placeholder is taken out", "/go/:name", "/about/.:name/details/"))],
    # The normalized redirect and header readings: a dot-segment, percent-encoded or backslash spelling of an
    # install path fails on either side of a rule and in a header pattern.
    ("a redirect into /install/ through a dot segment", append(REDIRECTS, "/setup/ /about/../install/ 301\n"),
        (1, "able to reach the install page or a path under it")),
    ("a rewrite into /install/ through a dot segment", append(REDIRECTS, "/setup/ /about/../install/ 200\n"),
        (1, "able to reach the install page or a path under it")),
    ("a redirect into /install/ through percent-encoded dot segments",
        append(REDIRECTS, "/setup/ /about/%2e%2e/install/ 301\n"),
        (1, "able to reach the install page or a path under it")),
    ("a redirect into /install/ through a backslash after the host",
        append(REDIRECTS, "/setup/ https://cleanlanguage.ai\\install/index.html 301\n"),
        (1, "able to reach the install page or a path under it")),
    ("a redirect whose source reaches /install/ through a dot segment",
        append(REDIRECTS, "/about/../install/ /about/ 301\n"),
        (1, "Only the 301 of each folded family page passes")),
    ("a header rule for /install/ through a dot segment",
        edit(HEADERS, SITE_LINE, "/about/../install/*\n  X-Robots-Tag: none\n\n" + SITE_LINE), (1, INSTALL_HEADER)),
    ("a class on the link to the 8k instruction file",
        edit(PAGE, MD_8K, MD_8K.replace("<a ", '<a class="fresh" ')), (1, OUTLINED)),
    ("the line of the links to the instruction files inside 2 further elements",
        change_line(MD_11K, lambda line: BOX[0] + line + BOX[1]), (1, OUTLINED)),
    # The empty-interior-segment rule of path_segment(): an interior // fails closed on either side of a redirect
    # rule and in a header pattern, because a slash-collapsing normalizer may read /about//../install/ as /install/.
    ("a redirect whose source holds an interior double slash before a dot segment",
        append(REDIRECTS, "/about//../install/ /about/ 301\n"),
        (1, "Only the 301 of each folded family page passes")),
    ("a redirect whose destination holds an interior double slash before a dot segment",
        append(REDIRECTS, "/qzsetup/ /about//../install/ 301\n"),
        (1, "able to reach the install page or a path under it")),
    ("a header rule for /install/ through an interior double slash and a dot segment",
        edit(HEADERS, SITE_LINE, "/about//../install/*\n  X-Robots-Tag: none\n\n" + SITE_LINE),
        (1, INSTALL_HEADER)),
]
# Faults the gate passes, and the words of the gate's docstring that name each (compared with runs of whitespace
# read as 1 space).
RESIDUALS = [
    ("the brand link of the header with another address",
        edit(PAGE, '<a class="brand" href="/"', '<a class="brand" href="/use/"'), OUTSIDE_LINK),
    ("a link of the footer with another address",
        edit(PAGE, 'href="https://aiqt.ai/"', 'href="https://example.org/"'), OUTSIDE_LINK),
    # A part that an edit takes out of div.doc and out of the outline together, where no rule asks for it, and a
    # control character that the page writes as a numeric character reference.
    # The Copy buttons of the 2 blocks stay: rule e holds each in the shape of its card.
    ("each Copy button but those of the 2 blocks taken out, the outline following",
        both(cut_each(PAGE, r'<button class="copy" type="button" data-copy="(?!say-)[^>]*>Copy</button>'),
             cut_each(OUTLINE, r'(?m)^[.pz] [0-9]+ button class="copy" type="button" data-copy="(?!say-).*\n'
                               r'[.pz] [0-9]+ "Copy"\n')), UNASKED_PART),
    ("the help link of the row Claude taken out of its third cell, the outline following",
        both(cut_each(PAGE, r'<a href="[^"]*" target="_blank" rel="noopener noreferrer">' + re.escape(HELP_SPAN) + "</a>"),
             cut_each(OUTLINE, r'\. 6 a href="[^"]*" target="_blank" rel="noopener noreferrer"\n' + re.escape(HELP_LINES))),
        UNASKED_PART),
    ("the control character U+001F as the reference &#x1F; between the 2 words of the h1, the outline following",
        follow(HERO, "<h1>Install&#x1F;CleanLanguage</h1>", '. 2 "Install CleanLanguage"', '. 2 "InstallCleanLanguage"'),
        UNSEEN_REFERENCE),
]
# Faults to a copy of STYLESHEETS and PIN_FILE for stylesheet_problems(), the comparison of the committed stylesheets
# with RULE_PIN, and the words that its problems must hold, each in 1 of them; none for none. Each rule is named as
# that comparison names it: a pinned rule by its file name and preludes, a rule the pin does not hold by its text.
# BASELINE_SHEET is a stylesheet that faults change. It is not named BASELINE, a name in VERSION_NAMES; see
# version_binding_problems().
BASELINE_SHEET = STYLESHEETS[2]
INLINE_RULE = ".btn.inline { position: static; display: inline-block; text-decoration: none; margin: 0 0.6rem 0.6rem 0; }"
HOVER_RULE = ".btn.inline:hover { color: var(--button-hover-fg); }"
WIDER_RULE = INLINE_RULE.replace("static", "absolute")
WRAP_RULE = ".wrap { margin: 0; padding: 0 var(--pad); }"
# A class name, a ] and a comma in a string count for no selector, and a quote after an even run of backslashes ends
# its string: "\\" is 1 backslash. can_match() reads each rule as able to match a pinned element, or the rule sets a
# custom property a pinned rule uses.
STRING_RULE = 'h1[title="].fresh"] { display: none; }'
QUOTE_RULE = 'h1[title="\\"].fresh"] { display: none; }'
ESCAPE_RULE = '[title="\\\\"] .fresh, h1 { display: none; }'
ESCAPE_PROPERTY_RULE = '.fresh { content: "\\\\"; --text: red; }'
PIN_CASES = (
    ("the committed stylesheets and pin", None, ()),
    ("a pinned rule changed", edit(BASELINE_SHEET, INLINE_RULE, WIDER_RULE),
        (f"{GONE} 'baseline.css: .btn.inline' there", f"the rule '{BASELINE_SHEET}: {WIDER_RULE}', {ADDED}")),
    ("a rule the pin must hold added", append(BASELINE_SHEET, "\n.btn { writing-mode: vertical-rl; }\n"),
        (f"the rule '{BASELINE_SHEET}: .btn {{ writing-mode: vertical-rl; }}', {ADDED}",)),
    ("a rule added to baseline.css that hides the where table", append(BASELINE_SHEET, "\n.where { display: none; }\n"),
        (f"the rule '{BASELINE_SHEET}: .where {{ display: none; }}', {ADDED}",)),
    ("a pinned rule removed", edit(BASELINE_SHEET, HOVER_RULE + "\n", ""), (f"{GONE} 'baseline.css: .btn.inline:hover' there",)),
    ("a pinned rule moved", edit(BASELINE_SHEET, INLINE_RULE + "\n" + HOVER_RULE, HOVER_RULE + "\n" + INLINE_RULE),
        (f"{GONE} 'baseline.css: .btn.inline:hover' there", f"the rule '{BASELINE_SHEET}: {HOVER_RULE}', {ADDED}")),
    ("a comment between var and its ( in a pinned rule", edit(BASELINE_SHEET, WRAP_RULE, WRAP_RULE.replace("var(", "var/**/(")),
        (f"{GONE} 'baseline.css: .wrap' there", f"the rule '{BASELINE_SHEET}: {WRAP_RULE.replace('var(', 'var/**/(')}', {ADDED}")),
    ("a pin entry with another digest", repin("baseline.css: .btn.inline"),
        (f"{GONE} 'baseline.css: .btn.inline' there", f"the rule '{BASELINE_SHEET}: {INLINE_RULE}', {ADDED}")),
    *[(name, append(BASELINE_SHEET, f"\n{rule}\n"), (f"the rule {f'{BASELINE_SHEET}: {rule}'!r}, {ADDED}",)) for name, rule in (
        ("a pinned name with a class name and a ] in a string", STRING_RULE),
        ("a pinned name with an escaped quote, a ] and a class name in a string", QUOTE_RULE),
        ("a pinned name after a string that ends in an escaped backslash", ESCAPE_RULE),
        ("a used custom property after a string that ends in an escaped backslash", ESCAPE_PROPERTY_RULE))],
)


def unread_at_rule(text: str) -> str:
    """The problem of a prelude or statement that starts an at-rule outside AT_RULES, or ""."""
    rule = re.match(r"\s*@([-\w]*)", text)
    if rule and rule.group(1).lower() not in AT_RULES:
        return f"holds the at-rule @{rule.group(1)}, which it does not read"
    return ""


def css_rules(css: str) -> tuple[list[tuple[str, str, tuple[str, ...]]], str]:
    """The rules of a stylesheet as (prelude, declarations, at-rules) triples, each in the order its block closes, the
    at-rules being the preludes of the at-rules whose blocks hold it, outermost first, and "" or the 1 problem that
    makes it unreadable.

    It normalizes only CSS whitespace and comments. Outside a string and an unquoted url(), each run of CSS whitespace
    reads as 1 space, and none at either end of a prelude or a block; a comment reads as nothing beside CSS whitespace,
    at either end of a prelude or a declaration, or beside a character of OWN_TOKENS (but a "(" after a NAME_CHAR), and
    as an empty comment, /**/, between any other 2 characters, so that the boundary it keeps between 2 tokens stays
    (var/**/(--pad) does not read as var(--pad), 1 function, and @media/**/screen reads as itself); a string stays as
    written, in its own quotes. So a comment ends at the first "*/" and opens nowhere inside a string, a string ends
    at its next unescaped quote and opens nowhere inside a comment, and no brace, ";" or comment opener in either
    delimits anything. It fails closed on what it does not model: an unclosed comment, a comment between 2 NAME_CHAR
    in a selector, a string that a line break, escaped or not, or its end leaves open, a backslash, "<!--" or "-->"
    outside a string, a comment and an unquoted url(), an unquoted url() holding a quote, a "(", a brace, a backslash or
    a line break, a brace inside brackets or parentheses, unbalanced braces, brackets or parentheses, a rule inside a
    rule (CSS nesting), and an at-rule outside AT_RULES that starts a prelude, or a statement that ends at a ";" or at
    the end of the stylesheet (unread_at_rule()). The character before a comment is the last one read before it and
    before the empty comments that adjacent comments left, so a run of adjacent comments between 2 NAME_CHAR in a
    selector fails too."""
    rules: list[tuple[str, str, tuple[str, ...]]] = []
    blocks: list[list[str]] = []
    brackets: list[str] = []
    text: list[str] = []
    index = 0
    while index < len(css):
        char = css[index]
        if css.startswith("/*", index):
            end = css.find("*/", index + 2)
            if end < 0:
                return [], "has an unclosed comment"
            index = end + 2
            # The character before a comment is read past the empty comments that adjacent comments before it left,
            # so that .a/**//**/b still holds a comment between 2 characters of names.
            kept = len(text)
            while kept and text[kept - 1] == "/**/":
                kept -= 1
            before, after = "".join(text[:kept])[-1:], css[index:index + 1]
            if (before.strip(CSS_SPACE) and after.strip(CSS_SPACE) and before not in OWN_TOKENS
                    and (after not in OWN_TOKENS or (after == "(" and NAME_CHAR.match(before)))):
                # Declarations sit in a style rule's block or an @font-face block; a prelude of a style rule is a
                # selector, and 1 of an at-rule starts with "@".
                values = blocks and (not blocks[-1][0].startswith("@") or re.match("@font-face", blocks[-1][0], re.I))
                if (NAME_CHAR.match(before) and NAME_CHAR.match(after) and not values
                        and not "".join(text).lstrip(" ").startswith("@")):
                    return [], "has a comment between 2 characters of names in a selector, which CSS reads as no space"
                text.append("/**/")
            continue
        if char in CSS_SPACE:
            if not (text and text[-1].endswith(" ")):
                text.append(" ")
            index += 1
            continue
        if char in "\"'":
            end = index + 1
            while end < len(css) and css[end] != char and css[end] not in "\r\n\f":
                if css[end] == "\\" and css[end + 1:end + 2] in ("\r", "\n", "\f"):
                    return [], "has a string that a line break ends"
                end += 2 if css[end] == "\\" else 1
            if end >= len(css):
                return [], "has a string that its end leaves open"
            if css[end] != char:
                return [], "has a string that a line break ends"
            text.append(css[index:end + 1])
            index = end + 1
            continue
        if char == "\\":
            return [], "holds a backslash outside a string"
        if css.startswith(("<!--", "-->"), index):
            return [], "holds <!-- or -->"
        url = URL_START.match(css, index) if char in "uU" else None
        if url and not re.match(r"[\w-]", css[index - 1:index]) and css[url.end():url.end() + 1] not in ("'", '"'):
            end = css.find(")", index)
            if end < 0 or re.search(r"[\"'(\\{}\r\n\f]", css[index + 4:end]):
                return [], "has an unquoted url() holding a quote, a (, a brace, a backslash or a line break"
            text.append(css[index:end + 1])
            index = end + 1
            continue
        if char in "([":
            brackets.append(char)
        elif char in ")]":
            if not brackets or brackets.pop() != "(["[")]".index(char)]:
                return [], "has unbalanced braces, brackets or parentheses"
        elif char in "{}" and brackets:
            return [], "has a brace inside brackets or parentheses"
        elif char == "{":
            prelude = "".join(text).strip(" ")
            if blocks and not blocks[-1][0].startswith("@"):
                return [], "has a rule inside a rule"
            if problem := unread_at_rule(prelude):
                return [], problem
            blocks.append([prelude])
            text = []
            index += 1
            continue
        elif char == "}":
            if not blocks:
                return [], "has unbalanced braces, brackets or parentheses"
            block = blocks.pop()
            rules.append((block[0], "".join(block[1:] + text).strip(" "), tuple(outer[0] for outer in blocks)))
            text = []
            index += 1
            continue
        elif char == ";" and not brackets:
            if problem := unread_at_rule("".join(text)):
                return [], problem
            if blocks:
                blocks[-1].append("".join(text) + ";")
            text = []
            index += 1
            continue
        text.append(char)
        index += 1
    if blocks or brackets:
        return [], "has unbalanced braces, brackets or parentheses"
    return ([], problem) if (problem := unread_at_rule("".join(text))) else (rules, "")


def blank_strings(text: str) -> str:
    """text with each character inside a string (STRING) read as U+0000, so that no bracket, separator or name in a
    string counts, and every character keeps its place."""
    return STRING.sub(lambda match: match.group(0)[0] + "\0" * (len(match.group(0)) - 2) + match.group(0)[-1], text)


def split_outside(text: str, separators: str) -> list[str]:
    """The parts of text between the characters of separators that sit outside every string, bracket and parenthesis."""
    parts, start, depth = [], 0, 0
    for at, char in enumerate(blank_strings(text)):
        if char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif depth == 0 and char in separators:
            parts.append(text[start:at])
            start = at + 1
    return parts + [text[start:]]


def can_match(prelude: str, classes: dict[str, set[str]]) -> bool:
    """Whether a selector list can match an element with a name and classes of classes (each tag with the classes it
    may carry; any element may carry none), read by the subject of each selector, its last compound selector, and
    conservatively: what it does not read by names and classes (a combinator and what comes before it, an attribute
    selector, an id, a pseudo-class with or without arguments, :has(), :is() and :not() among them, and a
    pseudo-element) is taken to match, as is a subject that holds a "|" outside brackets and parentheses, a namespace,
    whatever its classes (svg|section.zz; svg|section .zz is read by .zz). What sits in a string counts for nothing
    (blank_strings)."""
    for selector in split_outside(prelude, ","):
        subject = split_outside(selector.strip(" "), " >+~")[-1]
        depth, kept = 0, []
        for char in blank_strings(subject):
            depth += char in "(["
            kept.append(char if depth == 0 else "")
            depth -= char in ")]"
        compound = "".join(kept)
        if "|" in compound:
            return True
        tag = TYPE_NAME.match(compound)
        names = CLASS_NAME.findall(compound)
        if tag and tag.group(0) != "*":
            allowed = [classes.get(tag.group(0).lower(), set())]
        else:
            allowed = [*classes.values(), set()]
        if any(set(names) <= held for held in allowed):
            return True
    return False


def rule_text(prelude: str, declarations: str, at_rules: tuple[str, ...]) -> str:
    """A rule as the pin holds it: its prelude and its declarations in braces, inside the blocks of its at-rules."""
    text = " ".join(part for part in (prelude, "{", declarations, "}") if part)
    for at_rule in reversed(at_rules):
        text = f"{at_rule} {{ {text} }}"
    return text


def rule_pins(sheets: list[tuple[str, str]], classes: dict[str, set[str]]) -> tuple[list[tuple[str, str]], list[str]]:
    """The rules of sheets, as (path, css) pairs read together, that the pin holds, in order, each as its name (its
    file name, ": " and the preludes before its declarations) and its text ("<path>: <rule>"), and the problems of the
    stylesheets that css_rules() cannot read or that hold no rule. It holds every rule with no "@" at the start of its
    prelude that can_match() reads as able to match an element of classes (a keyframe written 12.5% only where classes
    gives an element named 12 the class 5), every rule with "@" there that holds a declaration of its own, a lone ";"
    included (an @font-face, or a bare declaration in @media or @supports), and every rule that sets a custom property
    that a rule it holds names after var( in lower case, until no more is added."""
    problems: list[str] = []
    read: list[tuple[str, tuple[str, str, tuple[str, ...]]]] = []
    for relative, css in sheets:
        rules, problem = css_rules(css)
        if problem or not rules:
            problems.append(f"{relative} {problem or 'holds no rule'}.")
        read += [(relative, rule) for rule in rules]
    held = {
        at for at, (_, (prelude, declarations, _)) in enumerate(read)
        if (declarations if prelude.startswith("@") else can_match(prelude, classes))
    }
    while True:
        used = {name for at in held for name in VAR_NAME.findall(read[at][1][1])}
        more = {at for at, (_, (_, declarations, _)) in enumerate(read) if at not in held
                and any(part.partition(":")[0].strip(" ") in used for part in split_outside(declarations, ";"))}
        if not more:
            break
        held |= more
    return [(f"{Path(relative).name}: " + " { ".join((*rule[2], rule[0])), f"{relative}: {rule_text(*rule)}")
            for at, (relative, rule) in enumerate(read) if at in held], problems


def pin_lines(held: list[tuple[str, str]]) -> list[str]:
    """Each rule as RULE_PIN holds it: the first 16 hexadecimal digits of the sha256 of its text, as UTF-8, then a space
    and its name. 64 bits tell apart the changes this pin guards against, honest edits; tools/check-baseline-pin.py
    pins each whole stylesheet of the baseline by its full sha256."""
    return [f"{hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]} {name}" for name, text in held]


def sheet_problems(sheets: list[tuple[str, str]], classes: dict[str, set[str]], pin: list[str]) -> list[str]:
    """For the stylesheets sheets, as (path, css) pairs read together: css_rules() reads a rule in each, and rule_pins()
    gives exactly the rules of pin, in its order; where it reads a rule in each, each rule it gives that pin does not
    hold there, and each rule of pin it does not give there, is a problem."""
    held, problems = rule_pins(sheets, classes)
    return problems or diff_problems(pin, held)


def sheet_case_problems() -> list[str]:
    """sheet_problems(), with CASE_CLASSES and the pin of CASE_RULES, gives each of SHEET_CASES a problem holding its
    words, or none where they are ""."""
    problems: list[str] = []
    for name, css, words in SHEET_CASES:
        found = sheet_problems([("the case", css)], CASE_CLASSES, pin_lines(list(CASE_RULES)))
        if not any(words in problem for problem in found) if words else found:
            problems.append(f"{name}: expected " + (f"a problem with {words!r}" if words else "none") + f", got {found}")
    return problems


def load_gate(code: types.CodeType | None = None):
    """The gate as a new module that runs code, by default the code that compiling GATE_BYTES gives, the bytes that
    gate_bytes() read and checked before this test ran any code of the gate; never through the import system, so
    that no cached bytecode stands in for those bytes."""
    if code is None:
        code = compile(GATE_BYTES, str(GATE), "exec", dont_inherit=True)
    gate = types.ModuleType("check_install_page")
    gate.__file__ = str(GATE)
    exec(code, gate.__dict__)
    return gate


OUTLINE_ATTRIBUTE = re.compile(r' ([^\s="]+)(?:=("(?:[^"\\]|\\.)*"))?')


def outline_elements(gate) -> list[tuple[str, str, dict[str, str | None]]]:
    """Each element line of the outline that the gate's load_outline() reads, as its state, its tag and its
    attributes, each name with its value as the line writes it, its tokens included, or None where the line gives
    the name alone."""
    elements = []
    for _, state, node in gate.load_outline()[1]:
        rest = node.partition(" ")[2]
        if rest.startswith('"'):
            continue
        tag, _, written = rest.partition(" ")
        elements.append((state, tag, {match.group(1): None if match.group(2) is None else json.loads(match.group(2))
                                      for match in OUTLINE_ATTRIBUTE.finditer(" " + written if written else "")}))
    return elements


def pinned_classes(elements: list[dict], outlined: list[tuple[str, str, dict[str, str | None]]]) -> dict[str, set[str]]:
    """Each tag of elements, the elements of a page as the gate's parse() gives them, and of outlined, the element
    lines of the outline in either state (outline_elements), with every class that an element of that tag carries
    there."""
    classes: dict[str, set[str]] = {}
    for element in elements:
        classes.setdefault(element["tag"], set()).update(element["classes"])
    for _, tag, values in outlined:
        classes.setdefault(tag, set()).update((values.get("class") or "").split())
    return classes


def committed_rules(root: Path = REPO_ROOT) -> tuple[list[str], list[str]]:
    """The rules of STYLESHEETS under root that rule_pins() holds for the classes of pinned_classes(), read from the
    committed page, anywhere on it, and from the committed outline, and the problems of reading them."""
    try:
        gate = load_gate()
        classes = pinned_classes(gate.parse((REPO_ROOT / PAGE).read_text(encoding="utf-8")).elements,
                                 outline_elements(gate))
    except (Exception, SystemExit) as error:
        return [], [f"the classes of the page and the outline could not be read with tools/{GATE.name}: {error!r}"]
    sheets: list[tuple[str, str]] = []
    problems: list[str] = []
    for relative in STYLESHEETS:
        try:
            sheets.append((relative, (root / relative).read_text(encoding="utf-8")))
        except (OSError, UnicodeError) as error:
            problems.append(f"{relative} could not be read: {error}")
    held, unread = rule_pins(sheets, classes)
    return held, problems + unread


def stylesheet_problems(root: Path = REPO_ROOT) -> list[str]:
    """The rules of STYLESHEETS under root that rule_pins() holds for the classes of pinned_classes() are exactly
    those of PIN_FILE under root (RULE_PIN, for the committed tree)."""
    held, problems = committed_rules(root)
    try:
        pin = (root / PIN_FILE).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as error:
        return problems + [f"{PIN_FILE} could not be read: {error}"]
    return problems or [f"{problem} Update the pin only as the docstring of tools/{Path(__file__).name} says."
                        for problem in diff_problems(pin, held)]


def pin_case_problems(files: list[str] = STYLESHEETS + [PIN_FILE]) -> list[str]:
    """stylesheet_problems(), on a copy of files (STYLESHEETS and PIN_FILE by default) with the fault of each of
    PIN_CASES, gives problems that hold each of its words, or none where it gives none; an edit whose text the copy does
    not hold is a problem. A copy that cannot be made, of a file that is missing or unreadable, say, is named once, as 1
    problem rather than a traceback, and no further case is run."""
    problems: list[str] = []
    for name, fault, words in PIN_CASES:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            try:
                for relative in files:
                    (root / relative).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(REPO_ROOT / relative, root / relative)
            except OSError as error:
                return problems + [f"the scratch copy for the case {name!r} of the rule pin's comparison could not be "
                                   f"made: {error}"]
            # A committed stylesheet that no longer holds the text a fault edits is a problem, not a crash, so the
            # comparison of the committed stylesheets with the pin still runs and names the rule.
            try:
                if fault:
                    fault(root)
            except AssertionError as error:
                problems.append(f"{name}: its fault could not be applied: {error}")
                continue
            found = stylesheet_problems(root)
        if [word for word in words if not any(word in problem for problem in found)] if words else found:
            problems.append(f"{name}: expected " + (f"problems with {words!r}" if words else "none") + f", got {found}")
    return problems


def diff_problems(pin: list[str], held: list[tuple[str, str]]) -> list[str]:
    """Each rule of held that pin does not hold there, by its text, and each rule of pin that held does not give
    there, unchanged, by its name."""
    lines = pin_lines(held)
    problems: list[str] = []
    for kind, first, last, start, end in difflib.SequenceMatcher(a=pin, b=lines, autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        problems += [f"the stylesheets do not give the pinned rule {line.partition(' ')[2]!r} there, or give it "
                     "changed." for line in pin[first:last]]
        problems += [f"the stylesheets give the rule {text!r}, {ADDED}." for _, text in held[start:end]]
    return problems


def head_pin_problems(loader=load_gate) -> list[str]:
    """The gate's HEAD_PIN holds exactly the meta, link and base elements that the committed page carries, by the
    gate's head_key(), each with every attribute it carries and that attribute's value, None only where
    FREE_HEAD_VALUES leaves it free; the elements of 1 key carry the same attributes, with the same values where they
    are not free."""
    try:
        gate = loader()
        found: dict = {}
        problems: list[str] = []
        for relative in (PAGE,):
            for element in gate.parse((REPO_ROOT / relative).read_text(encoding="utf-8")).elements:
                if element["tag"] not in ("meta", "link", "base"):
                    continue
                key = gate.head_key(element["tag"], element["values"])
                free = FREE_HEAD_VALUES.get(key)
                values = {name: None if name == free else value for name, value in element["values"].items()}
                if found.setdefault(key, values) != values:
                    problems.append(f"{relative} carries {key} as {values} and as {found[key]}.")
    except (Exception, SystemExit) as error:
        return [f"HEAD_PIN of tools/{GATE.name} could not be checked: {error!r}"]
    if gate.HEAD_PIN != found:
        problems.append(f"HEAD_PIN of tools/{GATE.name} holds {gate.HEAD_PIN}; the committed page carries {found}.")
    return problems + [f"FREE_HEAD_VALUES names {key}, which the committed page does not carry."
                       for key in FREE_HEAD_VALUES if key not in found]


def header_pin_problems(loader=load_gate) -> list[str]:
    """The gate's INSTALL_HEADERS holds, for each URL pattern of the committed site/_headers that the gate's
    reaches_page() reads as able to match the install page or a file the page loads, exactly the headers and values
    that the file sets there, and no detach."""
    try:
        gate = loader()
        entries = gate.load_tool("check-headers.py").parse((REPO_ROOT / HEADERS).read_text(encoding="utf-8"))
        found: dict[str, list[tuple[str, str, str | None]]] = {}
        for _, pattern, kind, name, value in entries:
            if gate.reaches_page(pattern):
                found.setdefault(pattern, []).append((kind, name.lower(), value))
        recorded = {pattern: [("set", name, value) for name, value in held] for pattern, held in gate.INSTALL_HEADERS.items()}
    except (Exception, SystemExit) as error:
        return [f"INSTALL_HEADERS of tools/{GATE.name} could not be checked: {error!r}"]
    if ({pattern: sorted(held, key=repr) for pattern, held in recorded.items()}
            != {pattern: sorted(held, key=repr) for pattern, held in found.items()}):
        return [f"INSTALL_HEADERS of tools/{GATE.name} holds {recorded}; the committed {HEADERS} sets {found} under "
                "the URL patterns that reaches_page() reads as able to match an install page or a file the install "
                "page loads."]
    return []


def page_attribute_pin_problems(loader=load_gate) -> list[str]:
    """The gate's PAGE_ATTRIBUTES holds, for each tag, exactly the attributes that the committed page gives an element
    of that tag, anywhere on it, or that an element line of the outline gives it, in either state, and no tag whose
    elements carry none. The outline is read too because the page is committed in 1 release state, and the outline
    holds the lines of both."""
    try:
        gate = loader()
        found: dict[str, set[str]] = {}
        for relative in (PAGE,):
            for element in gate.parse((REPO_ROOT / relative).read_text(encoding="utf-8")).elements:
                if element["attrs"]:
                    found.setdefault(element["tag"], set()).update(element["attrs"])
        for _, tag, values in outline_elements(gate):
            if values:
                found.setdefault(tag, set()).update(values)
        recorded = {tag: set(names) for tag, names in gate.PAGE_ATTRIBUTES.items()}
    except (Exception, SystemExit) as error:
        return [f"PAGE_ATTRIBUTES of tools/{GATE.name} could not be checked: {error!r}"]
    if recorded != found:
        return [f"PAGE_ATTRIBUTES of tools/{GATE.name} holds {recorded}; the committed page and the outline give {found}."]
    return []


def page_tag_pin_problems(loader=load_gate) -> list[str]:
    """The gate's PAGE_TAGS holds exactly the tags of the elements of the committed page, anywhere on it."""
    try:
        gate = loader()
        found = {element["tag"] for relative in (PAGE,)
                 for element in gate.parse((REPO_ROOT / relative).read_text(encoding="utf-8")).elements}
        recorded = set(gate.PAGE_TAGS)
    except (Exception, SystemExit) as error:
        return [f"PAGE_TAGS of tools/{GATE.name} could not be checked: {error!r}"]
    if recorded != found or len(recorded) != len(gate.PAGE_TAGS):
        return [f"PAGE_TAGS of tools/{GATE.name} holds {sorted(gate.PAGE_TAGS)}; the committed page gives {sorted(found)}."]
    return []


def outline_print() -> tuple[list[str], list[str]]:
    """The lines of the outline as this test prints them (PRINT_OUTLINE), and the problems of making them. First the
    record lines, as the committed outline holds them. Then the node lines: tools/build-site.py, run as a new module
    from the bytes of the file in the tree and held in sys.modules under the name build_site, builds the install
    page in memory from the committed tree in each release state, with the record's checksum, or SUM_CHECKSUM
    where the record holds the placeholder, for "p" and with the all-zero placeholder for "z"; the gate's
    outline_lines() reads each, with the gate's release_record() replaced by that state's values; and the 2
    readings are merged with difflib.SequenceMatcher, without autojunk: a line that both give there is written
    once with the state ".", and where they differ the lines of "p" come before those of "z"."""
    try:
        gate = load_gate()
        records = gate.load_outline()[0]
        builder = types.ModuleType("build_site")
        builder.__file__ = str(REPO_ROOT / BUILDER)
        sys.modules[builder.__name__] = builder
        exec(compile((REPO_ROOT / BUILDER).read_bytes(), builder.__file__, "exec", dont_inherit=True), builder.__dict__)
        record = json.loads((REPO_ROOT / RELEASE_JSON).read_bytes().decode("utf-8"))
        lines: dict[str, list[str]] = {}
        for state, checksum in (("p", record["checksum"] if PUBLISHED else SUM_CHECKSUM), ("z", "0" * 64)):
            outputs = builder.build(REPO_ROOT, release={**record, "checksum": checksum})[1]
            gate.release_record = lambda checksum=checksum: (record["version"], checksum)
            lines[state] = gate.outline_lines(gate.parse(outputs["install/index.html"].decode("utf-8")))
    except (Exception, SystemExit) as error:
        return [], [f"the outline could not be printed: {error!r}"]
    printed = [f"! {name} {words}" for name, words in records.items()]
    merge = difflib.SequenceMatcher(a=lines["p"], b=lines["z"], autojunk=False)
    for kind, first, last, start, end in merge.get_opcodes():
        if kind == "equal":
            printed += [f". {line}" for line in lines["p"][first:last]]
        else:
            printed += [f"p {line}" for line in lines["p"][first:last]] + [f"z {line}" for line in lines["z"][start:end]]
    return printed, []


def outline_print_problems() -> list[str]:
    """A problem unless the lines of outline_print(), each ended by a line feed, are the bytes of the committed
    outline, so that the outline holds, for both release states, what tools/build-site.py builds."""
    printed, problems = outline_print()
    if problems:
        return problems
    try:
        held = (REPO_ROOT / OUTLINE).read_bytes()
    except OSError as error:
        return [f"{OUTLINE} could not be read: {error}"]
    if "".join(line + "\n" for line in printed).encode("utf-8") != held:
        return [f"{OUTLINE} is not what python3 -I tools/{Path(__file__).name} {PRINT_OUTLINE} prints."]
    return []


def reading_problems() -> list[str]:
    """The gate's has_visible_text() and load_path(), run in this process apart from the pins: has_visible_text()
    reads U+034F, U+0000 and U+200B before U+034F as not visible, and load_path() reads a load target as a path from
    the site's root, refusing a . or .. segment even where the path it names is pinned, so its refusal does not rest
    on the pin alone."""
    try:
        gate = load_gate()
        problems = [f"has_visible_text() reads {text!r} as visible." for text in ("\u034f", "\0", "\u200b\u034f")
                    if gate.has_visible_text(text)]
        paths = ((f"/assets/baseline/copy.js?v={BASELINE}", "assets/baseline/copy.js"), ("/assets/./baseline/copy.js", None),
                 ("/assets/baseline/../baseline/copy.js", None), ("assets/baseline/copy.js", None),
                 ("//host/assets/baseline/copy.js", None), ("/assets/%2e%2e/images/a.png", None))
        problems += [f"load_path() reads {target!r} as {gate.load_path(target)!r}, not {path!r}."
                     for target, path in paths if gate.load_path(target) != path]
    except (Exception, SystemExit) as error:
        return [f"the readings of tools/{GATE.name} could not be checked: {error!r}"]
    return problems


# Fragments in which the gate's parse() reads a link to the test as hidden: by its own attribute; by a hiding ancestor;
# by a hiding class on an ancestor; by a details without open, which the gate reads as hiding all its content but its
# first summary child; by a noscript ancestor, 1 of HIDING_ELEMENTS; and, on a page that parse() hides as a whole, by a
# hiding body start tag before or after the link or by a frameset start tag.
HIDDEN_LINKS = (
    '<a href="/use/#test" hidden>Test it</a>',
    '<div hidden><p><a href="/use/#test"><span>Test it</span></a></p></div>',
    '<p class="vh"><a href="/use/#test">Test it</a></p>',
    '<details><summary>More</summary><a href="/use/#test">Test it</a></details>',
    '<noscript><a href="/use/#test">Test it</a></noscript>',
    '<h1>Claude</h1><a href="/use/#test">Test it</a><body hidden>',
    '<h1>Claude</h1><div><body hidden></body><a href="/use/#test">Test it</a></div>',
    '<frameset><h1>Claude</h1><a href="/use/#test">Test it</a>',
)


def hidden_link_problems(loader=load_gate) -> list[str]:
    """The gate's parse(), run in this process on the 8 fragments of HIDDEN_LINKS, gives no visible text to a link that
    it reads as hidden on a fragment that it does not hide as a whole; this fails if, on 1 of them, it
    gives such a link visible text. It reads only the anchors, h1 elements and page_hidden of the parser that parse()
    returns. On a fragment that parse() hides as a whole, a
    link that reads as hidden may keep its text, and this fails unless that fragment has an h1 and every h1 reads as
    hidden, so that check 4 refuses such a page. It also fails if parse() reads no link of a fragment as hidden, and,
    naming the error, if loading the gate or reading the fragments raises an exception. It takes the gate from loader():
    load_gate() by default, and in hidden_link_exit_problems() a stand-in whose parse() raises SystemExit(3)."""
    problems: list[str] = []
    try:
        gate = loader()
        for markup in HIDDEN_LINKS:
            parser = gate.parse(markup)
            hidden = [anchor for anchor in parser.anchors if anchor["hidden"]]
            if not hidden:
                problems.append(f"parse() reads no link in {markup!r} as hidden.")
            elif parser.page_hidden:
                if not parser.h1:
                    problems.append(f"parse() hides the page {markup!r} as a whole but it has no h1.")
                elif not all(heading["hidden"] for heading in parser.h1):
                    problems.append(f"parse() hides the page {markup!r} as a whole but not every h1 reads as hidden.")
            elif any(anchor["text"] for anchor in hidden):
                problems.append(f"parse() gives visible text to a link that it reads as hidden in {markup!r}.")
    except (Exception, SystemExit) as error:
        return [f"the hidden links of tools/{GATE.name} could not be checked: {error!r}"]
    return problems


def hidden_link_exit_problems() -> list[str]:
    """A problem unless hidden_link_problems(), given a stand-in for the gate whose parse() raises SystemExit(3), as the
    gate's die() does, returns the problem that names SystemExit(3), so that its catch cannot narrow to Exception
    unnoticed."""
    def parse(markup: str):
        raise SystemExit(3)

    expected = [f"the hidden links of tools/{GATE.name} could not be checked: SystemExit(3)"]
    try:
        found = hidden_link_problems(lambda: types.SimpleNamespace(parse=parse))
    except SystemExit as error:
        return [f"hidden_link_problems() let {error!r} through from a gate whose parse() raises it"]
    if found != expected:
        return [f"hidden_link_problems(), given a gate whose parse() raises SystemExit(3), returns {found!r}, not "
                f"{expected!r}"]
    return []


def exiting_gate():
    """The gate as load_gate() loads it, with parse() and load_tool() replaced by functions that raise SystemExit(3), as
    the gate's die() does."""
    def exit_now(*args, **kwargs):
        raise SystemExit(3)

    gate = load_gate()
    gate.parse = exit_now
    gate.load_tool = exit_now
    return gate


def gate_exit_problems() -> list[str]:
    """A problem unless loading exiting_gate() and running its parse() on <p>x</p> raises SystemExit(3), and 1 for each
    check of its tuple that, given exiting_gate() as its loader, does not return exactly 1 problem naming SystemExit(3).
    It is for the catches of those checks."""
    checks = (head_pin_problems, header_pin_problems, page_attribute_pin_problems, page_tag_pin_problems,
              end_tag_problems, loaded_segment_problems)
    try:
        exiting_gate().parse("<p>x</p>")
        raised = "nothing"
    except (Exception, SystemExit) as error:
        raised = repr(error)
    problems = [] if raised == "SystemExit(3)" else [
        f"exiting_gate().parse('<p>x</p>') raises {raised}, not SystemExit(3)"]
    for check in checks:
        try:
            found = check(loader=exiting_gate)
        except (Exception, SystemExit) as error:
            problems.append(f"{check.__name__}(), given exiting_gate() as its loader, let {error!r} through")
            continue
        if len(found) != 1 or "SystemExit(3)" not in found[0]:
            problems.append(f"{check.__name__}(), given exiting_gate() as its loader, returns {found!r}, not 1 problem "
                            "naming SystemExit(3)")
    return problems


# The functions, each with its reason, that in_process_run_problems() is given as exempt from the tuple of
# gate_exit_problems().
RUN_EXEMPT = {
    "pinned_baseline": "a loader: the module-level read of BASELINE runs it",
    "load_gate": "a loader: every load of the gate in this process calls it",
    "exiting_gate": "a loader: the stand-in that gate_exit_problems() hands each check of its tuple",
    "gate_exit_problems": ("it loads exiting_gate() and runs its parse() only to check, under its own catch, that it "
                           "raises SystemExit(3)"),
    "hidden_link_problems": "hidden_link_exit_problems() holds its catch with its own stand-in gate",
    "probe_name_problems": ("of the gate, it reads only READING_PROBES, which exiting_gate() leaves as the gate binds "
                            "it"),
    "committed_rules": ("it loads the gate with load_gate() and calls its parse() and, through outline_elements(), "
                        "its load_outline() under its own catch, which names SystemExit, and returns what it catches "
                        "as 1 problem"),
    "outline_print": ("it loads the gate with load_gate() and runs tools/build-site.py with exec(), and calls the "
                      "gate's load_outline(), parse() and outline_lines(), all under its own catch, which names "
                      "SystemExit, and returns what it catches as 1 problem"),
    "reading_problems": ("of the gate, it calls only has_visible_text() and load_path(), which call neither parse() "
                         "nor load_tool(), the functions that exiting_gate() replaces"),
    "workflow_path_problems": ("of the gate, it reads only SERVER_ENTRIES, which exiting_gate() leaves as the gate "
                               "binds it"),
    "statement_problems": "it loads the gate with load_gate() and reads only its docstring and ALLOWED_SCRIPTS",
    "version_problems": (f"it loads the gate with load_gate() and {INLINE_GATE} itself and, of what it loads, reads "
                         "only SUPPORTED_PYTHONS"),
    "redirect_break_problems": ("of the gate, it calls only redirect_break(), which calls neither parse() nor "
                                "load_tool(), the functions that exiting_gate() replaces"),
    "reader_pin_problems": ("it loads the gate with load_gate() from the code that it compiles from the bytes that it "
                            "pins, which a stand-in cannot be, calls no function of the gate and reads only the names "
                            "that it pins"),
}


def in_process_run_problems(source: str | None = None, exempt: dict[str, str] = RUN_EXEMPT) -> list[str]:
    """The problems that its rule, the code below, finds in the syntax tree of source, this file by default, given
    exempt; it is for the catches of the loads and runs of the gate or a sibling in this process. The cases of
    RUN_RULE_CASES give the start of each problem that it is to return on their planted sources."""
    names = {"load_gate", "loader", "pinned_baseline", "exiting_gate", "exec", "__import__"}
    attributes = {"exec_module", "load_tool", "run_path", "import_module", "parse"}
    loaders = {"load_gate", "pinned_baseline", "exiting_gate"}

    def run_name(node: ast.AST) -> str | None:
        if not isinstance(node, ast.Call):
            return None
        func = node.func
        if isinstance(func, ast.Name) and func.id in names:
            return func.id
        if (isinstance(func, ast.Attribute) and func.attr in attributes
                and not (func.attr == "parse" and isinstance(func.value, ast.Name) and func.value.id == "ast")):
            return func.attr
        return None

    def handler_names(handler: ast.ExceptHandler) -> set[str]:
        if handler.type is None:
            return {"BaseException"}
        caught = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
        return {node.id if isinstance(node, ast.Name) else getattr(node, "attr", "") for node in caught}

    runs: list[tuple[str | None, int, str, bool]] = []

    def visit(node: ast.AST, owner: str | None, scope: str, held: bool) -> None:
        if isinstance(node, (ast.Try, ast.TryStar)):
            catches = any("SystemExit" in handler_names(handler) for handler in node.handlers)
            for child in node.body:
                visit(child, owner, scope, held or catches)
            for child in [*node.handlers, *node.orelse, *node.finalbody]:
                visit(child, owner, scope, held)
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            inner = owner or scope + node.name
            for child in ast.iter_child_nodes(node):
                if any(child is statement for statement in node.body):
                    visit(child, inner, scope, not owner and inner in loaders)
                else:
                    visit(child, owner, scope, held)
            return
        if isinstance(node, ast.ClassDef) and not owner:
            scope += node.name + "."
        if isinstance(node, ast.Lambda):
            held = False
        name = run_name(node)
        if name:
            runs.append((owner, node.lineno, name, held))
        for child in ast.iter_child_nodes(node):
            visit(child, owner, scope, held)

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8") if source is None else source)
    for statement in tree.body:
        visit(statement, None, "", False)
    exits = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "gate_exit_problems"]
    tuples = [node.value for check in exits for node in ast.walk(check) if isinstance(node, ast.Assign)
              and [ast.unparse(target) for target in node.targets] == ["checks"] and isinstance(node.value, ast.Tuple)]
    held_checks = {ast.unparse(element) for value in tuples for element in value.elts
                   if isinstance(element, (ast.Name, ast.Attribute))}
    problems = [] if tuples else ["this check reads no tuple assigned to checks in gate_exit_problems()"]
    runners: dict[str, int] = {}
    for owner, line, name, held in runs:
        if owner:
            runners.setdefault(owner, line)
        if not held:
            problems.append(f"line {line}: this check reads {owner or 'the module level'} as calling {name}() outside "
                            "every try with a handler that names SystemExit")
    problems += [f"this check reads {owner}() as loading or running the gate or a sibling in this process (line "
                 f"{line}) and finds it neither in the tuple of gate_exit_problems() nor in RUN_EXEMPT with a reason"
                 for owner, line in runners.items() if owner not in held_checks and not exempt.get(owner)]
    problems += [f"RUN_EXEMPT names {name}, which this check either does not read as a function that loads or runs the "
                 "gate or a sibling in this process or finds in the tuple of gate_exit_problems()"
                 for name in exempt if name not in runners or name in held_checks]
    problems += [f"line {node.lineno}: a handler that this check reads as bare or as naming BaseException or "
                 "KeyboardInterrupt"
                 for node in ast.walk(tree) if isinstance(node, ast.ExceptHandler)
                 and handler_names(node) & {"BaseException", "KeyboardInterrupt"}]
    return problems


# The 2 lines that start each planted source of RUN_RULE_CASES, a gate_exit_problems() whose tuple holds held_problems
# and Checks.method_problems; each source's own lines start at line 3.
RUN_RULE_HEAD = "def gate_exit_problems():\n    checks = (held_problems, Checks.method_problems)\n"
RUN_HELD = ("def held_problems():\n    try:\n        load_gate().parse('')\n    except (Exception, SystemExit):\n"
            "        pass\n")
RUN_EXEMPT_HELD = ("def exempt_problems():\n    try:\n        load_gate()\n    except (Exception, SystemExit):\n"
                   "        pass\n")
RUN_UNHELD = "this check reads the module level as calling {}() outside every try with a handler that names SystemExit"
RUN_OWNER = ("this check reads {}() as loading or running the gate or a sibling in this process (line {}) and finds it "
             "neither in the tuple of gate_exit_problems() nor in RUN_EXEMPT with a reason")
RUN_NAMED = ("RUN_EXEMPT names {}, which this check either does not read as a function that loads or runs the gate or "
             "a sibling in this process or finds in the tuple of gate_exit_problems()")
RUN_HANDLER = "line 5: a handler that this check reads as bare or as naming BaseException or KeyboardInterrupt"
# Each case: its name, its source after RUN_RULE_HEAD, the RUN_EXEMPT that in_process_run_problems() is given with it,
# and the start of each problem that it is to return.
RUN_RULE_CASES = [
    ("a held run in a function of the tuple", RUN_HELD, {}, []),
    ("a run at the top level", "load_gate()\n", {}, ["line 3: " + RUN_UNHELD.format("load_gate")]),
    ("2 runs at the top level", "load_gate()\nexec('')\n", {},
     ["line 3: " + RUN_UNHELD.format("load_gate"), "line 4: " + RUN_UNHELD.format("exec")]),
    ("a run under a try whose handler names Exception only", "try:\n    exec('')\nexcept Exception:\n    pass\n", {},
     ["line 4: " + RUN_UNHELD.format("exec")]),
    ("a run in a handler that names SystemExit", "try:\n    pass\nexcept SystemExit:\n    exec('')\n", {},
     ["line 6: " + RUN_UNHELD.format("exec")]),
    ("a run under an if at the top level", "if True:\n    exec('')\n", {}, ["line 4: " + RUN_UNHELD.format("exec")]),
    ("a held run in a method of the tuple", "class Checks:\n    def method_problems(self):\n        try:\n"
     "            self.gate.parse('')\n        except (Exception, SystemExit):\n            pass\n", {}, []),
    ("a held run in a method outside the tuple", "class Other:\n    def parse_problems(self):\n        try:\n"
     "            self.gate.parse('')\n        except (Exception, SystemExit):\n            pass\n", {},
     [RUN_OWNER.format("Other.parse_problems", 6)]),
    ("a held run in a def nested in a function of the tuple", "def held_problems():\n    def inner():\n        try:\n"
     "            load_gate()\n        except (Exception, SystemExit):\n            pass\n    return inner\n", {}, []),
    ("a run in a nested def under a held try", "def held_problems():\n    try:\n        def inner():\n"
     "            load_gate()\n    except (Exception, SystemExit):\n        pass\n", {},
     ["line 6: this check reads held_problems as calling load_gate() outside every try with a handler that names "
      "SystemExit"]),
    ("a held run in a def under an if", "if True:\n    def guarded_problems():\n        try:\n            exec('')\n"
     "        except (Exception, SystemExit):\n            pass\n", {}, [RUN_OWNER.format("guarded_problems", 6)]),
    ("a held run in a def under a try", "try:\n    def tried_problems():\n        try:\n            exec('')\n"
     "        except (Exception, SystemExit):\n            pass\nexcept ImportError:\n    pass\n", {},
     [RUN_OWNER.format("tried_problems", 6)]),
    ("a load in a default", "def held_problems(gate=load_gate()):\n    return gate\n", {},
     ["line 3: " + RUN_UNHELD.format("load_gate")]),
    ("a run in a lambda under a held try",
     "try:\n    run = lambda: exec('')\nexcept (Exception, SystemExit):\n    pass\n", {},
     ["line 4: " + RUN_UNHELD.format("exec")]),
    ("the body of a loader", "def load_gate():\n    return spec.loader.exec_module(module)\n",
     {"load_gate": "a loader"}, []),
    ("a bare handler", "try:\n    pass\nexcept:\n    pass\n", {}, [RUN_HANDLER]),
    ("a handler that names BaseException", "try:\n    pass\nexcept BaseException:\n    pass\n", {}, [RUN_HANDLER]),
    ("a handler that names KeyboardInterrupt",
     "try:\n    pass\nexcept (ValueError, KeyboardInterrupt):\n    pass\n", {}, [RUN_HANDLER]),
    ("an exempt function with its reason", RUN_EXEMPT_HELD, {"exempt_problems": "a reason"}, []),
    ("an exempt function with no reason", RUN_EXEMPT_HELD, {"exempt_problems": ""},
     [RUN_OWNER.format("exempt_problems", 5)]),
    ("an exempt name that runs nothing", "def quiet_problems():\n    return []\n", {"quiet_problems": "a reason"},
     [RUN_NAMED.format("quiet_problems")]),
    ("an exempt name in the tuple", RUN_HELD, {"held_problems": "a reason"}, [RUN_NAMED.format("held_problems")]),
]


def run_rule_case_problems() -> list[str]:
    """A problem for each case of RUN_RULE_CASES whose starts do not match what in_process_run_problems() returns, given
    RUN_RULE_HEAD and the case's source with its RUN_EXEMPT."""
    problems: list[str] = []
    for name, source, exempt, starts in RUN_RULE_CASES:
        try:
            found = in_process_run_problems(RUN_RULE_HEAD + source, exempt)
        except Exception as error:
            problems.append(f"{name}: in_process_run_problems() raised {error!r}")
            continue
        if len(found) != len(starts) or not all(problem.startswith(start) for problem, start in zip(found, starts)):
            count = "1 problem that starts" if len(starts) == 1 else f"{len(starts)} problems that start"
            problems.append(f"{name}: in_process_run_problems() returns {found!r}, not {count} with {starts!r}, in "
                            "order")
    return problems


# Check 7: for each class of character that redirect_break() of the gate refuses (True) or allows (False), characters
# of it. The line feed is among them: redirect_problems() splits site/_redirects at each line feed, so no case that
# runs the gate gives it one, and only this call checks that it is allowed.
BREAK_CHARACTERS = (
    ("\n", False), (" ", False), ("a", False), ("\x00", True), ("\t", True), ("\r", True), ("\x0b", True),
    ("\x0c", True), ("\x1f", True), ("\x7f", True), ("\x85", True), ("\x9f", True), (chr(0x2028), True),
    (chr(0x2029), True), (chr(0xFEFF), True), (chr(0xA0), True), (chr(0x3000), True),
)


def redirect_break_problems(loader=load_gate) -> list[str]:
    """The gate's redirect_break() gives, for each character of BREAK_CHARACTERS, the answer given there."""
    try:
        gate = loader()
        found = [(char, gate.redirect_break(char), expected) for char, expected in BREAK_CHARACTERS]
    except (Exception, SystemExit) as error:
        return [f"redirect_break() could not be read from tools/{GATE.name}: {error!r}"]
    return [f"redirect_break() gives {got} for U+{ord(char):04X}, not {expected}"
            for char, got, expected in found if got != expected]


# Check 7: the function of the gate from which reader_names() reads the redirect reader that reader_pin_problems()
# pins.
READER_ROOT = "redirect_problems"
# Check 7: the functions of the gate's redirect reader, redirect_problems() and each function of the gate that it
# reads, and each that those read in turn, as reader_names() derives them from the gate.
READER_NAMES = ("decoded_segment", "die", "dot_segment", "exact_path_problem", "fold", "list_folder", "load_path",
                "load_tool", "occupied", "path_segment", "pinned_files", "reaches_install", "redirect_break",
                "redirect_problems", "target_problem")
# Check 7: the other names of the gate that those functions read and that a statement of the gate binds, its constants
# and imports, as reader_names() derives them.
READER_GLOBALS = ("EXACT_SEGMENT", "INSTALL_REDIRECTS", "LITERAL_SEGMENT", "LOADED_SEGMENTS", "Path",
                  "REDIRECT_TARGETS", "REPO_ROOT", "REQUESTED_FILES", "REUSED_NAMES", "functools", "os", "re", "stat",
                  "sys", "types")
# Check 7: the sha256 of reader_pin_text() for each name of READER_NAMES and READER_GLOBALS, in UTF-8, recorded after a
# reviewer read the code and the value of each. A reviewer records a new digest only after reading the change.
READER_SHA256 = {
    "decoded_segment": "e57b0e4027ab533d235f6b85d5b1d332fd92e753f877d8cc372a94ebc84c1952",
    "die": "392efc718af6e835c89ca360001dc95775121092b3e10dd75c9050a821bcd97b",
    "dot_segment": "44faecb0de18a4b8eca0cc63272e4fa67dd41db3fb7407ea2d36b263b95933e2",
    "exact_path_problem": "b5267b698166b41e969641c17ccf3e9e65a84eefa5531a294a5f6c37c5d9ccd3",
    "fold": "74d25268877834150b1e50a9999490a6ae7c3ab9d0042822b442f7200e694813",
    "list_folder": "29368418d4f88c591b1cca2caca3ca78249da0286becc74689b5f76e277ab381",
    "load_path": "59548c43b2d8c758f8b9e3fdfbec24f31a98afa82c493196e8927b650287091b",
    "load_tool": "88e8cbae8e9db445cdc4e3bb185634f6a21f7140aa42aaa94941c4e0e7cdca46",
    "occupied": "28ea039c437cae7e67c7b9d61bd398d60b9b136aded480afaa8c3b10a2a67190",
    "path_segment": "4585e8056e57cfe0e42c29306fbf28f72b7d7840c1547734e06ac5374a22195f",
    "pinned_files": "3bd69b5a098bac275f719dff08f9a3dcc7794db1372361a76e072a653c09517f",
    "reaches_install": "be81c8b70d07bb5d0ac4db0b1d54f641558aae970eba6ab1a6d1e2f92c9cb8e7",
    "redirect_break": "775340540fd3db064acb684840f4eb493f12474e564b8e70ab788f809d1d8cac",
    "redirect_problems": "cae136ab69f3f03ae0cfde9d95aad139551b949f3dc0d9de74d9818ae32dc384",
    "target_problem": "9ab8d4bcd7a3c5ca07cc7aa9ec13f69d4e24e6fb087e6f5a27015101ae5a22cd",
    "EXACT_SEGMENT": "8c6c96af990441a69281d416c0b374cdf4bc9351ab4cac03c0370b9b325e619d",
    "INSTALL_REDIRECTS": "50740661e318be5b14f2369fc7e5e2336e81547ff723d193f65c659bfdca0c05",
    "LITERAL_SEGMENT": "da8c981cf383c8012d57b9730ef442cf3e9af548d13489a5aef74e8a711d90fd",
    "LOADED_SEGMENTS": "ed9d57444c89d8aa4361264242ed7e2b5e098a1cd92f9c8f72e9bf4fe0001b4f",
    "Path": "bfcf7cb24e3c30ca249a994d501cee4566fcd9d61ec865d109197e5bb0639a13",
    "REDIRECT_TARGETS": "9881199e9b6f5a5d43e6faa34d3d95e874384448b5c2b138ac48b007f7e6e5fb",
    "REPO_ROOT": "90dae4f82531739655839be072cc4cf2b75dc618f2510dcc6869b7bfc451ce60",
    "REQUESTED_FILES": "6db6e4ea7c22ac56160ce68b0428994295b366bb6f9e126f996288c131716fc9",
    "REUSED_NAMES": "e7d999ddfd0f78f61ba293d19993a1e62fdf3dedf06a77902f6eb27516420c5a",
    "functools": "23782fd107279bee72053f76199cbf7d080a62779ec0fde39e6fb429ad5d5cf9",
    "os": "eddb730fcb19a5fac643bd9cb42009da4c5dc66a210054342aa6afcf5ceb6cc7",
    "re": "604fea19c04cea60b2382156730a1482fb90b98079cb2d8fd4af33d4b894b3a0",
    "stat": "2e3e61b5369b7f8717edc2fd1410571c666e1c702c9ee0305774058d033d7d27",
    "sys": "caa0420e550c5b448fe5209e61755d5f2cd73fe32e43059936b8fd599b5a0430",
    "types": "6eb51196c4e129a6fc3d8dc8c0c695c9c193dea7a1647e35d5f2da0c8dd9b3d5",
}


# Check 7: the fields of the syntax tree that hold a string but bind or declare no name, each as the name of the class
# of its node and of the field: an attribute, the kind and the value of a constant, the source text of an
# interpolation, the keywords of a class pattern, the tag of a type: ignore comment and the keyword of a call.
# binding_sites() fails closed: an entry left out here makes it find more, not less.
UNBOUND_FIELDS = frozenset({("Attribute", "attr"), ("Constant", "kind"), ("Constant", "value"),
                            ("Interpolation", "str"), ("MatchClass", "kwd_attrs"), ("TypeIgnore", "tag"),
                            ("keyword", "arg")})


def binding_sites(tree: ast.Module) -> dict[str, list[int]]:
    """Each name that the source of tree binds or declares by name, at any depth and in any scope, with the line of
    each node that does, found by walking the whole syntax tree: a name node that is not read (ast.Load), the name
    that an import binds for each of its aliases (its asname, or else the 1st part of its dotted name) and no other
    field of an import or of an alias, such as the module of a from import, and each other string that a node other
    than an import or an alias holds in a field, or in a list in a field, other than a type comment and the fields of
    UNBOUND_FIELDS. The forms that it must find are those of BINDING_FORMS, which binding_forms() makes as the product
    of each binding node and each parent node that holds it, sync and async, with the global and the nonlocal
    statement, which declare a name; binding_inventory_problems() holds them against binding_inventory(), read from the
    ast module, and binding_pin_problems() against literals apart from the generator. The walk reads every
    node, so it finds each at the top level, in the body of a def, an async def or a class and in a scope
    nested inside another. pin_value_problems() holds it with SECOND_BINDINGS and LINE_BINDINGS, and
    binding_form_problems() holds it, through the reader pin, with each placement of binding_placements()."""
    found: dict[str, list[int]] = collections.defaultdict(list)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names = [] if isinstance(node.ctx, ast.Load) else [node.id]
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [alias.asname or alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.alias):
            names = []
        else:
            names = [item for field, value in ast.iter_fields(node)
                     if field != "type_comment" and (type(node).__name__, field) not in UNBOUND_FIELDS
                     for item in (value if isinstance(value, list) else [value]) if isinstance(item, str)]
        for name in names:
            found[name].append(node.lineno)
    return found


def scope_reads(table: symtable.SymbolTable) -> set[str]:
    """The names that the scope of table, or a scope inside it, reads as globals, as Python's compiler reads them."""
    names = {symbol.get_name() for symbol in table.get_symbols() if symbol.is_global() and symbol.is_referenced()}
    for child in table.get_children():
        names |= scope_reads(child)
    return names


def reader_names(source: bytes) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """READER_NAMES and READER_GLOBALS as the gate's source gives them: from READER_ROOT, each name that a function
    defined at the top level of the gate reads as a global, in its body by the symbol table that Python's compiler
    builds and in its decorators and defaults by the syntax tree, and that the gate binds at its top level or declares
    global; a def so read is read in turn, and each other such name is a global. A name that the gate binds
    nowhere, such as a builtin or __file__, which the loader sets, is not read."""
    tree = ast.parse(source)
    table = symtable.symtable(importlib.util.decode_source(source), str(GATE), "exec")
    defs = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    tables = {(child.get_name(), child.get_lineno()): child for child in table.get_children()}
    module = {name for name in table.get_identifiers()
              if table.lookup(name).is_assigned() or table.lookup(name).is_imported()}
    module |= {name for node in ast.walk(tree) if isinstance(node, ast.Global) for name in node.names}
    functions: list[str] = []
    others: list[str] = []
    todo = [READER_ROOT]
    while todo:
        name = todo.pop()
        if name in functions:
            continue
        functions.append(name)
        node = defs[name]
        reads = scope_reads(tables[(name, node.lineno)])
        reads |= {child.id for part in (*node.decorator_list, *node.args.defaults, *node.args.kw_defaults)
                  if part is not None for child in ast.walk(part) if isinstance(child, ast.Name)}
        for read in sorted(reads & module):
            if read in defs:
                todo.append(read)
            elif read not in others:
                others.append(read)
    return tuple(sorted(functions)), tuple(sorted(others))


def top_statements(tree: ast.Module, name: str) -> list[ast.stmt]:
    """The statements at the top level of tree that are a def, an async def or a class named name, an assignment, an
    annotated or an augmented assignment with a name node of name in a target, or an import whose asname, or else the
    1st part of its dotted name, is name."""
    found: list[ast.stmt] = []
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names = [statement.name]
        elif isinstance(statement, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            names = [node.id for target in targets for node in ast.walk(target) if isinstance(node, ast.Name)]
        elif isinstance(statement, (ast.Import, ast.ImportFrom)):
            names = [alias.asname or alias.name.split(".")[0] for alias in statement.names]
        else:
            names = []
        if name in names:
            found.append(statement)
    return found


# Check 7: the types of the plain data that pin_value() writes by repr(), each matched as the exact type of a value, by
# identity, so that a subclass, which can write any repr(), is not plain data, and nor is a value whose type compares
# equal to 1 of those types; captured here, when this test is imported, before any code of the gate runs, so that a
# rebinding of the builtin name does not change what plain_data() accepts. capture_problems() holds it for each of
# them but type(None), which is read with the builtin type().
PLAIN_TYPES = (str, bytes, int, float, bool, type(None))
# Check 7: the containers of plain data, a tuple, a list and a dict, each matched by plain_data() as the exact type of a
# value, by identity, and captured here, when this test is imported, before any code of the gate runs, so that a
# rebinding of the builtin name does not change what plain_data() accepts. capture_problems() holds it.
PLAIN_CONTAINERS = (tuple, list, dict)
# Check 7: the other kinds of value that pin_value() writes, a pattern, a module, a class and a path, each matched as
# the exact type of a value, by identity, and captured here, when this test is imported, before any code of the gate
# runs; capture_problems() holds it for each kind but type. type(REPO_ROOT) is the type of a path on this platform;
# Path itself is not.
PIN_KINDS = (re.Pattern, types.ModuleType, type, type(REPO_ROOT))
# Check 7: the kinds of PLAIN_TYPES, PLAIN_CONTAINERS and PIN_KINDS that Python lets no class subclass, and no other
# kind, so that pin_value_problems() fails for each other kind of those 3 tuples whose bare subclass it cannot make,
# for each of these that it can, and for each kind named here that is in none of the 3 tuples. Python lets no class
# subclass other kinds too, such as slice and range, which are in none of the 3 tuples, so FINAL_KINDS does not name
# them.
FINAL_KINDS = (bool, type(None), re.Pattern)


class UnpinnableValue(ValueError):
    """A value of the gate that pin_value() does not write."""


def plain_data(value) -> bool:
    """Whether value is plain data: of exactly 1 type of PLAIN_TYPES, or exactly a tuple or a list whose items are plain
    data, or exactly a dict whose keys and values are plain data, each type compared by identity with 1 type of
    PLAIN_TYPES or PLAIN_CONTAINERS. A value that holds itself is not plain data."""
    plain_tuple, plain_list, plain_dict = PLAIN_CONTAINERS
    try:
        if any(type(value) is kind for kind in PLAIN_TYPES):
            return True
        if type(value) is plain_tuple or type(value) is plain_list:
            return all(plain_data(item) for item in value)
        if type(value) is plain_dict:
            return all(plain_data(key) and plain_data(item) for key, item in value.items())
    except RecursionError:
        return False
    return False


def pin_value(value) -> str:
    """A value of the gate as reader_pin_text() writes it: a pattern by its text and flags, a module, a class or a path
    by its name and plain data (plain_data()) by repr(), each kind matched as the
    exact type of the value, compared by identity with a type that this test captured when it was imported
    (PLAIN_TYPES, PLAIN_CONTAINERS, PIN_KINDS). The exact type of a value is read with the builtin type(), which a
    rebinding of a builtin can change, a class that the reader pin does not see (residual 2 of the module docstring).
    For a value of no such type it raises UnpinnableValue, so that the reader pin fails on it, the reviewed gate
    included: such a value can reach a helper whose code no text of it holds. For example, not a complete list: a dict
    or a list of functions or of classes, a set of functions, a subclass of a type that it writes, a class with its
    own metaclass, an object whose class gives 1 kind of PIN_KINDS as its __class__, or an object whose type compares
    equal to a type of plain data. pin_value_problems() names the values that it holds.
    The pin holds the values that a reviewed gate defines in ordinary code. It writes a module, a class or a path by
    its name, so a helper that such a module, class or path carries, as an attribute, through getattr() or in a
    slot, is in no digest here (the module docstring, residual 2). A value built to pose as another kind in a
    way that this check does not refuse, and code at the gate's top level that changes this test's functions or
    values, are held only by the reviewer who reads the gate's diff, since the gate's code runs in this process before
    the pin reads any value. The digest of the gate's bytes (gate_bytes()) is the control that makes every such gate
    need that review: no change to the gate runs before a reviewer records its GATE_SHA256."""
    pattern, module, kind_of_class, path = PIN_KINDS
    if type(value) is pattern:
        return f"re.compile({value.pattern!r}, {int(value.flags)})"
    if type(value) is module:
        return f"module {value.__name__}"
    if type(value) is kind_of_class:
        return f"class {value.__module__}.{value.__qualname__}"
    if type(value) is path:
        return f"path {value.relative_to(REPO_ROOT)}" if value.is_relative_to(REPO_ROOT) else f"path {value}"
    if plain_data(value):
        return repr(value)
    raise UnpinnableValue("pin_value() does not write its value")


def reader_pin_text(statement: ast.stmt, value) -> str:
    """What READER_SHA256 holds for a pinned name: the syntax tree of the statement of the gate that binds it, with no
    line numbers and with the docstring of a def or a class left out, and its value as the loaded gate holds it: a
    function, or a value with __wrapped__, that a def or an async def binds by the type of each wrapper around it and
    by its defaults, and any other value by pin_value(), so that a value that a def does not bind does not pass as a
    function by having __wrapped__."""
    if (isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and ast.get_docstring(statement, clean=False) is not None):
        statement = copy.copy(statement)
        statement.body = statement.body[1:]
    if (isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef))
            and (isinstance(value, types.FunctionType) or hasattr(value, "__wrapped__"))):
        wrappers: list[str] = []
        while hasattr(value, "__wrapped__"):
            wrappers.append(f"{type(value).__module__}.{type(value).__qualname__}")
            value = value.__wrapped__
        shown = (f"wrapped by {wrappers}; defaults {getattr(value, '__defaults__', None)!r}, "
                 f"{getattr(value, '__kwdefaults__', None)!r}")
    else:
        shown = pin_value(value)
    return ast.dump(statement) + "\n" + shown + "\n"


def reader_pin_problems(source: bytes | None = None) -> list[str]:
    """The reader pin of check 7. GATE_BYTES, or source if given, are read once: reader_names() reads their
    syntax tree and symbol table, and the code that compiling them gives runs as the gate in load_gate(). A problem
    unless the names that reader_names() gives are READER_NAMES and READER_GLOBALS, naming each list and each name that
    it lacks or holds more; unless READER_SHA256 holds exactly those names, naming each name that it lacks or holds
    more; for a star import; for each name that the source binds other than exactly once, at the line of a statement
    at its top level; for each function whose lookup in the loaded gate gives, under its wrappers (__wrapped__),
    anything but the function
    that its def makes: a function, with that def's own code object, the gate's globals and no closure; for each name
    whose value pin_value() refuses (UnpinnableValue); and for each name whose reader_pin_text() does not hash to its
    digest in READER_SHA256. In place of all of these, 1 problem that names the error, if reading the source or loading
    the gate raises an exception or SystemExit: a source that does not parse or compile, a gate from which
    reader_names() cannot derive the names, or a gate whose code raises when it loads. each_name_control_problems()
    holds each of these rules for every name that it is stated for, and the problem that names the error as exactly 1
    problem for a SyntaxError, a ValueError, a SystemExit and a KeyError. binding_form_problems() holds the rule of a
    binding exactly 1 time, at the line of a statement at the top level, for every name with each placement of
    binding_placements();
    a check that skips a binding by another trait of it, the traits that residual 4 of the module docstring names, or an
    error path that gives more than 1 problem for another error, is held by no finite set of gates (residual 4 of the
    module docstring)."""
    try:
        source = GATE_BYTES if source is None else source
        tree, code = ast.parse(source), compile(source, str(GATE), "exec", dont_inherit=True)
        functions, others = reader_names(source)
        gate = load_gate(code)
    except (Exception, SystemExit) as error:
        return [f"the redirect reader of tools/{GATE.name} could not be read: {error!r}"]
    problems: list[str] = []
    for found, written, label in ((functions, READER_NAMES, "READER_NAMES"), (others, READER_GLOBALS, "READER_GLOBALS")):
        if found != written:
            problems.append(f"the gate gives {label} as {list(found)}, not as written: {label} lacks "
                            f"{sorted(set(found) - set(written))} and holds {sorted(set(written) - set(found))} more")
    if set(READER_SHA256) != {*READER_NAMES, *READER_GLOBALS}:
        named = {*READER_NAMES, *READER_GLOBALS}
        problems.append(f"READER_SHA256 does not hold exactly the names of READER_NAMES and READER_GLOBALS: it lacks "
                        f"{sorted(named - set(READER_SHA256))} and holds {sorted(set(READER_SHA256) - named)} more")
    if any(alias.name == "*" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) for alias in node.names):
        problems.append(f"tools/{GATE.name} holds a star import, which can bind any name that the pin holds")
    sites = binding_sites(tree)
    for name in sorted({*functions, *others, *READER_NAMES, *READER_GLOBALS}):
        statements = top_statements(tree, name)
        if len(statements) != 1 or sites.get(name, []) != [statements[0].lineno]:
            problems.append(f"tools/{GATE.name} binds {name} at lines {sites.get(name, [])}, not exactly once, at the "
                            "line of a statement at its top level, so the pin cannot hold the binding that runs")
            continue
        statement, value = statements[0], vars(gate).get(name)
        if isinstance(statement, ast.FunctionDef):
            first = statement.decorator_list[0].lineno if statement.decorator_list else statement.lineno
            made = [constant for constant in code.co_consts if isinstance(constant, types.CodeType)
                    and constant.co_name == name and constant.co_firstlineno == first]
            function = value
            while hasattr(function, "__wrapped__"):
                function = function.__wrapped__
            if not (len(made) == 1 and isinstance(function, types.FunctionType) and function.__code__ is made[0]
                    and function.__globals__ is vars(gate) and function.__closure__ is None):
                problems.append(f"the lookup of {name} in the loaded gate gives {value!r}, which this test cannot show "
                                "to be, under its wrappers, the function that its def at line "
                                f"{statement.lineno} makes")
        try:
            text = reader_pin_text(statement, value)
        except UnpinnableValue as error:
            problems.append(f"{name} of tools/{GATE.name} cannot be pinned: {error}")
            continue
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if digest != READER_SHA256.get(name):
            problems.append(f"{name} of tools/{GATE.name} differs from its pin: its sha256 is {digest}, not "
                            f"{READER_SHA256.get(name)}; record the new digest only after reading the change")
    return problems


# Check 7: the name whose statement at the gate's top level pin_value_problems() replaces, found by the gate's syntax
# tree, and the 2 statements that it puts in its place: REQUESTED_FILES made a subclass of tuple whose repr() is that of
# the plain value, and REQUESTED_FILES made by a call of tuple(), a plain value whose statement differs. Each is 1
# simple statement, so that it can stand in the place of a statement that shares its line with others, where a
# compound statement such as a class cannot follow a semicolon.
PIN_NAME = "REQUESTED_FILES"
PIN_SUBCLASS = ('REQUESTED_FILES = type("_QzTuple", (tuple,), {"__repr__": lambda self: "(\'favicon.ico\',)"})'
                '(("favicon.ico",))')
PIN_PLAIN = 'REQUESTED_FILES = tuple(("favicon.ico",))'
# Check 7: the value that PIN_PLAIN binds, from which pin_value_problems() works out the whole problem that it gives.
PIN_PLAIN_VALUE = ("favicon.ico",)
# Check 7: the 2 pinned names of the gate whose statements pin_shared_gate() moves onto the line of PIN_NAME's
# statement, the 1st before it and the 2nd after it, so that a replaced span that reaches past PIN_NAME's statement
# on its line removes a pinned statement.
PIN_NEIGHBOURS = ("LOADED_SEGMENTS", "REDIRECT_TARGETS")


# Check 7: sources that each bind or declare {name} 1 time, each by a kind of node that binding_sites() reads as a
# binding: a name stored by a for, a with, an async for and an async with inside an async def, an augmented and an
# annotated assignment, an assignment inside an if or an assignment expression, a type alias, a name deleted, an
# except handler, a match capture, a match star and the rest of a mapping pattern, a global and a nonlocal
# statement, a def, an async def and a class inside an if, an import with an asname, a dotted import and a from
# import inside an if, a parameter, a type parameter of each of its 3 kinds, and a name stored inside each kind of
# unpacking target: a tuple, a list and a starred target of an assignment, and a tuple target of a for, of a with and
# of a del statement, so that a binding_sites() that stops reading the names of any 1 of these targets fails.
SECOND_BINDINGS = ("for {name} in ():\n    pass\n", "with open('.') as {name}:\n    pass\n",
                   "if True:\n    {name} = 1\n", "del {name}\n", "({name} := 1)\n",
                   "try:\n    pass\nexcept Exception as {name}:\n    pass\n",
                   "match 1:\n    case {name}:\n        pass\n", "match []:\n    case [*{name}]:\n        pass\n",
                   "match {{}}:\n    case {{**{name}}}:\n        pass\n", "global {name}\n",
                   "def qz():\n    nonlocal {name}\n",
                   "if True:\n    def {name}():\n        pass\n", "if True:\n    async def {name}():\n        pass\n",
                   "if True:\n    class {name}:\n        pass\n", "if True:\n    import os as {name}\n",
                   "if True:\n    import {name}.qz\n", "if True:\n    from os import {name}\n",
                   "def qz({name}):\n    pass\n", "def qz[{name}]():\n    pass\n", "def qz[*{name}]():\n    pass\n",
                   "def qz[**{name}]():\n    pass\n", "{name} += ()\n", "{name}: tuple = ()\n",
                   "async def qz():\n    async for {name} in qy:\n        pass\n",
                   "async def qz():\n    async with qy as {name}:\n        pass\n", "type {name} = tuple\n",
                   "qz, {name} = 1, 2\n", "[{name}] = [1]\n", "*{name}, = ()\n",
                   "for (qz, {name}) in ():\n    pass\n", "with open('.') as (qz, {name}):\n    pass\n",
                   "del (qz, {name})\n")
# Check 7: sources, each with the lines at which binding_sites() must find {name} in it, so that it records the line
# of each node that binds or declares it. 14 sources bind {name} 2 or 3 times on 1 line, so that each kind of node
# that binds or declares a name on 1 line does so on a line where binding_sites() has already found {name}, as
# ast.walk() visits them, but a def, an async def, a class and an except handler, which it visits first on their
# line: a name deleted, a lambda parameter, a def and its parameter, an async def and its parameter, a class and its
# type parameter, a def and its type parameter of each other kind, 2 imports with an asname, 2 from imports, 2
# global and 2 nonlocal statements, an except handler and a name stored in its body, and match captures, a match
# star and the rest of a mapping pattern. 1 source binds {name} on the line after its 1st binding. 2 sources bind
# {name} with a from import of the module {name} and with an import of {name} as qz after it, each of which binds
# another name.
LINE_BINDINGS = (("{name} = (); del {name}\n", [1, 1]), ("{name} = (lambda {name}: 0)\n", [1, 1]),
                 ("def {name}({name}): pass\n", [1, 1]), ("async def {name}(*, {name}): pass\n", [1, 1]),
                 ("class {name}[{name}]: pass\n", [1, 1]), ("def {name}[*{name}](): pass\n", [1, 1]),
                 ("def {name}[**{name}](): pass\n", [1, 1]), ("import os as {name}; import sys as {name}\n", [1, 1]),
                 ("from os import {name}; from sys import {name}\n", [1, 1]),
                 ("global {name}; global {name}\n", [1, 1]),
                 ("def qz():\n    nonlocal {name}; nonlocal {name}\n", [2, 2]),
                 ("try: pass\nexcept Exception as {name}: {name} = ()\n", [2, 2]),
                 ("match ():\n    case [{name}, {{**{name}}}, *{name}]: pass\n", [2, 2, 2]),
                 ("match ():\n    case [{{**{name}}}, {name}]: pass\n", [2, 2]), ("{name} = ()\ndel {name}\n", [1, 2]),
                 ("{name} = ()\nfrom {name} import qz\n", [1]), ("{name} = ()\nimport {name} as qz\n", [1]))
# Check 7: 2nd bindings of PIN_NAME that pin_value_problems() adds to the committed gate, each of which leaves 1
# statement that top_statements() gives for PIN_NAME and leaves its value as it was, so that the reader pin must
# fail by the lines at which binding_sites() finds PIN_NAME, not by its count of statements: each as True, put on the
# line of PIN_NAME's statement before it, or False, put after the gate's last line, its text, and the line of its text
# that binds PIN_NAME, counted from 1. On that line: an assignment expression, a comprehension and a lambda
# parameter; after the last line: an assignment inside a false conditional, a for over nothing and a parameter of a
# def.
GATE_BINDINGS = ((True, "({name} := ()); ", 1), (True, "[{name} for {name} in ()]; ", 1),
                 (True, "(lambda {name}: 0); ", 1), (False, "\nif False:\n    {name} = ()\n", 3),
                 (False, "\nfor {name} in ():\n    pass\n", 2), (False, "\ndef qz({name}):\n    pass\n", 2))
# Check 7: the kinds of scope that hold a statement, other than the top level, in which binding_form_problems() puts
# forms of BINDING_FORMS, each as its code, its words and its head, in which "{}" is z for the outer of 2 scopes
# and y for the inner: a def, an async def and a class. binding_depths() makes the depths of BINDING_DEPTHS from them.
BINDING_SCOPES = (("D", "a def", "def q{}():\n"), ("A", "an async def", "async def q{}():\n"),
                  ("C", "a class", "class Q{}:\n"))
# Check 7: for each need that an entry of BINDING_FORMS names, the codes of the innermost scopes, M for the top level
# and those of BINDING_SCOPES, in which Python compiles a form with that need, and the reason that it refuses the form
# in each other scope. binding_inventory_problems() holds the scopes: each placement that it leaves out must fail to
# compile, and each other placement must compile.
BINDING_NEEDS = {"": ("MDAC", ""),
                 "async": ("A", "Python compiles an async for, an async with and an async list, set or dict "
                                "comprehension only where the innermost scope is an async def"),
                 "function": ("DA", "Python compiles a nonlocal statement only where a def or an async def that "
                                    "encloses it binds the name, and a class scope does not count")}


def binding_depths() -> tuple[tuple[str, str, str, int, str], ...]:
    """The depths at which binding_form_problems() puts forms of BINDING_FORMS: the top level, inside a false
    conditional, each kind of scope of BINDING_SCOPES alone at the top level and each nesting of 2 of them, the 1st
    named the outer; the module docstring states the count of depths.
    Each is its code, the codes of its scopes, outer first, or M for the top level; its words; its head; the number of
    indents of a form inside that head; and the code of its innermost scope, by which BINDING_NEEDS says whether Python
    compiles a form there. A class whose body runs when the gate loads, one at the top level or inside 1 there, holds
    the form inside a false conditional; nothing that a false conditional holds runs, and the body of a def is not run,
    so no form runs when the gate loads.
    Residual 4 of the module docstring states the nestings that are not held."""
    scopes = {code: (words, head) for code, words, head in BINDING_SCOPES}
    depths = [("M", "at the top level, inside a false conditional", "if False:\n", 1, "M")]
    for chain in [*([code] for code in scopes), *([outer, inner] for outer in scopes for inner in scopes)]:
        head = "".join("    " * place + scopes[code][1].format("zy"[place]) for place, code in enumerate(chain))
        indents = len(chain)
        words = " inside ".join(f"the body of {scopes[code][0]}" for code in reversed(chain))
        if set(chain) == {"C"}:
            head += "    " * indents + "if False:\n"
            indents += 1
            words += ", inside a false conditional"
        depths.append(("".join(chain), f"in {words}", head, indents, chain[-1]))
    return tuple(depths)


def binding_forms() -> tuple[tuple[str, str, str], ...]:
    """The forms by which Python source binds or declares a name, made as the product of each binding node and each
    parent node that holds it: each as its words, its text, which binds {name} exactly 1 time
    on each line that holds {name}, and its need, a key of BINDING_NEEDS. They are a name as the target, alone, inside
    a tuple, inside a list and starred, of an assignment, a for, an async for, a with and an async with, and alone,
    inside a tuple and inside a list, of a del statement; the 2nd target of a chained assignment, an augmented and an
    annotated assignment, an annotation with no value, an assignment expression and a type alias; each of the 5 kinds
    of parameter of a def, an async def and a lambda; each of the 3 kinds of type parameter of a def, an async def, a
    class and a type alias; the target of a list, a set, a dict and a generator comprehension, each sync and async; a
    capture, an as pattern, a star and the rest of a mapping pattern in each kind of pattern that holds a pattern (the
    case itself, a sequence, a value of a mapping, a class pattern by position and by keyword, an as pattern and an
    or pattern), a star only in a sequence, since Python compiles it nowhere else (INVENTORY_REFUSED); an import and
    a from import, each with and without an asname, and a dotted import; a def, an async def and a
    class; an except and an except* clause; and the global and the nonlocal statement, which declare a name and which
    binding_sites() reads as a binding. The star import binds names that the source does not name, so it is not here:
    the reader pin refuses it apart. The global statement comes 1st, since Python refuses a global statement at the top
    level after a binding of the name there; and the form of the nonlocal statement also assigns the name in the def
    that encloses it, since Python refuses a nonlocal statement with no such binding. binding_inventory_problems()
    holds these forms against binding_inventory()."""
    forms = [("a global statement", "global {name}\n", "")]
    targets = (("a name as the target", "{name}", "{name}"), ("a name inside a tuple target", "qz, {name}",
                                                              "(qz, {name})"),
               ("a name inside a list target", "[{name}]", "[{name}]"), ("a starred target", "*{name},", "(*{name},)"))
    for statement, text, need, parenthesized in (("an assignment", "{target} = ()\n", "", False),
                                                 ("a for", "for {target} in ():\n    pass\n", "", False),
                                                 ("an async for", "async for {target} in qy:\n    pass\n", "async",
                                                  False),
                                                 ("a with", "with qy as {target}:\n    pass\n", "", True),
                                                 ("an async with", "async with qy as {target}:\n    pass\n", "async",
                                                  True)):
        forms += [(f"{words} of {statement}", text.replace("{target}", wrapped if parenthesized else bare), need)
                  for words, bare, wrapped in targets]
    forms += [(f"{words} of a del statement", "del {target}\n".replace("{target}", wrapped), "")
              for words, _, wrapped in targets[:3]]
    forms += [("the 2nd target of a chained assignment", "qz = {name} = ()\n", ""),
              ("an augmented assignment", "{name} += ()\n", ""),
              ("an annotated assignment", "{name}: tuple = ()\n", ""),
              ("an annotation with no value", "{name}: tuple\n", ""),
              ("an assignment expression", "({name} := ())\n", ""),
              ("a type alias", "type {name} = tuple\n", ""),
              ("an import", "import {name}\n", ""),
              ("a dotted import", "import {name}.qz\n", ""),
              ("an import with an asname", "import os as {name}\n", ""),
              ("a from import", "from os import {name}\n", ""),
              ("a from import with an asname", "from os import path as {name}\n", ""),
              ("a def", "def {name}():\n    pass\n", ""),
              ("an async def", "async def {name}():\n    pass\n", ""),
              ("a class", "class {name}:\n    pass\n", ""),
              ("an except clause", "try:\n    pass\nexcept Exception as {name}:\n    pass\n", ""),
              ("an except* clause", "try:\n    pass\nexcept* Exception as {name}:\n    pass\n", ""),
              ("a nonlocal statement", "{name} = ()\ndef qx():\n    nonlocal {name}\n", "function")]
    for kind, text in (("a positional-only parameter", "{name}, /"), ("a parameter", "{name}"),
                       ("a star parameter", "*{name}"), ("a keyword-only parameter", "*, {name}"),
                       ("a double-star parameter", "**{name}")):
        forms += [(f"{kind} of {owner}", head.replace("{parameter}", text), "")
                  for owner, head in (("a def", "def qy({parameter}):\n    pass\n"),
                                      ("an async def", "async def qy({parameter}):\n    pass\n"),
                                      ("a lambda", "(lambda {parameter}: 0)\n"))]
    for kind, text in (("a type variable", "{name}"), ("a type variable tuple", "*{name}"),
                       ("a parameter specification", "**{name}")):
        forms += [(f"{kind} of {owner}", head.replace("{parameter}", text), "")
                  for owner, head in (("a def", "def qy[{parameter}]():\n    pass\n"),
                                      ("an async def", "async def qy[{parameter}]():\n    pass\n"),
                                      ("a class", "class Qy[{parameter}]:\n    pass\n"),
                                      ("a type alias", "type Qy[{parameter}] = tuple\n"))]
    for kind, text in (("a list comprehension", "[0 {for} {name} in qy]\n"),
                       ("a set comprehension", "{{0 {for} {name} in qy}}\n"),
                       ("a dict comprehension", "{{0: 0 {for} {name} in qy}}\n"),
                       ("a generator expression", "(0 {for} {name} in qy)\n")):
        forms += [(f"the target of {kind}", text.replace("{for}", "for"), ""),
                  (f"the target of an async {kind[2:]}", text.replace("{for}", "async for"),
                   "" if kind == "a generator expression" else "async")]
    for kind, text, alternative in (("a capture", "{name}", "(0 as {name})"), ("an as pattern", "() as {name}",
                                                                              "(0 as {name})"),
                                    ("a star", "*{name}", None),
                                    ("the rest of a mapping pattern", "{{**{name}}}", "{{0: 0, **{name}}}")):
        for parent, head, _ in BINDING_PATTERN_PARENTS:
            if alternative is None and parent != "a sequence pattern":
                continue
            pattern = head.replace("{pattern}", text).replace("{alternative}", alternative or text)
            forms.append((f"{kind} in {parent}", f"match ():\n    case {pattern}:\n        pass\n", ""))
    return tuple(forms)


# Check 7: each kind of pattern that holds a pattern, as binding_forms() places a pattern in it, each as its words, its
# text, in which {pattern} is the pattern placed and {alternative} the 1st alternative of an or pattern, which binds
# the name too, since Python refuses an or pattern whose alternatives bind other names, and its parent node and field.
BINDING_PATTERN_PARENTS = (("a case", "{pattern}", ("Match", "pattern")),
                           ("a sequence pattern", "[{pattern}]", ("MatchSequence", "patterns")),
                           ("a value of a mapping pattern", "{{0: {pattern}}}", ("MatchMapping", "patterns")),
                           ("a class pattern by position", "qy({pattern})", ("MatchClass", "patterns")),
                           ("a class pattern by keyword", "qy(a={pattern})", ("MatchClass", "kwd_patterns")),
                           ("an as pattern", "({pattern}) as qz", ("MatchAs", "pattern")),
                           ("an or pattern", "({alternative}\n          | ({pattern}))", ("MatchOr", "patterns")))
# Check 7: the members of binding_inventory() that no form of BINDING_FORMS holds, since Python compiles none: a star
# pattern in each kind of pattern of BINDING_PATTERN_PARENTS but a sequence, each as its key, the reason and a text
# that binding_inventory_problems() requires Python to refuse.
INVENTORY_REFUSED = tuple(((*fields, "MatchStar", False), "Python compiles a star pattern only inside a sequence pattern",
                           "match ():\n    case " + head.replace("{pattern}", "*{name}").replace("{alternative}", "[]")
                           + ":\n        pass\n")
                          for parent, head, fields in BINDING_PATTERN_PARENTS if parent != "a sequence pattern")
BINDING_DEPTHS = binding_depths()
BINDING_FORMS = binding_forms()
# Check 7: the forms, each as its words, and the depths, each as its code, that binding_forms() and binding_depths()
# must make, in that order, and the number of placements and of bindings of each name that they must give, written
# here as literals apart from the generator, so that a generator narrowed to fewer forms, depths or placements fails
# (binding_pin_problems()). A change to these literals made together with the generator is held only by review.
BINDING_PIN_FORMS = (
    "a global statement", "a name as the target of an assignment", "a name inside a tuple target of an assignment",
    "a name inside a list target of an assignment", "a starred target of an assignment",
    "a name as the target of a for", "a name inside a tuple target of a for", "a name inside a list target of a for",
    "a starred target of a for", "a name as the target of an async for", "a name inside a tuple target of an async for",
    "a name inside a list target of an async for", "a starred target of an async for", "a name as the target of a with",
    "a name inside a tuple target of a with", "a name inside a list target of a with", "a starred target of a with",
    "a name as the target of an async with", "a name inside a tuple target of an async with",
    "a name inside a list target of an async with", "a starred target of an async with",
    "a name as the target of a del statement", "a name inside a tuple target of a del statement",
    "a name inside a list target of a del statement", "the 2nd target of a chained assignment",
    "an augmented assignment", "an annotated assignment", "an annotation with no value", "an assignment expression",
    "a type alias", "an import", "a dotted import", "an import with an asname", "a from import",
    "a from import with an asname", "a def", "an async def", "a class", "an except clause", "an except* clause",
    "a nonlocal statement", "a positional-only parameter of a def", "a positional-only parameter of an async def",
    "a positional-only parameter of a lambda", "a parameter of a def", "a parameter of an async def",
    "a parameter of a lambda", "a star parameter of a def", "a star parameter of an async def",
    "a star parameter of a lambda", "a keyword-only parameter of a def", "a keyword-only parameter of an async def",
    "a keyword-only parameter of a lambda", "a double-star parameter of a def",
    "a double-star parameter of an async def", "a double-star parameter of a lambda", "a type variable of a def",
    "a type variable of an async def", "a type variable of a class", "a type variable of a type alias",
    "a type variable tuple of a def", "a type variable tuple of an async def", "a type variable tuple of a class",
    "a type variable tuple of a type alias", "a parameter specification of a def",
    "a parameter specification of an async def", "a parameter specification of a class",
    "a parameter specification of a type alias", "the target of a list comprehension",
    "the target of an async list comprehension", "the target of a set comprehension",
    "the target of an async set comprehension", "the target of a dict comprehension",
    "the target of an async dict comprehension", "the target of a generator expression",
    "the target of an async generator expression", "a capture in a case", "a capture in a sequence pattern",
    "a capture in a value of a mapping pattern", "a capture in a class pattern by position",
    "a capture in a class pattern by keyword", "a capture in an as pattern", "a capture in an or pattern",
    "an as pattern in a case", "an as pattern in a sequence pattern", "an as pattern in a value of a mapping pattern",
    "an as pattern in a class pattern by position", "an as pattern in a class pattern by keyword",
    "an as pattern in an as pattern", "an as pattern in an or pattern", "a star in a sequence pattern",
    "the rest of a mapping pattern in a case", "the rest of a mapping pattern in a sequence pattern",
    "the rest of a mapping pattern in a value of a mapping pattern",
    "the rest of a mapping pattern in a class pattern by position",
    "the rest of a mapping pattern in a class pattern by keyword", "the rest of a mapping pattern in an as pattern",
    "the rest of a mapping pattern in an or pattern")
BINDING_PIN_DEPTHS = ("M", "D", "A", "C", "DD", "DA", "DC", "AD", "AA", "AC", "CD", "CA", "CC")
BINDING_PIN_PLACEMENTS = 1170
BINDING_PIN_BINDINGS = 1217
# Check 7: the text of each form that binding_forms() must make, beside its words and in the order of
# BINDING_PIN_FORMS, written here as a literal apart from the generator, so that a form whose text is changed
# while its words stay fails (binding_pin_problems()).
BINDING_PIN_TEXTS = (
    ("a global statement", "global {name}\n"),
    ("a name as the target of an assignment", "{name} = ()\n"),
    ("a name inside a tuple target of an assignment", "qz, {name} = ()\n"),
    ("a name inside a list target of an assignment", "[{name}] = ()\n"),
    ("a starred target of an assignment", "*{name}, = ()\n"),
    ("a name as the target of a for", "for {name} in ():\n    pass\n"),
    ("a name inside a tuple target of a for", "for qz, {name} in ():\n    pass\n"),
    ("a name inside a list target of a for", "for [{name}] in ():\n    pass\n"),
    ("a starred target of a for", "for *{name}, in ():\n    pass\n"),
    ("a name as the target of an async for", "async for {name} in qy:\n    pass\n"),
    ("a name inside a tuple target of an async for", "async for qz, {name} in qy:\n    pass\n"),
    ("a name inside a list target of an async for", "async for [{name}] in qy:\n    pass\n"),
    ("a starred target of an async for", "async for *{name}, in qy:\n    pass\n"),
    ("a name as the target of a with", "with qy as {name}:\n    pass\n"),
    ("a name inside a tuple target of a with", "with qy as (qz, {name}):\n    pass\n"),
    ("a name inside a list target of a with", "with qy as [{name}]:\n    pass\n"),
    ("a starred target of a with", "with qy as (*{name},):\n    pass\n"),
    ("a name as the target of an async with", "async with qy as {name}:\n    pass\n"),
    ("a name inside a tuple target of an async with", "async with qy as (qz, {name}):\n    pass\n"),
    ("a name inside a list target of an async with", "async with qy as [{name}]:\n    pass\n"),
    ("a starred target of an async with", "async with qy as (*{name},):\n    pass\n"),
    ("a name as the target of a del statement", "del {name}\n"),
    ("a name inside a tuple target of a del statement", "del (qz, {name})\n"),
    ("a name inside a list target of a del statement", "del [{name}]\n"),
    ("the 2nd target of a chained assignment", "qz = {name} = ()\n"),
    ("an augmented assignment", "{name} += ()\n"),
    ("an annotated assignment", "{name}: tuple = ()\n"),
    ("an annotation with no value", "{name}: tuple\n"),
    ("an assignment expression", "({name} := ())\n"),
    ("a type alias", "type {name} = tuple\n"),
    ("an import", "import {name}\n"),
    ("a dotted import", "import {name}.qz\n"),
    ("an import with an asname", "import os as {name}\n"),
    ("a from import", "from os import {name}\n"),
    ("a from import with an asname", "from os import path as {name}\n"),
    ("a def", "def {name}():\n    pass\n"),
    ("an async def", "async def {name}():\n    pass\n"),
    ("a class", "class {name}:\n    pass\n"),
    ("an except clause", "try:\n    pass\nexcept Exception as {name}:\n    pass\n"),
    ("an except* clause", "try:\n    pass\nexcept* Exception as {name}:\n    pass\n"),
    ("a nonlocal statement", "{name} = ()\ndef qx():\n    nonlocal {name}\n"),
    ("a positional-only parameter of a def", "def qy({name}, /):\n    pass\n"),
    ("a positional-only parameter of an async def", "async def qy({name}, /):\n    pass\n"),
    ("a positional-only parameter of a lambda", "(lambda {name}, /: 0)\n"),
    ("a parameter of a def", "def qy({name}):\n    pass\n"),
    ("a parameter of an async def", "async def qy({name}):\n    pass\n"),
    ("a parameter of a lambda", "(lambda {name}: 0)\n"),
    ("a star parameter of a def", "def qy(*{name}):\n    pass\n"),
    ("a star parameter of an async def", "async def qy(*{name}):\n    pass\n"),
    ("a star parameter of a lambda", "(lambda *{name}: 0)\n"),
    ("a keyword-only parameter of a def", "def qy(*, {name}):\n    pass\n"),
    ("a keyword-only parameter of an async def", "async def qy(*, {name}):\n    pass\n"),
    ("a keyword-only parameter of a lambda", "(lambda *, {name}: 0)\n"),
    ("a double-star parameter of a def", "def qy(**{name}):\n    pass\n"),
    ("a double-star parameter of an async def", "async def qy(**{name}):\n    pass\n"),
    ("a double-star parameter of a lambda", "(lambda **{name}: 0)\n"),
    ("a type variable of a def", "def qy[{name}]():\n    pass\n"),
    ("a type variable of an async def", "async def qy[{name}]():\n    pass\n"),
    ("a type variable of a class", "class Qy[{name}]:\n    pass\n"),
    ("a type variable of a type alias", "type Qy[{name}] = tuple\n"),
    ("a type variable tuple of a def", "def qy[*{name}]():\n    pass\n"),
    ("a type variable tuple of an async def", "async def qy[*{name}]():\n    pass\n"),
    ("a type variable tuple of a class", "class Qy[*{name}]:\n    pass\n"),
    ("a type variable tuple of a type alias", "type Qy[*{name}] = tuple\n"),
    ("a parameter specification of a def", "def qy[**{name}]():\n    pass\n"),
    ("a parameter specification of an async def", "async def qy[**{name}]():\n    pass\n"),
    ("a parameter specification of a class", "class Qy[**{name}]:\n    pass\n"),
    ("a parameter specification of a type alias", "type Qy[**{name}] = tuple\n"),
    ("the target of a list comprehension", "[0 for {name} in qy]\n"),
    ("the target of an async list comprehension", "[0 async for {name} in qy]\n"),
    ("the target of a set comprehension", "{{0 for {name} in qy}}\n"),
    ("the target of an async set comprehension", "{{0 async for {name} in qy}}\n"),
    ("the target of a dict comprehension", "{{0: 0 for {name} in qy}}\n"),
    ("the target of an async dict comprehension", "{{0: 0 async for {name} in qy}}\n"),
    ("the target of a generator expression", "(0 for {name} in qy)\n"),
    ("the target of an async generator expression", "(0 async for {name} in qy)\n"),
    ("a capture in a case", "match ():\n    case {name}:\n        pass\n"),
    ("a capture in a sequence pattern", "match ():\n    case [{name}]:\n        pass\n"),
    ("a capture in a value of a mapping pattern", "match ():\n    case {{0: {name}}}:\n        pass\n"),
    ("a capture in a class pattern by position", "match ():\n    case qy({name}):\n        pass\n"),
    ("a capture in a class pattern by keyword", "match ():\n    case qy(a={name}):\n        pass\n"),
    ("a capture in an as pattern", "match ():\n    case ({name}) as qz:\n        pass\n"),
    ("a capture in an or pattern", "match ():\n    case ((0 as {name})\n          | ({name})):\n        pass\n"),
    ("an as pattern in a case", "match ():\n    case () as {name}:\n        pass\n"),
    ("an as pattern in a sequence pattern", "match ():\n    case [() as {name}]:\n        pass\n"),
    ("an as pattern in a value of a mapping pattern", "match ():\n    case {{0: () as {name}}}:\n        pass\n"),
    ("an as pattern in a class pattern by position", "match ():\n    case qy(() as {name}):\n        pass\n"),
    ("an as pattern in a class pattern by keyword", "match ():\n    case qy(a=() as {name}):\n        pass\n"),
    ("an as pattern in an as pattern", "match ():\n    case (() as {name}) as qz:\n        pass\n"),
    ("an as pattern in an or pattern",
     "match ():\n    case ((0 as {name})\n          | (() as {name})):\n        pass\n"),
    ("a star in a sequence pattern", "match ():\n    case [*{name}]:\n        pass\n"),
    ("the rest of a mapping pattern in a case", "match ():\n    case {{**{name}}}:\n        pass\n"),
    ("the rest of a mapping pattern in a sequence pattern", "match ():\n    case [{{**{name}}}]:\n        pass\n"),
    ("the rest of a mapping pattern in a value of a mapping pattern",
     "match ():\n    case {{0: {{**{name}}}}}:\n        pass\n"),
    ("the rest of a mapping pattern in a class pattern by position",
     "match ():\n    case qy({{**{name}}}):\n        pass\n"),
    ("the rest of a mapping pattern in a class pattern by keyword",
     "match ():\n    case qy(a={{**{name}}}):\n        pass\n"),
    ("the rest of a mapping pattern in an as pattern", "match ():\n    case ({{**{name}}}) as qz:\n        pass\n"),
    ("the rest of a mapping pattern in an or pattern",
     "match ():\n    case ({{0: 0, **{name}}}\n          | ({{**{name}}})):\n        pass\n"))
# Check 7: the number of members of binding_inventory() less INVENTORY_REFUSED, and of INVENTORY_REFUSED, that
# the module docstring states, written here as literals apart from those tables (binding_pin_problems()).
BINDING_PIN_INVENTORY = 74
BINDING_PIN_REFUSED = 6
# Check 7: the binding nodes that binding_inventory() reads from the fields of the ast node classes, each a node whose
# own field holds the name that it binds or declares; the statements of them, which a block of statements holds; and
# the fields that hold a name node as a target, with its context, which the ast module does not give for a field, so
# that they are listed from the language reference, "Naming and binding", and the grammar: binding_inventory_problems()
# holds that each is a field of its class.
BINDING_NODES = (ast.arg, ast.alias, ast.ExceptHandler, ast.MatchAs, ast.MatchStar, ast.MatchMapping, ast.TypeVar,
                 ast.TypeVarTuple, ast.ParamSpec)
BINDING_STATEMENTS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Global, ast.Nonlocal)
TARGET_FIELDS = ((ast.Assign, "targets", "Store"), (ast.AugAssign, "target", "Store"), (ast.AnnAssign, "target", "Store"),
                 (ast.For, "target", "Store"), (ast.AsyncFor, "target", "Store"), (ast.withitem, "optional_vars", "Store"),
                 (ast.comprehension, "target", "Store"), (ast.NamedExpr, "target", "Store"),
                 (ast.TypeAlias, "name", "Store"), (ast.Tuple, "elts", "Store"), (ast.List, "elts", "Store"),
                 (ast.Starred, "value", "Store"), (ast.Delete, "targets", "Del"), (ast.Tuple, "elts", "Del"),
                 (ast.List, "elts", "Del"))


def pin_shared_gate(source: bytes) -> bytes:
    """source with the statements of PIN_NEIGHBOURS moved onto the line of the statement of PIN_NAME, the 1st before
    it and the 2nd after it, with a comment after them."""
    tree = ast.parse(source)
    rows = source.splitlines(keepends=True)
    found = {name: top_statements(tree, name)[0] for name in (PIN_NAME, *PIN_NEIGHBOURS)}
    texts = {name: rows[statement.lineno - 1][statement.col_offset:statement.end_col_offset]
             for name, statement in found.items()}
    before, after = PIN_NEIGHBOURS
    statement = found[PIN_NAME]
    row = rows[statement.lineno - 1]
    rows[statement.lineno - 1] = (row[:statement.col_offset] + texts[before] + b"; " + texts[PIN_NAME] + b"; "
                                  + texts[after] + b"  # moved here by pin_shared_gate()"
                                  + row[statement.end_col_offset:])
    for name in PIN_NEIGHBOURS:
        rows[found[name].lineno - 1] = b"\n"
    return b"".join(rows)


def pin_reflowed_gate(source: bytes) -> bytes:
    """source with the statement of PIN_NAME spread over 3 lines, with a comment after it."""
    statement = top_statements(ast.parse(source), PIN_NAME)[0]
    value = ast.get_source_segment(source.decode("utf-8"), statement.value)
    rows = source.splitlines(keepends=True)
    head = sum(map(len, rows[:statement.lineno - 1])) + statement.col_offset
    tail = sum(map(len, rows[:statement.end_lineno - 1])) + statement.end_col_offset
    return (source[:head] + f"{PIN_NAME} = (\n    {value}\n)  # reflowed by pin_reflowed_gate()".encode("utf-8")
            + source[tail:])


def pin_value_problems() -> list[str]:
    """A problem unless pin_value() writes each plain value below by its repr() and raises UnpinnableValue for each
    other value below: a subclass of dict, of tuple and of str, each with its own repr(), a dict that holds a function
    or a class or that a class keys, a list in a tuple that holds a function, a frozenset of functions, a list that
    holds itself, an object whose class gives each of PIN_KINDS as its __class__, an object whose type compares equal
    to every type, a subclass of types.ModuleType and of the path type, a class with its own metaclass, a subclass of
    dict and of list that holds only plain data, and, for each kind of PLAIN_TYPES, PLAIN_CONTAINERS and PIN_KINDS, an
    instance of a bare subclass, for each kind but those of FINAL_KINDS, and an object whose class gives the kind as
    its __class__, so that each kind test of pin_value() and plain_data() must match the exact type; a problem for
    each such subclass that cannot be made, for each kind of FINAL_KINDS that Python lets a class subclass, and for
    each kind of FINAL_KINDS that is in none of the 3 tuples; unless reader_pin_text() raises it for a subclass of dict
    with __wrapped__ that an assignment binds; unless binding_sites() finds PIN_NAME bound or declared
    exactly 2 times in each source of SECOND_BINDINGS after a statement that binds it, and at exactly the lines that
    LINE_BINDINGS gives for each of its sources; unless reader_pin_problems(), given the committed gate with each
    source of GATE_BINDINGS added, gives exactly 1 problem, which starts by naming the lines at which the gate binds
    PIN_NAME, the line of its statement and the line of the source added, a source placed by that statement and so
    not added where the committed gate binds PIN_NAME by 0 statements or by more; and unless, on each of 3 base
    gates, the committed gate, pin_shared_gate() of it and pin_reflowed_gate() of it, the gate binds PIN_NAME by
    exactly 1 statement at its top level, and reader_pin_problems(), given the gate with that statement, as the
    syntax tree places it, replaced by PIN_SUBCLASS, gives exactly 1 problem, which says that REQUESTED_FILES cannot
    be pinned, and, given it replaced by PIN_PLAIN, exactly 1 problem, the whole text that says that REQUESTED_FILES
    differs from its pin, with the sha256 of reader_pin_text() of PIN_PLAIN's statement and value and the digest that
    READER_SHA256 records, and each gate with the statement replaced keeps the comments of its base gate, as the
    tokenizer reads them.
    Before it replaces the statement of a built base gate, it requires that reader_pin_problems() gives no problem on
    it and that it has the layout of the
    docstring of its builder, in 2 parts, each checked apart (layout()). So a builder that returns its source
    unchanged, or that breaks either part of its layout, fails. control_problems() holds that this check fails with
    each of these rules broken, each part of each layout included."""

    def comments(source: bytes) -> list[str]:
        """The comments of source, as the tokenizer reads them."""
        return [token.string for token in tokenize.tokenize(io.BytesIO(source).readline)
                if token.type == tokenize.COMMENT]

    def layout(shared: bool, gate: bytes) -> str:
        """How gate departs from the layout that the docstring of pin_shared_gate(), if shared, or else of
        pin_reflowed_gate() gives, each of its 2 parts that it breaks named apart, or "" if it has that layout. On the
        shared-line gate: the line of the statement of PIN_NAME, parsed alone, ends with the statements of
        LOADED_SEGMENTS, PIN_NAME and REDIRECT_TARGETS, in that order, as ast.dump() gives each; and the rest of the
        line of the last of them, after it and its leading white space, starts with a comment. On the reflowed gate:
        the statement of PIN_NAME spans exactly 3 lines; and the rest of its last line, after it and its leading white
        space, starts with a comment."""
        try:
            tree = ast.parse(gate)
        except SyntaxError as error:
            return f"it does not parse: {error!r}"
        names = (PIN_NEIGHBOURS[0], PIN_NAME, PIN_NEIGHBOURS[1]) if shared else (PIN_NAME,)
        found = [top_statements(tree, name) for name in names]
        if any(len(statements) != 1 for statements in found):
            return f"it does not bind each of {', '.join(names)} by exactly 1 statement at its top level"
        rows = gate.splitlines(keepends=True)
        departures: list[str] = []
        if shared:
            before, pinned, after = (statements[0] for statements in found)
            moved = f"the statements of {PIN_NEIGHBOURS[0]}, {PIN_NAME} and {PIN_NEIGHBOURS[1]}"
            try:
                alone = [ast.dump(statement) for statement in ast.parse(rows[pinned.lineno - 1]).body[-3:]]
            except SyntaxError:
                alone = []
            last = max((before, pinned, after), key=lambda statement: (statement.end_lineno, statement.end_col_offset))
            if alone != [ast.dump(statement) for statement in (before, pinned, after)]:
                departures.append(f"the line of the statement of {PIN_NAME}, parsed alone, does not end with {moved}, "
                                  "in that order")
            if not rows[last.end_lineno - 1][last.end_col_offset:].lstrip().startswith(b"#"):
                departures.append(f"{moved} have no comment after the last of them")
            return "; ".join(departures)
        pinned = found[0][0]
        reflowed = f"the statement of {PIN_NAME}"
        if pinned.end_lineno - pinned.lineno != 2:
            departures.append(f"{reflowed} does not span exactly 3 lines")
        if not rows[pinned.end_lineno - 1][pinned.end_col_offset:].lstrip().startswith(b"#"):
            departures.append(f"{reflowed} has no comment after it")
        return "; ".join(departures)

    def posing(kind, **attributes):
        """An object whose class gives kind as its __class__, with attributes that pin_value() reads for kind."""
        return type("Posing", (), {"__class__": property(lambda self: kind), **attributes})()

    class EqualMeta(type):
        def __eq__(cls, other):
            return True

        __hash__ = type.__hash__

    class EqualType(metaclass=EqualMeta):
        def __repr__(self):
            return "''"

        def __iter__(self):
            return iter(())

        def items(self):
            return ()

    class ModuleSub(types.ModuleType):
        pass

    class PathSub(type(REPO_ROOT)):
        pass

    class OwnMeta(type):
        pass

    class WithMeta(metaclass=OwnMeta):
        pass

    class DictSub(dict):
        pass

    class ListSub(list):
        pass

    class ConstantDict(dict):
        def __repr__(self):
            return "{}"

    class ConstantTuple(tuple):
        def __repr__(self):
            return "()"

    class ConstantStr(str):
        def __repr__(self):
            return "''"

    class Wrapped(dict):
        __wrapped__ = None

    def helper(segment):
        return segment

    held = [1]
    held.append(held)
    plain = ("favicon.ico", b"#", 301, 0.5, True, None, ("assets",), ["assets", 301], {"check-baseline-pin.py":
             ("load_pin", "Unreadable", "PREFIX")}, {"assets": [("baseline", None)]})
    refused = (("a dict subclass with its own repr()", ConstantDict(ok=helper)),
               ("a tuple subclass with its own repr()", ConstantTuple((helper,))),
               ("a str subclass with its own repr()", ConstantStr("assets")),
               ("a dict that holds a function", {"ok": helper}),
               ("a dict that holds a class", {"ok": ConstantTuple}),
               ("a dict that a class keys", {ConstantTuple: "ok"}),
               ("a list in a tuple that holds a function", (("ok", [helper]),)),
               ("a frozenset of functions", frozenset({helper})),
               ("a list that holds itself", held))
    pattern, module, kind_of_class, path = PIN_KINDS
    refused += (("an object whose class gives re.Pattern as its __class__", posing(pattern, pattern="x", flags=32)),
                ("an object whose class gives types.ModuleType as its __class__", posing(module, __name__="re")),
                ("an object whose class gives type as its __class__",
                 posing(kind_of_class, __getattr__=lambda self, name: "Path")),
                ("an object whose class gives the path type as its __class__",
                 posing(path, is_relative_to=lambda self, other: False, __str__=lambda self: "/qz")),
                ("an object whose type compares equal to every type", EqualType()),
                ("a subclass of types.ModuleType", ModuleSub("qz")),
                ("a subclass of the path type", PathSub(REPO_ROOT)),
                ("a class with its own metaclass", WithMeta),
                ("a dict subclass that holds only plain data", DictSub(assets=301)),
                ("a list subclass that holds only plain data", ListSub(["assets", 301])))
    problems: list[str] = []
    # For each kind that pin_value() or plain_data() matches, an instance of a bare subclass of it, for each kind but
    # those of FINAL_KINDS, and an object whose class gives the kind as its __class__. A kind added to PLAIN_TYPES gets
    # both cases from this loop, but the check fails for it until FINAL_KINDS names it, if Python lets no class subclass
    # it (memoryview, for example), or until made_from gives the arguments that an instance of its bare subclass needs
    # (functools.partial, for example); a kind added to PLAIN_CONTAINERS, which plain_data() unpacks by position, or to
    # PIN_KINDS, which pin_value() and this check unpack by position, stops this check with ValueError until that code
    # is edited too. A subclass that cannot be made, as a class or as an instance from the arguments here, fails, never
    # a skip, and so does a kind of FINAL_KINDS that Python lets a class subclass, or that is in none of the 3 tuples,
    # such as slice, which Python lets no class subclass either.
    made_from = {types.ModuleType: ("qz",), kind_of_class: ("QzClass", (), {})}
    common = {"pattern": "x", "flags": 32, "__name__": "re", "__getattr__": lambda self, name: "Path",
              "is_relative_to": lambda self, other: False, "__str__": lambda self: "/qz",
              "__iter__": lambda self: iter(()), "items": lambda self: ()}
    for kind in (*PLAIN_TYPES, *PLAIN_CONTAINERS, *PIN_KINDS):
        named = f"{kind.__module__}.{kind.__qualname__}"
        final = any(kind is unsubclassable for unsubclassable in FINAL_KINDS)
        refused += ((f"an object whose class gives {named} as its __class__", posing(kind, **common)),)
        try:
            subclass = type(f"QzSub_{kind.__name__}", (kind,), {})
        except TypeError as error:
            if not final:
                problems.append(f"a bare subclass of {named}, which FINAL_KINDS does not name, could not be made: "
                                f"{error!r}")
            continue
        if final:
            problems.append(f"a bare subclass of {named} was made, though FINAL_KINDS names it as a kind that Python "
                            "lets no class subclass")
        try:
            refused += ((f"an instance of a bare subclass of {named}", subclass(*made_from.get(kind, ()))),)
        except Exception as error:
            problems.append(f"an instance of a bare subclass of {named} could not be made: {error!r}")
    for kind in FINAL_KINDS:
        if not any(kind is captured for captured in (*PLAIN_TYPES, *PLAIN_CONTAINERS, *PIN_KINDS)):
            problems.append(f"FINAL_KINDS names {kind.__module__}.{kind.__qualname__}, which is in none of "
                            "PLAIN_TYPES, PLAIN_CONTAINERS and PIN_KINDS")
    for value in plain:
        try:
            written = pin_value(value)
        except UnpinnableValue as error:
            problems.append(f"pin_value() refuses {value!r}, which is plain data: {error}")
            continue
        if written != repr(value):
            problems.append(f"pin_value() writes {value!r} as {written!r}, not by its repr()")
    for label, value in refused:
        try:
            problems.append(f"pin_value() writes {label} as {pin_value(value)!r}, not raising UnpinnableValue")
        except UnpinnableValue:
            pass
    try:
        problems.append(f"reader_pin_text() writes a value with __wrapped__ that an assignment binds as "
                        f"{reader_pin_text(ast.parse('X = 1').body[0], Wrapped(ok=helper))!r}, not raising "
                        "UnpinnableValue")
    except UnpinnableValue:
        pass
    bound = f"{PIN_NAME} = ()\n"
    for text in SECOND_BINDINGS:
        source = bound + text.format(name=PIN_NAME)
        sites = binding_sites(ast.parse(source)).get(PIN_NAME, [])
        if len(sites) != 2:
            problems.append(f"binding_sites() finds {PIN_NAME} at lines {sites} in {source!r}, not 2 times")
    for text, lines in LINE_BINDINGS:
        source = text.format(name=PIN_NAME)
        sites = binding_sites(ast.parse(source)).get(PIN_NAME, [])
        if sorted(sites) != lines:
            problems.append(f"binding_sites() finds {PIN_NAME} at lines {sites} in {source!r}, not at lines {lines}")
    gate_rows = GATE_BYTES.splitlines(keepends=True)
    # The sources of GATE_BINDINGS are placed by the 1 statement of PIN_NAME in the committed gate; where it binds
    # PIN_NAME by 0 statements or by more, or does not parse, none is added, and the loop over the base gates below
    # names the count or the error.
    try:
        pinned_statements = top_statements(ast.parse(GATE_BYTES), PIN_NAME)
    except SyntaxError:
        pinned_statements = []
    pinned_statement = pinned_statements[0] if len(pinned_statements) == 1 else None
    offset = (0 if pinned_statement is None
              else sum(map(len, gate_rows[:pinned_statement.lineno - 1])) + pinned_statement.col_offset)
    for on_line, text, line in GATE_BINDINGS if pinned_statement is not None else ():
        added = text.format(name=PIN_NAME).encode("utf-8")
        found = reader_pin_problems(GATE_BYTES[:offset] + added + GATE_BYTES[offset:] if on_line
                                    else GATE_BYTES + added)
        sites = [pinned_statement.lineno, (pinned_statement.lineno - 1 if on_line else len(gate_rows)) + line]
        naming = f"tools/{GATE.name} binds {PIN_NAME} at lines {sites}, "
        if len(found) != 1 or not found[0].startswith(naming):
            problems.append(f"reader_pin_problems() gives {found!r} on the committed gate with {added!r} added, not 1 "
                            f"problem that starts {naming!r}")
    bases = [("the committed gate", GATE_BYTES)]
    for label, build, shared in (("the shared-line gate", pin_shared_gate, True),
                                 ("the reflowed gate", pin_reflowed_gate, False)):
        try:
            base = build(GATE_BYTES)
            found = reader_pin_problems(base)
        except Exception as error:
            problems.append(f"{label}, {build.__name__}() of tools/{GATE.name}, could not be built or read: {error!r}")
            continue
        if found:
            problems.append(f"reader_pin_problems() gives {found!r} on {label}, not no problem")
            continue
        departure = layout(shared, base)
        if departure:
            problems.append(f"{label}, {build.__name__}() of tools/{GATE.name}, is not in the layout of the docstring "
                            f"of {build.__name__}(): {departure}")
            continue
        bases.append((label, base))
    # The whole problem that PIN_PLAIN must give: the sha256 of reader_pin_text() of its statement and of the value
    # that it binds, PIN_PLAIN_VALUE, and the digest that READER_SHA256 records.
    plain_digest = hashlib.sha256(reader_pin_text(ast.parse(PIN_PLAIN).body[0], PIN_PLAIN_VALUE)
                                  .encode("utf-8")).hexdigest()
    differs = (f"{PIN_NAME} of tools/{GATE.name} differs from its pin: its sha256 is {plain_digest}, not "
               f"{READER_SHA256.get(PIN_NAME)}; record the new digest only after reading the change")
    for label, base in bases:
        try:
            statements = top_statements(ast.parse(base), PIN_NAME)
        except (SyntaxError, ValueError) as error:
            problems.append(f"{label} could not be parsed, so its statement of {PIN_NAME} was not found: {error!r}")
            continue
        if len(statements) != 1:
            problems.append(f"{label} binds {PIN_NAME} by {len(statements)} statements at its top level, not by 1 "
                            "statement")
            continue
        # The statement's span in the base gate: its lines as the syntax tree counts them, and its columns, which are
        # offsets in the UTF-8 bytes of a line, so that a comment or another statement beside it stays outside the span.
        lines = base.splitlines(keepends=True)
        first = sum(map(len, lines[:statements[0].lineno - 1])) + statements[0].col_offset
        last = sum(map(len, lines[:statements[0].end_lineno - 1])) + statements[0].end_col_offset
        for replacement, start, whole in (
                (PIN_SUBCLASS, f"REQUESTED_FILES of tools/{GATE.name} cannot be pinned: ", False),
                (PIN_PLAIN, differs, True)):
            changed = base[:first] + replacement.encode("utf-8") + base[last:]
            try:
                found = reader_pin_problems(changed)
            except Exception as error:
                problems.append(f"reader_pin_problems() raised {error!r} on {label} with {replacement!r}")
                continue
            if len(found) != 1 or not (found[0] == start if whole else found[0].startswith(start)):
                problems.append(f"reader_pin_problems() gives {found!r} on {label} with {replacement!r}, not 1 "
                                f"problem that {'reads' if whole else 'starts'} {start!r}")
            try:
                kept = comments(changed) == comments(base)
            except Exception as error:
                problems.append(f"the comments of {label} with {replacement!r} could not be read: {error!r}")
                continue
            if not kept:
                problems.append(f"{label} with {replacement!r} does not keep the comments of {label}")
    return problems


def binding_placements(name: str) -> list[tuple[str, str, str, str, list[int]]]:
    """Each form of BINDING_FORMS placed at each depth of BINDING_DEPTHS at which BINDING_NEEDS says that Python
    compiles it, binding name: each as its words, the code and the words of its depth, its block, the head of the
    depth with the form indented inside it, and the line of each binding in the block, counted from 0, each line of
    the form that holds {name}."""
    placements: list[tuple[str, str, str, str, list[int]]] = []
    for form, text, need in BINDING_FORMS:
        for code, words, head, indents, scope in BINDING_DEPTHS:
            if scope not in BINDING_NEEDS[need][0]:
                continue
            rows = text.splitlines(keepends=True)
            lines = [head.count("\n") + offset for offset, row in enumerate(rows) if "{name}" in row]
            placements.append((form, code, words, head + "".join("    " * indents + row for row in rows)
                               .format(name=name), lines))
    return placements


def binding_form_gate(name: str) -> tuple[bytes, int, list[tuple[str, str, int]], list[tuple[str, str]]]:
    """The committed gate with name bound by each placement of binding_placements(), each in a block of its own, all
    put before the statement at the gate's top level that binds name, before its decorators; the line of that
    statement in the result; for each binding that a form adds, its words, the words of its depth and its line in the
    result; and each placement as its form and the code of its depth. Raises ValueError, which names the error,
    unless the gate parses, and ValueError unless it binds name by exactly 1 statement at its top level."""
    try:
        statements = top_statements(ast.parse(GATE_BYTES), name)
    except SyntaxError as error:
        raise ValueError(f"tools/{GATE.name} could not be parsed: {error!r}") from error
    if len(statements) != 1:
        raise ValueError(f"tools/{GATE.name} binds {name} by {len(statements)} statements at its top level, not by 1 "
                         "statement")
    statement = statements[0]
    decorators = getattr(statement, "decorator_list", [])
    start = decorators[0].lineno if decorators else statement.lineno
    blocks: list[str] = []
    bindings: list[tuple[str, str, int]] = []
    placed: list[tuple[str, str]] = []
    line = start
    for form, code, words, block, lines in binding_placements(name):
        bindings += [(form, words, line + each) for each in lines]
        placed.append((form, code))
        blocks.append(block)
        line += block.count("\n")
    rows = GATE_BYTES.splitlines(keepends=True)
    added = "".join(blocks).encode("utf-8")
    return b"".join((*rows[:start - 1], added, *rows[start - 1:])), statement.lineno + line - start, bindings, placed


def binding_pairs() -> collections.Counter:
    """Each form of BINDING_FORMS with the code of each depth of BINDING_DEPTHS at which BINDING_NEEDS says that
    Python compiles it, read from those 3 tables apart from binding_placements(), each counted 1 time."""
    return collections.Counter((form, depth[0]) for form, _, need in BINDING_FORMS for depth in BINDING_DEPTHS
                               if depth[4] in BINDING_NEEDS[need][0])


def binding_inventory() -> set[tuple[str, str, str, bool]]:
    """Each way in which a node can bind or declare a name, read from the ast node classes of the ast module and the
    types of their fields (_fields, _field_types), apart from BINDING_FORMS: each as its parent node class, the field
    that holds it, its own node class, with the context of a name node, and whether it is the target of an async
    comprehension. Each node of BINDING_NODES in each field of each class whose type admits it; each name node in each
    field of TARGET_FIELDS; and each statement of BINDING_STATEMENTS, whose parent is a block of statements ("block"). A
    node that holds arguments, a with item, a comprehension or a case stands in for it as the parent, so that a
    parameter of a def, of an async def and of a lambda, the target of an async and a sync comprehension of each kind
    and that of a with and an async with are each a member of its own."""
    classes = {kind for kind in vars(ast).values() if isinstance(kind, type) and issubclass(kind, ast.AST)}

    def kinds(annotation) -> set[type]:
        if getattr(annotation, "__args__", None) is not None:
            return {kind for each in annotation.__args__ for kind in kinds(each)}
        return {annotation} if isinstance(annotation, type) and issubclass(annotation, ast.AST) else set()

    fields = {(kind, field): kinds(annotation) for kind in classes
              for field, annotation in (getattr(kind, "_field_types", None) or {}).items() if field in kind._fields}
    stand_ins = {held: [kind for (kind, _), types_held in fields.items() if held in types_held]
                 for held in (ast.arguments, ast.withitem, ast.comprehension, ast.match_case)}

    def members(kind: type, field: str, binder: str) -> set[tuple[str, str, str, bool]]:
        if kind in stand_ins:
            return {(owner.__name__, field, binder, flag) for owner in stand_ins[kind]
                    for flag in ((False, True) if kind is ast.comprehension else (False,))}
        return {(kind.__name__, field, binder, False)}

    inventory = {member for (kind, field), types_held in fields.items() for binder in BINDING_NODES
                 if any(issubclass(binder, held) for held in types_held)
                 for member in members(kind, field, binder.__name__)}
    inventory |= {member for kind, field, context in TARGET_FIELDS for member in members(kind, field, f"Name({context})")}
    return inventory | {("block", "statements", kind.__name__, False) for kind in BINDING_STATEMENTS}


def binding_members(tree: ast.AST, name: str) -> set[tuple[str, str, str, bool]]:
    """The members of binding_inventory() that tree holds for name, read with ast.walk: each node that binds or declares
    name, as binding_inventory() writes it."""
    parents = {child: (node, field) for node in ast.walk(tree) for field, value in ast.iter_fields(node)
               for child in (value if isinstance(value, list) else [value]) if isinstance(child, ast.AST)}
    found: set[tuple[str, str, str, bool]] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            binds, kind = node.id == name and not isinstance(node.ctx, ast.Load), f"Name({type(node.ctx).__name__})"
        elif isinstance(node, ast.alias):
            binds, kind = (node.asname or node.name.split(".")[0]) == name, "alias"
        elif isinstance(node, ast.arg):
            binds, kind = node.arg == name, "arg"
        elif isinstance(node, ast.MatchMapping):
            binds, kind = node.rest == name, "MatchMapping"
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            binds, kind = name in node.names, type(node).__name__
        else:
            binds, kind = getattr(node, "name", None) == name and isinstance(node, ast.AST), type(node).__name__
        if not binds:
            continue
        if isinstance(node, ast.stmt):
            found.add(("block", "statements", kind, False))
            continue
        parent, field = parents[node]
        flag = isinstance(parent, ast.comprehension) and bool(parent.is_async)
        if isinstance(parent, (ast.arguments, ast.withitem, ast.comprehension, ast.match_case)):
            parent = parents[parent][0]
        found.add((type(parent).__name__, field, kind, flag))
    return found


def binding_inventory_problems() -> list[str]:
    """A problem unless the members of binding_inventory() that ast.walk finds across the placements of
    binding_placements() (binding_members()) are exactly the members of binding_inventory() less those of
    INVENTORY_REFUSED, naming each member that no placement holds and each that a placement holds and the inventory
    does not; for each member of INVENTORY_REFUSED that is not in binding_inventory(), or whose text Python compiles;
    for each class and field of TARGET_FIELDS that is not a field of that class; for each placement that Python does
    not compile alone; and for each form of BINDING_FORMS at each depth of BINDING_DEPTHS that BINDING_NEEDS leaves
    out that Python compiles, naming the reason that BINDING_NEEDS gives. So a member of binding_inventory(), sync or
    async, that neither BINDING_FORMS nor INVENTORY_REFUSED holds fails, as does a placement left out with no reason. It
    reads the ast module of the Python that runs it, and the contexts of TARGET_FIELDS from that table (residual 4 of
    the module docstring)."""
    name = "qzbound"
    problems = [f"TARGET_FIELDS names {kind.__name__}.{field}, which is not a field of {kind.__name__}"
                for kind, field, _ in TARGET_FIELDS if field not in kind._fields]
    inventory = binding_inventory()
    held: set[tuple[str, str, str, bool]] = set()
    for form, code, _, block, _ in binding_placements(name):
        try:
            compile(block, "<placement>", "exec")
            held |= binding_members(ast.parse(block), name)
        except SyntaxError as error:
            problems.append(f"Python does not compile {form} at depth {code}: {error!r}")
    for member, reason, text in INVENTORY_REFUSED:
        if member not in inventory:
            problems.append(f"INVENTORY_REFUSED names {member!r}, which binding_inventory() does not hold")
        try:
            compile(text.format(name=name), "<refused>", "exec")
            problems.append(f"Python compiles {text!r}, which INVENTORY_REFUSED says it refuses: {reason}")
        except SyntaxError:
            pass
    wanted = inventory - {member for member, _, _ in INVENTORY_REFUSED}
    problems += [f"no placement of binding_placements() holds {member!r} of binding_inventory()"
                 for member in sorted(wanted - held)]
    problems += [f"a placement of binding_placements() holds {member!r}, which binding_inventory() does not hold"
                 for member in sorted(held - wanted)]
    for form, form_text, need in BINDING_FORMS:
        scopes, reason = BINDING_NEEDS[need]
        for code, _, head, indents, scope in BINDING_DEPTHS:
            if scope in scopes:
                continue
            block = head + "".join("    " * indents + row for row in form_text.splitlines(keepends=True))
            try:
                compile(block.format(name=name), "<left out>", "exec")
                problems.append(f"Python compiles {form} at depth {code}, which BINDING_NEEDS leaves out: {reason}")
            except SyntaxError:
                pass
    return problems


def binding_pin_problems() -> list[str]:
    """A problem unless binding_forms() and BINDING_FORMS each hold exactly the forms of BINDING_PIN_FORMS, as their
    words and in that order; for each form of either whose text is not the text that BINDING_PIN_TEXTS pins beside its
    words; unless binding_depths() and BINDING_DEPTHS each hold exactly the depths of BINDING_PIN_DEPTHS, as their
    codes and in that order; unless binding_pairs() and binding_placements() each give BINDING_PIN_PLACEMENTS
    placements, which bind each name BINDING_PIN_BINDINGS times; unless binding_inventory() less INVENTORY_REFUSED
    holds BINDING_PIN_INVENTORY members and INVENTORY_REFUSED holds BINDING_PIN_REFUSED; and unless the module
    docstring states the counts of forms, of depths, of placements, of bindings, of inventory members and of refused
    members, as those literals give them, and the docstring of binding_depths() points to the module docstring for the
    count of depths. The pins are literals written apart from the generator, so that a generator narrowed to fewer
    forms, depths or placements, a form whose text changes while its words stay, such as a dotted import made a plain
    import, or a docstring count that differs, fails, though binding_pairs() reads the same tables as
    binding_placements(). An edit that changes a pinned literal together with the code that it pins passes; that is a
    visible change, held by review (residual 4 of the module docstring)."""
    problems: list[str] = []
    for table, pinned, made in (
            ("binding_forms()", BINDING_PIN_FORMS, tuple(form for form, _, _ in binding_forms())),
            ("BINDING_FORMS", BINDING_PIN_FORMS, tuple(form for form, _, _ in BINDING_FORMS)),
            ("binding_depths()", BINDING_PIN_DEPTHS, tuple(depth[0] for depth in binding_depths())),
            ("BINDING_DEPTHS", BINDING_PIN_DEPTHS, tuple(depth[0] for depth in BINDING_DEPTHS))):
        if made != pinned:
            problems.append(f"{table} holds {len(made)} entries, not the {len(pinned)} pinned in their order; it "
                            f"leaves out {[each for each in pinned if each not in made][:3]!r} and adds "
                            f"{[each for each in made if each not in pinned][:3]!r}, the 1st 3 of each")
    texts = dict(BINDING_PIN_TEXTS)
    if tuple(texts) != BINDING_PIN_FORMS:
        problems.append("BINDING_PIN_TEXTS does not pin a text beside the words of each form of BINDING_PIN_FORMS, "
                        "1 time each and in their order")
    for table, made in (("binding_forms()", binding_forms()), ("BINDING_FORMS", BINDING_FORMS)):
        problems += [f"{table} makes {form} as {text!r}, not as {texts[form]!r}, the text that BINDING_PIN_TEXTS pins"
                     for form, text, _ in made if form in texts and text != texts[form]]
    for what, count, pinned in (("the members of binding_inventory() less INVENTORY_REFUSED",
                                 len(binding_inventory()) - len(INVENTORY_REFUSED), BINDING_PIN_INVENTORY),
                                ("the members of INVENTORY_REFUSED", len(INVENTORY_REFUSED), BINDING_PIN_REFUSED)):
        if count != pinned:
            problems.append(f"{what} number {count}, not the {pinned} pinned")
    placements = binding_placements("qzpinned")
    for what, count, pinned in (("the placements of binding_pairs()", sum(binding_pairs().values()),
                                 BINDING_PIN_PLACEMENTS),
                                ("the placements of binding_placements()", len(placements), BINDING_PIN_PLACEMENTS),
                                ("the bindings of each name in the placements of binding_placements()",
                                 sum(len(lines) for *_, lines in placements), BINDING_PIN_BINDINGS)):
        if count != pinned:
            problems.append(f"{what} number {count}, not the {pinned} pinned")
    module_doc = " ".join((__doc__ or "").split())
    depth_doc = " ".join((binding_depths.__doc__ or "").split())
    for where, doc, words in (
            ("the module docstring", module_doc,
             f"binding_forms() makes the {len(BINDING_PIN_FORMS)} forms of BINDING_FORMS"),
            ("the module docstring", module_doc,
             f"binding_depths() makes the {len(BINDING_PIN_DEPTHS)} depths of BINDING_DEPTHS"),
            ("the module docstring", module_doc,
             f"{BINDING_PIN_PLACEMENTS} placements in all, and {BINDING_PIN_BINDINGS} bindings of each name"),
            ("the module docstring", module_doc,
             f"are exactly the {BINDING_PIN_INVENTORY} that remain of the "
             f"{BINDING_PIN_INVENTORY + BINDING_PIN_REFUSED} that binding_inventory() reads"),
            ("the module docstring", module_doc,
             f"once the {BINDING_PIN_REFUSED} that Python compiles nowhere (INVENTORY_REFUSED) are taken away"),
            ("the docstring of binding_depths()", depth_doc, "the module docstring states the count of depths")):
        if words not in doc:
            problems.append(f"{where} does not state {words!r}")
    return problems


def binding_form_problems(names: tuple[str, ...] | None = None) -> list[str]:
    """The problems of binding_pin_problems(), which holds the generator against literals apart from it, so that a
    generator narrowed to fewer forms, depths or placements fails, and of binding_inventory_problems(); and, for each
    name of READER_NAMES and READER_GLOBALS, or of names if given, a problem unless binding_form_gate() of the name
    places exactly the pairs of binding_pairs(), each form at each depth at which Python compiles it, each exactly 1
    time, read from the tables apart from binding_placements(), so that a placement that binding_placements() leaves
    out fails; and unless reader_pin_problems(), given binding_form_gate() of the name, gives exactly 1 problem, the
    problem that the gate binds the name at lines other than once, at the line of a statement at its top level, and
    names in it
    exactly the line of that statement and the line of each binding that a placement of binding_placements() adds, each
    as many times as it binds the name there, so that a binding check that skips any 1 placement, for any 1 name, fails.
    Each problem names the form and the depth of each line that the reader pin does not name, and each line that it
    names and no binding gives. It holds the forms and the depths that those 2 tables give; a check that skips a binding
    by any other trait of it, the traits that residual 4 of the module docstring names, is not held by any finite set of
    such gates and rests on review (residual 4 of the module docstring). control_problems() holds its rules."""
    gate = f"tools/{GATE.name}"
    problems: list[str] = binding_pin_problems() + binding_inventory_problems()
    pairs = binding_pairs()
    for name in (*READER_NAMES, *READER_GLOBALS) if names is None else names:
        where = f"the committed gate with {name} bound by each placement of binding_placements()"
        try:
            source, statement_line, bindings, placed = binding_form_gate(name)
        except ValueError as error:
            problems.append(f"{where} could not be built: {error}")
            continue
        placed_pairs = collections.Counter(placed)
        if placed_pairs != pairs:
            problems.append(f"binding_form_gate() places {sum(placed_pairs.values())} forms at depths on {where}, not "
                            f"the {sum(pairs.values())} pairs of binding_pairs(), each 1 time; it leaves out "
                            f"{sorted((pairs - placed_pairs).elements())[:3]!r} and adds "
                            f"{sorted((placed_pairs - pairs).elements())[:3]!r}, the 1st 3 of each")
        try:
            found = reader_pin_problems(source)
        except (Exception, SystemExit) as error:
            problems.append(f"reader_pin_problems() raised {error!r} on {where}")
            continue
        named = re.fullmatch(rf"{re.escape(gate)} binds {re.escape(name)} at lines \[([0-9, ]*)\], not exactly once, "
                             r"at the line of a statement at its top level, so the pin cannot hold the binding that "
                             r"runs",
                             found[0]) if len(found) == 1 else None
        if named is None:
            problems.append(f"reader_pin_problems() gives {found!r} on {where}, not exactly 1 problem that names the "
                            f"lines at which it binds {name}")
            continue
        lines = collections.Counter(int(each) for each in named[1].split(", ") if each)
        wanted = collections.Counter([statement_line, *(line for _, _, line in bindings)])
        missing, extra = wanted - lines, lines - wanted
        if missing[statement_line]:
            problems.append(f"reader_pin_problems() does not name line {statement_line}, the statement of {name}, on "
                            f"{where}")
        for form, depth, line in bindings:
            if missing[line]:
                problems.append(f"reader_pin_problems() does not find {name} bound by {form} {depth}, at line {line} "
                                f"of {where}")
        for line in sorted(extra.elements()):
            problems.append(f"reader_pin_problems() names line {line} of {where}, at which no form binds {name}, or "
                            "names it more times than forms bind it there")
    return problems


def capture_problems() -> list[str]:
    """A problem unless the kinds that pin_value() and plain_data() match are those captured when this test was
    imported: with re.Pattern, types.ModuleType, this test's REPO_ROOT (the path kind is type(REPO_ROOT)), str, bytes,
    int, float, bool, tuple, list or dict rebound to a stand-in, 1 name at a time, pin_value() still writes a real
    value of that kind as before and refuses an instance of the stand-in; and a problem for each name that is not
    restored once the last of them has been rebound, which is then restored, so that no later check runs with it
    rebound. It holds no rebinding of type: the exact type of a value is read with the builtin type(), and a stand-in
    for it breaks that reading itself, so the capture of type and of type(None), and of the reading of type(), rests
    on review (residual 2 of the module docstring)."""

    def stand_in(**attributes):
        """A class that is none of the kinds, with attributes that pin_value() reads for each kind."""
        return type("QzStandIn", (), {"pattern": "qz", "flags": 2, "__name__": "re", "__iter__": lambda self: iter(()),
                                      "items": lambda self: (), **attributes})

    root = REPO_ROOT
    path_stand_in = stand_in(__fspath__=lambda self: str(root), is_relative_to=lambda self, other: False)()
    held = (("re.Pattern", vars(re), "Pattern", re.compile("qz", re.I), stand_in()),
            ("types.ModuleType", vars(types), "ModuleType", types, stand_in()),
            ("REPO_ROOT", globals(), "REPO_ROOT", REPO_ROOT / "tools", path_stand_in),
            ("str", vars(builtins), "str", "favicon.ico", stand_in()),
            ("bytes", vars(builtins), "bytes", b"#", stand_in()),
            ("int", vars(builtins), "int", 301, stand_in()),
            ("float", vars(builtins), "float", 0.5, stand_in()),
            ("bool", vars(builtins), "bool", True, stand_in()),
            ("tuple", vars(builtins), "tuple", ("favicon.ico", ("assets",)), stand_in()),
            ("list", vars(builtins), "list", ["assets", 301], stand_in()),
            ("dict", vars(builtins), "dict", {"assets": [("baseline", None)]}, stand_in()))
    originals = [(label, space, name, space[name]) for label, space, name, _, _ in held]
    problems: list[str] = []
    for label, space, name, real, rebound in held:
        instance = rebound if label == "REPO_ROOT" else rebound()
        original = space[name]
        try:
            before = pin_value(real)
        except Exception as error:
            problems.append(f"pin_value() does not write a real value of {label}'s kind: {error!r}")
            continue
        try:
            space[name] = rebound
            try:
                after = pin_value(real)
            except Exception as error:
                after = f"an error, {error!r}"
            try:
                written = f"writes it as {pin_value(instance)!r}"
            except UnpinnableValue:
                written = ""
            except Exception as error:
                written = f"raises {error!r}"
        finally:
            space[name] = original
        if after != before:
            problems.append(f"with {label} rebound to a stand-in, pin_value() gives {after!r} for {real!r}, not "
                            f"{before!r} as before")
        if written:
            problems.append(f"with {label} rebound to a stand-in, pin_value() {written} for an instance of the "
                            "stand-in, not raising UnpinnableValue")
    for label, space, name, original in originals:
        if space[name] is not original:
            problems.append(f"{label} was not restored after it was rebound")
            space[name] = original
    return problems


# The sentence on the scope of the reader pin, and the words that each docstring of this file that holds it must also
# hold, so that the scope is not stated without the residual of a module, a class or a path written by its name.
SCOPE_SENTENCE = "The pin holds the values that a reviewed gate defines in ordinary code."
SCOPE_RESIDUAL = "a module, a class or a path by its name"


def scope_sentence_problems(source: str | None = None) -> list[str]:
    """A problem for each docstring of source, this file by default, the module's or that of a def or a class, that
    holds SCOPE_SENTENCE but not SCOPE_RESIDUAL, each read with its white space runs as 1 space; and a problem unless
    at least 1 docstring holds SCOPE_SENTENCE, so that a check that reads none does not pass."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8") if source is None else source)
    nodes = [node for node in ast.walk(tree)
             if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    problems: list[str] = []
    holding = 0
    for node in nodes:
        doc = " ".join((ast.get_docstring(node, clean=False) or "").split())
        if SCOPE_SENTENCE not in doc:
            continue
        holding += 1
        if SCOPE_RESIDUAL not in doc:
            where = "the module docstring" if isinstance(node, ast.Module) else f"the docstring of {node.name}()"
            problems.append(f"{where} states the scope of the reader pin without the words {SCOPE_RESIDUAL!r}")
    if not holding:
        problems.append(f"no docstring of this file holds {SCOPE_SENTENCE!r}")
    return problems


def control_problems() -> list[str]:
    """A problem unless each rule below of capture_problems(), pin_value_problems(), scope_sentence_problems() and
    reader_pin_problems() makes that check fail on a stand-in that breaks the rule, so that an edit that removes 1 of
    these rules from its check, and from nothing else, fails here. Each stand-in is a name of this module rebound for 1
    call and restored after it, or a source given to scope_sentence_problems() or to reader_pin_problems(). A problem
    unless capture_problems() gives: with pin_value() rebound to a stand-in that reads each of the 11 kinds by its name
    when it is called, a problem for an instance of each name's stand-in (re.Pattern, types.ModuleType, REPO_ROOT, str,
    bytes, int, float, bool, tuple, list and dict); with 1 stand-in that writes a real value otherwise while any of
    those names is rebound, a problem for each name that it does not write it as before; and with 1 stand-in that, while
    dict is rebound, rebinds each of the other 10 names, a problem for each of them that it was not restored, after
    which each name is restored. A problem unless pin_value_problems() gives: with pin_value() rebound to a stand-in
    that writes every value, a problem for each of the 10 plain values that it does not write by its repr(), for each of
    the 19 committed refused values, for each derived object whose class gives a kind of the 3 tuples as its __class__,
    for each derived instance of a bare subclass of a kind that FINAL_KINDS does not name, and for the value with
    __wrapped__; with FINAL_KINDS rebound to (int, slice) and map added to PLAIN_TYPES, a problem for each kind of the 3
    tuples that the committed FINAL_KINDS names, whose bare subclass cannot be made, for int, whose subclass can, for
    slice, which is in none of the 3 tuples, and for map, whose bare subclass cannot be called with no arguments; with
    binding_sites() rebound to a stand-in that finds no binding, to 1 that finds each binding 2 times and to 1 that
    finds the 1st binding of each name 1 more time, a problem for each of the 32 sources of SECOND_BINDINGS and for each
    of the 17 sources of LINE_BINDINGS; with binding_sites() rebound to a stand-in that finds only the 1st binding of
    each name, a problem for each source of SECOND_BINDINGS and for each of the 15 sources of LINE_BINDINGS that give
    more than 1 line; with binding_sites() rebound to a stand-in that finds each binding 1 line lower, a problem for
    each source of LINE_BINDINGS; with binding_sites() rebound to a stand-in that reads no name inside a tuple, a list
    or a starred target, a problem for each of the 6 sources of SECOND_BINDINGS that bind PIN_NAME inside such a target,
    each written here; with reader_pin_problems() rebound to a stand-in that finds no problem, to 1 that gives each
    problem 2 times and to 1 that names line 0 before the lines and another digest in each problem, a problem for each
    of the 6 sources of GATE_BINDINGS, with the 1st and the 2nd of them a problem for each of the 2 replacements on each
    of the 3 base gates, and with the 3rd a problem for PIN_PLAIN on each base gate; with reader_pin_problems() rebound
    to a stand-in that names the 2nd of the lines 1 line lower, a problem for each source of GATE_BINDINGS, and to 1
    that puts 0 before the digest that READER_SHA256 records, a problem for PIN_PLAIN on each base gate; with both
    builders rebound to stand-ins that return their source unchanged, a problem for each built base gate, which lacks
    the layout of its builder; with 1 builder at a time rebound to a stand-in that changes the result of the builder so
    that it breaks exactly 1 of the 2 parts of its layout, 5 stand-ins for the shared-line layout, which move each of
    its 3 statements out of its place or drop its comment, and 4 stand-ins for the reflowed layout, which put its
    statement on 2 lines or on 4 lines, drop its comment or put a statement that holds # in a string in place of the
    comment, a problem for its built base gate that names that part; with pin_shared_gate() rebound to a stand-in that
    puts such a statement in place of its comment, which breaks both parts, since the 3 statements then no longer end
    their line, a problem that names each part; with both builders rebound to a stand-in that raises ValueError on every
    source, a problem for each built base gate, which could not be built; with GATE_BYTES rebound to the gate with a 2nd
    statement of PIN_NAME after it, a problem that the committed gate binds PIN_NAME by 2 statements; with both builders
    rebound to stand-ins that add a binding of LOADED_SEGMENTS after the result of the builder, a problem that the
    reader pin gives a problem on each built base gate; with both builders rebound to stand-ins that add a 2nd
    statement of
    PIN_NAME after the result of the builder, and reader_pin_problems() to 1 that finds no problem, a problem for each
    built base gate that it does not bind each name that its layout reads by exactly 1 statement; and with PIN_SUBCLASS
    rebound to PIN_PLAIN and PIN_PLAIN to PIN_PLAIN with a comment after it, a problem on each base gate that it does
    not give the 1 problem that starts as written, and 1 problem that it does not keep the comments. A problem unless
    scope_sentence_problems() fails a source whose docstring holds no SCOPE_SENTENCE, 1 source whose module docstring
    holds it without SCOPE_RESIDUAL, and 1 source each whose class, def or async def docstring does so, and gives 2
    problems for 1 source whose class and def docstrings both do so. A problem unless reader_pin_problems() gives: with
    READER_NAMES written with 1 name more and READER_GLOBALS with 1 name fewer, and with READER_NAMES written with 1
    name fewer and READER_GLOBALS with 1 name more, a problem for each of the 2 that the derived names are not as
    written; with READER_SHA256 holding 1 name more, and with it holding 1 name fewer, a problem that it does not hold
    exactly those names; given the committed gate with a star import added that binds no name that the pin holds, a
    problem for the star import; and with load_gate() rebound to a stand-in that rebinds READER_ROOT in the loaded gate
    to a function with another code object, and to 1 that rebinds it to a function with the code object of its def and
    other globals, a problem that the loaded gate does not bind READER_ROOT to the function that its def makes. A
    problem unless name_site_problems() gives, with binding_sites() rebound to a stand-in that finds only the 1st
    binding of each name and to 1 that finds the 1st binding of each name 1 more time, a problem for each name of
    READER_NAMES and READER_GLOBALS and each source of SECOND_BINDINGS, so that its rule of exactly 2 times is held in
    both directions. A problem unless binding_form_problems() gives, with reader_pin_problems() rebound to a stand-in
    that finds no problem, to 1 that gives each problem 2 times, to 1 that leaves out the lowest line that each problem
    names, to 1 that leaves out the highest, to 1 that names line 0 too and to 1 that names the highest line 2 times, a
    problem for each name. A problem unless pin_value_problems() and binding_form_problems(), with GATE_BYTES rebound to
    the gate with the statement of PIN_NAME renamed, so that it binds PIN_NAME by 0 statements, each give a problem that
    names that count. A problem unless rebound_problems() and expect() of this function each give exactly 1 problem,
    which names it, for a call that raises SystemExit. A problem unless exactly() of this function gives, for 2 starts,
    exactly 1 problem, which names what it gives, for a stand-in call that gives 1 problem and for 1 that gives 3, and
    no problem for 1 that gives 2 problems, each starting with the start in its place. A problem unless expect() of this
    function and rebound_problems() each hold the grid of wanted_grid_problems(), exactly() of this function the grid of
    place_grid_problems(), which holds its rule of exactly as many problems as starts, each starting with the start in
    its place, and exact_problems() the grid of exact_grid_problems(); and unless zero_controls() runs its 2 controls
    once each for a committed gate that binds PIN_NAME by 1 statement, and none, giving exactly 1 problem that names the
    count or the SyntaxError, for 0, 2 and 3 statements and for a gate that does not parse. A problem unless
    name_site_problems(), with binding_sites() rebound to a stand-in that finds each binding 1 line lower, gives a
    problem for each name of READER_NAMES and READER_GLOBALS and each source of LINE_BINDINGS. A problem unless, with
    GATE_BYTES rebound to the gate with a 2nd statement of PIN_NAME after it, pin_value_problems() gives exactly 2
    problems that start with what reader_pin_problems() gives, those of the 2 built base gates, so that no source of
    GATE_BINDINGS is placed, and binding_form_gate() raises ValueError that names the count. A problem unless, with
    GATE_BYTES rebound to the gate with a line added that does not parse, binding_form_gate() raises ValueError that
    names the SyntaxError, pin_value_problems() gives a problem that names it, and each_name_control_problems() gives
    exactly 1 problem, which names it. A problem unless each_name_control_problems(), given the last name of
    READER_NAMES, with GATE_BYTES rebound to the gate with a 2nd statement of that name after it, and to the gate with
    its def renamed, gives the problem of each of its 2 guards that names the count, and raises nothing. A problem
    unless exact_problems(), with reader_pin_problems() rebound to a stand-in that finds no problem, to 1 that gives its
    problem 2 times, to 1 that gives 1 problem that names another error and to 1 that raises SystemExit, gives exactly 1
    problem, which names it, and unless binding_form_problems() of PIN_NAME, with reader_pin_problems() rebound to 1
    that raises SystemExit, gives exactly 1 problem that starts with reader_pin_problems(), which names it. A problem
    unless the controls of a gate that binds PIN_NAME by 0 statements, with GATE_BYTES rebound to the gate with its
    statement of PIN_NAME renamed and to the gate with a 2nd statement of it after it, give exactly the problem of their
    guard of exactly 1 statement that names the count, and raise nothing. A problem unless check_call_problems(), given
    this file, gives no problem, and given this file with 2 main() at its top level and with 0, with 2 pass lines and
    with 0, with the case loop named 2 times in the pass line and 0 times, with the statement that adds the problems of
    copied to failures made 2 times and 0 times, and with head_pin_problems() called 2 times and 0 times, gives exactly
    1 problem of that rule, which names the count, so that each of its 5 rules of exactly 1 time is held in both
    directions; and given this file with its single pass line made not to end with PASS_END, the problem of the pass
    line rule with the count 1. A problem unless each of the 4 grids above, wanted_grid_problems() with
    rebound_problems(), place_grid_problems() with exactly() of this function, exact_grid_problems() with
    exact_problems() and zero_grid() with zero_controls(), run with a stand-in run that calls its stand-in calls 0
    times, and again with one that calls them 2 times, for each call that the grid expects, gives the grid's own problem
    of its counts, so that the calls half of each grid's check of its counts is held in both directions. The rules of
    the span, which the committed and the 2 built base gates hold, and of capture_problems()'s restore in its finally
    clause are held by those checks as they run. These controls hold each rule for the names and the sources written
    above; each_name_control_problems() holds the rules that reader_pin_problems() and layout() state for each name for
    every such name. The grids above hold the rules of the control helpers. An edit that removes a rule from its check
    and from this function too, an edit that removes or weakens a control of a check here, other than a rule of a
    control helper, an edit that changes a helper together with its grid, its oracle and the literal of its count of
    cells, and an edit that weakens a comparison of a grid's oracle alone, so that it accepts more than the count that
    it holds, rest on review (residual 4 of the module docstring)."""
    space = globals()
    real_pin, real_shared, real_reflowed = pin_value, pin_shared_gate, pin_reflowed_gate
    original_dict = dict
    problems: list[str] = []

    def expect(what: str, call, wanted: list[tuple[str, str]], **values) -> None:
        """A problem for each (start, inner) of wanted that no problem of call(), run with each name of values
        rebound in this module to its value, starts with and holds; an entry given n times needs n such problems; or
        1 problem, which names the error, if call() raises an exception or SystemExit."""
        saved = {name: space[name] for name in values}
        space.update(values)
        try:
            found = call()
        except (Exception, SystemExit) as error:
            problems.append(f"{what} raised {error!r}")
            return
        finally:
            space.update(saved)
        for start, inner in dict.fromkeys(wanted):
            if sum(problem.startswith(start) and inner in problem for problem in found) < wanted.count((start, inner)):
                problems.append(f"{what} gives {wanted.count((start, inner))} problem(s) that start with {start!r} "
                                f"and hold {inner!r} only {sum(p.startswith(start) and inner in p for p in found)} "
                                "time(s), so a rule that it states is not held")

    names = (("re.Pattern", vars(re), "Pattern"), ("types.ModuleType", vars(types), "ModuleType"),
             ("REPO_ROOT", space, "REPO_ROOT"),
             *((name, vars(builtins), name)
               for name in ("str", "bytes", "int", "float", "bool", "tuple", "list", "dict")))

    def reading(value):
        """pin_value() with each kind read by its name when it is called, not captured when this test was imported."""
        kinds = [type(where[name]) if name == "REPO_ROOT" else where[name] for _, where, name in names]
        return "qz" if any(type(value) is kind for kind in kinds) else real_pin(value)

    originals = [(label, where, name, where[name]) for label, where, name in names]

    def changing(value):
        """pin_value(), but writing each value otherwise while any of the names is rebound."""
        written = real_pin(value)
        return written if all(where[name] is held for _, where, name, held in originals) else written + " (rebound)"

    def unrestoring(value):
        """pin_value(), but rebinding each other name while dict is rebound, once it has written value."""
        written = real_pin(value)
        if vars(builtins)["dict"] is not original_dict:
            for label, where, name, _ in originals:
                if label != "dict":
                    where[name] = object
        return written

    expect("capture_problems() with each kind read by its name", capture_problems,
           [(f"with {label} rebound to a stand-in, pin_value() writes it as ", "") for label, _, _ in names],
           pin_value=reading)
    expect("capture_problems() with a value written otherwise while a name is rebound", capture_problems,
           [(f"with {label} rebound to a stand-in, pin_value() gives ", "as before") for label, _, _ in names],
           pin_value=changing)
    try:
        expect("capture_problems() with each name but dict left rebound", capture_problems,
               [(f"{label} was not restored after it was rebound", "") for label, _, _ in names if label != "dict"],
               pin_value=unrestoring)
        for label, where, name, held in originals:
            if where[name] is not held:
                problems.append(f"capture_problems() leaves {label} rebound after it was rebound")
    finally:
        for label, where, name, held in originals:
            where[name] = held

    kinds = (*PLAIN_TYPES, *PLAIN_CONTAINERS, *PIN_KINDS)
    named = {kind: f"{kind.__module__}.{kind.__qualname__}" for kind in kinds}
    committed = ("a dict subclass with its own repr()", "a tuple subclass with its own repr()",
                 "a str subclass with its own repr()", "a dict that holds a function", "a dict that holds a class",
                 "a dict that a class keys", "a list in a tuple that holds a function", "a frozenset of functions",
                 "a list that holds itself", "an object whose class gives re.Pattern as its __class__",
                 "an object whose class gives types.ModuleType as its __class__",
                 "an object whose class gives type as its __class__",
                 "an object whose class gives the path type as its __class__",
                 "an object whose type compares equal to every type", "a subclass of types.ModuleType",
                 "a subclass of the path type", "a class with its own metaclass",
                 "a dict subclass that holds only plain data", "a list subclass that holds only plain data")
    derived = ([f"an object whose class gives {named[kind]} as its __class__" for kind in kinds]
               + [f"an instance of a bare subclass of {named[kind]}" for kind in kinds
                  if not any(kind is final for final in FINAL_KINDS)])
    expect("pin_value_problems() with every value written", pin_value_problems,
           [("pin_value() writes ", ", not by its repr()")] * 10
           + [(f"pin_value() writes {label} as ", "") for label in (*committed, *derived)]
           + [("reader_pin_text() writes a value with __wrapped__", "")], pin_value=lambda value: "qz")
    expect("pin_value_problems() with FINAL_KINDS as (int, slice) and map in PLAIN_TYPES", pin_value_problems,
           [(f"a bare subclass of {named[kind]}, which FINAL_KINDS does not name, could not be made", "")
            for kind in kinds if any(kind is final for final in FINAL_KINDS)]
           + [("a bare subclass of builtins.int was made, though FINAL_KINDS names it", ""),
              ("FINAL_KINDS names builtins.slice, which is in none of", ""),
              ("an instance of a bare subclass of builtins.map could not be made", "")],
           FINAL_KINDS=(int, slice), PLAIN_TYPES=(*PLAIN_TYPES, map))

    def reflowed_stand_in(source: bytes) -> bytes:
        return source

    def shared_stand_in(source: bytes) -> bytes:
        return source

    real_sites = binding_sites
    for what, stand_in in (("finding no binding", lambda tree: {}),
                           ("finding each binding 2 times",
                            lambda tree: {name: lines * 2 for name, lines in real_sites(tree).items()}),
                           ("finding the 1st binding of each name 1 more time",
                            lambda tree: {name: lines + lines[:1] for name, lines in real_sites(tree).items()})):
        expect(f"pin_value_problems() with binding_sites() {what}", pin_value_problems,
               [("binding_sites() finds ", ", not 2 times")] * 32
               + [("binding_sites() finds ", ", not at lines ")] * 17, binding_sites=stand_in)
    # Only the 1st binding of each name: 1 binding in each source of SECOND_BINDINGS, so that a rule of exactly 2
    # times that accepts 1 fails, and fewer lines in each source of LINE_BINDINGS but the 2 that give 1 line.
    expect("pin_value_problems() with binding_sites() finding only the 1st binding of each name", pin_value_problems,
           [("binding_sites() finds ", ", not 2 times")] * 32 + [("binding_sites() finds ", ", not at lines ")] * 15,
           binding_sites=lambda tree: {name: lines[:1] for name, lines in real_sites(tree).items()})
    expect("pin_value_problems() with binding_sites() finding each binding 1 line lower", pin_value_problems,
           [("binding_sites() finds ", ", not at lines ")] * 17,
           binding_sites=lambda tree: {name: [line + 1 for line in lines] for name, lines in real_sites(tree).items()})

    def unpacking_unread(tree: ast.Module) -> dict[str, list[int]]:
        """binding_sites() of tree with each name inside a tuple, a list or a starred target read as a name read."""
        tree = copy.deepcopy(tree)
        for parent in ast.walk(tree):
            if isinstance(parent, (ast.Tuple, ast.List, ast.Starred)) and not isinstance(parent.ctx, ast.Load):
                for node in ast.walk(parent):
                    if isinstance(node, ast.Name):
                        node.ctx = ast.Load()
        return real_sites(tree)

    # The 6 sources of SECOND_BINDINGS that bind PIN_NAME inside an unpacking target, written here and not read from
    # SECOND_BINDINGS, so that a source dropped from it fails.
    unpacking = ("qz, {name} = 1, 2\n", "[{name}] = [1]\n", "*{name}, = ()\n", "for (qz, {name}) in ():\n    pass\n",
                 "with open('.') as (qz, {name}):\n    pass\n", "del (qz, {name})\n")
    bound = f"{PIN_NAME} = ()\n"
    expect("pin_value_problems() with binding_sites() reading no name inside an unpacking target", pin_value_problems,
           [("binding_sites() finds ", f" in {bound + text.format(name=PIN_NAME)!r}, not 2 times")
            for text in unpacking],
           binding_sites=unpacking_unread)
    real_reader = reader_pin_problems
    labels = ("the committed gate", "the shared-line gate", "the reflowed gate")
    expect("pin_value_problems() with a reader pin that finds no problem", pin_value_problems,
           [("reader_pin_problems() gives [] on the committed gate with ", " added, not 1 problem")] * 6
           + [("reader_pin_problems() gives [] on ", f"{label} with {replacement!r}, not 1 problem")
              for label in labels for replacement in (PIN_SUBCLASS, PIN_PLAIN)],
           reader_pin_problems=lambda source=None: [])
    expect("pin_value_problems() with a reader pin that gives each problem 2 times", pin_value_problems,
           [("reader_pin_problems() gives [", " added, not 1 problem")] * 6
           + [("reader_pin_problems() gives [", f"on {label} with {replacement!r}, not 1 problem")
              for label in labels for replacement in (PIN_SUBCLASS, PIN_PLAIN)],
           reader_pin_problems=lambda source=None: real_reader(source) * 2)
    expect("pin_value_problems() with a reader pin that names another line and another digest", pin_value_problems,
           [("reader_pin_problems() gives [", " added, not 1 problem")] * 6
           + [("reader_pin_problems() gives [", f"on {label} with {PIN_PLAIN!r}, not 1 problem") for label in labels],
           reader_pin_problems=lambda source=None: [
               problem.replace(" at lines [", " at lines [0, ").replace("its sha256 is ", "its sha256 is 0")
               for problem in real_reader(source)])
    # Each of these 2 stand-ins changes exactly 1 part of a problem that the check holds whole or by its start: the
    # 2nd of the 2 lines that a problem of GATE_BINDINGS names, the line of the source added, which it makes 1 line
    # lower, and the digest that READER_SHA256 records in the problem of PIN_PLAIN, before which it puts a 0.
    expect("pin_value_problems() with a reader pin that names another 2nd line", pin_value_problems,
           [("reader_pin_problems() gives [", " added, not 1 problem")] * 6,
           reader_pin_problems=lambda source=None: [
               re.sub(r" at lines \[(\d+), (\d+)\]",
                      lambda lines: f" at lines [{lines[1]}, {int(lines[2]) + 1}]", problem)
               for problem in real_reader(source)])
    expect("pin_value_problems() with a reader pin that names another recorded digest", pin_value_problems,
           [("reader_pin_problems() gives [", f"on {label} with {PIN_PLAIN!r}, not 1 problem") for label in labels],
           reader_pin_problems=lambda source=None: [
               problem.replace(f", not {READER_SHA256[PIN_NAME]};", f", not 0{READER_SHA256[PIN_NAME]};")
               for problem in real_reader(source)])
    # The check of reader_pin_problems() that the names that reader_names() derives are exactly those written, held
    # with each list written with 1 name more and with 1 name fewer, and its check that the loaded gate binds each
    # function, under its wrappers, to the function that its def makes, with that def's own code object and the gate's
    # globals, held with READER_ROOT rebound in the loaded gate to a function with another code object and to 1 with
    # other globals.
    expect("reader_pin_problems() with READER_NAMES written with 1 name more and READER_GLOBALS with 1 fewer",
           reader_pin_problems, [(f"the gate gives {label} as ", ", not as written: ")
                                 for label in ("READER_NAMES", "READER_GLOBALS")],
           READER_NAMES=(*READER_NAMES, "qz"), READER_GLOBALS=READER_GLOBALS[1:])
    expect("reader_pin_problems() with READER_NAMES written with 1 name fewer and READER_GLOBALS with 1 more",
           reader_pin_problems, [(f"the gate gives {label} as ", ", not as written: ")
                                 for label in ("READER_NAMES", "READER_GLOBALS")],
           READER_NAMES=READER_NAMES[1:], READER_GLOBALS=(*READER_GLOBALS, "qz"))
    # Its check that READER_SHA256 holds exactly the names of READER_NAMES and READER_GLOBALS, held with READER_SHA256
    # holding 1 name more and 1 name fewer, and its check of a star import, held with the committed gate with a star
    # import added that binds no name that the pin holds, so that only that check can fail on it.
    for what, digests in (("1 name more", {**READER_SHA256, "qz": "0"}),
                          ("1 name fewer", {name: digest for name, digest in READER_SHA256.items()
                                            if name != READER_ROOT})):
        expect(f"reader_pin_problems() with READER_SHA256 holding {what}", reader_pin_problems,
               [("READER_SHA256 does not hold exactly the names of READER_NAMES and READER_GLOBALS", "")],
               READER_SHA256=digests)
    expect("reader_pin_problems() given the committed gate with a star import added",
           lambda: reader_pin_problems(GATE_BYTES + b"\nfrom string import *\n"),
           [(f"tools/{GATE.name} holds a star import, which can bind any name that the pin holds", "")])
    real_load = load_gate

    def loading_with(change):
        """A stand-in for load_gate() that rebinds READER_ROOT in the gate that it loads to change() of its function
        and of the gate's globals."""

        def load(code=None):
            gate = real_load(code)
            vars(gate)[READER_ROOT] = change(vars(gate)[READER_ROOT], vars(gate))
            return gate

        return load

    for what, change in (
            ("another code object", lambda function, held: types.FunctionType(
                (lambda: None).__code__, held, function.__name__, function.__defaults__)),
            ("other globals", lambda function, held: types.FunctionType(
                function.__code__, dict(held), function.__name__, function.__defaults__))):
        expect(f"reader_pin_problems() with {READER_ROOT} bound to a function with {what}", reader_pin_problems,
               [(f"the lookup of {READER_ROOT} in the loaded gate gives ",
                 ", which this test cannot show to be, under its wrappers, the function that its def at line ")],
               load_gate=loading_with(change))
    expect("pin_value_problems() with builders that return their source", pin_value_problems,
           [(f"{label}, {name}() of tools/{GATE.name}, is not in the layout", "")
            for label, name in (("the shared-line gate", "shared_stand_in"), ("the reflowed gate", "reflowed_stand_in"))],
           pin_reflowed_gate=reflowed_stand_in, pin_shared_gate=shared_stand_in)

    def moved(name: str, change):
        """A stand-in for pin_shared_gate() named name: its result with the text from the start of the 1st of the 3
        statements of its layout to the end of their line replaced by change() of the texts of the 3 statements and of
        the rest of that line."""

        def build(source: bytes) -> bytes:
            result = real_shared(source)
            tree = ast.parse(result)
            statements = [top_statements(tree, each)[0] for each in (PIN_NEIGHBOURS[0], PIN_NAME, PIN_NEIGHBOURS[1])]
            rows = result.splitlines(keepends=True)
            row = rows[statements[1].lineno - 1]
            texts = [row[statement.col_offset:statement.end_col_offset] for statement in statements]
            rows[statements[1].lineno - 1] = (row[:statements[0].col_offset]
                                              + change(*texts, row[statements[2].end_col_offset:]))
            return b"".join(rows)

        build.__name__ = name
        return build

    def reflowed(name: str, change):
        """A stand-in for pin_reflowed_gate() named name: its result with the 3 lines of the reflowed statement
        replaced by the lines that change() gives for them."""

        def build(source: bytes) -> bytes:
            result = real_reflowed(source)
            statement = top_statements(ast.parse(result), PIN_NAME)[0]
            rows = result.splitlines(keepends=True)
            rows[statement.lineno - 1:statement.end_lineno] = change(*rows[statement.lineno - 1:statement.end_lineno])
            return b"".join(rows)

        build.__name__ = name
        return build

    shared_names = f"the statements of {PIN_NEIGHBOURS[0]}, {PIN_NAME} and {PIN_NEIGHBOURS[1]}"
    reflowed_name = f"the statement of {PIN_NAME}"
    # Each stand-in breaks exactly 1 part of the layout of its builder and keeps every statement of the result, so
    # that the reader pin gives no problem on the built base gate and the problem for that part is the one that it
    # must give.
    # The shared-line stand-ins move each of the 3 statements out of its place, or drop the comment; the reflowed ones
    # put the statement on 2 lines or on 4 lines, or drop the comment.
    on_line = f"the line of the statement of {PIN_NAME}, parsed alone, does not end with {shared_names}, in that order"
    reflowed_text = f"{reflowed_name} does not span exactly 3 lines"
    parts = (("pin_shared_gate", "the shared-line gate", on_line,
              moved("shared_off_line",
                    lambda before, pinned, after, rest: before + b"; " + pinned + b"\n" + after + rest)),
             ("pin_shared_gate", "the shared-line gate", on_line,
              moved("shared_before_off_line",
                    lambda before, pinned, after, rest: before + b"\n" + pinned + b"; " + after + rest)),
             ("pin_shared_gate", "the shared-line gate", on_line,
              moved("shared_out_of_order",
                    lambda before, pinned, after, rest: pinned + b"; " + before + b"; " + after + rest)),
             ("pin_shared_gate", "the shared-line gate", on_line,
              moved("shared_pinned_last",
                    lambda before, pinned, after, rest: before + b"; " + after + b"; " + pinned + rest)),
             ("pin_shared_gate", "the shared-line gate", f"{shared_names} have no comment after the last of them",
              moved("shared_uncommented",
                    lambda before, pinned, after, rest: before + b"; " + pinned + b"; " + after + b"\n")),
             ("pin_reflowed_gate", "the reflowed gate", reflowed_text,
              reflowed("reflowed_on_4_lines", lambda first, value, last: [first, value, b"\n", last])),
             ("pin_reflowed_gate", "the reflowed gate", reflowed_text,
              reflowed("reflowed_on_2_lines", lambda first, value, last: [first, value.rstrip(b"\r\n") + last])),
             ("pin_reflowed_gate", "the reflowed gate", f"{reflowed_name} has no comment after it",
              reflowed("reflowed_uncommented", lambda first, value, last: [first, value, b")\n"])),
             ("pin_reflowed_gate", "the reflowed gate", f"{reflowed_name} has no comment after it",
              reflowed("reflowed_hash_in_string", lambda first, value, last: [first, value, b'); QZ = "#"\n'])))
    for builder, label, departure, stand_in in parts:
        expect(f"pin_value_problems() with {stand_in.__name__}() as {builder}()", pin_value_problems,
               [(f"{label}, {stand_in.__name__}() of tools/{GATE.name}, is not in the layout", f": {departure}")],
               **{builder: stand_in})
    # A statement that holds # in a string, in place of the comment of the shared-line layout, breaks both of its
    # parts, since the 3 statements then no longer end their line; each part must be named.
    hashed = moved("shared_hash_in_string",
                   lambda before, pinned, after, rest: before + b"; " + pinned + b"; " + after + b'; QZ = "#"\n')
    expect("pin_value_problems() with shared_hash_in_string() as pin_shared_gate()", pin_value_problems,
           [(f"the shared-line gate, shared_hash_in_string() of tools/{GATE.name}, is not in the layout", departure)
            for departure in (on_line, f"{shared_names} have no comment after the last of them")],
           pin_shared_gate=hashed)

    def refusing(source: bytes) -> bytes:
        raise ValueError("qz")

    expect("pin_value_problems() with builders that refuse every source", pin_value_problems,
           [(f"{label}, refusing() of tools/{GATE.name}, could not be built or read", "")
              for label in ("the shared-line gate", "the reflowed gate")],
           pin_reflowed_gate=refusing, pin_shared_gate=refusing)
    expect("pin_value_problems() with a committed gate that binds PIN_NAME by 2 statements", pin_value_problems,
           [(f"the committed gate binds {PIN_NAME} by 2 statements at its top level, not by 1 statement", "")],
           GATE_BYTES=GATE_BYTES + f"\n{PIN_NAME} = ()\n".encode("utf-8"))
    rebinding = f"\n{PIN_NEIGHBOURS[0]} = ()\n".encode("utf-8")
    expect("pin_value_problems() with builders that add a binding", pin_value_problems,
           [("reader_pin_problems() gives ", f"on {label}, not no problem")
            for label in ("the shared-line gate", "the reflowed gate")],
           pin_shared_gate=lambda source: real_shared(source) + rebinding,
           pin_reflowed_gate=lambda source: real_reflowed(source) + rebinding)
    # A 2nd statement of PIN_NAME after each built base gate, with a reader pin that finds no problem, so that the
    # built gate reaches layout(), whose rule of exactly 1 statement for each name that it reads must then fail.
    twice = f"\n{PIN_NAME} = ()\n".encode("utf-8")
    expect("pin_value_problems() with builders that add a statement of PIN_NAME and a reader pin that finds no problem",
           pin_value_problems,
           [(f"{label}, <lambda>() of tools/{GATE.name}, is not in the layout", ": it does not bind each of ")
            for label in ("the shared-line gate", "the reflowed gate")],
           pin_shared_gate=lambda source: real_shared(source) + twice,
           pin_reflowed_gate=lambda source: real_reflowed(source) + twice, reader_pin_problems=lambda source=None: [])
    commented = PIN_PLAIN + "  # qz"
    expect("pin_value_problems() with replacements that break the span's rules", pin_value_problems,
           [("reader_pin_problems() gives ", f"on {label} with {PIN_PLAIN!r}, not 1 problem that starts")
            for label in ("the committed gate", "the shared-line gate", "the reflowed gate")]
           + [(f"{label} with {commented!r} does not keep the comments of {label}", "")
              for label in ("the committed gate", "the shared-line gate", "the reflowed gate")],
           PIN_SUBCLASS=PIN_PLAIN, PIN_PLAIN=commented)
    quote = '"' * 3
    for what, source, start in (
            ("no docstring that holds SCOPE_SENTENCE", f"{quote}qz{quote}\n", "no docstring of this file holds "),
            ("a module docstring that holds SCOPE_SENTENCE alone", f"{quote}{SCOPE_SENTENCE}{quote}\n",
             "the module docstring states the scope of the reader pin without the words "),
            ("a class docstring that holds SCOPE_SENTENCE alone", f"class Qz:\n    {quote}{SCOPE_SENTENCE}{quote}\n",
             "the docstring of Qz() states the scope of the reader pin without the words "),
            ("a def docstring that holds SCOPE_SENTENCE alone", f"def qz():\n    {quote}{SCOPE_SENTENCE}{quote}\n",
             "the docstring of qz() states the scope of the reader pin without the words "),
            ("an async def docstring that holds SCOPE_SENTENCE alone",
             f"async def qy():\n    {quote}{SCOPE_SENTENCE}{quote}\n",
             "the docstring of qy() states the scope of the reader pin without the words ")):
        expect(f"scope_sentence_problems() given {what}", lambda: scope_sentence_problems(source), [(start, "")])
    both = f"class Qz:\n    {quote}{SCOPE_SENTENCE}{quote}\ndef qz():\n    {quote}{SCOPE_SENTENCE}{quote}\n"
    expect("scope_sentence_problems() given a class and a def docstring that each hold SCOPE_SENTENCE alone",
           lambda: scope_sentence_problems(both),
           [(f"the docstring of {name}() states the scope of the reader pin without the words ", "")
            for name in ("Qz", "qz")])
    # The rule of name_site_problems() of exactly 2 times, held in both directions: with 1 binding and with 3 found in
    # each source of SECOND_BINDINGS, a problem for each name and each such source.
    pinned_names = (*READER_NAMES, *READER_GLOBALS)
    for what, stand_in in (("finding only the 1st binding of each name",
                            lambda tree: {name: lines[:1] for name, lines in real_sites(tree).items()}),
                           ("finding the 1st binding of each name 1 more time",
                            lambda tree: {name: lines + lines[:1] for name, lines in real_sites(tree).items()})):
        expect(f"name_site_problems() with binding_sites() {what}", name_site_problems,
               [("binding_sites() finds ", ", not 2 times")] * (len(pinned_names) * len(SECOND_BINDINGS)),
               binding_sites=stand_in)

    def relined(change):
        """A stand-in for reader_pin_problems() that writes the lines that each of its problems names as change() of
        them."""

        def reader(source=None):
            return [re.sub(r" at lines \[([0-9, ]*)\]", lambda found: " at lines "
                           + str(change([int(each) for each in found[1].split(", ") if each])), problem)
                    for problem in real_reader(source)]

        return reader

    # The rules of binding_form_problems(): exactly 1 problem, and in it exactly the lines of the statement and of each
    # binding, held with no problem, with each problem 2 times, with the lowest line of the gate's bindings, that of the
    # global statement at the top level, left out, with the line of the statement, the highest, left out, with line 0
    # added and with the highest line named 2 times, a problem for each name.
    form_gate = "on the committed gate with "
    for what, stand_in, start, inner in (
            ("that finds no problem", lambda source=None: [], f"reader_pin_problems() gives [] {form_gate}",
             ", not exactly 1 problem that names the lines"),
            ("that gives each problem 2 times", lambda source=None: real_reader(source) * 2,
             "reader_pin_problems() gives [", ", not exactly 1 problem that names the lines"),
            ("that leaves out the lowest line", relined(lambda lines: sorted(lines)[1:]),
             "reader_pin_problems() does not find ", " bound by a global statement at the top level, inside a false "),
            ("that leaves out the highest line", relined(lambda lines: sorted(lines)[:-1]),
             "reader_pin_problems() does not name line ", ", the statement of "),
            ("that names line 0 too", relined(lambda lines: [0, *lines]),
             "reader_pin_problems() names line 0 of the committed gate with ", ", at which no form binds "),
            ("that names the highest line 2 times", relined(lambda lines: [*lines, max(lines)]),
             "reader_pin_problems() names line ", ", or names it more times than forms bind it there")):
        expect(f"binding_form_problems() with a reader pin {what}", binding_form_problems,
               [(start, inner)] * len(pinned_names), reader_pin_problems=stand_in)
    # A committed gate that binds PIN_NAME by 0 statements, its statement renamed: pin_value_problems() and
    # binding_form_problems() must each name the count, not raise.
    def zero_controls() -> None:
        """The controls of a committed gate that binds PIN_NAME by 0 statements, built from GATE_BYTES, or a problem
        with no control run, unless GATE_BYTES binds PIN_NAME by exactly 1 statement."""
        try:
            statements = top_statements(ast.parse(GATE_BYTES), PIN_NAME)
        except SyntaxError as error:
            statements = None
            problems.append(f"tools/{GATE.name} could not be parsed, so the controls of a gate that binds {PIN_NAME} "
                            f"by 0 statements were not run: {error!r}")
        if statements is not None and len(statements) != 1:
            problems.append(f"tools/{GATE.name} binds {PIN_NAME} by {len(statements)} statements at its top level, "
                            "not by 1 statement, so the controls of a gate that binds it by 0 statements were not run")
        elif statements is not None:
            rows = GATE_BYTES.splitlines(keepends=True)
            row = rows[statements[0].lineno - 1]
            rows[statements[0].lineno - 1] = row[:statements[0].col_offset] + b"QZ" + row[statements[0].col_offset:]
            expect("pin_value_problems() with a committed gate that binds PIN_NAME by 0 statements",
                   pin_value_problems,
                   [(f"the committed gate binds {PIN_NAME} by 0 statements at its top level, not by 1 statement", "")],
                   GATE_BYTES=b"".join(rows))
            expect("binding_form_problems() with a committed gate that binds PIN_NAME by 0 statements",
                   binding_form_problems,
                   [(f"the committed gate with {PIN_NAME} bound by each placement of binding_placements() could not "
                     f"be built: tools/{GATE.name} binds {PIN_NAME} by 0 statements at its top level, not by 1 "
                     "statement", "")],
                   GATE_BYTES=b"".join(rows))

    zero_controls()

    # The catch of rebound_problems() and of expect() here, held with a call that raises SystemExit: each must give
    # exactly 1 problem that names it, not let it end the run with no failure line.
    def exiting():
        raise SystemExit("qz")

    named = ["a call that raises SystemExit raised SystemExit('qz')"]
    try:
        caught = rebound_problems("a call that raises SystemExit", exiting, [])
    except SystemExit as error:
        caught = [f"it let through {error!r}"]
    if caught != named:
        problems.append(f"rebound_problems() gives {caught!r} for a call that raises SystemExit('qz'), not {named!r}")
    held = len(problems)
    try:
        expect("a call that raises SystemExit", exiting, [])
        caught = problems[held:]
    except SystemExit as error:
        caught = [f"it let through {error!r}"]
    del problems[held:]
    if caught != named:
        problems.append(f"expect() of control_problems() gives {caught!r} for a call that raises SystemExit('qz'), "
                        f"not {named!r}")

    def exactly(what: str, call, starts: list[str], among: str = "", **values) -> None:
        """A problem unless call(), run with each name of values rebound in this module to its value, raises nothing
        and gives, of its problems that start with among, exactly as many as starts, each starting with the entry of
        starts in its place."""
        got: list[str] = []
        problems.extend(rebound_problems(what, lambda: got.extend(each for each in call() if each.startswith(among))
                                         or [], [], **values))
        if [problem[:len(start)] for problem, start in zip(got, starts)] != starts or got[len(starts):]:
            problems.append(f"{what} gives {got!r}, not exactly {len(starts)} problem(s) that start with {starts!r}")

    # The rule of exactly() of exactly as many problems as starts, held both ways: stand-in calls that give 1 fewer
    # problem than starts, 1 more, and exactly the right problems. Each of the 1st and the 2nd must give exactly 1
    # problem, which names what it gives, and the 3rd none.
    starts = ["qz a", "qz b"]
    for what, given, wanted in (
            ("1 fewer problem than starts", ["qz a 1"],
             [f"a stand-in call that gives 1 fewer problem than starts gives {['qz a 1']!r}, not exactly 2 problem(s) "
              f"that start with {starts!r}"]),
            ("1 more problem than starts", ["qz a 1", "qz b 1", "qz b 2"],
             [f"a stand-in call that gives 1 more problem than starts gives {['qz a 1', 'qz b 1', 'qz b 2']!r}, not "
              f"exactly 2 problem(s) that start with {starts!r}"]),
            ("exactly the right problems", ["qz a 1", "qz b 1"], [])):
        held = len(problems)
        exactly(f"a stand-in call that gives {what}", lambda given=given: given, starts)
        caught = problems[held:]
        del problems[held:]
        if caught != wanted:
            problems.append(f"exactly() of control_problems() gives {caught!r} for a stand-in call that gives {what}, "
                            f"not {wanted!r}")

    # The rules of the control helpers, each held by a grid over the domain that its docstring states, judged by an
    # oracle written apart from it, with a count of the cells run and of the calls of the stand-in calls.
    def taking(judge):
        def run(*args, **values) -> list[str]:
            held = len(problems)
            try:
                judge(*args, **values)
                return problems[held:]
            finally:
                del problems[held:]
        return run

    problems.extend(wanted_grid_problems("expect() of control_problems()", taking(expect)))
    problems.extend(wanted_grid_problems("rebound_problems()", rebound_problems))
    problems.extend(place_grid_problems("exactly() of control_problems()", taking(exactly)))
    problems.extend(exact_grid_problems("exact_problems()", exact_problems))
    zero_grid(problems, zero_controls)
    # The controls of the calls half of each grid's check of its counts, which the docstring above states.
    def repeating(run, times: int):
        """A stand-in for run that runs it times times, giving the problems of its last run, or none."""
        def again(*args, **values) -> list[str]:
            got: list[str] = []
            for _ in range(times):
                got = run(*args, **values)
            return got
        return again

    def zero_grid_taken(what: str, run) -> list[str]:
        """The problems that zero_grid() gives with run in place of zero_controls(), taken out of problems."""
        held = len(problems)
        try:
            zero_grid(problems, run)
            return problems[held:]
        finally:
            del problems[held:]

    for times in (0, 2):
        for grid, run in ((wanted_grid_problems, rebound_problems), (place_grid_problems, taking(exactly)),
                          (exact_grid_problems, exact_problems), (zero_grid_taken, zero_controls)):
            found = grid(f"a run that calls its stand-in calls {times} times", repeating(run, times))
            if not any(problem.startswith("the grid of ") for problem in found):
                problems.append(f"{grid.__name__}() gives {found!r} for a run that calls its stand-in calls {times} "
                                "times for each call that the grid expects, not the problem of its count of calls")

    def built() -> list[str]:
        """The text of the ValueError that binding_form_gate() of PIN_NAME raises, or no text."""
        try:
            binding_form_gate(PIN_NAME)
        except ValueError as error:
            return [str(error)]
        return []

    gate = f"tools/{GATE.name}"
    malformed = GATE_BYTES + b"\n)\n"
    doubled = GATE_BYTES + f"\n{PIN_NAME} = ()\n".encode("utf-8")
    # The rule of name_site_problems() of the lines of LINE_BINDINGS, for each name and each source.
    expect("name_site_problems() with binding_sites() finding each binding 1 line lower", name_site_problems,
           [(f"binding_sites() finds {name} at lines ", f" in {text.format(name=name)!r}, not at lines {lines}")
            for name in pinned_names for text, lines in LINE_BINDINGS],
           binding_sites=lambda tree: {name: [line + 1 for line in lines] for name, lines in real_sites(tree).items()})
    # The rule of exactly 1 statement of PIN_NAME in pin_value_problems() and binding_form_gate(), with 2 statements.
    exactly("pin_value_problems() with a committed gate that binds PIN_NAME by 2 statements", pin_value_problems,
            [f"reader_pin_problems() gives ['{gate} binds {PIN_NAME} at lines ["] * 2,
            among="reader_pin_problems() gives ", GATE_BYTES=doubled)
    exactly("binding_form_gate() with a committed gate that binds PIN_NAME by 2 statements", built,
            [f"{gate} binds {PIN_NAME} by 2 statements at its top level, not by 1 statement"], GATE_BYTES=doubled)
    # A committed gate that does not parse: each check that parses it gives a problem that names the error.
    exactly("binding_form_gate() with a committed gate that does not parse", built,
            [f"{gate} could not be parsed: SyntaxError("], GATE_BYTES=malformed)
    expect("pin_value_problems() with a committed gate that does not parse", pin_value_problems,
           [("the committed gate could not be parsed, so its statement of ", "SyntaxError(")], GATE_BYTES=malformed)
    exactly("each_name_control_problems() with a committed gate that does not parse",
            lambda: each_name_control_problems((PIN_NAME,)),
            [f"{gate} could not be parsed, so the controls of each name were not run: SyntaxError("],
            GATE_BYTES=malformed)
    # The 2 guards of each_name_control_problems() of exactly 1 statement, with a committed gate that binds the last
    # name of READER_NAMES by 2 statements and by 0, its def renamed.
    last = READER_NAMES[-1]
    for count, source in ((2, GATE_BYTES + f"\n{last} = ()\n".encode("utf-8")),
                          (0, GATE_BYTES.replace(f"def {last}(".encode("utf-8"), f"def qz{last}(".encode("utf-8")))):
        expect(f"each_name_control_problems() with a committed gate that binds {last} by {count} statements",
               lambda: each_name_control_problems((last,)),
               [(f"{gate} binds {last} by {count} statements at its top level, not by 1 statement, so the controls of "
                 f"its {kind} were not run", "") for kind in ("binding", "function")], GATE_BYTES=source)
    # exact_problems() on both sides of exactly 1 problem, and its catch of SystemExit; the catch of
    # binding_form_problems() of SystemExit.
    reading = f"the redirect reader of {gate} could not be read: qz"
    other = f"the redirect reader of {gate} could not be read: qy"
    for what, stand_in, wanted in (
            ("that finds no problem", lambda source=None: [],
             f"reader_pin_problems() gives [] given a qz source, not exactly 1 problem, which starts {reading!r}"),
            ("that gives 1 problem that names another error", lambda source=None: [other],
             f"reader_pin_problems() gives {[other]!r} given a qz source, not exactly 1 problem, which starts "
             f"{reading!r}"),
            ("that gives its problem 2 times", lambda source=None: [reading] * 2,
             f"reader_pin_problems() gives {[reading] * 2!r} given a qz source, not exactly 1 problem, which starts "
             f"{reading!r}"),
            ("that raises SystemExit", lambda source=None: exiting(),
             "reader_pin_problems() given a qz source raised SystemExit('qz')")):
        exactly(f"exact_problems() with a reader pin {what}", lambda: exact_problems("a qz source", GATE_BYTES, "qz"),
                [wanted], reader_pin_problems=stand_in)
    exactly("binding_form_problems() of PIN_NAME with a reader pin that raises SystemExit",
            lambda: binding_form_problems((PIN_NAME,)),
            [f"reader_pin_problems() raised SystemExit('qz') on the committed gate with {PIN_NAME} bound by each "
             "placement of binding_placements()"], among="reader_pin_problems() ",
            reader_pin_problems=lambda source=None: exiting())
    # The guard of zero_controls() of exactly 1 statement of PIN_NAME, with a committed gate that binds it by 0
    # statements, its statement renamed, and by 2: each must give the problem of the guard that names the count, no
    # other problem, and raise nothing.
    renamed = GATE_BYTES.replace(f"\n{PIN_NAME} = ".encode("utf-8"), f"\nQZ{PIN_NAME} = ".encode("utf-8"), 1)
    for count, source in ((0, renamed), (2, doubled)):
        held = len(problems)
        problems.extend(rebound_problems(f"zero_controls() with a committed gate that binds PIN_NAME by {count} "
                                         "statements", lambda: zero_controls() or [], [], GATE_BYTES=source))
        caught = problems[held:]
        del problems[held:]
        guarded = [f"{gate} binds {PIN_NAME} by {count} statements at its top level, not by 1 statement, so the "
                   "controls of a gate that binds it by 0 statements were not run"]
        if caught != guarded:
            problems.append(f"zero_controls() gives {caught!r} for a committed gate that binds {PIN_NAME} by {count} "
                            f"statements, not {guarded!r}")
    # check_call_problems() given this file unchanged, which must give no problem, and given this file with 1 of its 5
    # rules of exactly 1 broken each way: 2 main() at the top level, and 0, its main() renamed; 2 pass lines, and 0; a
    # phrase of MAIN_CHECKS named 2 times in the pass line, and 0 times; the statement that adds the problems of copied
    # to failures made 2 times, and 0; and the call of a check made 2 times, and 0. Each must give the problem of its
    # rule that names the count.
    own = Path(__file__).read_text(encoding="utf-8")
    exactly("check_call_problems() given this file unchanged", lambda: check_call_problems(own), [])
    defined = "\ndef main() -> int:\n"
    begin = own.index(f'    print(f"{PASS_HEAD}all ', own.index(defined))
    printed = own[begin:own.index(f'{PASS_END}")\n', begin) + len(f'{PASS_END}")\n')]
    copying = '    failures += [f"the scratch copy: {problem}" for problem in copied]\n'
    heading = '    failures += [f"the head pin: {problem}" for problem in head_pin_problems()]\n'
    passing = (f"main() prints {{}} pass lines that start with {PASS_HEAD + 'all '!r}, not exactly 1 that ends with "
               f"{PASS_END!r}")
    looping = "main()'s pass line names 'the case loop' of MAIN_CHECKS {} times, not exactly 1 time"
    for what, source, among, wanted in (
            ("2 main() at its top level", own + f"{defined}    return 0\n", "this file defines ",
             "this file defines 2 main() at its top level, not 1"),
            ("its main() renamed", own.replace(defined, "\ndef qzmain() -> int:\n", 1), "this file defines ",
             "this file defines 0 main() at its top level, not 1"),
            ("2 pass lines", own.replace(printed, printed * 2, 1), "main() prints ", passing.format(2)),
            ("no pass line", own.replace(printed, "", 1), "main() prints ", passing.format(0)),
            ("the case loop named 2 times in the pass line",
             own.replace(printed, printed.replace("the case loop, ", "the case loop, the case loop, ", 1), 1),
             "main()'s pass line names 'the case loop' ", looping.format(2)),
            ("the case loop not named in the pass line",
             own.replace(printed, printed.replace("the case loop, ", "", 1), 1),
             "main()'s pass line names 'the case loop' ", looping.format(0)),
            ("the statement that adds copied made 2 times", own.replace(copying, copying * 2, 1),
             "main() adds the problems of copied", "main() adds the problems of copied, from copy_problems(), to "
             "failures 2 times, not exactly 1 time"),
            ("the statement that adds copied removed", own.replace(copying, "", 1),
             "main() adds the problems of copied", "main() adds the problems of copied, from copy_problems(), to "
             "failures 0 times, not exactly 1 time"),
            ("head_pin_problems() called 2 times", own.replace(heading, heading * 2, 1),
             "main() calls head_pin_problems() ", "main() calls head_pin_problems() 2 times, not exactly 1 time"),
            ("head_pin_problems() not called", own.replace(heading, "", 1),
             "main() calls head_pin_problems() ", "main() calls head_pin_problems() 0 times, not exactly 1 time"),
            ("a pass line that does not end with PASS_END",
             own.replace(printed, printed.replace(f'{PASS_END}")\n', f'{PASS_END}qz")\n', 1), 1), "main() prints ",
             passing.format(1))):
        exactly(f"check_call_problems() given this file with {what}", lambda: check_call_problems(source), [wanted],
                among=among)
    return problems


def rebound_problems(what: str, call, wanted: list[tuple[str, str]], **values) -> list[str]:
    """A problem for each (start, inner) of wanted that no problem of call(), run with each name of values rebound in
    this module to its value and restored after it, starts with and holds, an entry given n times needing n such
    problems; or 1 problem, which names the error, if call() raises an exception or SystemExit."""
    space = globals()
    saved = {name: space[name] for name in values}
    space.update(values)
    try:
        found = call()
    except (Exception, SystemExit) as error:
        return [f"{what} raised {error!r}"]
    finally:
        space.update(saved)
    return [f"{what} gives {wanted.count(entry)} problem(s) that start with {entry[0]!r} and hold {entry[1]!r} only "
            f"{sum(problem.startswith(entry[0]) and entry[1] in problem for problem in found)} time(s), so a rule "
            "that it states is not held for that name"
            for entry in dict.fromkeys(wanted)
            if sum(problem.startswith(entry[0]) and entry[1] in problem for problem in found) < wanted.count(entry)]


def chains_of(kinds: tuple, length: int) -> list[list]:
    """Every list of length entries, each an entry of kinds."""
    chains: list[list] = [[]]
    for _ in range(length):
        chains = [[*chain, kind] for chain in chains for kind in kinds]
    return chains


def zero_grid(problems: list[str], zero_controls) -> None:
    """The grid of zero_controls() of control_problems(), which runs the zero_controls() that it is given and adds its
    problems to problems, the list that zero_controls() adds its own problems to. control_problems() runs it with its
    zero_controls(), and with the stand-ins of the controls that the docstring of control_problems() states."""
    space = globals()
    # The grid of zero_controls(): GATE_BYTES binding PIN_NAME by 0 to 3 statements, and not parsing. With 1 statement
    # each of its 2 controls must run once; otherwise none may run, and it must give exactly 1 problem, which names
    # the count or the SyntaxError.
    controls = {"pin_value_problems": 0, "binding_form_problems": 0}
    real_controls = {name: space[name] for name in controls}

    def counting(name: str):
        def call() -> list[str]:
            controls[name] += 1
            return []
        return call

    zero_sources = [(count, (f"{PIN_NAME} = ()\n" * count).encode("utf-8")) for count in range(4)]
    zero_cells = 0
    for count, source in [*zero_sources, (None, b")\n")]:
        zero_cells += 1
        before = dict(controls)
        held = len(problems)
        saved = space["GATE_BYTES"]
        space.update({name: counting(name) for name in controls}, GATE_BYTES=source)
        try:
            zero_controls()
            caught = problems[held:]
        except (Exception, SystemExit) as error:
            caught = [f"it let through {error!r}"]
        finally:
            space.update(real_controls, GATE_BYTES=saved)
            del problems[held:]
        ran = sum(controls.values()) - sum(before.values())
        if count == 1:
            right = ran == len(controls) and all(controls[name] - before[name] == 1 for name in controls)
        else:
            named = "SyntaxError(" if count is None else f"binds {PIN_NAME} by {count} statements at its top level"
            right = ran == 0 and len(caught) == 1 and named in caught[0]
        if not right:
            problems.append(f"zero_controls() gives {caught!r} and runs {ran} control(s) for a committed gate that "
                            + ("does not parse" if count is None else f"binds {PIN_NAME} by {count} statements")
                            + ", so its rule that the controls run only for exactly 1 statement, with 1 problem that "
                            "names the count or the SyntaxError otherwise, is not held")
    if zero_cells != 5 or sum(controls.values()) != 2:
        problems.append(f"the grid of zero_controls() runs {zero_cells} cells and calls its stand-in calls "
                        f"{sum(controls.values())} times, not 5 cells and 2 calls, the counts of its stated domain")


def wanted_grid_problems(what: str, run) -> list[str]:
    """A problem unless the helper that run(name, call, wanted, **values) runs, giving the problems that it gives, holds
    its rule in every cell of a grid over its stated domain: wanted lists of 2 entries, each given 0 to 3 times;
    stand-in calls that give 0 to 3 problems that start with the start of each entry and hold its inner, with and
    without a problem that starts with each start but lacks its inner and a problem that holds each inner but starts
    otherwise; and, for each wanted list, a stand-in call that raises ValueError and 1 that raises SystemExit. Each
    cell runs with GATE_BYTES rebound to a marker, which the stand-in call must see and which must be restored after
    the call, on return and on raise. The oracle, written apart from the helpers, counts the matches of each entry and
    wants exactly 1 problem, which names the entry and its count of matches, for each entry whose matches fall below
    the times it is given, and none for the others; and, for a call that raises, exactly 1 problem, which names the
    error. A problem unless the grid runs exactly 544 cells, and the stand-in calls are called exactly 544 times, a
    literal written apart from the grid's variables, so that a grid narrowed or widened alone fails."""
    space = globals()
    entries = (("qz a", "x1"), ("qz b", "y1"))
    times = range(4)
    misses = (False, True)
    errors = (ValueError("qz"), SystemExit("qz"))
    marker, real = b"qz marker", space["GATE_BYTES"]
    faults: list[str] = []
    failed: list[str] = []
    cells, calls = 0, [0]

    def standing(found: list[str], error: BaseException | None = None):
        def call() -> list[str]:
            calls[0] += 1
            if space["GATE_BYTES"] is not marker:
                faults.append(f"{what} runs a stand-in call with GATE_BYTES not rebound to its value")
            if error is not None:
                raise error
            return list(found)
        return call

    def judged(name: str, call, wanted: list[tuple[str, str]]) -> list[str]:
        try:
            got = run(name, call, wanted, GATE_BYTES=marker)
        except (Exception, SystemExit) as error:
            got = [f"it let through {error!r}"]
        if space["GATE_BYTES"] is not real:
            faults.append(f"{what} does not restore GATE_BYTES after {name}")
            space["GATE_BYTES"] = real
        return got

    for first in times:
        for second in times:
            wanted = [entries[0]] * first + [entries[1]] * second
            for count_a in times:
                for count_b in times:
                    for missed in misses:
                        found = [f"qz a x1 {k}" for k in range(count_a)] + [f"qz b y1 {k}" for k in range(count_b)]
                        if missed:
                            found = ["qz a no inner", "zz x1", *found, "qz b no inner", "zz y1"]
                        cells += 1
                        got = judged("qz", standing(found), wanted)
                        short = []
                        for start, inner in entries:
                            given = len([entry for entry in wanted if entry == (start, inner)])
                            matched = len([text for text in found if text[:len(start)] == start and inner in text[4:]])
                            if matched < given:
                                short.append((start, inner, matched))
                        if len(got) != len(short) or not all(
                                repr(start) in text and repr(inner) in text and f"only {matched} time(s)" in text
                                for text, (start, inner, matched) in zip(got, short)):
                            failed.append(f"wanted {wanted!r} and a stand-in call that gives {found!r} give {got!r}")
            for error in errors:
                cells += 1
                got = judged("qz", standing([], error), wanted)
                if len(got) != 1 or not got[0].startswith(f"qz raised {error!r}"):
                    failed.append(f"wanted {wanted!r} and a stand-in call that raises {error!r} give {got!r}")
    problems = list(dict.fromkeys(faults))
    if failed:
        problems.append(f"{what} breaks its rule that an entry given n times needs n problems that start with its "
                        f"start and hold its inner, or 1 problem that names the error of a call that raises, in "
                        f"{len(failed)} cell(s) of its grid; the 1st: {failed[0]}")
    if cells != 544 or calls[0] != 544:
        problems.append(f"the grid of {what} runs {cells} cells and calls its stand-in calls {calls[0]} times, not "
                        "544 times each, the count of cells of its stated domain")
    return problems


def place_grid_problems(what: str, run) -> list[str]:
    """A problem unless the helper that run(name, call, starts, among) runs, giving the problems that it gives, holds
    its rule in every cell of a grid over its stated domain: starts lists of 0 to 3 entries and stand-in calls that give
    0 to 4 problems, each starting with the start of its place, with the start of another place (2 starts swapped) or
    with no start, with and without a problem that does not start with among before each, which the helper must ignore;
    and, for each starts list, a stand-in call that raises ValueError and 1 that raises SystemExit. The oracle, written
    apart from the helper, keeps the problems that start with among and wants no problem if they number exactly as many
    as starts and the i-th starts with the i-th start, and exactly 1 problem, which names what the call gives,
    otherwise; for a call that raises, the problem that names the error, and the problem of the count unless starts is
    empty. A problem unless the grid runs exactly 976 cells, and the stand-in calls are called exactly 976 times, a
    literal written apart from the grid's variables, so that a grid narrowed or widened alone fails."""
    places = [f"qz {letter}" for letter in "abcdef"]
    among = "qz "
    counts, lengths = range(4), range(5)
    kinds, mixes = ("own", "other", "none"), (False, True)
    errors = (ValueError("qz"), SystemExit("qz"))
    failed: list[str] = []
    cells, calls = 0, [0]

    def standing(given: list[str], error: BaseException | None = None):
        def call() -> list[str]:
            calls[0] += 1
            if error is not None:
                raise error
            return list(given)
        return call

    def judged(call, starts: list[str]) -> list[str]:
        try:
            return run("qz", call, starts, among)
        except (Exception, SystemExit) as error:
            return [f"it let through {error!r}"]

    for count in counts:
        starts = places[:count]
        for length in lengths:
            for chosen in chains_of(kinds, length):
                for mixed in mixes:
                    given: list[str] = []
                    for place, kind in enumerate(chosen):
                        if mixed:
                            given.append(f"zz {place}")
                        given.append({"own": places[place], "other": places[place ^ 1], "none": "qz z"}[kind]
                                     + f" {place}")
                    cells += 1
                    got = judged(standing(given), starts)
                    kept = [text for text in given if text[:len(among)] == among]
                    right = len(kept) == count and all(kept[i][:len(starts[i])] == starts[i] for i in range(count))
                    if got != ([] if right else got[:1]) or not right and (
                            len(got) != 1 or f"gives {kept!r}, not exactly {count} problem(s)" not in got[0]):
                        failed.append(f"starts {starts!r} and a stand-in call that gives {given!r} give {got!r}")
        for error in errors:
            cells += 1
            got = judged(standing([], error), starts)
            if len(got) != (1 if count == 0 else 2) or not got[0].startswith(f"qz raised {error!r}"):
                failed.append(f"starts {starts!r} and a stand-in call that raises {error!r} give {got!r}")
    problems = []
    if failed:
        problems.append(f"{what} breaks its rule that the problems of a call that start with among number exactly as "
                        f"many as starts, each starting with the start in its place, in {len(failed)} cell(s) of its "
                        f"grid; the 1st: {failed[0]}")
    if cells != 976 or calls[0] != 976:
        problems.append(f"the grid of {what} runs {cells} cells and calls its stand-in calls {calls[0]} times, not "
                        "976 times each, the count of cells of its stated domain")
    return problems


def exact_grid_problems(what: str, run) -> list[str]:
    """A problem unless the helper that run(name, source, error) runs, giving the problems that it gives, holds its
    rule in every cell of a grid over its stated domain, with reader_pin_problems() rebound for each cell to a stand-in
    call and restored after it: stand-in calls that give 0 to 3 problems, each starting with the words that the
    redirect reader could not be read and then the error, with those words and another error, or with neither; and a
    stand-in call that raises ValueError and 1 that raises SystemExit. The oracle, written apart from the helper, wants
    no problem if the stand-in call gives exactly 1 problem and it starts with those words and the error, and exactly 1
    problem, which names what the call gives, otherwise; for a call that raises, exactly 1 problem, which names the
    error. A problem unless the grid runs exactly 42 cells, and the stand-in calls are called exactly 42 times, a
    literal written apart from the grid's variables, so that a grid narrowed or widened alone fails."""
    space = globals()
    real = space["reader_pin_problems"]
    head = f"the redirect reader of tools/{GATE.name} could not be read: "
    kinds = (head + "qz error 1", head + "qz other", "qz error")
    lengths = range(4)
    errors = (ValueError("qz"), SystemExit("qz"))
    source = b"qz source"
    faults: list[str] = []
    failed: list[str] = []
    cells, calls = 0, [0]

    def judged(given: list[str], error: BaseException | None = None) -> list[str]:
        def stand_in(read: bytes) -> list[str]:
            calls[0] += 1
            if read is not source:
                faults.append(f"{what} does not give reader_pin_problems() its source")
            if error is not None:
                raise error
            return list(given)

        space["reader_pin_problems"] = stand_in
        try:
            return run("qz", source, "qz error")
        except (Exception, SystemExit) as raised:
            return [f"it let through {raised!r}"]
        finally:
            space["reader_pin_problems"] = real

    for length in lengths:
        for given in chains_of(kinds, length):
            cells += 1
            got = judged(given)
            if len(given) == 1 and given[0][:len(head) + 8] == head + "qz error":
                right = got == []
            else:
                right = len(got) == 1 and f"gives {given!r} given qz, not exactly 1 problem" in got[0]
            if not right:
                failed.append(f"a stand-in reader_pin_problems() that gives {given!r} gives {got!r}")
    for error in errors:
        cells += 1
        got = judged([], error)
        if len(got) != 1 or not got[0].endswith(f" raised {error!r}"):
            failed.append(f"a stand-in reader_pin_problems() that raises {error!r} gives {got!r}")
    problems = list(dict.fromkeys(faults))
    if failed:
        problems.append(f"{what} breaks its rule of exactly 1 problem, which starts with the words that the redirect "
                        f"reader could not be read and then the error, or 1 problem that names the error of a call "
                        f"that raises, in {len(failed)} cell(s) of its grid; the 1st: {failed[0]}")
    if cells != 42 or calls[0] != 42:
        problems.append(f"the grid of {what} runs {cells} cells and calls its stand-in calls {calls[0]} times, not "
                        "42 times each, the count of cells of its stated domain")
    return problems


def name_site_problems() -> list[str]:
    """For each name of READER_NAMES and READER_GLOBALS, a problem unless binding_sites(), which the reader pin reads,
    finds the name, written in place of PIN_NAME, exactly 2 times in each source of SECOND_BINDINGS after a statement
    that binds it, and at exactly the lines that LINE_BINDINGS gives for each of its sources, as pin_value_problems()
    requires for PIN_NAME alone. control_problems() holds its rule of exactly 2 times in both directions, and its rule
    of the lines of LINE_BINDINGS for each name."""
    problems: list[str] = []
    for name in (*READER_NAMES, *READER_GLOBALS):
        for text in SECOND_BINDINGS:
            source = f"{name} = ()\n" + text.format(name=name)
            found = binding_sites(ast.parse(source)).get(name, [])
            if len(found) != 2:
                problems.append(f"binding_sites() finds {name} at lines {found} in {source!r}, not 2 times")
        for text, lines in LINE_BINDINGS:
            source = text.format(name=name)
            found = binding_sites(ast.parse(source)).get(name, [])
            if sorted(found) != lines:
                problems.append(f"binding_sites() finds {name} at lines {found} in {source!r}, not at lines {lines}")
    return problems


def exact_problems(what: str, source: bytes, error: str) -> list[str]:
    """A problem unless reader_pin_problems(), given source, gives exactly 1 problem, which starts with the words that
    the redirect reader could not be read and then error, so that the error path gives 1 problem and no more, as its
    docstring states; or 1 problem, which names the error, if it raises an exception or SystemExit. control_problems()
    holds each of these rules."""
    start = f"the redirect reader of tools/{GATE.name} could not be read: {error}"
    try:
        found = reader_pin_problems(source)
    except (Exception, SystemExit) as raised:
        return [f"reader_pin_problems() given {what} raised {raised!r}"]
    if len(found) != 1 or not found[0].startswith(start):
        return [f"reader_pin_problems() gives {found!r} given {what}, not exactly 1 problem, which starts {start!r}"]
    return []


def each_name_control_problems(names: tuple[str, ...] | None = None) -> list[str]:
    """A problem unless each rule that the docstring of reader_pin_problems() states for each name, and the rule of
    layout() in pin_value_problems() of exactly 1 statement for each name that it reads, makes that check fail on a
    stand-in that breaks the rule for 1 name, for every such name in turn, so that a check narrowed to the names that
    control_problems() uses, or to any other subset of the names, fails here. Each stand-in is a name of this module
    rebound for 1 call and restored after it, or a source given to reader_pin_problems(). For each name of READER_NAMES
    and READER_GLOBALS, a problem unless reader_pin_problems() gives: with the name moved from its list to the other
    list, a problem for each of the 2 lists that names it, as lacking in its own list and as 1 more in the other; with
    the name left out of its list, a problem that names it as lacking there, and a problem that READER_SHA256 holds it
    more; with READER_SHA256 holding no digest for the name, a problem that READER_SHA256 lacks it, and a problem that
    its sha256 differs from its pin; with READER_SHA256 holding for the name its digest with every hex digit changed,
    the whole problem that its sha256 differs from its pin, with both digests; with load_gate() rebound to a stand-in
    that binds the name in the loaded gate to object(), whose value pin_value() refuses, a problem that it cannot be
    pinned; given the committed gate with a 2nd binding of the name on the line of its statement (before a simple
    statement, or in the return annotation of a def, since a def cannot follow a semicolon), with 1 inside a false
    conditional after the gate's last line, and with a 2nd statement at the top level after that line that binds the
    name to itself, a problem that names the name and the lines at which the gate binds it; and given the committed gate
    with the statement of the name, its decorators included, put inside a true conditional, so that no statement at the
    top level binds it, a problem that names the name and its line, or, for READER_ROOT, from which reader_names()
    starts, the problem that the redirect reader could not be read, naming the KeyError. For each name of READER_NAMES,
    a problem unless reader_pin_problems() gives, with load_gate() rebound to a stand-in that sets the __wrapped__
    attribute of the innermost wrapper that a decorator put around the function that the name holds in the loaded gate,
    the link that the reader pin follows to the function, or, with no wrapper, binds the name, to a function with
    another code object, a function with the code object of its def and other globals, a function with that code object,
    the gate's globals and an empty closure, or an object that is not a function but holds that code object, the gate's
    globals and no closure as attributes, a problem that the loaded gate does not bind it to the function that its def
    makes. The problems of name_site_problems(). A problem unless reader_pin_problems() gives the problem of a star
    import for the committed gate with a star import added inside a true conditional, so that a check that reads only
    the statements at the gate's top level fails. A problem unless reader_pin_problems() gives exactly 1 problem, the
    problem that the redirect reader could not be read, naming the error, given the committed gate with a line added
    that does not parse, with a line added that raises ValueError when the gate loads, with a line added that raises
    SystemExit, and with the statement of READER_ROOT inside a true conditional, which gives the KeyError
    (exact_problems()). A problem, in place of the controls of a name that need its statement, for each name that the
    committed gate binds by other than exactly 1 statement at its top level, so that such a gate fails with a problem
    that names the count, not with an exception; and 1 problem, which names the error, in place of every other control
    and of the problems of the 2 wrapper grids below, if the committed gate does not parse. control_problems() holds
    these 3 guards. The 2 wrapper grids run first, before the gate is parsed, for every gate and also given names. Given
    names, only those 2 grids and then the controls above for each name run, for those names. For each of
    LOADED_SEGMENTS, PIN_NAME and REDIRECT_TARGETS, the names that layout() reads, a problem unless
    pin_value_problems(), with reader_pin_problems() rebound to a stand-in that finds no problem and each builder whose
    layout reads the name rebound to a stand-in that adds a 2nd statement of the name after the result of the real
    builder, and then to a stand-in that renames the statement of the name in that result so that no statement binds it,
    gives a problem for each built base gate of those builders that it does not bind each name that its layout reads by
    exactly 1 statement. A problem unless expect() of this function holds the grid of wanted_grid_problems() and exact()
    of this function the grid of exact_grid_problems(), so that a wrapper that drops what it passes on, or passes it on
    2 times, fails. Each grid holds its count of cells to a literal written apart from its variables, so that a grid
    narrowed or widened alone fails. An edit that removes or weakens a rule in its check and in this function too, an
    edit that changes a helper together with its grid, its oracle and the literal of its count of cells, and an edit
    that weakens a comparison of a grid's oracle alone, so that it accepts more than the count that it holds, rest on
    review (residual 4 of the module docstring)."""
    problems: list[str] = []

    def expect(what: str, call, wanted: list[tuple[str, str]], **values) -> None:
        problems.extend(rebound_problems(what, call, wanted, **values))

    gate = f"tools/{GATE.name}"

    def exact(what: str, source: bytes, error: str) -> None:
        problems.extend(exact_problems(what, source, error))

    # The 2 wrappers, each held by the grid of the helper whose problems it passes on, so that a wrapper that drops
    # them or passes them on 2 times fails.
    def taking(judge):
        def run(*args, **values) -> list[str]:
            held = len(problems)
            try:
                judge(*args, **values)
                return problems[held:]
            finally:
                del problems[held:]
        return run

    problems.extend(wanted_grid_problems("expect() of each_name_control_problems()", taking(expect)))
    problems.extend(exact_grid_problems("exact() of each_name_control_problems()", taking(exact)))

    try:
        tree = ast.parse(GATE_BYTES)
    except SyntaxError as error:
        return [f"{gate} could not be parsed, so the controls of each name were not run: {error!r}"]
    rows = GATE_BYTES.splitlines(keepends=True)
    held = "READER_SHA256 does not hold exactly the names of READER_NAMES and READER_GLOBALS: it lacks "
    real_load = load_gate

    def rebinding(name: str, change, inside: bool = False):
        """A stand-in for load_gate() that binds name in the gate that it loads to change() of its value and of the
        gate's globals, or, if inside and its value is a wrapper, sets the __wrapped__ attribute of the innermost
        wrapper, the link that the reader pin follows, to change() of the function that it names; the wrapper still
        calls the function that it was made with, so only that link changes."""

        def load(code=None):
            loaded = real_load(code)
            holder, value = None, vars(loaded)[name]
            while inside and hasattr(value, "__wrapped__"):
                holder, value = value, value.__wrapped__
            if holder is None:
                vars(loaded)[name] = change(value, vars(loaded))
            else:
                holder.__wrapped__ = change(value, vars(loaded))
            return loaded

        return load

    lists = {"READER_NAMES": READER_NAMES, "READER_GLOBALS": READER_GLOBALS}
    other_digits = str.maketrans("0123456789abcdef", "123456789abcdef0")
    for name in (*READER_NAMES, *READER_GLOBALS) if names is None else names:
        own, other = ("READER_NAMES", "READER_GLOBALS") if name in READER_NAMES else ("READER_GLOBALS", "READER_NAMES")
        kept = tuple(each for each in lists[own] if each != name)
        expect(f"reader_pin_problems() with {name} moved from {own} to {other}", reader_pin_problems,
               [(f"the gate gives {own} as ", f", not as written: {own} lacks [{name!r}] and holds [] more"),
                (f"the gate gives {other} as ", f", not as written: {other} lacks [] and holds [{name!r}] more")],
               **{own: kept, other: (*lists[other], name)})
        expect(f"reader_pin_problems() with {name} left out of {own}", reader_pin_problems,
               [(f"the gate gives {own} as ", f", not as written: {own} lacks [{name!r}] and holds [] more"),
                (f"{held}[] and holds [{name!r}] more", "")], **{own: kept})
        expect(f"reader_pin_problems() with READER_SHA256 holding no digest for {name}", reader_pin_problems,
               [(f"{held}[{name!r}] and holds [] more", ""),
                (f"{name} of {gate} differs from its pin: its sha256 is ", ", not None; record the new digest only")],
               READER_SHA256={each: digest for each, digest in READER_SHA256.items() if each != name})
        changed = READER_SHA256[name].translate(other_digits)
        expect(f"reader_pin_problems() with READER_SHA256 holding another digest for {name}", reader_pin_problems,
               [(f"{name} of {gate} differs from its pin: its sha256 is {READER_SHA256[name]}, not {changed}; record "
                 "the new digest only after reading the change", "")],
               READER_SHA256={**READER_SHA256, name: changed})
        expect(f"reader_pin_problems() with {name} bound to object() in the loaded gate", reader_pin_problems,
               [(f"{name} of {gate} cannot be pinned: pin_value() does not write its value", "")],
               load_gate=rebinding(name, lambda value, space: object()))
        statements = top_statements(tree, name)
        if len(statements) != 1:
            problems.append(f"{gate} binds {name} by {len(statements)} statements at its top level, not by 1 "
                            "statement, so the controls of its binding were not run")
            continue
        statement = statements[0]
        line, end = statement.lineno, statement.end_lineno
        decorated = isinstance(statement, ast.FunctionDef) and statement.decorator_list
        start = statement.decorator_list[0].lineno if decorated else line
        row = rows[line - 1]
        binding = f"[{name} for {name} in ()]".encode("utf-8")
        if not isinstance(statement, ast.FunctionDef):
            shared = row[:statement.col_offset] + binding + b"; " + row[statement.col_offset:]
        elif statement.returns is None:
            colon = row.rstrip(b"\r\n").rindex(b":")
            shared = row[:colon] + b" -> " + binding + row[colon:]
        else:
            shared = row[:statement.returns.col_offset] + binding + b" or " + row[statement.returns.col_offset:]
        for where, source, sites in (
                ("on the line of its statement", b"".join((*rows[:line - 1], shared, *rows[line:])), [line, line]),
                ("inside a false conditional after the gate's last line",
                 GATE_BYTES + f"\nif False:\n    {name} = ()\n".encode("utf-8"), [line, len(rows) + 3]),
                ("by a 2nd statement at the top level after the gate's last line",
                 GATE_BYTES + f"\n{name} = {name}\n".encode("utf-8"), [line, len(rows) + 2])):
            expect(f"reader_pin_problems() given the committed gate with a 2nd binding of {name} {where}",
                   lambda source=source: reader_pin_problems(source),
                   [(f"{gate} binds {name} at lines {sites}, not exactly once, at the line of a statement at its top "
                     "level", "")])
        unbound = b"".join((*rows[:start - 1], b"if True:\n", *(b"    " + each for each in rows[start - 1:end]),
                            *rows[end:]))
        what = f"the committed gate with the statement of {name} inside a true conditional"
        if name == READER_ROOT:
            exact(what, unbound, f"KeyError({name!r})")
        else:
            expect(f"reader_pin_problems() given {what}", lambda source=unbound: reader_pin_problems(source),
                   [(f"{gate} binds {name} at lines [{line + 1}], not exactly once, at the line of a statement at its "
                     "top level", "")])
    for name in READER_NAMES if names is None else [each for each in READER_NAMES if each in names]:
        statements = top_statements(tree, name)
        if len(statements) != 1:
            problems.append(f"{gate} binds {name} by {len(statements)} statements at its top level, not by 1 "
                            "statement, so the controls of its function were not run")
            continue
        line = statements[0].lineno
        for what, change in (
                ("a function with another code object", lambda function, space: types.FunctionType(
                    (lambda: None).__code__, space, function.__name__, function.__defaults__)),
                ("a function with the code object of its def and other globals", lambda function, space:
                    types.FunctionType(function.__code__, dict(space), function.__name__, function.__defaults__)),
                ("a function with the code object of its def, the gate's globals and an empty closure",
                 lambda function, space: types.FunctionType(function.__code__, space, function.__name__,
                                                            function.__defaults__, ())),
                ("an object that is not a function but holds the code object of its def, the gate's globals and no "
                 "closure", lambda function, space: type("QzFunction", (), {
                     "__code__": function.__code__, "__globals__": space, "__closure__": None})())):
            expect(f"reader_pin_problems() with {name} bound, under its wrappers, to {what}", reader_pin_problems,
                   [(f"the lookup of {name} in the loaded gate gives ",
                     ", which this test cannot show to be, under its wrappers, the function that its def at line "
                     f"{line} makes")],
                   load_gate=rebinding(name, change, inside=True))
    if names is not None:
        return problems
    problems += name_site_problems()
    expect("reader_pin_problems() given the committed gate with a star import added inside a true conditional",
           lambda: reader_pin_problems(GATE_BYTES + b"\nif True:\n    from string import *\n"),
           [(f"{gate} holds a star import, which can bind any name that the pin holds", "")])
    for what, added, error in (("a line added that does not parse", b"\n)\n", "SyntaxError("),
                               ("a line added that raises ValueError when the gate loads",
                                b"\nraise ValueError('qz')\n", "ValueError('qz')"),
                               ("a line added that raises SystemExit when the gate loads",
                                b"\nraise SystemExit('qz')\n", "SystemExit('qz')")):
        exact(f"the committed gate with {what}", GATE_BYTES + added, error)
    real_builders = {"pin_shared_gate": pin_shared_gate, "pin_reflowed_gate": pin_reflowed_gate}
    reads = (("pin_shared_gate", "the shared-line gate", (PIN_NEIGHBOURS[0], PIN_NAME, PIN_NEIGHBOURS[1])),
             ("pin_reflowed_gate", "the reflowed gate", (PIN_NAME,)))

    def adding(build, name: str):
        """A stand-in for build that adds a 2nd statement of name after its result."""

        def added(source: bytes) -> bytes:
            return build(source) + f"\n{name} = ()\n".encode("utf-8")

        return added

    def renaming(build, name: str):
        """A stand-in for build that renames the statement of name in its result, so that no statement binds name."""

        def renamed(source: bytes) -> bytes:
            result = build(source)
            statement = top_statements(ast.parse(result), name)[0]
            lines = result.splitlines(keepends=True)
            text = lines[statement.lineno - 1]
            lines[statement.lineno - 1] = text[:statement.col_offset] + b"QZ" + text[statement.col_offset:]
            return b"".join(lines)

        return renamed

    for name in (PIN_NEIGHBOURS[0], PIN_NAME, PIN_NEIGHBOURS[1]):
        reading = [(builder, label) for builder, label, names in reads if name in names]
        for what, change in (("add a 2nd statement of", adding), ("rename the statement of", renaming)):
            stand_ins = {builder: change(real_builders[builder], name) for builder, _ in reading}
            expect(f"pin_value_problems() with builders that {what} {name} and a reader pin that finds no problem",
                   pin_value_problems,
                   [(f"{label}, {stand_ins[builder].__name__}() of {gate}, is not in the layout",
                     ": it does not bind each of ") for builder, label in reading],
                   reader_pin_problems=lambda source=None: [], **stand_ins)
    return problems


def checked_load_problems() -> list[str]:
    """A problem unless gate_bytes(), given a copy of the gate with 1 byte added, raises SystemExit with a message that
    names the file and both digests, and, given a copy that is missing or is a folder, so that no bytes can be read,
    with 1 that names the file, the error that reading it raises in this process, as str() writes it, and the digest
    that GATE_SHA256 records; and unless CHECKED_LOAD, run as a separate process on each such copy, exits 1 with such
    a message, and, run on a copy of GATE_BYTES, loads the gate. It holds the check of the 1st layer as written, not
    the gate."""
    problems: list[str] = []
    changed_bytes = GATE_BYTES + b"#"
    changed_digest = hashlib.sha256(changed_bytes).hexdigest()
    with tempfile.TemporaryDirectory() as scratch:
        same, changed, missing, folder = (Path(scratch) / name for name in ("same", "changed", "missing", "folder"))
        for place, source in ((same, GATE_BYTES), (changed, changed_bytes)):
            place.mkdir()
            (place / GATE.name).write_bytes(source)
        missing.mkdir()
        (folder / GATE.name).mkdir(parents=True)
        errors: dict[Path, str] = {}
        for place in (missing, folder):
            try:
                (place / GATE.name).read_bytes()
                problems.append(f"a copy of the gate at {place / GATE.name} can be read, so it stands for no copy "
                                "that cannot")
            except OSError as error:
                errors[place] = str(error)
        both = "the file and both digests"
        unread = "the file, the error and the digest that GATE_SHA256 records"
        stops = (("with 1 byte added", changed, (changed_digest, GATE_SHA256), both),
                 ("that is missing", missing, (errors.get(missing, ""), GATE_SHA256), unread),
                 ("that is a folder", folder, (errors.get(folder, ""), GATE_SHA256), unread))
        for label, place, parts, named in stops:
            try:
                gate_bytes(place / GATE.name)
                problems.append(f"gate_bytes() returns bytes for a copy of the gate {label}")
            except SystemExit as stop:
                if not isinstance(stop.code, str) or not all(part in stop.code for part in (GATE.name, *parts)):
                    problems.append(f"gate_bytes() stops on a copy of the gate {label} with {stop.code!r}, not a "
                                    f"message that names {named}")
        probe = CHECKED_LOAD + "sys.exit(0 if callable(gate.redirect_problems) else 2)\n"
        runs = [("that is unchanged", same, (), "")] + list(stops)
        for label, place, parts, named in runs:
            code, wanted = (1, (str(place / GATE.name), *parts)) if parts else (0, ())
            result = subprocess.run([sys.executable, "-I", "-c", probe, str(place / GATE.name)], capture_output=True,
                                    text=True)
            if result.returncode != code or not all(part in result.stderr for part in wanted):
                problems.append(f"CHECKED_LOAD on a copy of the gate {label}: exit {result.returncode}, expected {code}"
                                + (f" and a message that names {named}" if parts else "")
                                + f": {(result.stdout + result.stderr).strip()[:300]}")
    return problems


def end_tag_problems(loader=load_gate) -> list[str]:
    """The gate's P_PARENTS, IMPLIED_ENDS, TABLE_PARTS and SVG_SHAPES hold exactly what this states, so widening or
    narrowing any of them fails. Its parse(), run in this process on fragments, reads no misnested end tag (check 8)
    where a page leaves out an end tag that the HTML standard lets it omit where no more content follows in the parent
    element, for each such element and each parent at whose end tag a browser may close it too, inside the table in
    which a table part counts as opened; in 3 fragments where a page leaves out an li's end tag before a sibling li;
    where a table start tag sits in a cell or a caption or after a table has ended; and for a self-closing svg, or
    circle or path directly in an svg. It reads 1 where a browser may keep open an element that the parser closes (a p
    in a span, a b or an a, and a div around an open table cell, whose end tag a browser may ignore), where that parent
    is a table part outside the parents of TABLE_PARTS, which does not count as opened there, where a table start tag
    ends the table around it, where a self-closing div, p or rect is in an svg or a self-closing path is in a b in an
    svg or in a div, and in 5 fragments where the parser keeps an element whose end tag a page omits before a sibling
    open around that sibling, as the gate's docstring states."""
    p_parents = ["address", "article", "aside", "blockquote", "caption", "dd", "details", "dialog", "div", "dt", "fieldset",
                 "figcaption", "figure", "footer", "form", "header", "hgroup", "li", "main", "nav", "section", "td", "th"]
    implied = {"li": ["li", "menu", "ol", "ul"], "dd": ["div", "dl"], "p": p_parents, "rt": ["ruby"], "rp": ["ruby"],
               "optgroup": ["select"], "option": ["datalist", "optgroup", "select"], "tbody": ["table"], "tfoot": ["table"],
               "tr": ["table", "tbody", "tfoot", "thead"], "td": ["tr"], "th": ["tr"]}
    table_parts = {"caption": ["table"], "tbody": ["table"], "tfoot": ["table"], "thead": ["table"],
                   "tr": ["table", "tbody", "tfoot", "thead"], "td": ["tr"], "th": ["tr"]}
    svg_shapes = ["circle", "path"]
    # What the parser must hold, before the part itself, for each table part to count as opened.
    opening = {"caption": "<table>", "tbody": "<table>", "tfoot": "<table>", "thead": "<table>", "tr": "<table>",
               "td": "<table><tr>", "th": "<table><tr>"}
    omitted = [f"{opening.get(parent, '')}<{parent}><{child}>x</{parent}>"
               for child, parents in implied.items() for parent in parents]
    omitted += ["<ul><li>a<li>b</ul>", "<ol><li>a<li>b<li>c</ol>", "<ul><li>a<li><p>b</ul>",
                "<table><tr><td><table></table><p>x</td>", "<table><tr><th><table></table><p>x</th>",
                "<table><caption><table></table><p>x</caption>", "<table></table><table><tr><td><p>x</td>",
                "<svg><path/></svg>", "<svg><circle/><path/></svg>", '<span class="vh"><svg><path/></svg></span>',
                "<span><svg/></span>"]
    misnested = ['<span class="vh"><p>x</span>', "<b><p>x</b>", "<a><p>x</a>", "<div><table><tr><td>x</div>",
                 # A table part with no table around it, and each in a parent that TABLE_PARTS does not name.
                 *[f"<{part}><{child}>x</{part}>" for part in opening for child, parents in implied.items()
                   if part in parents],
                 "<table><td><p>x</td>", "<table><caption><td><p>x</td>", "<table><tr><div><td><p>x</td>",
                 '<span class="vh"><td><p>x</td></span>', '<span class="vh"><caption><p>x</caption></span>',
                 # A table start tag that ends the table around it, in a row: nothing from that table on counts as
                 # opened, so the gate refuses the cell's end tag with the p still open in the first, and the outer
                 # table's end tag with the row still open in the third. The second puts the cell in a div in the
                 # table, after such a start tag; a td whose parent is a div never counts as opened (TABLE_PARTS), so
                 # it reads as misnested with or without that start tag.
                 "<table><tr><table></table><td><p>x</td>", "<table><div><table></table><td><p>x</td>",
                 "<table><tr><table></table></table>",
                 # A self-closing tag in an svg that is not 1 of SVG_SHAPES, or 1 whose parent is not the svg.
                 '<span class="vh"><svg><div/></svg></span>', "<svg><p/></svg>", "<svg><rect/></svg>",
                 "<svg><b><path/></b></svg>", "<div><path/></div>",
                 # An end tag omitted before a sibling.
                 '<span class="vh"><li>a<li>b</span>', "<ul><li><p>a<li>b</ul>", "<div><p>a<p>b</div>",
                 "<dl><dd>a<dd>b</dl>", "<table><tr><td>a<td>b</table>"]
    try:
        gate = loader()
        problems = [f"{name} of tools/{GATE.name} holds {sorted(held)}, not {sorted(stated)}." for name, held, stated in (
            ("P_PARENTS", gate.P_PARENTS, p_parents), ("SVG_SHAPES", gate.SVG_SHAPES, svg_shapes),
            *[(f"IMPLIED_ENDS[{child!r}]", gate.IMPLIED_ENDS.get(child, ()), implied[child]) for child in implied],
            *[(f"TABLE_PARTS[{part!r}]", gate.TABLE_PARTS.get(part, ()), table_parts[part]) for part in table_parts],
            ("IMPLIED_ENDS", gate.IMPLIED_ENDS, implied), ("TABLE_PARTS", gate.TABLE_PARTS, table_parts),
        ) if sorted(held) != sorted(stated)]
        problems += [f"parse() reads {markup!r} as misnested: {gate.parse(markup).misnested}." for markup in omitted
                     if gate.parse(markup).misnested]
        problems += [f"parse() reads {markup!r} with no misnested end tag." for markup in misnested
                     if not gate.parse(markup).misnested]
    except (Exception, SystemExit) as error:
        return [f"the end tags of tools/{GATE.name} could not be checked: {error!r}"]
    return problems


def loaded_segment_problems(loader=load_gate) -> list[str]:
    """The gate's LOADED_SEGMENTS holds exactly the first path segments of the files the committed page loads: each
    src, each href of a link other than the canonical link, and each url() of STYLESHEETS, read from the address of
    its stylesheet, so that the redirect and header refusal of check 7 covers every 1 of them. Each load is 1 of the
    files that tools/check-baseline-pin.py pins or 1 of the gate's ICON_FILES, and ICON_FILES holds exactly the loads
    under images."""
    try:
        gate = loader()
        loads: set[str] = set()
        for relative in (PAGE,):
            for element in gate.parse((REPO_ROOT / relative).read_text(encoding="utf-8")).elements:
                values = element["values"]
                if "src" in values:
                    loads.add(values["src"])
                if element["tag"] == "link" and values.get("rel") != "canonical":
                    loads.add(values.get("href", ""))
        for relative in STYLESHEETS:
            address = "/" + relative.removeprefix("site/")
            for match in CSS_URL.finditer((REPO_ROOT / relative).read_text(encoding="utf-8")):
                loads.add(urllib.parse.urljoin(address, match.group(1)))
        found = {gate.path_segment(load).lower() for load in loads}
        recorded = set(gate.LOADED_SEGMENTS)
        unpinned = sorted(load for load in loads if gate.load_path(load) not in gate.pinned_files()
                          and gate.load_path(load) not in gate.ICON_FILES)
        icons = sorted(gate.load_path(load) or load for load in loads if gate.path_segment(load).lower() == "images")
    except (Exception, SystemExit) as error:
        return [f"LOADED_SEGMENTS of tools/{GATE.name} could not be checked: {error!r}"]
    if any(not load.startswith("/") for load in loads):
        return [f"the committed page loads {sorted(load for load in loads if not load.startswith('/'))}, which is "
                "not a path from the site's root, so LOADED_SEGMENTS cannot cover it."]
    if unpinned:
        return [f"the committed page or stylesheets load {unpinned}, which the gate's load_path() does not read as 1 "
                "of the files tools/check-baseline-pin.py pins or as 1 of its ICON_FILES."]
    if icons != sorted(gate.ICON_FILES) or len(set(gate.ICON_FILES)) != len(gate.ICON_FILES):
        return [f"ICON_FILES of tools/{GATE.name} holds {sorted(gate.ICON_FILES)}; the committed page loads {icons} "
                "from images/."]
    if recorded != found:
        return [f"LOADED_SEGMENTS of tools/{GATE.name} holds {sorted(recorded)}; the committed page loads files under "
                f"{sorted(found)}."]
    return []


def glob_pattern(pattern: str) -> re.Pattern:
    """A path filter of a workflow as GitHub reads it, as far as this test needs: ** matches any characters, / among
    them, and * any characters but /."""
    parts = re.split(r"(\*\*|\*)", pattern)
    return re.compile("".join({"**": ".*", "*": "[^/]*"}.get(part, re.escape(part)) for part in parts))


def site_read_paths() -> list[str]:
    """The paths under site/ that the workflow must cover: every committed file under site/, the path of each source
    of the committed site/_redirects, which occupied() of check 7 lists in any letter case, a new page at the top of
    site/ and at any depth, a new file under site/assets/ and a new entry at the top of site/."""
    site = REPO_ROOT / "site"
    paths = [str(path.relative_to(REPO_ROOT)) for path in sorted(site.rglob("*")) if path.is_file()]
    for line in (REPO_ROOT / REDIRECTS).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].startswith("/") and not fields[0].startswith("#"):
            paths.append("site" + fields[0])
    return paths + ["site/new.html", "site/a/b/new.html", "site/assets/a/new.svg", "site/Assets"]


def builder_read_paths() -> list[str]:
    """BUILDER, each file of BUILDER_READS and each committed file under a folder of BUILDER_READS, with a new file
    at the top of each folder and at any depth under it."""
    paths = [BUILDER]
    for relative in BUILDER_READS:
        if (REPO_ROOT / relative).is_dir():
            paths += [str(path.relative_to(REPO_ROOT)) for path in sorted((REPO_ROOT / relative).rglob("*")) if path.is_file()]
            paths += [f"{relative}/new.html", f"{relative}/a/b/new.html"]
        else:
            paths.append(relative)
    return paths


def workflow_path_problems(text: str | None = None) -> list[str]:
    """Each of the 2 path lists of WORKFLOW (pull_request and push) covers every file the gate, this test and the
    workflow read, and every path of the gate's SERVER_ENTRIES, as a file and at any depth under a directory, so that a
    change to any of them runs the workflow, and holds no negative pattern (1 that starts with !). GitHub reads the
    patterns in order, and a negative 1 excludes the paths it matches until a later pattern includes them again; this
    reads each positive pattern as a match on its own, so it fails closed on every negative pattern of a path list,
    whatever it matches. A path list is the lines after a line that is only paths:, up to the first line, blank
    lines and comment lines aside, that is not indented deeper than it. Of those lines, this reads only an item
    written as - "PATTERN" or - 'PATTERN', with no backslash and no quote of that kind in the pattern and nothing after
    its closing quote but spaces and a comment that spaces set off, and refuses every other line, so an item it cannot
    read (unquoted, escaped, or with a doubled single quote), a negative pattern among them, fails instead of going
    unread. It reads no other form of a list: a paths: line with anything else on it (a flow sequence, an anchor, an
    alias or a comment), and items not indented deeper than paths:, hold no list here, and a workflow with fewer
    than 2 path lists fails."""
    try:
        if text is None:
            text = (REPO_ROOT / WORKFLOW).read_text(encoding="utf-8")
        gate = load_gate()
        entries = [path for name in gate.SERVER_ENTRIES for path in (name, f"{name}/index.js", f"{name}/a/b/index.js")]
    except (Exception, SystemExit) as error:
        return [f"{WORKFLOW} could not be checked: {error!r}"]
    lists: list[list[str]] = []
    unread: list[str] = []
    indent = None
    for line in text.splitlines():
        depth = len(line) - len(line.lstrip(" "))
        if line.strip() == "paths:":
            lists.append([])
            indent = depth
        elif indent is None or not line.strip() or line.strip().startswith("#"):
            continue
        elif depth > indent:
            item = re.fullmatch(r""" *- (?:"([^"\\]+)"|'([^'\\]+)')(?: +#.*| *)""", line)
            if item:
                lists[-1].append(item.group(1) or item.group(2))
            else:
                unread.append(line.strip())
        else:
            indent = None
    problems = [f"a path list of {WORKFLOW} holds {line!r}, which this test does not read: it reads only an item "
                """written - "PATTERN" or - 'PATTERN', with no backslash or quote of that kind in it and nothing after the """
                "closing quote but spaces and a comment." for line in unread]
    lists = [held for held in lists if held]
    if len(lists) != 2:
        return problems + [f"{WORKFLOW} has {len(lists)} path lists with entries, not 2 (pull_request and push)."]
    read = [f"tools/{GATE.name}", f"tools/{Path(__file__).name}", *FILES, *STYLESHEETS, PIN_FILE, *WORKFLOW_ALSO,
            *site_read_paths(), *builder_read_paths()]
    for number, held in enumerate(lists, 1):
        problems += [f"path list {number} of {WORKFLOW} holds the negative pattern {pattern}; this test does not read "
                     "the order of the patterns, so it refuses every negative 1." for pattern in held if pattern[:1] == "!"]
        patterns = [glob_pattern(pattern) for pattern in held if pattern[:1] != "!"]
        problems += [f"path list {number} of {WORKFLOW} does not cover {path}."
                     for path in [*read, *entries] if not any(pattern.fullmatch(path) for pattern in patterns)]
    return problems


def workflow_case_problems() -> list[str]:
    """workflow_path_problems() refuses the committed workflow with site/_redirects and site/** removed from 1 path
    list, or from both, and with site/** alone removed from 1 path list, or from both (site/** covers site/_redirects,
    so site/_redirects removed alone leaves each list covering what it needs, and this check does not try that), with
    functions/** narrowed to functions/*, which covers no nested path, in 1 path list or in both, and with
    !functions/**, which GitHub reads as excluding what functions/** before it includes, after functions/** in 1 path
    list or in both: double-quoted, single-quoted, written with the escape \\x21 for its !, or quoted either way and
    followed by a comment. It refuses, in the first path list or in both, each other form of an item that it does not
    read: an unquoted item, a comment with no space before it, a doubled single quote and a backslash in single quotes;
    and each form of a list that it does not read: a flow sequence, an anchored list, a comment on the paths: line and
    an indentless sequence, the last in both lists and the others in the first. It finds no problem in the committed
    workflow with a blank line and a comment line after functions/** in both path lists, with a further functions/**
    single-quoted, followed by a comment, or both, or with site/** itself written so in both, which GitHub reads as
    it reads the committed 1; and that last shows that it reads those items, since each list needs site/** (no other
    item covers every file under site/) and so finds problems with site/** removed. site/_redirects written so no
    longer shows it, since site/** covers that path whether or not the item is read, so it is not tried."""
    text = (REPO_ROOT / WORKFLOW).read_text(encoding="utf-8")
    line = '      - "site/_redirects"\n'
    if text.count(line) != 2:
        return [f"{WORKFLOW} holds the text {line!r} {text.count(line)} times, not 2 times."]
    # site/** covers site/_redirects too, so the removal takes both lines out.
    site_tree = '      - "site/**"\n'
    if text.count(site_tree) != 2:
        return [f"{WORKFLOW} holds the text {site_tree!r} {text.count(site_tree)} times, not 2 times."]
    problems: list[str] = []
    for name, edited in (("from the first path list", text.replace(line, "", 1).replace(site_tree, "", 1)),
                         ("from both", text.replace(line, "").replace(site_tree, ""))):
        if not workflow_path_problems(edited):
            problems.append(f"site/_redirects and site/** removed {name}: workflow_path_problems() found no problem.")
    for name, edited in (("from the first path list", text.replace(site_tree, "", 1)),
                         ("from both", text.replace(site_tree, ""))):
        if not workflow_path_problems(edited):
            problems.append(f"site/** removed {name}: workflow_path_problems() found no problem.")
    tree = '      - "functions/**"\n'
    if text.count(tree) != 2:
        return problems + [f"{WORKFLOW} holds the text {tree!r} {text.count(tree)} times, not 2 times."]
    narrow = '      - "functions/*"\n'
    for name, edited in (("in the first path list", text.replace(tree, narrow, 1)), ("in both", text.replace(tree, narrow))):
        if not workflow_path_problems(edited):
            problems.append(f"functions/** narrowed to functions/* {name}: workflow_path_problems() found no problem.")
    for item in ('"!functions/**"', "'!functions/**'", '"\\x21functions/**"', '"!functions/**" # excluded',
                 "'!functions/**' # excluded", "functions/**", '"functions/**"#x', "'functions''**'",
                 "'\\x21functions/**'"):
        excluded = tree + f"      - {item}\n"
        for name, edited in (("in the first path list", text.replace(tree, excluded, 1)),
                             ("in both", text.replace(tree, excluded))):
            if not workflow_path_problems(edited):
                problems.append(f"- {item} after functions/** {name}: workflow_path_problems() found no problem.")
    block = re.compile(r'( *)paths:\n(?: +- .*\n)+')
    for name, edited in (("a flow sequence", block.sub(r'\1paths: ["functions/**"]\n', text, count=1)),
                         ("an anchored list", text.replace("paths:\n", "paths: &list\n", 1)),
                         ("a comment on the paths: line", text.replace("paths:\n", "paths: # note\n", 1)),
                         ("an indentless sequence", re.sub(r'\n {6}- ', r'\n    - ', text))):
        if not workflow_path_problems(edited):
            problems.append(f"{name} in a path list: workflow_path_problems() found no problem.")
    spaced = workflow_path_problems(text.replace(tree, tree + "\n      # Pages Functions\n"))
    if spaced:
        problems.append(f"a blank line and a comment line after functions/** in both: workflow_path_problems() found "
                        f"{spaced}, though GitHub reads the lists as committed.")
    for item in ("'functions/**'", '"functions/**" # again', "'functions/**' # again"):
        found = workflow_path_problems(text.replace(tree, tree + f"      - {item}\n"))
        if found:
            problems.append(f"- {item} after functions/** in both: workflow_path_problems() found {found}, though GitHub "
                            "reads it as the same pattern.")
    for item in ("'site/**'", '"site/**" # every file', "'site/**' # every file"):
        found = workflow_path_problems(text.replace(site_tree, f"      - {item}\n"))
        if found:
            problems.append(f"site/** written {item} in both: workflow_path_problems() found {found}, though GitHub "
                            "reads it as the committed item.")
    return problems


def version_problems() -> list[str]:
    """The gate runs only on 3.14, and under each version of FAKED_VERSIONS exits 3 before it prints a result line."""
    problems: list[str] = []
    try:
        gate = load_gate()
        if gate.SUPPORTED_PYTHONS != ((3, 14),):
            problems.append(f"SUPPORTED_PYTHONS of tools/{GATE.name} is {gate.SUPPORTED_PYTHONS!r}, not ((3, 14),).")
    except (Exception, SystemExit) as error:
        problems.append(f"SUPPORTED_PYTHONS could not be read from tools/{GATE.name}: {error!r}")
    else:
        try:
            spec = importlib.util.spec_from_file_location("check_inline_code", REPO_ROOT / INLINE_GATE)
            inline = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(inline)
            missing = [version for version in gate.SUPPORTED_PYTHONS if version not in inline.SUPPORTED_PYTHONS]
            if missing:
                problems.append(f"SUPPORTED_PYTHONS of tools/{GATE.name} lists {missing!r}, which {INLINE_GATE} "
                                "does not support.")
        except (Exception, SystemExit) as error:
            problems.append(f"SUPPORTED_PYTHONS could not be read from {INLINE_GATE}: {error!r}")
    for version in FAKED_VERSIONS:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            probe = VERSION_PROBE.format(*version)
            result = subprocess.run([sys.executable, "-I", "-c", probe, str(root / "tools" / GATE.name)],
                                    capture_output=True, text=True)
            refusal = OWN_REFUSAL.format(*version[:2])
            if result.returncode != 3 or result.stdout or result.stderr.splitlines() != [refusal]:
                problems.append(f"under Python {version[0]}.{version[1]}: exit {result.returncode}, expected 3 with no "
                                f"result line and only the gate's own refusal {refusal!r}: "
                                f"{(result.stdout + result.stderr).strip()[:300]}")
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        text, count = INLINE_LIST.subn(INLINE_UNSUPPORTED, (root / INLINE_GATE).read_text(encoding="utf-8"), count=1)
        if not count:
            problems.append(f"{INLINE_GATE} has no SUPPORTED_PYTHONS line to change.")
            return problems
        (root / INLINE_GATE).write_text(text, encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", str(root / "tools" / GATE.name)], capture_output=True, text=True)
        lines = result.stderr.splitlines()
        if (result.returncode != 3 or result.stdout or len(lines) != 1
                or not lines[0].startswith(f"check-install-page: {INLINE_GATE} ")):
            problems.append(f"with {INLINE_GATE} refusing this version: exit {result.returncode}, expected 3 with no "
                            f"result line and 1 line from check-install-page naming {INLINE_GATE}: "
                            f"{(result.stdout + result.stderr).strip()[:300]}")
    return problems


def statement_problems() -> list[str]:
    """The gate's docstring names the scripts that ALLOWED_SCRIPTS holds."""
    try:
        module = load_gate()
    except (Exception, SystemExit) as error:
        return [f"ALLOWED_SCRIPTS could not be read from tools/{GATE.name}: {error!r}"]
    listed = re.search(r"``ALLOWED_SCRIPTS``: (.*?)\)", module.__doc__, re.S)
    names = tuple(re.findall(r"``([a-z]+\.js)``", listed.group(1))) if listed else ()
    if names != module.ALLOWED_SCRIPTS:
        return [f"the docstring lists ALLOWED_SCRIPTS as {names}; the code holds {module.ALLOWED_SCRIPTS}"]
    return []


def version_literal_problems() -> list[str]:
    """Each ?v= token in this file's own source that starts with a digit and that KEPT_TOKENS does not name: a case
    writes the current baseline version as BASELINE, read from the pin."""
    text = Path(__file__).read_text(encoding="utf-8")
    return [f"line {text.count(chr(10), 0, match.start()) + 1} carries {match.group(0)!r}; write BASELINE, or name "
            "the token in KEPT_TOKENS with the reason it is kept"
            for match in VERSION_LITERAL.finditer(text) if match.group(0) not in KEPT_TOKENS]


def unscoped_statements(node: ast.AST):
    """Each statement under node that no def or class under node holds."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.stmt):
            yield child
        if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield from unscoped_statements(child)


def version_binding_problems() -> list[str]:
    """The problems with the names of VERSION_NAMES in this file's own source, read from its syntax tree.

    The pinned assignment of a name is a statement that no def or class holds, whose only target is the name and
    whose value is a call of the name pinned_baseline with no arguments: NAME = pinned_baseline(). Each name must
    have exactly 1; a name with none is reported, and when a name has more than 1, each of them is reported by its
    line. Apart from each pinned assignment, each of these forms that binds, annotates, deletes or declares the name
    is reported by its own line, wherever it is in this file: a Name node in a store or delete context (a target of
    a plain, augmented, annotated, starred or := assignment, an annotation with no value, a for, comprehension or
    with target, a type alias, or a del), an import alias, a def, an async def, a class, an except name, a
    parameter, a type parameter, a match capture, or a global or nonlocal statement. Each star import is reported
    by its line.

    Nothing else is reported. The check reads the syntax tree and does not run the file, so a binding of the name that
    none of these forms makes passes with no report, such as globals()["NAME"] = value,
    setattr(sys.modules[__name__], "NAME", value), exec("NAME = value") or sys.modules[__name__].NAME = value. It
    also reads only the name of the function that the pinned assignment calls, not what that name holds when the
    assignment runs or what the function's body does, so each of these passes with no report and makes the name
    hold what it returns: a second def pinned_baseline() placed before the pinned assignment, a rebinding such as
    pinned_baseline = lambda: "x" placed there, and a body of pinned_baseline() that returns a literal."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    pinned: dict[str, list[ast.Name]] = {name: [] for name in VERSION_NAMES}
    for statement in unscoped_statements(tree):
        if (isinstance(statement, ast.Assign) and len(statement.targets) == 1
                and isinstance(statement.targets[0], ast.Name) and statement.targets[0].id in pinned
                and isinstance(statement.value, ast.Call) and isinstance(statement.value.func, ast.Name)
                and statement.value.func.id == "pinned_baseline"
                and not statement.value.args and not statement.value.keywords):
            pinned[statement.targets[0].id].append(statement.targets[0])
    exempt = {id(target) for targets in pinned.values() for target in targets}
    problems = [f"{name} has no pinned assignment {name} = pinned_baseline() outside every def and class"
                for name, targets in pinned.items() if not targets]
    problems += [f"line {target.lineno} is 1 of {len(targets)} pinned assignments {name} = pinned_baseline(); "
                 "keep exactly 1" for name, targets in pinned.items() if len(targets) > 1 for target in targets]
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names = [node.id]
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.ExceptHandler,
                               ast.MatchAs, ast.MatchStar, ast.TypeVar, ast.ParamSpec, ast.TypeVarTuple)):
            names = [node.name]
        elif isinstance(node, ast.MatchMapping):
            names = [node.rest]
        elif isinstance(node, ast.alias) and node.name == "*":
            found.append((node.lineno, f"line {node.lineno} imports *; import each name it needs by name"))
            continue
        elif isinstance(node, ast.alias):
            names = [node.asname or node.name.partition(".")[0]]
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            names = node.names
        elif isinstance(node, ast.arg):
            names = [node.arg]
        else:
            continue
        if id(node) not in exempt:
            found += [(node.lineno, f"line {node.lineno} binds, annotates, deletes or declares {name}, which only its "
                       f"pinned assignment {name} = pinned_baseline() may bind; remove it or use another name")
                      for name in names if name in pinned]
    return problems + [problem for _, problem in sorted(found)]


def load_faults(defined: str, renamed: str, attribute: str) -> list[tuple[str, object, str]]:
    """6 of the ways a sibling tool can fail to load, each a fault on 1 file with the words of the refusal it gives: the
    file missing, its mode 000, its mode 000 beside a valid cached file, a syntax error, the definition of attribute
    renamed, and a syntax error beside a cached file of the unbroken source that the normal loader runs without
    comparing it with the source (an unchecked hash-based file). The tool must always read the source, so that no cached
    file stands in for it. Root reads a file whatever its mode, so under root the 2 mode-000 cases are not run, and
    main() names them as skipped."""
    def missing(path: Path) -> None:
        path.unlink()

    def locked(path: Path) -> None:
        os.chmod(path, 0)

    def cached_locked(path: Path) -> None:
        py_compile.compile(str(path), cfile=importlib.util.cache_from_source(str(path)), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        os.chmod(path, 0)

    def broken(path: Path) -> None:
        path.write_bytes(path.read_bytes() + b"\ndef (\n")

    def rename(path: Path) -> None:
        text = path.read_text(encoding="utf-8")
        if defined not in text:
            raise AssertionError(f"{defined!r} is not in {path.name}")
        path.write_text(text.replace(defined, renamed, 1), encoding="utf-8")

    def stale(path: Path) -> None:
        py_compile.compile(str(path), cfile=importlib.util.cache_from_source(str(path)), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        broken(path)

    return [("missing", missing, "could not be read"), ("with mode 000", locked, "could not be read"),
            ("with mode 000 beside a valid cached file", cached_locked, "could not be read"),
            ("with a syntax error", broken, "could not be loaded"),
            (f"with {attribute} renamed", rename, f"defines no {attribute}"),
            ("with a syntax error beside a stale cached file", stale, "could not be loaded")]


LOAD_CASES = [(f"tools/check-inline-code.py {name}", lambda root, fault=fault: fault(root / INLINE_GATE),
               (3, f"check-install-page: {INLINE_GATE} {words}"))
              for name, fault, words in load_faults("def inline_code_problems(",
                                                    "def inline_code_problems_unused(", "inline_code_problems")]
# The lines that start LOCK_PROBE and SORTED_PROBE, the checked load of the copy of the gate in a separate process:
# they read the bytes of the copy once, stop with exit 1 unless their sha256 is GATE_SHA256, naming the file and both
# digests, or, where the bytes cannot be read, the file, the error and the digest that GATE_SHA256 records, and then
# compile and run exactly those bytes as a new module, as load_gate() does, never through the import system.
CHECKED_LOAD = f"""\
import hashlib, sys, types
from pathlib import Path
try:
    source = Path(sys.argv[1]).read_bytes()
except OSError as error:
    sys.exit(f'probe: {{sys.argv[1]}} could not be read, so its sha256 could not be compared with {GATE_SHA256}, the '
             f'digest that GATE_SHA256 records: {{error}}')
found = hashlib.sha256(source).hexdigest()
if found != {GATE_SHA256!r}:
    sys.exit(f'probe: {{sys.argv[1]}} has the sha256 {{found}}, not {GATE_SHA256}, the digest that GATE_SHA256 records')
gate = types.ModuleType('check_install_page')
gate.__file__ = sys.argv[1]
exec(compile(source, sys.argv[1], 'exec', dont_inherit=True), gate.__dict__)
"""
# The folder that the case of LOCKED_CASES sets to mode 000, and the probe that runs the gate for it. The probe loads
# the copy of the gate by CHECKED_LOAD, wraps its occupied() to record each folder that it could not list, sets the
# folder's mode to 000 and runs the gate's main(). It exits 4 unless occupied() recorded the refusal that names that
# folder, and otherwise exits with main()'s code.
LOCKED_FOLDER = "site/assets/old"
LOCK_PROBE = CHECKED_LOAD + """\
import os
refusals = []
listed = gate.occupied
def occupied(source):
    entry, unlisted = listed(source)
    if unlisted is not None:
        refusals.append(unlisted)
    return entry, unlisted
gate.occupied = occupied
folder = Path(sys.argv[2]).resolve().relative_to(gate.REPO_ROOT)
os.chmod(sys.argv[2], 0)
code = gate.main()
if not any(refusal.startswith(f'the folder {folder} could not be listed: ') for refusal in refusals):
    print(f'lock probe: occupied() gave no refusal for the folder {folder}', file=sys.stderr)
    sys.exit(4)
sys.exit(code)
"""
LOCKED_CASES = [
    ("a dropped logo that cannot be evaluated, its folder set to mode 000",
        both(append(REDIRECTS, "/assets/old/aiqt-card.svg /assets/baseline/logos/aiqt.svg 301\n"),
             lambda root: (root / LOCKED_FOLDER).mkdir()),
        (1, "site/_redirects line 53 has the source /assets/old/aiqt-card.svg, " + UNEVALUATED
            + f"the folder {LOCKED_FOLDER} could not be listed")),
]
# The probe that runs the gate for each case of CASE_FOLDER_CASES. It loads the copy of the gate by CHECKED_LOAD, wraps
# its list_folder() to give the entries of each folder sorted by name, so that site/assets/QZM is listed before
# site/assets/qzm wherever the copy holds both, and exits with main()'s code.
SORTED_PROBE = CHECKED_LOAD + """\
listed = gate.list_folder
gate.list_folder = lambda folder: sorted(listed(folder), key=lambda entry: entry.name)
sys.exit(gate.main())
"""
# 2 folders whose names differ only in letter case match the segment qzm of a source, and occupied() must enter each:
# the file that occupies the source lies in the folder listed last, then in the folder listed first. A file system that
# treats 2 such names as 1 cannot hold both folders, so main() runs these cases only where folds_letter_case() finds
# that the file system of the case's own scratch folder holds both names; elsewhere it names each as skipped (FOLDED).
CASE_FOLDER_CASES = [
    ("a redirect of a file in the last listed of 2 folders whose names differ only in letter case",
        both(create("site/assets/QZM/keep.txt", "x\n"), create("site/assets/qzm/old.svg", "<svg></svg>\n"),
             target("/assets/baseline/logos/aiqt.svg 301", "/assets/qzm/old.svg")),
        (1, "at or above which site/assets/qzm/old.svg exists, " + OCCUPIED)),
    ("a redirect of a file in the first listed of 2 folders whose names differ only in letter case",
        both(create("site/assets/QZM/old.svg", "<svg></svg>\n"), create("site/assets/qzm/keep.txt", "x\n"),
             target("/assets/baseline/logos/aiqt.svg 301", "/assets/qzm/old.svg")),
        (1, "at or above which site/assets/QZM/old.svg exists, " + OCCUPIED)),
]
CASES += CASE_FOLDER_CASES
# Each case that main() runs through a probe in place of the gate alone: the probe, then the paths under the copy that
# the probe is given after the copy of the gate.
PROBED = {LOCKED_CASES[0][0]: (LOCK_PROBE, (LOCKED_FOLDER,)),
          **{case[0]: (SORTED_PROBE, ()) for case in CASE_FOLDER_CASES}}
# Root reads a file and lists a folder whatever its mode, so under root a mode-000 case cannot fail to read or list: it
# is left out of CASES, and main() names it as skipped.
SKIPPED = [case[0] for case in LOAD_CASES + LOCKED_CASES if "mode 000" in case[0] and os.geteuid() == 0]
CASES += [case for case in LOAD_CASES + LOCKED_CASES if case[0] not in SKIPPED]
ROOT_READS = "root reads a file and lists a folder whatever its mode"
FOLDED = ("the file system of its scratch folder treats 2 names that differ only in letter case as 1, so the copy "
          "cannot hold the 2 folders that the case needs")


def folds_letter_case(folder: Path) -> bool:
    """Whether the file system that holds folder treats 2 names that differ only in letter case as 1, probed in folder
    and not read from the platform's name: it makes the folder qzcase there, then QZCASE, which such a file
    system refuses as already there. Any other OSError passes through."""
    lower, upper = folder / "qzcase", folder / "QZCASE"
    lower.mkdir()
    try:
        upper.mkdir()
    except FileExistsError:
        lower.rmdir()
        return True
    upper.rmdir()
    lower.rmdir()
    return False


TWINNED = frozenset(case[0] for case in CASE_FOLDER_CASES)


def letter_case_skip(name: str, scratch: Path, probe=folds_letter_case) -> str | None:
    """Why main() does not run the case name in its scratch folder, or None if it runs it: FOLDED when the case is of
    CASE_FOLDER_CASES and probe(scratch) finds that the file system there treats 2 names that differ only in letter
    case as 1. No other case is probed, and any OSError of the probe passes through."""
    if name in TWINNED and probe(scratch):
        return FOLDED
    return None


def raise_error(error: OSError) -> None:
    """The onerror of case_twins()'s os.walk(): a folder that cannot be listed raises its OSError."""
    raise error


def case_twins(root: Path, walk=os.walk) -> list[str]:
    """Pairs of entries of 1 folder under root whose names differ only in letter case, read with str.casefold(), 2
    folders, 2 files or a folder and a file, as their 2 paths from root; os.walk() enters no link. A folder that cannot
    be listed raises its OSError, so that no twins below it go unread."""
    twins: list[str] = []
    for folder, folders, files in walk(root, onerror=raise_error):
        first: dict[str, str] = {}
        for name in sorted(folders + files):
            kept = first.setdefault(name.casefold(), name)
            if kept != name:
                twins.append(f"{Path(folder, kept).relative_to(root)} and {Path(folder, name).relative_to(root)}")
    return twins


def twin_problems(name: str, twins: list[str]) -> list[str]:
    """Why the case name, whose copy holds twins (case_twins()), does not hold to CASE_FOLDER_CASES: a case outside it
    whose copy holds twins, or a case of it whose copy holds none."""
    if twins and name not in TWINNED:
        return [f"{name}: its copy holds {'; '.join(twins)}, whose names differ only in letter case, but it is not of "
                "CASE_FOLDER_CASES, which main() skips where the file system treats such names as 1"]
    if name in TWINNED and not twins:
        return [f"{name}: its copy holds no 2 names that differ only in letter case"]
    return []


class StandInFolder:
    """A stand-in for a folder for folds_letter_case() and folds_on_second_look(): it holds the names made in it, treats
    2 names that differ only in letter case as 1 when folding is true, both in making a name and in finding it as a
    folder, and refuses to make a name of refused with a PermissionError."""

    def __init__(self, folding: bool, refused: tuple[str, ...] = ()):
        self.folding = folding
        self.refused = refused
        self.names: set[str] = set()

    def key(self, name: str) -> str:
        return name.casefold() if self.folding else name

    def __truediv__(self, name: str):
        folder = self

        class Entry:
            def mkdir(self) -> None:
                if name in folder.refused:
                    raise PermissionError(13, "Permission denied", name)
                if folder.key(name) in {folder.key(held) for held in folder.names}:
                    raise FileExistsError(name)
                folder.names.add(name)

            def rmdir(self) -> None:
                folder.names.remove(name)

            def is_dir(self) -> bool:
                return folder.key(name) in {folder.key(held) for held in folder.names}
        return Entry()


def stand_in_walk(*listings):
    """A stand-in for os.walk() that yields each of listings, a (folder, folders, files) triple, and then, if it is
    given an onerror, calls it with an OSError for a folder that it cannot list, as os.walk() does."""
    def walk(root, onerror=None):
        for folder, folders, files in listings:
            yield str(root / folder), list(folders), list(files)
        if onerror is not None:
            onerror(PermissionError(13, "Permission denied", str(root / "locked")))
    return walk


def letter_case_problems() -> list[str]:
    """A problem unless folds_letter_case() gives True for a stand-in folder that treats 2 names that differ only in
    letter case as 1 and False for 1 that does not, leaving each as it was, lets through the PermissionError of a
    stand-in folder that refuses to make QZCASE with it, and on a scratch folder of this file system gives what a 2nd
    look gives: whether a folder made as qzcase is found as QZCASE; unless letter_case_skip()
    gives FOLDED for each case of CASE_FOLDER_CASES with a probe that finds folding, None with a probe that does not,
    lets a probe's OSError through, and gives None for a case outside it without calling the probe; unless
    case_twins() finds 2 folders, 2 files, and a folder and a file whose names differ only in letter case, finds none
    in names that differ otherwise, and raises the OSError of a folder that it cannot list; and unless twin_problems()
    rejects twins outside CASE_FOLDER_CASES and a case of it without twins, and passes the others."""
    problems: list[str] = []
    for folding in (True, False):
        folder = StandInFolder(folding)
        try:
            found = folds_letter_case(folder)
        except OSError as error:
            found = repr(error)
        if found is not folding or folder.names:
            problems.append(f"folds_letter_case() gives {found!r} for a stand-in folder whose folding is {folding} and "
                            f"leaves it holding {sorted(folder.names)}")
    try:
        found = folds_letter_case(StandInFolder(False, ("QZCASE",)))
        problems.append(f"folds_letter_case() gives {found!r} for a stand-in folder that refuses to make QZCASE with a "
                        "PermissionError, not that error")
    except PermissionError:
        pass
    with tempfile.TemporaryDirectory() as scratch:
        try:
            found = folds_letter_case(Path(scratch))
            left = sorted(os.listdir(scratch))
            (Path(scratch) / "qzcase").mkdir()
            seen = (Path(scratch) / "QZCASE").is_dir()
        except OSError as error:
            problems.append(f"folds_letter_case() could not be checked on a scratch folder: {error}")
        else:
            if found != seen or left:
                problems.append(f"folds_letter_case() gives {found} for a scratch folder in which a folder made as "
                                f"qzcase is{'' if seen else ' not'} found as QZCASE, and leaves it holding {left}")
    twinned, other = sorted(TWINNED), CASES[0][0]
    asked: list[Path] = []

    def probe(answer):
        def check(scratch: Path) -> bool:
            asked.append(scratch)
            return answer
        return check

    def failing(scratch: Path) -> bool:
        raise PermissionError(13, "Permission denied", str(scratch))

    for name, answer, expected in [(name, answer, FOLDED if answer else None) for name in twinned
                                   for answer in (True, False)] + [(other, True, None)]:
        asked.clear()
        found = letter_case_skip(name, Path("scratch"), probe(answer))
        if found != expected or asked != ([Path("scratch")] if name in TWINNED else []):
            problems.append(f"letter_case_skip() gives {found!r} for {name} with a probe that gives {answer}, not "
                            f"{expected!r}, having probed {asked}")
    try:
        letter_case_skip(twinned[0], Path("scratch"), failing)
        problems.append(f"letter_case_skip() lets no OSError through from a probe that raises it for {twinned[0]}")
    except PermissionError:
        pass
    root = Path("copy")
    for listing, expected in (
            (("site", ["QZM", "qzm"], []), ["site/QZM and site/qzm"]),
            (("site", [], ["QZF.txt", "qzf.txt"]), ["site/QZF.txt and site/qzf.txt"]),
            (("site", ["QZD"], ["qzd"]), ["site/QZD and site/qzd"]),
            (("site", ["qzm", "qzn"], ["qzm.txt", "QZN.svg"]), [])):
        walk = stand_in_walk(listing)
        try:
            found = case_twins(root, lambda root, onerror=None: walk(root))
        except OSError as error:
            found = repr(error)
        if found != expected:
            problems.append(f"case_twins() gives {found!r} for a folder that holds {listing[1:]}, not {expected!r}")
    try:
        found = case_twins(root, stand_in_walk(("site", ["qzm"], [])))
        problems.append(f"case_twins() gives {found!r} where a folder cannot be listed, not its OSError")
    except PermissionError:
        pass
    for name, twins, count in ((other, ["site/QZT and site/qzt"], 1), (other, [], 0),
                               (twinned[0], ["site/assets/QZM and site/assets/qzm"], 0), (twinned[0], [], 1)):
        found = twin_problems(name, twins)
        if len(found) != count or not all(problem.startswith(f"{name}: its copy holds ") for problem in found):
            problems.append(f"twin_problems() gives {found!r} for {name} with the twins {twins}, not {count} problem"
                            f"{'' if count == 1 else 's'}")
    return problems


# The start of each line by which the gate writes a problem (run_gate()).
PROBLEM_LINE = "  - "


def holds_words(output: str, word: str, code: int) -> bool:
    """Whether output, what the gate wrote, holds word as run_gate() reads it: as a part of it, or, where word is a
    Whole, as the whole output but its last line feed with the code 0, and as 1 whole line after PROBLEM_LINE with
    any other code."""
    if not isinstance(word, Whole):
        return word in output
    return output == word + "\n" if code == 0 else PROBLEM_LINE + word in output.splitlines()


def run_gate(name: str, root: Path, expected) -> list[str]:
    """The failure of the case name unless the gate, or the case's probe of PROBED, run on the copy at root as a
    separate process, exits with expected's code and, where expected is (code, words), its output holds those words
    (holds_words()): as a part of it, or, where the words are a Whole, as a whole message.
    Where words is a tuple, the case states its whole set of problems: the output must hold each of its words, and
    each line of the output that starts with PROBLEM_LINE, as the gate writes a problem, must hold 1 of them."""
    command = [sys.executable, "-I", str(root / "tools" / GATE.name)]
    if name in PROBED:
        probe, paths = PROBED[name]
        command[2:2] = ["-c", probe]
        command += [str(root / path) for path in paths]
    result = subprocess.run(command, capture_output=True, text=True)
    code, words = expected if isinstance(expected, tuple) else (expected, "")
    output = result.stdout + result.stderr
    named = words if isinstance(words, tuple) else (words,)
    unnamed = [line for line in output.splitlines() if isinstance(words, tuple) and line.startswith(PROBLEM_LINE)
               and not any(word in line for word in named)]
    if result.returncode != code or not all(holds_words(output, word, code) for word in named) or unnamed:
        return [f"{name}: exit {result.returncode}, expected {code}" + (f" and {words!r}" if words else "")
                + (f", with {len(unnamed)} problem{'' if len(unnamed) == 1 else 's'} that the case does not name"
                   if unnamed else "")
                + f": {(unnamed[0] if unnamed else output).strip()[:300]}"]
    return []


def problem_set_problems() -> list[str]:
    """A problem unless run_gate(), on a stand-in for the gate that writes 2 problems and exits 1, passes a case that
    names 1 of them as (1, words), fails a case that states that 1 as its whole set, (1, (words,)), saying that the
    case does not name 1 problem, passes a case that states both, and fails a case that states both and words that
    the output does not hold; unless it passes a case that gives 1 of the 2 problems as a Whole and fails a case that
    gives a part of that problem as a Whole; and unless, on a stand-in that writes 2 lines and exits 0, it passes a
    case that gives both lines as a Whole and fails a case that gives the first line alone as a Whole."""
    problems: list[str] = []
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root / "tools").mkdir()
        for code, lines, rows in (
                (1, f"Install page problems found:\\n{PROBLEM_LINE}qza\\n{PROBLEM_LINE}qzb", (
                    ((1, "qza"), []),
                    ((1, ("qza",)), ["a stand-in: exit 1, expected 1 and ('qza',), with 1 problem that the case does "
                                     "not name: - qzb"]),
                    ((1, ("qza", "qzb")), []),
                    ((1, ("qza", "qzb", "qzc")), ["a stand-in: exit 1, expected 1 and ('qza', 'qzb', 'qzc'): Install "
                                                  "page problems found:\n  - qza\n  - qzb"]),
                    ((1, Whole("qza")), []),
                    ((1, Whole("qz")), ["a stand-in: exit 1, expected 1 and 'qz': Install page problems found:\n"
                                        "  - qza\n  - qzb"]))),
                (0, "qza\\nqzb", (
                    ((0, Whole("qza\nqzb")), []),
                    ((0, Whole("qza")), ["a stand-in: exit 0, expected 0 and 'qza': qza\nqzb"])))):
            (root / "tools" / GATE.name).write_text(f"import sys\nprint('{lines}')\nsys.exit({code})\n",
                                                    encoding="utf-8")
            for expected, wanted in rows:
                found = run_gate("a stand-in", root, expected)
                if found != wanted:
                    problems.append(f"run_gate() gives {found!r} for a gate that writes {lines!r} with exit {code} "
                                    f"and a case that expects {expected!r}, not {wanted!r}")
    return problems


def run_cases(run, probe=folds_letter_case, make=make_root, twins_of=case_twins, gate=run_gate):
    """main()'s loop: each case of run, a (name, fault, expected) triple, in a scratch folder of its own. Unless
    letter_case_skip(), with probe, gives a reason not to run the case there, it makes the copy there with make,
    applies the fault, fails the case if twins_of() cannot list a folder of the copy and otherwise by twin_problems(),
    and runs the gate with gate. It returns the failures, the name of each case that it ran or stopped with a failure,
    and each case that it did not run, with its reason."""
    failures: list[str] = []
    tried: list[str] = []
    unrun: list[tuple[str, str]] = []
    for name, fault, expected in run:
        with tempfile.TemporaryDirectory() as scratch:
            try:
                reason = letter_case_skip(name, Path(scratch), probe)
            except OSError as error:
                failures.append(f"{name}: folds_letter_case() could not probe its scratch folder: {error}")
                tried.append(name)
                continue
            if reason is not None:
                unrun.append((name, reason))
                continue
            tried.append(name)
            root = make(Path(scratch))
            if fault:
                fault(root)
            try:
                twins = twins_of(root)
            except OSError as error:
                failures.append(f"{name}: case_twins() could not list a folder of its copy: {error}")
                continue
            failures += twin_problems(name, twins)
            failures += gate(name, root, expected)
    return failures, tried, unrun


def case_loop_problems() -> list[str]:
    """A problem unless run_cases(), given stand-ins for the probe, the copy, the reading of twins and the gate, on a
    case outside CASE_FOLDER_CASES and the cases of it, each with a fault that names the case to the stand-in reading
    of twins: runs each case through the gate with a probe that finds no folding; with a probe that finds folding,
    leaves each case of CASE_FOLDER_CASES unrun with FOLDED and runs the other; fails the other, and still runs the
    gate for it, when its copy holds twins; fails it, without running the gate for it, when a folder of its copy cannot
    be listed; and fails each case of CASE_FOLDER_CASES whose copy holds none."""
    twinned, other = sorted(TWINNED), CASES[0][0]
    problems: list[str] = []
    for title, folding, twins_for, failing, expected in (
            ("a probe that finds no folding", False, twinned, [], ([], [other, *twinned], [], [other, *twinned])),
            ("a probe that finds folding", True, twinned, [],
             ([], [other], [(name, FOLDED) for name in twinned], [other])),
            ("twins in the copy of the other case", False, [other, *twinned], [],
             ([f"{other}: its copy holds "], [other, *twinned], [], [other, *twinned])),
            ("a folder of the other case's copy that cannot be listed", False, twinned, [other],
             ([f"{other}: case_twins() could not list a folder of its copy: "], [other, *twinned], [], twinned)),
            ("no twins in any copy", False, [], [],
             ([f"{name}: its copy holds no 2 names" for name in twinned], [other, *twinned], [],
              [other, *twinned]))):
        current: list[str] = []
        gated: list[str] = []

        def named(name):
            return lambda root: current.append(name)

        def twins_of(root: Path) -> list[str]:
            if current[-1] in failing:
                raise PermissionError(13, "Permission denied", str(root / "locked"))
            return ["site/QZT and site/qzt"] if current[-1] in twins_for else []

        def gate(name: str, root: Path, expected) -> list[str]:
            gated.append(name)
            return []

        try:
            failures, tried, unrun = run_cases([(name, named(name), 0) for name in (other, *twinned)],
                                               lambda scratch: folding, lambda scratch: scratch, twins_of, gate)
        except Exception as error:
            problems.append(f"run_cases() raises {error!r} with {title}")
            continue
        starts, *rest = expected
        if (len(failures) != len(starts) or not all(map(str.startswith, failures, starts))
                or [tried, unrun, gated] != rest):
            problems.append(f"run_cases() gives the failures {failures!r}, runs {tried!r}, leaves {unrun!r} unrun and "
                            f"runs the gate for {gated!r} with {title}, not the failures that start with {starts!r}, "
                            f"{rest[0]!r}, {rest[1]!r} and {rest[2]!r}")
    return problems


def folds_on_second_look(new_folder=tempfile.TemporaryDirectory, folder=Path) -> bool:
    """Whether a folder made as qzcase in a new scratch folder, which new_folder() opens and folder() reads, is found as
    QZCASE: a look, apart from folds_letter_case(), at whether the file system there treats 2 names that differ only in
    letter case as 1. Any OSError passes through."""
    with new_folder() as scratch:
        (folder(scratch) / "qzcase").mkdir()
        return (folder(scratch) / "QZCASE").is_dir()


def unrun_problems(unrun: list[tuple[str, str]], look=folds_on_second_look) -> list[str]:
    """main()'s reading of each case that run_cases() left unrun, with its reason: a failure unless the case is of
    CASE_FOLDER_CASES, its reason is FOLDED and look(), a 2nd look at a new scratch folder, gives True; an OSError of
    the look fails it too."""
    failures: list[str] = []
    for name, reason in unrun:
        if name not in TWINNED or reason != FOLDED:
            failures.append(f"{name}: main() did not run it, with the reason {reason!r}, but only a case of "
                            "CASE_FOLDER_CASES may go unrun in its loop, with the reason FOLDED")
            continue
        try:
            folds = look()
        except OSError as error:
            folds = f"not known: {error}"
        if folds is not True:
            failures.append(f"{name}: main() did not run it, with the reason FOLDED, but whether a folder made as "
                            f"qzcase in a new scratch folder is found as QZCASE is {folds}")
    return failures


def case_run_problems(run, wanted: list[str], loop=run_cases, look=folds_on_second_look):
    """main()'s run of the cases of run through loop(), run_cases() by default: the failures that loop() gives, a
    failure for each name of wanted, read apart from run, or of what loop() ran or left unrun, that it did not run or
    leave unrun with a reason exactly as often as wanted holds it, and the failures of unrun_problems(), with look, on
    what it left unrun; then the names of the cases it ran and the cases it left unrun, with their reasons."""
    looped, tried, unrun = loop(run)
    failures = list(looped)
    held, counted = collections.Counter(tried + [name for name, _ in unrun]), collections.Counter(wanted)
    failures += [f"{name}: main() ran it or left it unrun with a reason {held[name]} times, not {counted[name]}"
                 for name in counted | held if held[name] != counted[name]]
    failures += unrun_problems(unrun, look)
    return failures, tried, unrun


class StandInScratch:
    """A stand-in for tempfile.TemporaryDirectory for folds_on_second_look(): each use opens a new StandInFolder whose
    folding is folding and that refuses to make a name of refused, and keeps it in opened."""

    def __init__(self, folding: bool, refused: tuple[str, ...] = ()):
        self.folding = folding
        self.refused = refused
        self.opened: list[StandInFolder] = []

    def __call__(self):
        return self

    def __enter__(self) -> StandInFolder:
        self.opened.append(StandInFolder(self.folding, self.refused))
        return self.opened[-1]

    def __exit__(self, *details) -> None:
        return None


def second_look_problems() -> list[str]:
    """A problem unless folds_on_second_look() gives True in a new stand-in folder that treats 2 names that differ only
    in letter case as 1 and False in 1 that does not, having opened exactly 1 such folder and made qzcase in it alone,
    lets through the PermissionError of a stand-in folder that refuses to make qzcase, and on this file system gives
    what folds_letter_case() gives on a scratch folder; and unless unrun_problems() passes a case of CASE_FOLDER_CASES
    left unrun with FOLDED only when its look gives True, fails it when the look gives False or raises an OSError,
    fails a case outside it or another reason without a look, and gives nothing, with no look, when no case is left
    unrun."""
    problems: list[str] = []
    for folding in (True, False):
        scratch = StandInScratch(folding)
        try:
            found = folds_on_second_look(scratch, lambda folder: folder)
        except OSError as error:
            found = repr(error)
        made = [sorted(folder.names) for folder in scratch.opened]
        if found is not folding or made != [["qzcase"]]:
            problems.append(f"folds_on_second_look() gives {found!r} in a stand-in folder whose folding is {folding}, "
                            f"having made {made} in the folders it opened, not {folding} and [['qzcase']]")
    try:
        found = folds_on_second_look(StandInScratch(False, ("qzcase",)), lambda folder: folder)
        problems.append(f"folds_on_second_look() gives {found!r} in a stand-in folder that refuses to make qzcase "
                        "with a PermissionError, not that error")
    except PermissionError:
        pass
    with tempfile.TemporaryDirectory() as scratch:
        try:
            first = folds_letter_case(Path(scratch))
            second = folds_on_second_look()
        except OSError as error:
            problems.append(f"folds_on_second_look() could not be checked on this file system: {error}")
        else:
            if second is not first:
                problems.append(f"folds_on_second_look() gives {second!r} on this file system, where "
                                f"folds_letter_case() gives {first!r}")
    twinned, other = sorted(TWINNED), CASES[0][0]
    looks: list[bool | OSError] = []

    def look(answer):
        def second() -> bool:
            looks.append(answer)
            if isinstance(answer, OSError):
                raise answer
            return answer
        return second

    denied = PermissionError(13, "Permission denied", "scratch")
    for unrun, answer, starts, count in (
            ([(twinned[0], FOLDED)], True, [], 1),
            ([(twinned[0], FOLDED)], False, [f"{twinned[0]}: main() did not run it, with the reason FOLDED, but"], 1),
            ([(twinned[0], FOLDED)], denied, [f"{twinned[0]}: main() did not run it, with the reason FOLDED, but"], 1),
            ([(other, FOLDED)], True, [f"{other}: main() did not run it, with the reason {FOLDED!r}, but only"], 0),
            ([(twinned[0], ROOT_READS)], True,
             [f"{twinned[0]}: main() did not run it, with the reason {ROOT_READS!r}, but only"], 0),
            ([], False, [], 0)):
        looks.clear()
        try:
            found = unrun_problems(unrun, look(answer))
        except Exception as error:
            problems.append(f"unrun_problems() raises {error!r} for {unrun!r} with a look that gives {answer!r}")
            continue
        if (len(found) != len(starts) or not all(map(str.startswith, found, starts)) or len(looks) != count
                or (isinstance(answer, OSError) and "not known: " not in "".join(found))):
            problems.append(f"unrun_problems() gives {found!r} for {unrun!r} with a look that gives {answer!r}, "
                            f"having looked {len(looks)} times, not the failures that start with {starts!r} after "
                            f"{count} looks")
    # main()'s run of the cases, case_run_problems(), given stand-ins for run_cases() and the look: it passes on what
    # the loop gives, fails a case run twice or neither run nor left unrun, and fails a case left unrun with FOLDED
    # unless the look gives True, so that its call of unrun_problems() cannot be dropped unnoticed.
    run = [(twinned[0], None, 0), (other, None, 0)]
    for looped, tried, unrun, answer, starts in (
            ([], [twinned[0], other], [], False, []),
            ([], [other], [(twinned[0], FOLDED)], True, []),
            ([], [other], [(twinned[0], FOLDED)], False,
             [f"{twinned[0]}: main() did not run it, with the reason FOLDED, but"]),
            (["a failure of the loop"], [twinned[0], other], [], False, ["a failure of the loop"]),
            ([], [twinned[0], twinned[0], other], [], False,
             [f"{twinned[0]}: main() ran it or left it unrun with a reason 2 times, not 1"]),
            ([], [other], [], False, [f"{twinned[0]}: main() ran it or left it unrun with a reason 0 times, not 1"])):
        given: list = []

        def loop(cases, result=(looped, tried, unrun)):
            given.append(cases)
            return result
        try:
            found = case_run_problems(run, [twinned[0], other], loop, look(answer))
        except Exception as error:
            problems.append(f"case_run_problems() raises {error!r} for a loop that gives {(looped, tried, unrun)!r}")
            continue
        if (given != [run] or found[1:] != (tried, unrun) or len(found[0]) != len(starts)
                or not all(map(str.startswith, found[0], starts))):
            problems.append(f"case_run_problems() gives {found!r} for a loop that gives {(looped, tried, unrun)!r} "
                            f"with a look that gives {answer!r}, having given the loop {given!r}, not the failures "
                            f"that start with {starts!r}, {tried!r} and {unrun!r}, having given it {[run]!r}")
    return problems


def main_call_problems(source: str | None = None) -> list[str]:
    """A problem unless case_run_problems() takes run_cases() and folds_on_second_look() by default, and unless main(),
    in the syntax tree of source, this file by default, calls case_run_problems() exactly once, as
    case_run_problems(run, wanted, run_cases, folds_on_second_look), calls none of run_cases(), unrun_problems() and
    folds_on_second_look() itself, binds none of the names of those 4 functions by a name node or by the asname, or
    else the whole dotted name, of an import (import run_cases.y, which binds run_cases, passes), declares no name
    global or nonlocal, and sets or deletes no attribute, as those forms read in the
    syntax tree: main() passes the loop and the look itself, so a change of the defaults after this check reads them
    does not reach its call. It reads no other form, so an edit to main() that runs the cases, or reads those it left
    unrun, with another loop or look in such a form, as through globals() or under another name, and an edit that
    changes those functions or their defaults before this check runs, as in a check that main() calls first, are not
    caught and rest on review; so does a name of those 4 functions bound again, or 1 of them changed, outside main()
    after this check runs. No case holds main()'s own use of what that call returns. A problem, too, unless main() calls
    check_call_problems() exactly 1 time, as check_call_problems(), which holds the call of each other check of main()
    and that of this check."""
    problems: list[str] = []
    if case_run_problems.__defaults__ != (run_cases, folds_on_second_look):
        problems.append(f"case_run_problems() takes {case_run_problems.__defaults__!r} by default, not run_cases() "
                        "and folds_on_second_look()")
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8") if source is None else source)
    mains = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"]
    calls = [node for main_node in mains for node in ast.walk(main_node)
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)]
    runs = [ast.unparse(call) for call in calls if call.func.id == "case_run_problems"]
    if len(mains) != 1 or runs != ["case_run_problems(run, wanted, run_cases, folds_on_second_look)"]:
        problems.append(f"main() calls case_run_problems() as {runs!r} in {len(mains)} main(), not exactly once as "
                        "case_run_problems(run, wanted, run_cases, folds_on_second_look) in 1")
    others = sorted({call.func.id for call in calls} & {"run_cases", "unrun_problems", "folds_on_second_look"})
    if others:
        problems.append(f"main() calls {', '.join(others)} itself, not only through case_run_problems()")
    names = {"case_run_problems", "run_cases", "unrun_problems", "folds_on_second_look"}
    bound = sorted({node.id for main_node in mains for node in ast.walk(main_node)
                    if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load) and node.id in names}
                   | {alias.asname or alias.name for main_node in mains for node in ast.walk(main_node)
                      if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}
                   & names)
    if bound:
        problems.append(f"main() binds {', '.join(bound)}")
    if any(isinstance(node, (ast.Global, ast.Nonlocal)) for main_node in mains for node in ast.walk(main_node)):
        problems.append("main() declares a name global or nonlocal")
    if any(isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Load)
           or isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("setattr", "delattr")
           for main_node in mains for node in ast.walk(main_node)):
        problems.append("main() sets or deletes an attribute, such as the defaults or the code of a function")
    checks = [ast.unparse(call) for call in calls if call.func.id == "check_call_problems"]
    if checks != ["check_call_problems()"]:
        problems.append(f"main() calls check_call_problems() as {checks!r}, not exactly 1 time as "
                        "check_call_problems()")
    return problems


# The head and the end of main()'s pass line, between which it names what it checked.
PASS_HEAD = "test-install-page: "
PASS_END = " passed."
# Each phrase by which main()'s pass line names what it checked, as the syntax tree writes the pass line, each value
# that it formats written as {expression}, with each call of a check that main() makes for it, as ast.unparse() writes
# the call, or the statement by which main() adds the problems of the case loop to its failures. check_call_problems()
# reads the phrases from the pass line itself, so a phrase that the pass line names and this table does not fails.
MAIN_CHECKS = (("all {cases_run} cases", ("failures += looped", "wrap_problems()", "unhosted_line_problems()")),
               ("the {len(RESIDUALS)} named residuals", ("failures += looped", "cut_each_problems()")),
               ("the docstring check of ALLOWED_SCRIPTS", ("statement_problems()",)),
               ("the scan of this file for literal versions", ("version_literal_problems()",)),
               ("version_binding_problems()", ("version_binding_problems()",)),
               ("the scratch copy", ("copy_problems()",)),
               ("the checks of HEAD_PIN, INSTALL_HEADERS, PAGE_ATTRIBUTES, PAGE_TAGS",
                ("head_pin_problems()", "header_pin_problems()", "page_attribute_pin_problems()",
                 "page_tag_pin_problems()")),
               ("the print of the outline", ("outline_print_problems()",)),
               ("the readings of visible text and of load paths", ("reading_problems()",)),
               ("the hidden links and their exit", ("hidden_link_problems()", "hidden_link_exit_problems()")),
               ("the exits of the gate and of its copy", ("gate_exit_problems()", "copy_exit_problems()")),
               ("the in-process runs and their rule", ("in_process_run_problems()", "run_rule_case_problems()")),
               ("the probe names", ("probe_name_problems()",)),
               ("the end tags", ("end_tag_problems()",)),
               ("LOADED_SEGMENTS and the pinned loads", ("loaded_segment_problems()",)),
               ("the {len(BREAK_CHARACTERS)} characters of redirect_break()", ("redirect_break_problems()",)),
               ("the sha256 of tools/{GATE.name} and its checked load", ("checked_load_problems()",)),
               ("the reader pin of {len(READER_NAMES)} functions and {len(READER_GLOBALS)} other names of check 7 and "
                "its refusal of values that it cannot pin", ("reader_pin_problems()", "pin_value_problems()")),
               ("its binding check of each name by {len(BINDING_FORMS)} binding forms at {len(BINDING_DEPTHS)} depths",
                ("binding_form_problems()",)),
               ("{sum(binding_pairs().values())} placements in all", ("binding_form_problems()",)),
               ("and their inventory of {len(binding_inventory()) - len(INVENTORY_REFUSED)} binding nodes in their "
                "parents", ("binding_form_problems()",)),
               ("the capture of the kinds that it matches", ("capture_problems()",)),
               ("the scope sentence of this file's docstrings", ("scope_sentence_problems()",)),
               ("the controls of those checks and of each name that they hold",
                ("control_problems()", "each_name_control_problems()")),
               ("the letter-case guard", ("letter_case_problems()",)),
               ("the case loop", ("case_loop_problems()",)),
               ("the reading of a case's whole set of problems", ("problem_set_problems()",)),
               ("the 2nd look", ("second_look_problems()",)),
               ("main()'s call of case_run_problems()", ("main_call_problems()",)),
               ("its {len(MAIN_CALLS)} calls of checks", ("check_call_problems()",)),
               ("the workflow's path lists", ("workflow_path_problems()", "workflow_case_problems()")),
               ("the Python version checks", ("version_problems()",)),
               ("the {len(SHEET_CASES)} cases of the stylesheet reader", ("sheet_case_problems()",)),
               ("the {len(PIN_CASES)} cases of the rule pin's comparison", ("pin_case_problems()",)),
               ("the rule pin of the stylesheets", ("stylesheet_problems()",)))
# Each call of a check of MAIN_CHECKS, 1 time each, in their order: the calls of checks that the pass line counts.
MAIN_CALLS = tuple(dict.fromkeys(entry for _, entries in MAIN_CHECKS for entry in entries if entry.endswith(")")))
# The exact set of calls of checks that main() must make, each as ast.unparse() writes it, written here as a literal
# apart from MAIN_CHECKS, so that an edit that empties the calls of an entry of MAIN_CHECKS, or drops 1 call from it,
# together with that call in main(), fails (check_call_problems()). A change to this literal made together with the
# same change to main() and MAIN_CHECKS passes; it is a visible change, held by review.
MAIN_CALL_PIN = frozenset((
    "statement_problems()", "version_literal_problems()", "version_binding_problems()", "copy_problems()",
    "head_pin_problems()", "header_pin_problems()", "page_attribute_pin_problems()",
    "page_tag_pin_problems()", "outline_print_problems()", "reading_problems()", "hidden_link_problems()",
    "hidden_link_exit_problems()", "gate_exit_problems()", "copy_exit_problems()", "in_process_run_problems()",
    "run_rule_case_problems()", "probe_name_problems()", "end_tag_problems()", "loaded_segment_problems()",
    "redirect_break_problems()", "checked_load_problems()", "reader_pin_problems()", "pin_value_problems()",
    "binding_form_problems()", "capture_problems()", "scope_sentence_problems()", "control_problems()",
    "each_name_control_problems()", "letter_case_problems()", "case_loop_problems()", "problem_set_problems()",
    "second_look_problems()", "main_call_problems()", "check_call_problems()", "workflow_path_problems()",
    "workflow_case_problems()", "version_problems()", "sheet_case_problems()", "pin_case_problems()",
    "stylesheet_problems()", "cut_each_problems()", "wrap_problems()", "unhosted_line_problems()"))


def check_call_problems(source: str | None = None) -> list[str]:
    """A problem unless there is exactly 1 main() in the syntax tree of source, this file by default, and unless it
    prints exactly 1 f-string that starts with PASS_HEAD and "all ", its pass line, and that ends with PASS_END; a
    problem for each part of that pass line, read from the syntax tree with each value that it formats written as
    {expression} and split at ", " and " and " where a phrase of MAIN_CHECKS ends, that is no phrase of MAIN_CHECKS, and
    for each phrase of MAIN_CHECKS that the pass line names other than exactly 1 time; and a problem for each call or
    statement that MAIN_CHECKS ties to a phrase that the pass line names and that main() makes other than exactly 1
    time, as ast.unparse() writes it.
    A problem, too, unless MAIN_CALL_PIN, a literal written apart from MAIN_CHECKS, equals the set of calls of checks
    that main() makes, each call of a name that ends with _problems but case_run_problems(); unless it equals the set
    of calls that MAIN_CHECKS ties to its phrases; unless each entry of MAIN_CHECKS ties at least 1 call or statement;
    and for each call that it pins and that main() makes other than exactly 1 time. So an edit that removes the call
    of a check from main(), or makes it 2 times, fails, naming the call, even with the call removed from its entry in
    MAIN_CHECKS, or its entry emptied, while the pass line still names the check, as does an edit that removes the
    statement by which main() adds the problems of case_run_problems() to its failures, failures += looped. A problem,
    too, unless main() adds the problems of copied, which copy_problems() gives, to failures by a comprehension exactly
    1 time. main_call_problems() holds the call of this check, and this check holds that of main_call_problems(). It
    reads only those calls and statements in the syntax tree, so a call made through another name, as through
    globals(), a call whose result main() does not add to its failures, a call that a condition keeps from running and
    a check that is changed to give no problem are not caught and rest on review; and an edit that changes
    MAIN_CALL_PIN together with main() and MAIN_CHECKS, such as a check removed from all 3 and its words from the pass
    line, passes: that is a visible change to a pinned literal, held by review (residual 4 of the module
    docstring)."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8") if source is None else source)
    mains = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"]
    walked = [node for main_node in mains for node in ast.walk(main_node)]
    made = collections.Counter(ast.unparse(node) for node in walked
                               if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                               or isinstance(node, ast.AugAssign) and isinstance(node.value, ast.Name))
    problems = [] if len(mains) == 1 else [f"this file defines {len(mains)} main() at its top level, not 1"]
    lines = ["".join(part.value if isinstance(part, ast.Constant) else "{" + ast.unparse(part.value) + "}"
                     for part in node.args[0].values) for node in walked
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print"
             and node.args and isinstance(node.args[0], ast.JoinedStr)]
    passes = [line for line in lines if line.startswith(PASS_HEAD + "all ")]
    phrases = {phrase for phrase, _ in MAIN_CHECKS}
    named: list[str] = []
    if len(passes) != 1 or not passes[0].endswith(PASS_END):
        problems.append(f"main() prints {len(passes)} pass lines that start with {PASS_HEAD + 'all '!r}, not exactly "
                        f"1 that ends with {PASS_END!r}")
    else:
        body, place = passes[0][len(PASS_HEAD):-len(PASS_END)], 0
        while place < len(body):
            ends = [place + len(phrase) for phrase in phrases if body.startswith(phrase, place)
                    and (place + len(phrase) == len(body) or body.startswith((", ", " and "), place + len(phrase)))]
            if not ends:
                problems.append(f"main()'s pass line names {body[place:].split(', ')[0]!r}, which MAIN_CHECKS ties to "
                                "no check that main() calls")
                ends = [body.find(", ", place) if ", " in body[place:] else len(body)]
            else:
                named.append(body[place:max(ends)])
            place = max(ends)
            place += next((len(separator) for separator in (", ", " and ") if body.startswith(separator, place)), 0)
    counted = collections.Counter(named)
    problems += [f"main()'s pass line names {phrase!r} of MAIN_CHECKS {counted[phrase]} times, not exactly 1 time"
                 for phrase, _ in MAIN_CHECKS if counted[phrase] != 1]
    wanted = dict.fromkeys(entry for phrase, entries in MAIN_CHECKS if counted[phrase] for entry in entries)
    # copy_problems() is called apart from the statement that adds its problems to the failures, so that statement is
    # read too: a comprehension over copied, added to failures, exactly 1 time.
    added = [node for main_node in mains for node in ast.walk(main_node) if isinstance(node, ast.AugAssign)
             and ast.unparse(node.target) == "failures" and isinstance(node.value, ast.ListComp)
             and ast.unparse(node.value.generators[0].iter) == "copied"]
    if len(added) != 1:
        problems.append(f"main() adds the problems of copied, from copy_problems(), to failures {len(added)} times, "
                        "not exactly 1 time")
    # The calls of checks are held against MAIN_CALL_PIN, a literal apart from MAIN_CHECKS: the calls of checks that
    # main() makes, the calls that MAIN_CHECKS ties to its phrases, and each entry of MAIN_CHECKS, which ties at least
    # 1 call or statement. case_run_problems() is not a check of MAIN_CHECKS: main_call_problems() holds its call.
    found = {ast.unparse(node) for node in walked if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
             and node.func.id.endswith("_problems") and node.func.id != "case_run_problems"}
    tied = {entry for _, entries in MAIN_CHECKS for entry in entries if entry.endswith(")")}
    for what, calls in (("main() makes", found), ("MAIN_CHECKS ties to its phrases", tied)):
        problems += [f"{what} the call {entry}, which MAIN_CALL_PIN does not pin"
                     for entry in sorted(calls - MAIN_CALL_PIN)]
        problems += [f"{what} no call {entry}, which MAIN_CALL_PIN pins" for entry in sorted(MAIN_CALL_PIN - calls)]
    problems += [f"MAIN_CHECKS ties no call or statement to {phrase!r}"
                 for phrase, entries in MAIN_CHECKS if not entries]
    wanted.update(dict.fromkeys(sorted(MAIN_CALL_PIN - set(wanted))))
    return problems + [f"main() {'calls' if entry.endswith(')') else 'runs'} {entry} {made[entry]} times, not exactly "
                       "1 time" for entry in wanted if made[entry] != 1]


def main() -> int:
    if sys.argv[1:] == [PRINT_PIN]:
        held, problems = committed_rules()
        print("\n".join(problems or pin_lines(held)), file=sys.stderr if problems else sys.stdout)
        return 1 if problems else 0
    if sys.argv[1:] == [PRINT_OUTLINE]:
        printed, problems = outline_print()
        print("\n".join(problems or printed), file=sys.stderr if problems else sys.stdout)
        return 1 if problems else 0
    failures: list[str] = statement_problems()
    failures += [f"the version literals: {problem}" for problem in version_literal_problems()]
    failures += [f"the version binding: {problem}" for problem in version_binding_problems()]
    copied = copy_problems()
    failures += [f"the scratch copy: {problem}" for problem in copied]
    failures += [f"the head pin: {problem}" for problem in head_pin_problems()]
    failures += [f"the pinned headers: {problem}" for problem in header_pin_problems()]
    failures += [f"the page attribute pin: {problem}" for problem in page_attribute_pin_problems()]
    failures += [f"the page tag pin: {problem}" for problem in page_tag_pin_problems()]
    failures += [f"the print of the outline: {problem}" for problem in outline_print_problems()]
    failures += [f"the readings: {problem}" for problem in reading_problems()]
    failures += [f"the hidden links: {problem}" for problem in hidden_link_problems()]
    failures += [f"the hidden link exit: {problem}" for problem in hidden_link_exit_problems()]
    failures += [f"the gate exit: {problem}" for problem in gate_exit_problems()]
    failures += [f"the copy exit: {problem}" for problem in copy_exit_problems()]
    failures += [f"the in-process runs: {problem}" for problem in in_process_run_problems()]
    failures += [f"the in-process rule: {problem}" for problem in run_rule_case_problems()]
    failures += [f"the probe names: {problem}" for problem in probe_name_problems()]
    failures += [f"the end tags: {problem}" for problem in end_tag_problems()]
    failures += [f"the loaded files: {problem}" for problem in loaded_segment_problems()]
    failures += [f"the characters of site/_redirects: {problem}" for problem in redirect_break_problems()]
    failures += [f"the reader pin: {problem}" for problem in reader_pin_problems()]
    failures += [f"the pinned values: {problem}" for problem in pin_value_problems()]
    failures += [f"the binding forms: {problem}" for problem in binding_form_problems()]
    failures += [f"the captured kinds: {problem}" for problem in capture_problems()]
    failures += [f"the scope sentence: {problem}" for problem in scope_sentence_problems()]
    failures += [f"the controls of the checks: {problem}" for problem in control_problems()]
    failures += [f"the controls of each name: {problem}" for problem in each_name_control_problems()]
    failures += [f"the checked load: {problem}" for problem in checked_load_problems()]
    failures += [f"the workflow paths: {problem}" for problem in workflow_path_problems() + workflow_case_problems()]
    failures += [f"the stylesheets: {problem}"
                 for problem in sheet_case_problems() + pin_case_problems() + stylesheet_problems()]
    if not copied:
        failures += [f"the Python version: {problem}" for problem in version_problems()]
    doc = " ".join((ast.get_docstring(ast.parse(GATE_BYTES.decode("utf-8"))) or "").split())
    for name, _, words in RESIDUALS:
        if words not in doc:
            failures.append(f"{name}: the docstring of tools/{GATE.name} does not name it ({words!r}).")
    failures += [f"the cuts of the residuals: {problem}" for problem in cut_each_problems()]
    failures += [f"the wrap of a case: {problem}" for problem in wrap_problems()]
    failures += [f"the unhosted redirect lines: {problem}" for problem in unhosted_line_problems()]
    failures += [f"the letter-case guard: {problem}" for problem in letter_case_problems()]
    failures += [f"the case loop: {problem}" for problem in case_loop_problems()]
    failures += [f"the problem sets: {problem}" for problem in problem_set_problems()]
    failures += [f"the second look: {problem}" for problem in second_look_problems()]
    failures += [f"the case run: {problem}" for problem in main_call_problems()]
    failures += [f"the check calls: {problem}" for problem in check_call_problems()]
    skipped = [(name, ROOT_READS) for name in SKIPPED]
    run = [] if copied else CASES + [(name, fault, 0) for name, fault, _ in RESIDUALS]
    # Each case and each residual, read here apart from run, must be run, or left unrun with a reason, exactly once.
    wanted = [] if copied else [case[0] for case in CASES] + [name for name, _, _ in RESIDUALS]
    looped, tried, unrun = case_run_problems(run, wanted, run_cases, folds_on_second_look)
    failures += looped
    skipped += unrun
    for name, reason in skipped:
        print(f"test-install-page: skipped {name}: {reason}")
    if failures:
        print("test-install-page: failures:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    # The cases that main() ran: every name that it ran but the residuals, each of which it ran once.
    cases_run = len(tried) - len(RESIDUALS)
    print(f"test-install-page: all {cases_run} cases, the {len(RESIDUALS)} named residuals, the docstring check of "
          f"ALLOWED_SCRIPTS, the scan of this file for literal versions, version_binding_problems(), "
          f"the scratch copy, the checks of HEAD_PIN, INSTALL_HEADERS, "
          f"PAGE_ATTRIBUTES, PAGE_TAGS, the print of the outline, "
          f"the readings of visible text and of load paths, the hidden links and their exit, the exits of the gate and of its copy, "
          f"the in-process runs and their rule, the probe names, "
          f"the end tags, LOADED_SEGMENTS and the pinned loads, the {len(BREAK_CHARACTERS)} characters of "
          f"redirect_break(), the sha256 of tools/{GATE.name} and its checked load, "
          f"the reader pin of {len(READER_NAMES)} functions and {len(READER_GLOBALS)} other names "
          f"of check 7 and its refusal of values that it cannot pin, its binding check of each name by "
          f"{len(BINDING_FORMS)} binding forms at {len(BINDING_DEPTHS)} depths, "
          f"{sum(binding_pairs().values())} placements in all, and their inventory of "
          f"{len(binding_inventory()) - len(INVENTORY_REFUSED)} binding nodes in their parents, the capture of the "
          f"kinds that it matches, the "
          f"scope sentence of this file's docstrings, the controls of those checks and of each name that they hold, "
          f"the letter-case guard, "
          f"the case loop, the reading of a case's whole set of problems, "
          f"the 2nd look, main()'s call of case_run_problems() and its {len(MAIN_CALLS)} calls of "
          f"checks, the "
          f"workflow's path lists, the Python version checks, the "
          f"{len(SHEET_CASES)} cases of the "
          f"stylesheet reader, the {len(PIN_CASES)} cases of the rule pin's comparison and the rule pin of the "
          "stylesheets passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
