#!/usr/bin/env python3
"""Tests for tools/check-install-page.py: the install pages' contract and the site-wide policy.

Each case copies the gate and the files it reads into a temporary repository
(under $TMPDIR) and, the committed tree aside, applies 1 fault there: it
changes or removes the install page, a family page, site/_headers,
site/_redirects, .baseline/pin.toml, the copy of the gate,
tools/check-headers.py or tools/check-inline-code.py (in 2 cases as another
user and 1 as root, adding a cached file of it too), swaps 2 family pages, or
adds a file that Cloudflare Pages may run or read: package.json,
functions/_middleware.js, site/_worker.js, site/_worker.js/index.js,
wrangler.json, wrangler.jsonc, wrangler.toml, runtime.txt, requirements.txt,
Pipfile or Gemfile. The copy holds the 3 stylesheets too. Its
site/_redirects and site/_headers, and the whole site/ that some cases copy,
are put into the unhosted state (no hosted plugin zip, no SHA256SUMS and none
of their lines), whatever state the committed tree is in, so the line numbers
the cases expect hold in both states. For check 7,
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
characters, in place of part of the path of the font that the install pages
load, each in a case of its own, and that a header rule
for such a path still fails; in this process it also calls the gate's redirect_break()
on 1 character of each class that it refuses or allows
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
   gate, by a statement at its top level, so that a later binding of it, a
   local one, a parameter, a global statement or a star import fails; unless
   the gate as loaded binds each function to the function that its def makes,
   with that def's own code object, the gate's globals and no closure; and
   unless, for each name, the sha256 of its statement, as the syntax tree gives
   it with any docstring left out, and of its value as the loaded gate holds
   it, in the text that pin_value() writes for it, equals READER_SHA256, and it
   names each name that differs. Where reading the bytes or loading the gate
   raises an exception or SystemExit, it gives in place of all of these 1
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
   the name, the reviewed gate included; so does reader_pin_text() for a value
   with __wrapped__ that a def does not bind. pin_value_problems() holds these
   refusals for each kind of PLAIN_TYPES, PLAIN_CONTAINERS and PIN_KINDS, for
   an instance of a subclass, for each kind but those of FINAL_KINDS, which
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
   leaves 1 statement at the top level that binds it and its value as they
   were. binding_form_problems() fails unless, on the committed gate with each
   name of READER_NAMES and READER_GLOBALS bound by each form of BINDING_FORMS
   at each depth of BINDING_DEPTHS at which Python compiles it, the reader pin
   gives exactly 1 problem, which names exactly the line of the name's
   statement and the line of each such binding, so that a binding check that
   skips any 1 form at any 1 depth for any 1 name fails. binding_forms() makes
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
   leaves out fails to compile, for the reason that it gives; and unless
   binding_form_gate() places exactly the pairs of form and depth of
   binding_pairs(), read from the tables apart from binding_placements(). It
   fails, too, unless binding_pin_problems() finds that the generator makes
   exactly the forms of BINDING_PIN_FORMS, each with the text that
   BINDING_PIN_TEXTS pins beside its words, and the depths of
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
   or exec of a builtin, of a module by another module of the same name, of a
   function by a wrapper around it, of __file__, of a pinned value by another
   module, class or path of the same name, or of a function of a sibling tool,
   rebound and restored around a call.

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
   code that it pins passes; that is a visible change, held by review. So
   does an edit of version_binding_problems(), unscoped_statements(),
   version_capture_problems(), VERSION_NAMES or the capture block,
   VERSION_CAPTURE, made together with its new digest in VERSION_PIN_SHA256,
   and an edit that weakens version_pin_problems(), the version pin, itself:
   the pin fails on any other edit of their code, so a weakened matcher,
   scope walk, control or capture shows in the diff, but its digests live in
   this file. The checking code calls only the objects that VERSION_CAPTURE
   took before any other code of this file ran, and
   version_capture_problems() reports a later rebinding of each of them, a
   builtin, a function or class of the ast module, Path or __file__; a
   forged VERSION_CAPTURE, an in-place change of an object that the capture
   does not record, code that runs before the capture block, and code that
   Python calls while the check runs rest on review, as the docstring of
   version_capture_problems() states. The test cannot hold itself against
   its own edits, so the capture and the version pin inside this file do not
   hold the version guarantee against an edit of this file. The separate
   check tools/check-install-page-test.py holds it for the bytes of this file
   alone: the workflow runs it as a step before the step that runs this test,
   and it reads the bytes of this file without running them, fails unless
   their sha256 is its TEST_SHA256, and runs the binding rule of
   version_binding_problems() with its own ast. So every edit of this file, a
   comment or a docstring included, fails there until TEST_SHA256 is renewed,
   which shows in the diff. A renewed digest makes the edit visible; it does
   not refuse it. Once it is renewed, a binding that the scan does not read,
   such as globals()["BASELINE"] = value, passes that check too. The check
   reads no other file, so it does not hold code that this test loads into
   its own process, such as tools/check-inline-code.py in version_problems()
   and tools/check-baseline-pin.py in pinned_baseline(), either of which can
   set BASELINE or PAGE_BASELINE of this module while it runs and pass that
   check (item 3). Nor does it hold itself, the workflow or
   tools/run_all_checks.sh. Its suite, tools/test-check-install-page-test.py,
   which the workflow runs as a step before both, tests it and reads the
   workflow's step order as text; an edit of that suite passes too. This
   file must never pin the sha256 of that check, since that check pins the
   sha256 of this file.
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
refusal. 1 case, of LOCKED_CASES, runs the gate through LOCK_PROBE in place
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
of those 4 functions, declares no name global or nonlocal and sets or
deletes no attribute. It reads only those forms in the syntax tree, so an
edit to main() that runs the cases another way, as through globals() or
under another name, or an edit that changes those functions before
main_call_problems() runs, rests on review. No case holds main()'s own use
of what case_run_problems() returns, as none holds its use of any check it
calls. check_call_problems() reads main()'s pass line from the syntax
tree and fails unless each phrase of it is a phrase of MAIN_CHECKS, and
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
ended by ``--!>`` on a family page, and 3 run a copy of the gate that expects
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
that each probe has its copy. 1 case gives a family link the class ``btn``
alone and expects the gate's refusal of it as not a button, so that the suite
fails if the gate accepts that link. 1 more check asserts that the gate's
docstring names exactly the scripts in ``ALLOWED_SCRIPTS``, and 1 that this
file's own source carries no ``?v=`` token starting with a digit apart from
those KEPT_TOKENS names, since a case writes the baseline version of the pages
it tests as PAGE_BASELINE, and 1 is
version_binding_problems(), whose docstring states what it reports and what it
passes, with the version pin, version_pin_problems(), which holds its code by
sha256, and version_capture_problems(), which holds the objects that it calls
(VERSION_CAPTURE). BASELINE, read from ``.baseline/pin.toml``, is the pinned
version.
The gate reads the build under site/ outside site/draft/, so the cases test
those pages, in their copy, at the baseline they carry (page_baseline()): with
base / and no preview in site-src/site.json, as on main, that build is the
build of the committed sources, PAGE_BASELINE is BASELINE, and this test exits
1 before any case runs unless the live stylesheet and every token on the 6
pages carry it; while site-src/site.json sets base /draft/ or ``"preview":
true``, as on the draft branch, that build is the earlier live build, which
only promotion replaces, PAGE_BASELINE is the version that its
site/assets/baseline/baseline.css names, every token on the 6 pages must carry
it, and the preview build's site/draft/assets/baseline/baseline.css must name
BASELINE. So no case writes the pinned version into a page built at another
baseline. A further check, hidden_link_problems(), runs the gate's parse() in
this process on the 8 fragments of HIDDEN_LINKS and fails if parse() reads no
link of a fragment as hidden, if a link it reads as hidden has visible text on
a fragment that parse() does not hide as a whole, if a fragment that parse()
hides as a whole has no h1 or an h1 that does not read as hidden, or if loading
the gate or reading the fragments raises an exception. It reads only the
anchors, h1 elements and page_hidden of the parser that parse() returns, and
never calls the gate's family_checked(), which holds the 2 filters of the links
back, on not hidden and on visible text. hidden_link_exit_problems() fails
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

It also fails unless the gate's CLASS_PIN (check 8) holds exactly the classes
that the 6 committed pages give each kind of checked element, each of its
ancestors and each element it holds, by tag, so that the class pin cannot be
widened unnoticed, and unless the gate's RULE_ATTRIBUTES (check 8) holds
exactly the attributes, ``hidden`` aside (HIDING_ATTRIBUTE), that the
attribute selectors of the rules rule_pins() holds name, read from each rule's
name with its strings blanked, so that the gate cannot drop one unnoticed,
and unless the gate's INSTALL_HEADERS (check 7) holds exactly the headers
and values that the committed site/_headers sets under each URL pattern that
the gate's reaches_page() reads as able to match an install page or a file
the pages load, so that the header pin cannot be widened unnoticed. It also
fails unless the gate's
ATTRIBUTE_PIN (check 8) holds exactly the attributes that the 6 committed
pages give each kind of checked element, each of its ancestors and each
element it holds, by tag, and unless the gate's HEAD_PIN (check 9) holds
exactly the meta, link and base elements that the 6 committed pages carry, by
the gate's head_key(), each with its attributes and their values, None only
where FREE_HEAD_VALUES below leaves a value free, so that neither pin can be
widened unnoticed. It also fails unless the gate's TAG_PIN (check 8) holds
exactly the tags that the 6 committed pages give each kind of checked
element, each of its ancestors and each element it holds; unless its
PAGE_ATTRIBUTES (check 8) holds exactly the attributes that they give an
element of each tag anywhere on them, and its PAGE_TAGS (check 8) exactly the
tags of their elements; unless its LOADED_SEGMENTS (checks
6 and 7) holds exactly the first path segments of every file they load (each
src, each href of a link other than the canonical link, and each url() of
the 3 stylesheets, read from the stylesheet's address), and its load_path()
reads each of those as 1 of the files that tools/check-baseline-pin.py pins
(check 6); and unless its parse() and name_text(), run in this process on
fragments apart from the pins, read a br, a </br> and a hidden br in a heading,
and its has_visible_text() text of only U+034F, as check 4 says; and unless
its P_PARENTS, IMPLIED_ENDS, TABLE_PARTS and SVG_SHAPES hold exactly what
this test states and its parse(), run in this process on fragments, reads no
misnested end tag where a fragment leaves out an end tag that its IMPLIED_ENDS
holds in a parent that counts as opened, and 1 where a browser may keep open an
element that the parser closes, where a table part sits outside the parents of
its TABLE_PARTS, where a table start tag ends the table around it, where a
self-closing tag in an svg is not 1 of SVG_SHAPES directly in it, or where the
parser keeps any element but an li directly in an li open around a sibling
(check 8). On a family
page the checks of CLASS_PIN, ATTRIBUTE_PIN and TAG_PIN read the checked
elements through the gate's family_checked(), as the gate holds them, so of
the links to #get and #test they read the required link back to each and,
for the pins of a link back, each other link that can become it once the
links before it are gone (paragraph_links(): shown, with visible text and no
class, and in no li, such as the ChatGPT page's link to #get in its
div.callout), and they must also pass with a further link back to #get in a
Gemini step, which the gate passes. And it fails unless
each of the 2 path lists of .github/workflows/install-page.yml covers every
file the gate, this test and that workflow read (site_read_paths() among
them: every file under site/, the path of each committed source of
site/_redirects, which occupied() of check 7 lists, and a new file or entry
anywhere under site/) and each path of the gate's SERVER_ENTRIES
(check 10), as a file and at any depth under a directory, and holds no
negative pattern (1 that starts with !, which GitHub reads in order as
excluding what the patterns before it include; this check reads no order, so
it refuses every one) and no line that it cannot read (it reads only an item
written - "PATTERN" or - 'PATTERN', with no backslash or quote of that kind in
it and nothing after the closing quote but spaces and a comment, so any other
form fails, as does a list in any form it does not read as a list),
and unless that check refuses the workflow with
site/_redirects and site/** removed from 1 list or from both, with site/**
alone removed from 1 list or from both, with functions/** narrowed
to functions/* in 1 list or in both, or with !functions/** after
functions/** in 1 list or in both, double-quoted, single-quoted, escaped as
\\x21functions/** or followed by a comment, refuses those other forms, and
passes it with a blank line and a comment line after functions/** in both, or
with functions/** or site/** single-quoted or followed by a comment.

It also pins the stylesheets every install page loads (fonts.css,
palettes.css and baseline.css under site/assets/baseline/): it fails unless
the rules that rule_pins() holds are exactly those of RULE_PIN
(tools/install-page-rules.txt), in its order, naming each rule added, changed,
moved or removed. rule_pins() holds every rule whose selector can match an
element with a name and the classes of CLASS_PIN (any element may carry no
class), read by can_match() from the last compound selector of each selector
in its list, inside an at-rule or not: a type selector, or ``*``, and the class
selectors decide, and what it does not read by names and classes (a combinator
and what comes before it, an attribute selector, an id, a pseudo-class with or
without arguments, :has(), :is() and :not() among them, and a pseudo-element)
counts as matching, as does a namespace; a class name, a bracket or a comma
in a string counts for nothing. It also holds every keyframe and
@font-face rule, and every rule that sets a custom property that a rule it
holds names in var(), compared with regard to case, as CSS compares them, until
no more is added. Each rule is held verbatim, by the first 16 hexadecimal
digits of the sha256 of its text with the preludes of the at-rules around it,
beside its file name and preludes, which name it (pin_lines()), after
css_rules() normalizes only CSS whitespace and comments: each
run of CSS whitespace (space, tab, line feed, carriage return and form feed,
and no other character) outside a string reads as 1 space, a comment reads as
nothing where deleting it joins no 2 tokens (beside CSS whitespace, at either
end of a prelude or a declaration, or beside a parenthesis, a bracket, a
brace, a comma, a colon or a semicolon, but a ``(`` after a character of
names), and elsewhere as an empty comment, ``/**/``, so that the boundary it
keeps stays (``var/**/(--pad)``, which CSS reads as an invalid value, does not
read as ``var(--pad)``), and a string stays as written. So
``.fresh { --PAD: 9999px; padding: 0 var(--PAD); }`` passes here, and the
gate refuses ``<h1 class="fresh">``, while ``.btn { writing-mode:
vertical-rl; }`` fails here. It judges no value: what a pinned rule does is
what a reviewer accepted when it was pinned.

To update the pin after a deliberate change to the 3 stylesheets (a baseline
update re-pinned by tools/check-baseline-pin.py, say): read each rule this test
names and confirm that it hides, clips, zeroes the opacity of and moves no
checked element, then run
``python3 -I tools/test-install-page.py --print-rule-pin``, which prints the
pin of the rules rule_pins() holds, 1 per line, write its output to
tools/install-page-rules.txt, and review the diff of that file in the same pull
request. A new class on a checked element, an ancestor or an element it holds
needs CLASS_PIN of the gate and the committed pages changed together, which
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
open, a backslash outside a string, ``<!--`` or ``-->``, an unquoted ``url()``
holding a quote, a ``(``, a brace, a backslash or a line break, a brace inside
brackets or parentheses, unbalanced braces, brackets or parentheses, a rule
inside a rule, or an at-rule other than those of AT_RULES (``@container``, ``@font-face``,
``@keyframes``, ``@media`` and ``@supports``). Before it reads them, it fails
unless sheet_problems() reads each of SHEET_CASES as that case expects, and
unless stylesheet_problems(), which compares the committed stylesheets with
RULE_PIN, gives each of PIN_CASES, on a copy of the 3 stylesheets and RULE_PIN
with its fault, the problems that case expects: the copy as committed passes,
and a pinned rule changed, removed or moved, a rule the pin must hold added,
a comment between ``var`` and its ``(`` in a pinned rule (``.wrap``),
a pin entry with another digest, and 4 rules that the pin must hold only
because a string is read as CSS reads it (``h1[title="].fresh"]``,
``h1[title="\\"].fresh"]``, ``[title="\\\\"] .fresh, h1`` and a used custom
property set after ``content: "\\\\";``) each fail, naming the rule.

It also fails unless the promotion rehearsal, promotion_problems(), finds the
gate's output on a production build of this tree equal to PROMOTION_GAPS, a
reviewed list of its exit status and its lines on stdout and stderr. The
rehearsal copies the build's inputs, the gate and each of the gate's
SERVER_ENTRIES that exists to a scratch tree, puts the copy in production
mode by the text edits of set_mode(), whose 3 copies, here and in
tools/test-build-site.py and tools/test-release-links.py,
mode_copy_problems() holds alike, puts the staged baseline copy of
site/draft/assets/baseline/ in place of site/assets/baseline/, runs
tools/build-site.py and then its --check, removes each file that --check
names as neither generated nor listed in static_files, as git rm would at
promotion, requires a second --check to pass and runs the gate on the copy
as a separate process. It keeps the copy's site/_redirects and
site/sitemap.xml as this tree has them; it does not regenerate them as
promotion does. It removes a named file only when the text that --check
gives after site/ is a relative path with no empty, . or .. part and the
path, resolved, is that same path, a regular file inside the resolved site/
of the copy. Its negative controls require a problem when the gate prints a
line on stdout or on stderr that the list does not record, when the list
records a line on either stream that the gate does not print, when a line is
printed twice and recorded once, when 2 lines come in another order, when
the exit status differs, when a family page is put back on the copy, and
when the base of preview mode or MODES differs between this file's
set_mode() and either other copy; and they feed crafted --check lines (an
absolute path, a path that climbs out by .., a path through a link to a
folder outside the copy, a link to a file outside it, a path with a . part,
one with an empty part, and an allowed line before an absolute path) through
the same removal code, requiring that each is refused and that no file or
folder, inside the copy or outside it, changes, and that an allowed line on
its own removes its file and the folder that it leaves empty and nothing
else.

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

# The version capture, taken here, after the imports and before any other code of this file runs: each object that
# unscoped_statements(), version_binding_problems() and version_capture_problems() call or match, by the namespace
# that owns it and its name there, with what it must still be when they run. They read no builtin, no function or
# class of the ast module, no Path and no __file__ by name as they run; each takes the objects it calls from this tuple.
# So a later rebinding of 1 of them, through an assignment, globals(), setattr or exec, does not change what they run,
# and version_capture_problems() reports it. Its members, in order: the text of a 1st call of ast.unparse(), made
# here so that the module _ast_unparse, which that call imports and binds as ast._Unparser, is loaded before the
# record is taken; the owners, each a label and its namespace; the held objects, each an owner's label, a name and the
# object; the names and values of the builtins module, of the ast module and of _ast_unparse; each class of the ast
# module or of _ast_unparse with its method resolution order and the names and values of its namespace; and each
# function of those 2 modules or of 1 of their classes with its code and defaults. The version pin holds this
# statement; the docstring of version_capture_problems() states what still rests on review.
VERSION_CAPTURE = (
    ast.unparse(ast.Constant(0)),
    (("builtins", vars(builtins)), ("ast", vars(ast)), ("_ast_unparse", vars(sys.modules["_ast_unparse"])),
     ("pathlib", vars(sys.modules[Path.__module__])), ("types", vars(types)), ("this module", globals())),
    tuple(("builtins", name, vars(builtins)[name])
          for name in ("compile", "enumerate", "id", "isinstance", "len", "next", "open", "range", "repr", "set",
                       "sorted", "type", "vars"))
    + tuple(("ast", name, vars(ast)[name])
            for name in ("AST", "Assign", "AsyncFunctionDef", "Attribute", "Call", "ClassDef", "Constant", "Del",
                         "Dict", "ExceptHandler", "FunctionDef", "Global", "Load", "MatchAs", "MatchMapping",
                         "MatchStar", "Name", "Nonlocal", "ParamSpec", "PyCF_ONLY_AST", "Starred", "Store", "Tuple",
                         "TypeVar", "TypeVarTuple", "alias", "arg", "iter_child_nodes", "keyword", "stmt", "unparse",
                         "walk"))
    + (("pathlib", "Path", Path), ("types", "SimpleNamespace", types.SimpleNamespace), ("this module", "ast", ast),
       ("this module", "Path", Path), ("this module", "__file__", __file__)),
    (("builtins", tuple(vars(builtins).items())), ("ast", tuple(vars(ast).items())),
     ("_ast_unparse", tuple(vars(sys.modules["_ast_unparse"]).items()))),
    tuple((kind, kind.__mro__, tuple(vars(kind).items()))
          for kind in {kind: None for space in (vars(ast), vars(sys.modules["_ast_unparse"]))
                       for kind in space.values()
                       if isinstance(kind, type) and kind.__module__ in ("ast", "_ast_unparse")}),
    tuple((function, function.__code__, function.__defaults__, function.__kwdefaults__)
          for function in {function: None
                           for space in (vars(ast), vars(sys.modules["_ast_unparse"]),
                                         *(vars(kind) for space in (vars(ast), vars(sys.modules["_ast_unparse"]))
                                           for kind in space.values() if isinstance(kind, type)
                                           and kind.__module__ in ("ast", "_ast_unparse")))
                           for function in space.values() if type(function) is types.FunctionType
                           and function.__module__ in ("ast", "_ast_unparse")}))

REPO_ROOT = Path(__file__).resolve().parent.parent
GATE = REPO_ROOT / "tools" / "check-install-page.py"
# The sha256 of the bytes of tools/check-install-page.py, recorded after a reviewer read them. gate_bytes() compares the
# gate's bytes with it before this test runs any code of the gate. Record a new digest only after reading the diff of
# the gate since the bytes that this digest names; a new digest accepts whatever that diff holds.
GATE_SHA256 = "83c0d9f974af9ebb8518c2dd1242d826d4e2a86083db6496b05681f705fad1bf"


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


# The pinned baseline version. On main the pages' ?v= tokens carry it, and PAGE_BASELINE below, which every case
# writes, is this one, so a move of the baseline needs no edit here; a pin that cannot be read fails this test with
# exit 1, rather than with a traceback.
try:
    BASELINE = pinned_baseline()
except (Exception, SystemExit) as error:
    print(f"test-install-page: failures:\n  - the baseline version could not be read from .baseline/pin.toml: {error!r}")
    raise SystemExit(1)
# The names that hold a baseline version, each with the call of its pinned assignment, as ast.unparse() writes it:
# BASELINE, the version read from the pin, and PAGE_BASELINE, the version of the pages under test, which page_baseline()
# settles from BASELINE. version_binding_problems() reads this file's syntax tree for them; its docstring states what
# it reports and what it passes.
VERSION_NAMES = {"BASELINE": "pinned_baseline()", "PAGE_BASELINE": "page_baseline(BASELINE)"}
# The ?v= tokens that start with a digit and that this file keeps as literals on purpose, each with its reason;
# version_literal_problems() refuses any other, so that no case carries a baseline version that goes stale at a move.
KEPT_TOKENS = {
    "?v=20260101-1": "the retired install script's own token, which its case refuses for the path, not the version",
    "?v=0123456789ab": "the stand-in content token of site.css, which is not a baseline version",
}
VERSION_LITERAL = re.compile(r"\?v=[0-9][^\"'\s<>]*")
PAGE = "site/install/index.html"
CLAUDE = "site/install/claude/index.html"
CHATGPT = "site/install/chatgpt/index.html"
GEMINI = "site/install/gemini/index.html"
COPILOT = "site/install/copilot/index.html"
OTHER = "site/install/other-ai/index.html"
HEADERS = "site/_headers"
REDIRECTS = "site/_redirects"
# The 3 stylesheets are copied too, so that the copy holds the files under site/assets/baseline/ that the pages link,
# and occupied() of check 7 finds them. The gate does not read their url(), and a stylesheet that a page links and the
# copy lacks does not fail it.
FILES = [PAGE, CLAUDE, CHATGPT, GEMINI, COPILOT, OTHER, HEADERS, REDIRECTS, "tools/check-headers.py",
         "tools/check-inline-code.py", "tools/check-baseline-pin.py", ".baseline/pin.toml",
         "site/assets/baseline/fonts.css", "site/assets/baseline/palettes.css", "site/assets/baseline/baseline.css"]
# The first line of a baseline stylesheet, which names the baseline version of the copy it heads.
SHEET_VERSION = re.compile(r"/\* baseline\.css ([0-9]+\.[0-9]+\.[0-9]+): [^\n]*")
# Each ?v= token on a page, as the pages write it.
PAGE_TOKEN = re.compile(r"\?v=([^\"'\s<>]*)")


def sheet_version(relative: str) -> str:
    """The baseline version that the first line of the baseline.css at relative names; ValueError if that line does
    not name one."""
    first = (REPO_ROOT / relative).read_text(encoding="utf-8").split("\n", 1)[0]
    match = SHEET_VERSION.fullmatch(first)
    if not match:
        raise ValueError(f"the first line of {relative} names no baseline version: {first!r}")
    return match.group(1)


def page_baseline(pinned: str) -> str:
    """The baseline version of the pages that the gate reads and every case tests: the build under site/ outside
    site/draft/, as the version that its site/assets/baseline/baseline.css names.

    With base / and no "preview": true in site-src/site.json (production, as on main after promotion), that build is
    the build of the committed sources, so its version must be pinned, the version of .baseline/pin.toml. While
    site.json sets another base or "preview": true (as on the draft branch), that build is the earlier live build,
    which only promotion replaces and which may carry an earlier baseline; the build of the committed sources is then
    the preview build under site/draft/, whose site/draft/assets/baseline/baseline.css must name pinned. In both modes
    every ?v= token on the 6 pages must be the version returned, so no case writes a version into a page built at
    another. Any other state raises ValueError, naming it, so this test fails with exit 1 before any case runs."""
    config = json.loads((REPO_ROOT / "site-src/site.json").read_text(encoding="utf-8"))
    production = config.get("base") == "/" and config.get("preview") is not True
    live = sheet_version("site/assets/baseline/baseline.css")
    if production and live != pinned:
        raise ValueError(f"site-src/site.json builds at base / with no preview, but site/assets/baseline/baseline.css "
                         f"names baseline {live}, not {pinned}, the version of .baseline/pin.toml")
    if not production:
        staged = sheet_version("site/draft/assets/baseline/baseline.css")
        if staged != pinned:
            raise ValueError(f"site-src/site.json builds a preview, but site/draft/assets/baseline/baseline.css names "
                             f"baseline {staged}, not {pinned}, the version of .baseline/pin.toml")
    for relative in (PAGE, CLAUDE, CHATGPT, GEMINI, COPILOT, OTHER):
        tokens = sorted(set(PAGE_TOKEN.findall((REPO_ROOT / relative).read_text(encoding="utf-8"))))
        if tokens != [live]:
            raise ValueError(f"{relative} carries the ?v= tokens {tokens!r}, not only {live}, the baseline of the "
                             f"build that holds it ({'production' if production else 'the earlier live build'})")
    return live


# The baseline version of the pages that every case tests, which each case writes (page_baseline()): BASELINE on main,
# and the earlier live build's own version on the draft branch. A state in which the pages the gate reads do not
# carry one version, or the build of the committed sources does not carry the pinned one, fails this test with exit 1.
try:
    PAGE_BASELINE = page_baseline(BASELINE)
except (Exception, SystemExit) as error:
    print(f"test-install-page: failures:\n  - the baseline of the pages under test could not be settled: {error}")
    raise SystemExit(1)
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
OTHER_LINK = '<a class="btn inline" id="other-ai" href="/install/other-ai/">Other AI systems</a>'
CLAUDE_LINK = '<a class="btn inline" id="claude" href="/install/claude/">Claude</a>'
SELECT = f"/assets/baseline/select.js?v={PAGE_BASELINE}"
ROW = '<p><a class="btn inline" id="claude"'
ROW_END = OTHER_LINK + "</p>"
# The hero's heading, the "pick" label and the whole button row that follows it, each a line of the committed
# install page.
HERO = "<h1>Pick the AI you use and follow the steps</h1>"
PICK = '<p class="lbl blk" id="pick">Pick your AI</p>'
ROW_LINE = "<p>" + " ".join(f'<a class="btn inline" id="{fam.lower()}" href="/install/{fam.lower()}/">{fam}</a>'
                            for fam in ("Claude", "ChatGPT", "Gemini", "Copilot")) + " " + ROW_END
# The labels that start the "Scope" section, below the button row, and the "Get Clean Language" section after it.
SCOPE = '<p class="lbl blk">Scope</p>'
GET_LABEL = '<p class="lbl sec">Get Clean Language</p>'
MAIN = '<main id="main-content">\n'
STEPS = '<ol class="steps">'
# The gate's messages for a bdo or a dir that starts before the button row or a family page's h1 ends, and for an
# html or body start tag with dir.
ROW_DIR = "an element that starts before the paragraph of family links ends is a bdo or carries dir"
H1_DIR = "an element that starts before the <h1> ends is a bdo or carries dir"
PAGE_DIR = "an html or body start tag carries dir"
# The gate's messages for a class outside its CLASS_PIN, an attribute of its RULE_ATTRIBUTES, a later html or body
# start tag with attributes, and a stylesheet other than the 3 the rule pin reads.
PINNED = "which the committed pages do not give"
RULE_NAMED = "which a pinned stylesheet rule names"
LATER_TAG = "a later html or body start tag carries attributes"
OTHER_SHEET = "the only stylesheets that the rule pin reads"
# The gate's messages for an html or body start tag with attributes that is not an ancestor of every checked element,
# a page without the doctype, a Link header in site/_headers, and a header outside INSTALL_HEADERS under a URL pattern
# that the gate reads, failing closed, as able to match an install page; and the opening lines that the generator
# writes.
NOT_ANCESTOR = "an html or body start tag that is not an ancestor of every checked element carries attributes"
NO_DOCTYPE = "the page does not begin with <!doctype html>"
LINK_SET = "sets a Link header"
INSTALL_HEADER = "which this gate reads, failing closed, as able to match an install page"
# The gate's messages for an attribute outside its ATTRIBUTE_PIN, a meta, link or base element outside its HEAD_PIN,
# and a rule of site/_redirects whose source the gate reads, failing closed, as able to match an install page or a file
# the pages load.
GIVEN = "which the committed pages do not give"
HEAD_PINNED = "(HEAD_PIN)"
REDIRECT = ("which this gate reads, failing closed, as able to match an install page or a file the install pages load; "
            "a rule that matches such a path can send the reader away")
# The gate's words for a source of site/_redirects under LOADED_SEGMENTS that is not an exact path, that a file of the
# tree occupies or lies beneath, and that cannot be evaluated; for a rule there that does not send its source to a
# pinned logo with the status 301, before the reason that target_problem() gives; and the 14 release lines of the
# committed file, before its logo redirects.
NOT_EXACT = REDIRECT + " from the page or serve other content. Under a loaded segment only an exact path passes"
OCCUPIED = "compared in any letter case; under a loaded segment only a path that no file, folder or link"
UNEVALUATED = "which could not be evaluated: "
TARGET = (REDIRECT + " from the page or serve other content. Under a loaded segment a rule passes only when it sends "
          "its source with the status 301 to a file under /assets/baseline/logos/ that tools/check-baseline-pin.py "
          "pins, and ")
# The URL patterns of the 2 site/_headers rules that a tree hosting a plugin zip adds (tools/set-release-links.py with
# --plugin-checksum), beside 1 line of site/_redirects that names cleanlanguage-plugin and the zip and SHA256SUMS under
# site/downloads/.
HOSTED_RULE = re.compile(r"/downloads/(cleanlanguage-plugin-[^/\s]*\.zip|SHA256SUMS)")
HOSTED_ENTRY = re.compile(r"cleanlanguage-plugin.*|SHA256SUMS")


def unhosted_text(relative: str) -> str:
    """The committed text of relative in the unhosted state, whatever state the committed tree is in: site/_redirects
    with no line that names cleanlanguage-plugin, site/_headers with no block whose URL pattern is 1 of HOSTED_RULE,
    and any other file as committed. On a committed tree in the unhosted state this is the committed text, byte for
    byte. make_root() and whole_site() write it, so every case reads the line numbers and the release lines of the
    unhosted site/_redirects in either state; tools/test-release-links.py and tools/test-build-site.py build the same
    state with their unhost()."""
    text = (REPO_ROOT / relative).read_bytes().decode("utf-8")
    if relative == REDIRECTS:
        return "\n".join(line for line in text.split("\n") if "cleanlanguage-plugin" not in line)
    if relative == HEADERS and text.endswith("\n"):
        kept = [block for block in text[:-1].split("\n\n")
                if not HOSTED_RULE.fullmatch(next((line for line in block.split("\n")
                                                   if line.strip() and not line.strip().startswith("#")), ""))]
        return "\n\n".join(kept) + "\n"
    return text


RELEASE_LINES = "".join(unhosted_text(REDIRECTS).splitlines(keepends=True)[:14])
# The gate's words for a line of site/_redirects that holds a character other than the line feed at which a reading
# may end a line or a field, and each such character, named: str.splitlines() ends a line at each of the first 10, and
# str.split() a field at each but the last 3, which are other control characters and a byte order mark.
BREAK = ("site/_redirects line 37 holds the character U+{:04X}; a line of site/_redirects may hold no control "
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
# The gate's messages for a tag outside its TAG_PIN, an attribute outside its PAGE_ATTRIBUTES, a src outside its
# LOADED_SEGMENTS and 1 of its SERVER_ENTRIES that exists.
TAG_GIVEN = "a tag that the committed pages do not give an element there (TAG_PIN)"
NONE_GIVEN = "which the committed pages give no"
OUTSIDE_LOADS = "(LOADED_SEGMENTS)"
SERVER_ENTRY = "exists; Cloudflare Pages may run it, or read it"
PIN_UNREAD = "check-install-page: tools/check-baseline-pin.py could not read the baseline pin"
# The gate's words for a load outside the baseline pin, an element of a tag that the committed pages do not use, a
# family link whose label is not its family's name, and a switch that is not exactly the template's.
OUTSIDE_PIN = "which is not 1 of the files tools/check-baseline-pin.py pins"
PAGE_TAG = "a tag that the committed pages do not use (PAGE_TAGS)"
WRONG_LABEL = "the claude family link's visible label is not \"Claude\""
SWITCH = "the page carries the light and dark switch 0 times"
MISNESTED = "open inside it; a browser may keep that element open, reopen it or ignore the end tag"
# The words of a Gemini step, which a case extends with a link; the step stays found when it holds 1 already.
GEMINI_STEP = "<strong>New Gem</strong>"
VERIFIED = '<p class="verified">'
MODIFIED = '<meta property="article:modified_time" content="'
REFRESH = '<meta http-equiv="refresh" content="0; url=/">'
DOCTYPE = "<!doctype html>\n"
HTML = '<html lang="en" class="site-cleanlanguage">\n'
# The scheme.js tag of template specification 7.33, with the version of the pages under test (PAGE_BASELINE), as the
# committed pages carry it.
SCHEME = f'<script data-cfasync="false" src="/assets/baseline/scheme.js?v={PAGE_BASELINE}"></script>'
COPY = f'<script src="/assets/baseline/copy.js?v={PAGE_BASELINE}" defer></script>'
FONTS = f'<link rel="stylesheet" href="/assets/baseline/fonts.css?v={PAGE_BASELINE}">'
LATER = f'<link rel="stylesheet" href="/assets/baseline/baseline.css?v={PAGE_BASELINE}">'
STYLESHEETS = ["site/assets/baseline/fonts.css", "site/assets/baseline/palettes.css", "site/assets/baseline/baseline.css"]
# The rule pin: each rule of STYLESHEETS that rule_pins() keeps, as a digest of its text and its name (pin_lines()),
# 1 per line, in the order the stylesheets give them. Update it only as the docstring says.
PIN_FILE = "tools/install-page-rules.txt"
RULE_PIN = REPO_ROOT / PIN_FILE
# The workflow that runs this test and the gate, and the files it reads besides those of the gate and this test; each of
# its 2 path lists must cover all of them (workflow_path_problems).
WORKFLOW = ".github/workflows/install-page.yml"
WORKFLOW_ALSO = ("tools/check-python-version.py", "tools/check-install-page-test.py",
                 "tools/test-check-install-page-test.py", ".python-version", WORKFLOW)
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
# A custom property that a var() names, compared with regard to case, as CSS compares them (--PAD is not --pad).
VAR_NAME = re.compile(r"var\([ \t\n\r\f]*(--[\w\u0080-\U0010ffff-]+)")
# The class selectors of a compound selector, and the type selector or * that starts it, once what sits in its
# brackets and parentheses is dropped (can_match); an id, a pseudo-class or a pseudo-element constrains nothing here.
CLASS_NAME = re.compile(r"\.([\w\u0080-\U0010ffff-]+)")
TYPE_NAME = re.compile(r"[\w\u0080-\U0010ffff-]+|\*")
# The at-rules css_rules() reads through: those the stylesheets use, which only say when the rules inside them apply
# or hold no rule for an element. Any other (@import, which loads rules it never sees, or @scope, whose :scope and
# bare declarations apply to an element its prelude names, say) makes the stylesheet unreadable.
AT_RULES = ("container", "font-face", "keyframes", "media", "supports")
URL_START = re.compile(r"url\(\s*", re.I)
# A string as css_rules() reads it: a backslash escapes the character after it, so a quote after an odd run of
# backslashes ends no string ("\\" holds 1 backslash, and ends at its second quote).
STRING = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'", re.S)
# The attribute that an attribute selector names, with or without a namespace, once its strings are blanked; HTML
# reads attribute names in a selector without regard to case.
ATTRIBUTE_NAME = re.compile(r"\[[ \t\n\r\f]*(?:(?:[\w\u0080-\U0010ffff-]+|\*)?\|)?([\w\u0080-\U0010ffff-]+)")
# The attribute the pinned rules name that the gate's RULE_ATTRIBUTES leaves out, because the gate reads it as hiding.
HIDING_ATTRIBUTE = "hidden"
# Stylesheets for sheet_problems() with CASE_CLASSES and the pin of CASE_RULES in place of the gate's CLASS_PIN and
# RULE_PIN: an h1 that may carry the class x, and a pin of the 3 rules of CASE_SHEET (the second and third set the custom property
# the first uses, and 1 it uses). Each case gives the words that 1 of its problems holds, or "" for none; a brace in a
# string or a comment opens or closes no block as CSS reads it, so only a misreading makes a pinned rule appear there.
CASE_CLASSES = {"h1": {"x"}}
CASE_SHEET = 'h1 { margin: 0 var(--pad); font-family: "a  b", serif; } .y { --pad: var(--q); } .z { --q: 1rem; }'
CASE_RULES = (("the case: h1", 'the case: h1 { margin: 0 var(--pad); font-family: "a  b", serif; }'),
              ("the case: .y", "the case: .y { --pad: var(--q); }"), ("the case: .z", "the case: .z { --q: 1rem; }"))
ADDED = "which the pin does not hold there"
GONE = "no longer give the pinned rule"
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
# UnsupportedPython prints its line after the pages are read.
FAKED_VERSIONS = ((3, 13, 3), (3, 15, 0))
VERSION_PROBE = (
    "import sys, runpy; "
    "sys.version_info = ({}, {}, {}, 'final', 0); "
    "runpy.run_path(sys.argv[1], run_name='__main__')"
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
            # The copy is in the unhosted state whatever state the committed tree is in (unhosted_text()).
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
    """Copy the whole committed site/ over the copy's, so that occupied() of check 7 lists every file and folder of
    the committed tree, then put it into the unhosted state, as make_root() does: no hosted plugin zip and no
    SHA256SUMS under site/downloads/, and site/_redirects and site/_headers as unhosted_text() gives them."""
    shutil.copytree(REPO_ROOT / "site", root / "site", dirs_exist_ok=True, symlinks=True)
    downloads = root / "site/downloads"
    if downloads.is_dir():
        for entry in downloads.iterdir():
            if HOSTED_ENTRY.fullmatch(entry.name):
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
    for relative in (REDIRECTS, HEADERS):
        (root / relative).write_bytes(unhosted_text(relative).encode("utf-8"))


def target(rest: str, source: str = "/assets/baseline/logos/aiqt-zz.svg"):
    """A rule of source, an exact path that nothing in the copy occupies, followed by rest, after the committed
    rules."""
    return append(REDIRECTS, f"{source} {rest}\n")


def break_cases() -> list[tuple]:
    """A case for each character of BREAKS between a source and a destination: the gate reads the lines of
    site/_redirects only at a line feed and refuses the character, so a destination after it cannot go unjudged."""
    return [(f"a redirect whose source and destination {name} separates",
             append(REDIRECTS, f"/foo{char}/assets/baseline/logos/aiqt-card.svg 301\n"),
             (1, BREAK.format(ord(char[0])))) for name, char in BREAKS]


def both(*faults):
    return lambda root: [fault(root) for fault in faults][-1]


def wrap(relative: str, start: str, end: str, before: str, after: str):
    """Put before ahead of the first start and after behind the first end, so the markup between sits inside."""
    return both(edit(relative, start, before + start), edit(relative, end, end + after))


def move(relative: str, start: str, end: str, before: str):
    """Move the markup from the first start up to the first end after it, so it sits just before the first before."""
    def apply(root: Path) -> None:
        path = root / relative
        text = path.read_text(encoding="utf-8")
        block = text[text.index(start):text.index(end, text.index(start))]
        text = text.replace(block, "", 1)
        path.write_text(text.replace(before, block + before, 1), encoding="utf-8")
    return apply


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


def steps_of(root: Path, relative: str) -> str:
    """The first step list of a page, from its <ol class="steps"> to the first </ol> after it."""
    text = (root / relative).read_text(encoding="utf-8")
    start = text.index(STEPS)
    return text[start:text.index("</ol>", start) + len("</ol>")]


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
            raise AssertionError(f"READING_PROBES of tools/{GATE.name} has {len(at)} lines that start with the probe "
                                 f"{name!r} and end with an expected count of 0 or 1, not exactly 1")
        line = lines[at[0]]
        lines[at[0]] = line[:-3] + ("1" if line[-3] == "0" else "0") + "),"
        path.write_text("\n".join(lines), encoding="utf-8")
    return apply


# The ChatGPT page's link to #test in its prose, its required link back to #test; dropped, its a.start is its only
# link to #test.
PROSE_TEST = '<a href="/install/#test">Test it</a>'
ONLY_START = edit(CHATGPT, PROSE_TEST, "Test it")
# A further link back to #get in a Gemini step, which the gate passes, held by the pins of a step; the inventories of
# the pins pass with it too (inventory_case_problems).
STEP_LINK = edit(GEMINI, GEMINI_STEP, GEMINI_STEP + ', from <a href="/install/#get">Get Clean Language</a>')
CASES = [
    ("the committed tree", None, 0),
    ("a family link pointing elsewhere", edit(PAGE, 'id="chatgpt" href="/install/chatgpt/"', 'id="chatgpt" href="/install/gemini/"'), 1),
    ("a family link removed", edit(PAGE, '<a class="btn inline" id="claude" href="/install/claude/">Claude</a> ', ""), 1),
    ("a family id removed", edit(PAGE, 'id="gemini" href="/install/gemini/"', 'href="/install/gemini/"'), 1),
    ("a family link duplicated", edit(PAGE, OTHER_LINK, OTHER_LINK + ' <a class="btn inline" id="copilot" href="/install/copilot/">Copilot</a>'), 1),
    ("a family link that is not a button", edit(PAGE, '<a class="btn inline" id="copilot"', '<a id="copilot"'), 1),
    # A button needs both classes, so a family link with btn alone fails.
    ("a family link with the class btn only", edit(PAGE, '<a class="btn inline" id="copilot"', '<a class="btn" id="copilot"'),
        (1, "the copilot family link is not a button (the classes btn and inline)")),
    # HTML splits class names on ASCII whitespace only: btn U+00A0 inline is 1 class, and x U+00A0 vh is not vh.
    ("a family link whose btn and inline are joined by a no-break space",
        edit(PAGE, '<a class="btn inline" id="copilot"', '<a class="btn\u00a0inline" id="copilot"'), 1),
    ("a family page heading whose 1 class joins x and vh by a no-break space", edit(CLAUDE, "<h1>", '<h1 class="x\u00a0vh">'),
        (1, "the <h1> carries the class 'x\\xa0vh'")),
    ("header.mast with a no-break space in its class on a family page",
        edit(CLAUDE, '<header class="mast">', '<header class="mast\u00a0x">'), 1),
    ("a family link with aria-current", edit(PAGE, 'id="claude" href="/install/claude/"', 'id="claude" href="/install/claude/" aria-current="page"'), 1),
    ("a family link hidden", edit(PAGE, 'id="gemini" href="/install/gemini/"', 'id="gemini" href="/install/gemini/" hidden'), 1),
    ("a family link aria-hidden", edit(PAGE, 'id="gemini" href="/install/gemini/"', 'id="gemini" href="/install/gemini/" aria-hidden="TRUE"'), 1),
    ("a family link with the class vh", edit(PAGE, '<a class="btn inline" id="gemini"', '<a class="btn inline vh" id="gemini"'), 1),
    ("the button row with the class vh", edit(PAGE, '<p><a class="btn inline" id="claude"', '<p class="vh"><a class="btn inline" id="claude"'), 1),
    ("the button row with the class only-dark",
        edit(PAGE, '<p><a class="btn inline" id="claude"', '<p class="only-dark"><a class="btn inline" id="claude"'), 1),
    ("the button row with the class skip",
        edit(PAGE, '<p><a class="btn inline" id="claude"', '<p class="skip"><a class="btn inline" id="claude"'), 1),
    ("a family link outside the button row", both(
        edit(PAGE, " " + OTHER_LINK, ""), edit(PAGE, '<p class="lbl blk">Scope</p>', f"<p>{OTHER_LINK}</p>\n" + '<p class="lbl blk">Scope</p>')), 1),
    ("a family link after Get Clean Language", both(
        edit(PAGE, " " + OTHER_LINK, ""), edit(PAGE, '<h2 id="get">Get Clean Language</h2>', f'<h2 id="get">Get Clean Language</h2>\n<p>{OTHER_LINK}</p>')), 1),
    # With the get id moved above the pick label, the h1, the label and the row stay in place, so only the order
    # check refuses.
    ("the get id moved above the pick label", both(edit(PAGE, '<h2 id="get">', "<h2>"),
        edit(PAGE, '<p class="meta">', '<p class="meta" id="get">')), (1, 'comes after the "get" id')),
    ("the h1, the pick label and the button row after the get id", both(edit(PAGE, HERO + "\n", ""),
        edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""), edit(PAGE, '<h2 id="get">Get Clean Language</h2>',
        '<h2 id="get">Get Clean Language</h2>\n' + HERO + "\n" + PICK + "\n" + ROW_LINE)), 1),
    # The opening of the page's content is pinned (the gate's BODY_OPENING, MAIN_OPENING and DOC_OPENING), so any
    # element moved or added there fails, shown or hidden, whatever its class.
    ("the h1, the pick label and the button row moved down together, still before the get id",
        both(edit(PAGE, HERO + "\n", ""), edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""),
             edit(PAGE, GET_LABEL, HERO + "\n" + PICK + "\n" + ROW_LINE + "\n" + GET_LABEL)), 1),
    ("Scope and On a phone moved above the h1", move(PAGE, SCOPE, GET_LABEL, HERO), 1),
    ("Scope and On a phone moved above the h1, their labels given the class first", both(
        move(PAGE, SCOPE, GET_LABEL, HERO), edit(PAGE, SCOPE, SCOPE.replace("lbl blk", "lbl blk first")),
        edit(PAGE, '<p class="lbl accent blk">', '<p class="lbl accent blk first">')), 1),
    ("a second label with the class first above the h1", edit(PAGE, HERO, '<p class="lbl first">Scope</p>\n' + HERO), 1),
    ("a callout without a label above the h1", edit(PAGE, HERO, '<div class="callout"><p>Note.</p></div>\n' + HERO), 1),
    ("a paragraph in main before div.wrap", edit(PAGE, MAIN, MAIN + "<p>Note.</p>\n"), 1),
    ("a paragraph between div.wrap and div.doc", edit(PAGE, '<div class="wrap"><div class="doc">',
        '<div class="wrap"><p>Note.</p><div class="doc">'), 1),
    ("a heading inside the meta paragraph", edit(PAGE, '<p class="meta">', '<p class="meta"><h2>Scope</h2>'), 1),
    ("a label inside div.rail", edit(PAGE, '<div class="rail">', '<div class="rail">' + SCOPE), 1),
    ("a heading above the h1, outside main", edit(PAGE, "<main", "<h2>Install</h2>\n<main"), 1),
    ("main opened after the h1", both(edit(PAGE, MAIN, ""), edit(PAGE, HERO + "\n", HERO + "\n" + MAIN)), 1),
    ("a label above the h1, outside main", edit(PAGE, MAIN, '<p class="lbl">Install</p>\n' + MAIN), 1),
    # The pin reads the body's elements before main, not what header.mast holds, so a hidden span in its nav passes.
    ("a vh span in the nav", edit(PAGE, '<nav class="nav" aria-label="Site">',
        '<nav class="nav" aria-label="Site"><span class="vh">Site</span>'), 0),
    # The committed pages give no h2 a class (PAGE_ATTRIBUTES), so a vh heading fails wherever it sits.
    ("a vh heading in the nav", edit(PAGE, '<nav class="nav" aria-label="Site">',
        '<nav class="nav" aria-label="Site"><h2 class="vh">Site</h2>'), (1, "a h2 carries the attribute 'class', " + NONE_GIVEN)),
    # baseline.css declares only padding-top for the class first (.lbl.first), 0.9rem at top level and 0 inside its
    # @media (max-width: 1000px) rules, so a label without it is correct.
    ("the opening label without the class first", edit(PAGE, '<p class="lbl first">Install</p>', '<p class="lbl">Install</p>'), 0),
    ("the hero's h1 hidden", edit(PAGE, HERO, HERO.replace("<h1>", '<h1 class="vh">')), (1, "the hero's h1 reads as hidden")),
    ("the hero's h1 emptied", edit(PAGE, HERO, "<h1></h1>"), (1, "the hero's h1 reads as hidden or has no text")),
    ("the pick label hidden", edit(PAGE, PICK, PICK.replace("lbl blk", "lbl blk vh")), (1, 'the "pick" label reads as hidden')),
    ("the hero's h1 with a bdo", edit(PAGE, HERO, HERO.replace("<h1>Pick", '<h1><bdo dir="rtl">Pick</bdo>')),
        (1, "the hero's h1 holds a bdo element or a dir")),
    ("the hero's h1 with a dir attribute", edit(PAGE, HERO, HERO.replace("<h1>", '<h1 dir="rtl">')),
        (1, "the hero's h1 holds a bdo element or a dir")),
    # A bidi control, a bdo or a dir can reorder the letters of the hero's h1, the pick label or a family link's label.
    ("the hero's h1 with a right-to-left override", edit(PAGE, HERO, HERO.replace("Pick the", "Pick &#x202E;the")),
        (1, "the hero's h1 holds a bidi control")),
    ("the pick label with a right-to-left override",
        edit(PAGE, PICK, PICK.replace(">Pick your AI<", ">Pick &#x202E;your AI<")), (1, 'the "pick" label holds a bidi')),
    ("the pick label with a dir attribute", edit(PAGE, PICK, PICK.replace(' id="pick"', ' id="pick" dir="rtl"')),
        (1, 'the "pick" label holds a bidi')),
    ("a family link whose label a bdo reverses",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", '><bdo dir="rtl">Claude</bdo><')),
        (1, "the claude family link's label holds a bidi")),
    ("a family link with a dir attribute", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace("<a ", '<a dir="rtl" ')),
        (1, "the claude family link's label holds a bidi")),
    ("a family link whose label holds a right-to-left override",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", ">Cla&#x202E;ude<")),
        (1, "the claude family link's label holds a bidi")),
    # No element that starts before the button row ends, shown or hidden, may be a bdo or carry dir, in any value:
    # a dir on the row or an ancestor can show the buttons in another order, and a browser may reopen a formatting
    # element that an end tag closed out of order, with its dir, around the later links.
    ("a family link beside a bdo in a hidden span",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><span>Claude</span><span hidden><bdo>x</bdo></span><")),
        (1, ROW_DIR)),
    ("the button row with a dir attribute", edit(PAGE, ROW, ROW.replace("<p>", '<p dir="rtl">')), (1, ROW_DIR)),
    ("div.doc with a dir attribute", edit(PAGE, '<div class="doc">', '<div class="doc" dir="rtl">'), (1, ROW_DIR)),
    ("div.wrap with dir=auto", edit(PAGE, '<div class="wrap">', '<div class="wrap" dir="auto">'), (1, ROW_DIR)),
    ("main with a dir attribute", edit(PAGE, MAIN, '<main id="main-content" dir="rtl">\n'), (1, ROW_DIR)),
    ("the body with a dir attribute", edit(PAGE, "<body>", '<body dir="rtl">'), (1, ROW_DIR)),
    ("the html element with dir=ltr", edit(PAGE, '<html lang="en"', '<html dir="ltr" lang="en"'), (1, ROW_DIR)),
    ("a bdo around the body", edit(PAGE, "<body>", "<bdo><body>"), (1, ROW_DIR)),
    ("the title with a dir attribute", edit(PAGE, "<title>", '<title dir="rtl">'), (1, ROW_DIR)),
    ("the skip link, hidden, with a dir attribute", edit(PAGE, '<a class="skip"', '<a class="skip" dir="rtl"'), (1, ROW_DIR)),
    ("header.mast with a dir attribute", edit(PAGE, '<header class="mast">', '<header class="mast" dir="rtl">'),
        (1, ROW_DIR)),
    ("the site navigation with a dir attribute",
        edit(PAGE, '<nav class="nav" aria-label="Site">', '<nav class="nav" aria-label="Site" dir="rtl">'), (1, ROW_DIR)),
    ("the opening label with a dir attribute",
        edit(PAGE, '<p class="lbl first">Install</p>', '<p class="lbl first" dir="rtl">Install</p>'), (1, ROW_DIR)),
    ("p.meta with a dir attribute", edit(PAGE, '<p class="meta">', '<p class="meta" dir="rtl">'), (1, ROW_DIR)),
    ("the rail image with a dir attribute", edit(PAGE, '<img class="rail-logo"', '<img dir="rtl" class="rail-logo"'),
        (1, ROW_DIR)),
    ("a b with dir closed out of order in a hidden span in a family link",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", '>Claude<span hidden><b dir="rtl"></span><')), (1, ROW_DIR)),
    # A browser may add the attributes of a later html or body start tag to the page's own element.
    ("a later body start tag with a dir attribute", edit(PAGE, "</main>", '</main><body dir="rtl">'), (1, PAGE_DIR)),
    # The class pin reads the page's own html and body; a browser may add a later tag's attributes to them, so a later
    # html or body start tag may carry none.
    ("a later body start tag with a class", edit(PAGE, "</main>", '</main><body class="fresh">'), (1, LATER_TAG)),
    ("a later html start tag with a class on a family page", edit(CLAUDE, "</main>", '</main><html class="fresh">'),
        (1, LATER_TAG)),
    ("a later body start tag with no attribute", edit(PAGE, "</main>", "</main><body>"), 0),
    # Nor may an html or body start tag that is not an ancestor of every checked element, as the parser holds it open,
    # carry any, the first of each included: on a page whose opening body is gone, a browser may open the body itself.
    ("a family page whose opening body is gone, with a later body start tag with data-preset",
        both(edit(CHATGPT, "<body>\n", ""), edit(CHATGPT, "</main>", "</main><body data-preset>")), (1, NOT_ANCESTOR)),
    ("a family page whose opening body is gone, with a later body start tag with a class",
        both(edit(CHATGPT, "<body>\n", ""), edit(CHATGPT, "</main>", '</main><body class="fresh">')), (1, NOT_ANCESTOR)),
    ("a family page whose opening body is gone, with a later body start tag with no attribute",
        both(edit(CHATGPT, "<body>\n", ""), edit(CHATGPT, "</main>", "</main><body>")), 0),
    # With its opening html start tag gone, a page's head is not html > head, which check 6 refuses, and a later html
    # start tag with an attribute is not an ancestor of every checked element, which check 8 refuses.
    ("the install page whose opening html is gone, with a later html start tag with a class",
        both(edit(PAGE, HTML, ""), edit(PAGE, "</main>", '</main><html class="fresh">')), (1, NOT_ANCESTOR)),
    ("a family page whose opening html is gone, with a later html start tag with a class",
        both(edit(GEMINI, HTML, ""), edit(GEMINI, "</main>", '</main><html class="fresh">')), (1, NOT_ANCESTOR)),
    # Without the doctype a browser may match class names without regard to case; the class pin and the rule pin do not.
    ("the install page without its doctype", edit(PAGE, DOCTYPE, ""), (1, NO_DOCTYPE)),
    ("a family page without its doctype", edit(CHATGPT, DOCTYPE, ""), (1, NO_DOCTYPE)),
    ("the pick label emptied", edit(PAGE, PICK, PICK.replace(">Pick your AI<", "><")),
        (1, 'the "pick" label has no text that reads as visible')),
    ("the pick label of only U+200B", edit(PAGE, PICK, PICK.replace(">Pick your AI<", ">" + chr(0x200B) + "<")),
        (1, 'the "pick" label has no text that reads as visible')),
    # Text sitting directly in div.doc, div.wrap, main or the body above the button row fails as an element does.
    ("bare text between the pick label and the button row", edit(PAGE, PICK, PICK + "\nChoose one."),
        (1, "text sits directly in the body, main, div.wrap or div.doc")),
    ("bare text above the h1", edit(PAGE, HERO, "Note.\n" + HERO), (1, "text sits directly in the body")),
    ("bare text in main before div.wrap", edit(PAGE, MAIN, MAIN + "Note.\n"), (1, "text sits directly in the body")),
    ("bare text in the body before main", edit(PAGE, "<main", "Note.\n<main"), (1, "text sits directly in the body")),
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
    ("a blank line between the pick label and the button row", edit(PAGE, PICK, PICK + "\n \n"), 0),
    ("bare text right after the button row", edit(PAGE, ROW_END, ROW_END + "Note."), 0),
    # A browser may add the attributes of a later html or body start tag to the page's own element, so the gate reads
    # a hiding one as hiding the h1 and the label whose text the parser has already read as visible.
    ("the hero's h1 hidden by a later body start tag", edit(PAGE, "</main>", "</main><body hidden>"),
        (1, "the hero's h1 reads as hidden")),
    ("the pick label hidden by a later html start tag", edit(PAGE, "</main>", '</main><html class="vh">'),
        (1, 'the "pick" label reads as hidden')),
    ("the pick label without the class lbl", edit(PAGE, PICK, PICK.replace("lbl blk", "blk")), 1),
    # div.doc then holds only the pinned opening's first 2 elements; the gate must say so, not crash.
    ("div.doc closed after the h1", edit(PAGE, HERO, HERO + '</div><div class="doc">'),
        (1, "the opening of the page's content is not")),
    ("main replaced by a div", both(edit(PAGE, MAIN, '<div id="main-content">\n'), edit(PAGE, "</main>", "</div>")), 1),
    ("the pick label without its id, beside an id elsewhere", both(edit(PAGE, PICK, PICK.replace(' id="pick"', "")),
        edit(PAGE, SCOPE, SCOPE.replace('">', '" id="pick">'))), (1, 'does not carry the "pick" id')),
    # The pick id on a paragraph that is not a label, moved with the button row above the h1.
    ("the pick paragraph without its label class and the button row moved above the h1", both(
        edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""),
        edit(PAGE, HERO, PICK.replace('class="lbl blk" ', "") + "\n" + ROW_LINE + "\n" + HERO)), 1),
    ("the button row moved down, still before the get id", both(edit(PAGE, ROW_LINE + "\n", ""),
        edit(PAGE, '<p class="lbl sec">Get Clean Language</p>', ROW_LINE + '\n<p class="lbl sec">Get Clean Language</p>')), 1),
    # Moved together below Scope and On a phone, the label and the row pass every other check.
    ("the pick label and the button row moved down together, still before the get id",
        both(edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""), edit(PAGE, '<p class="lbl sec">Get Clean Language</p>',
             PICK + "\n" + ROW_LINE + '\n<p class="lbl sec">Get Clean Language</p>')), 1),
    ("the pick label and the button row moved above the h1",
        both(edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""), edit(PAGE, HERO, PICK + "\n" + ROW_LINE + "\n" + HERO)), 1),
    # The gate must say that the h1 is missing: a crash on the missing h1 also exits 1.
    ("the install page with no h1 and no label above the pick label", both(edit(PAGE, '<p class="lbl first">Install</p>',
        "<p>Install</p>"), edit(PAGE, HERO, "<p>Pick the AI you use and follow the steps</p>")), (1, "the page has no h1")),
    # Nothing may sit between the pick label and the row, shown or hidden.
    ("a paragraph without a label between the pick label and the button row", edit(PAGE, PICK, PICK + "\n<p>Choose one.</p>"), 1),
    ("a vh heading between the pick label and the button row", edit(PAGE, PICK, PICK + '\n<h2 class="vh">Pick</h2>'), 1),
    ("a family link with no label", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><")), 1),
    ("a family link whose only label is in a hidden span",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><span hidden>Claude</span><")), 1),
    ("a family link whose only label is in a vh span",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", '><span class="vh">Claude</span><')), 1),
    ("a family link labelled only with U+200B", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", ">" + chr(0x200B) + "<")), 1),
    ("a family link labelled only with &nbsp;", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", ">&nbsp;<")), 1),
    ("a family link whose label is in a later link", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><a>Claude</a><")), 1),
    ("a family link whose label follows a later link", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><a></a>Claude<")), 1),
    ("a family link whose only label is a structured-data script", edit(PAGE, CLAUDE_LINK,
        CLAUDE_LINK.replace(">Claude<", '><script type="application/ld+json">"Claude"</script><')), 1),
    # A browser may render the content of each only as fallback or in a control, so it hides here.
    *[(f"a family link whose only label is in {tag}",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", f"><{tag}>Claude</{tag}><")), 1)
        for tag in ("audio", "canvas", "meter", "object", "progress", "select", "video")],
    # Check 5 refuses each of these, whose text a browser might not render.
    ("a family link whose only label is in a style element",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><style>Claude</style><")), 1),
    ("a family link whose only label is in an SVG desc",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><svg><desc>Claude</desc></svg><")), 1),
    # The committed pages put no element inside a family link (TAG_PIN).
    ("a family link whose label is in a span", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><span>Claude</span><")),
        (1, "a span inside a family link is a span, " + TAG_GIVEN)),
    ("a family link with a label and a hidden span",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", '>Claude<span class="vh"> setup</span><')), (1, PINNED)),
    ("the family links out of order", both(
        edit(PAGE, 'id="claude" href="/install/claude/">Claude', 'id="tmp" href="/install/claude/">Claude'),
        edit(PAGE, 'id="chatgpt" href="/install/chatgpt/">ChatGPT', 'id="claude" href="/install/claude/">ChatGPT'),
        edit(PAGE, 'id="tmp" href="/install/claude/">Claude', 'id="chatgpt" href="/install/chatgpt/">Claude')), 1),
    ("data-picker reintroduced", edit(PAGE, '<p class="lbl first">', '<p data-picker class="lbl first">'), 1),
    ("data-family-link reintroduced", edit(PAGE, '<a class="btn inline" id="claude"', '<a class="btn inline" data-family-link="claude" id="claude"'), 1),
    ("data-family-section on a family page", edit(COPILOT, '<p class="lbl first">', '<p data-family-section="copilot" class="lbl first">'), 1),
    ("a picker reset on a family page", edit(GEMINI, "</main>", '<button class="btn" type="button" data-picker-reset hidden>x</button></main>'), 1),
    ("the assurance id removed", edit(PAGE, '<h2 id="assurance">', "<h2>"), 1),
    ("the get id renamed", edit(PAGE, '<h2 id="get">', '<h2 id="cl-get">'), 1),
    ("the pick id removed", edit(PAGE, 'id="pick"', 'id="pick-gone"'), 1),
    ("the technical id removed", edit(PAGE, '<h2 id="technical">', "<h2>"), 1),
    ("a duplicate id on the install page", edit(PAGE, '<h2 id="spelling">', '<h2 id="spelling"><span id="test"></span>'), 1),
    # A browser with scripting on may render no markup inside noscript, so neither an id nor a link there counts.
    ("the test id only inside a noscript", both(
        edit(PAGE, '<h2 id="test">', "<h2>"), edit(PAGE, "</main>", '<noscript><span id="test"></span></noscript></main>')), 1),
    ("a duplicate id on a family page", edit(CHATGPT, '<p class="verified">', '<p class="verified" id="main-content">'), 1),
    ("a family page missing", remove(GEMINI), 3),
    ("a family page with no setup steps", edit(CLAUDE, '<ol class="steps">', "<ol>"), 1),
    ("a family page with an empty step list", edit(OTHER, STEPS, STEPS + "</ol><ol>"), 1),
    # Copilot's second step list keeps its steps, so each list must have a step, not only the page.
    ("a family page step list whose 1 setup step is empty",
        lambda root: edit(COPILOT, steps_of(root, COPILOT), STEPS + "<li><span></span></li></ol>")(root), 1),
    ("a family page whose steps are only in a hidden li",
        lambda root: edit(OTHER, steps_of(root, OTHER), STEPS + "<li hidden><span>Save the file.</span></li></ol>")(root), 1),
    # Text in a list inside a step counts for that step too, unless it is hidden; but the committed pages put no list
    # inside a step (TAG_PIN), and a step list inside a step carries a class that they do not give an ol there
    # (CLASS_PIN).
    ("a family page step whose only text is in a nested list", lambda root: edit(OTHER, steps_of(root, OTHER),
        STEPS + "<li><ol><li>Save the file.</li></ol></li></ol>")(root), (1, "an ol inside a step is an ol, " + TAG_GIVEN)),
    ("a family page step whose only text is hidden in a nested list", lambda root: edit(OTHER, steps_of(root, OTHER),
        STEPS + "<li><ol><li><span hidden>Save the file.</span></li></ol></li></ol>")(root), 1),
    ("a family page step list nested in a step", lambda root: edit(OTHER, steps_of(root, OTHER),
        STEPS + "<li>" + STEPS + "<li>Save the file.</li></ol></li></ol>")(root),
        (1, "an ol inside a step list carries the class 'steps'")),
    # Each checked element, each of its ancestors and each element it holds carries only the classes the committed
    # pages give it there (the gate's CLASS_PIN), so that no stylesheet rule outside the rule pin reaches it by a class.
    ("the hero's h1 with a class", edit(PAGE, HERO, HERO.replace("<h1>", '<h1 class="fresh">')),
        (1, "the hero's h1 carries the class 'fresh'")),
    ("the pick label with a further class", edit(PAGE, PICK, PICK.replace("lbl blk", "lbl blk fresh")),
        (1, "the \"pick\" label carries the class 'fresh'")),
    ("the button row with a class", edit(PAGE, ROW, ROW.replace("<p>", '<p class="fresh">')),
        (1, "the paragraph of family links carries the class 'fresh'")),
    ("a family link with a further class", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace("btn inline", "btn inline fresh")),
        (1, "a family link carries the class 'fresh'")),
    ("div.doc with a further class", edit(PAGE, '<div class="doc">', '<div class="doc fresh">'),
        (1, "a div around the hero's h1 carries the class 'fresh'")),
    ("a family link whose label is in a span with a class",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", '><span class="fresh">Claude</span><')),
        (1, "a span inside a family link carries the class 'fresh'")),
    ("a family page heading with a class", edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1 class="fresh">ChatGPT</h1>'),
        (1, "the <h1> carries the class 'fresh'")),
    ("a family page heading in a section with a class",
        wrap(CHATGPT, "<h1>", "</h1>", '<section class="fresh">', "</section>"),
        (1, "a section around the <h1> carries the class 'fresh'")),
    ("a family page heading naming its family in a span with a class",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1><span class="fresh">ChatGPT</span></h1>'),
        (1, "a span inside the <h1> carries the class 'fresh'")),
    ("a family page verified line with a further class", edit(GEMINI, '<p class="verified">', '<p class="verified fresh">'),
        (1, "a verified line carries the class 'fresh'")),
    ("a family page step list with a further class", edit(CLAUDE, STEPS, '<ol class="steps fresh">'),
        (1, "a step list carries the class 'fresh'")),
    ("a family page step with a class", edit(OTHER, STEPS + "<li>", STEPS + '<li class="fresh">'),
        (1, "a step carries the class 'fresh'")),
    # The pins hold, for each target, the required link back, which on each committed page is a link with no class in
    # a paragraph, so each of these changes the ChatGPT page's link to #test in its prose; a change to its a.start, a
    # further link, passes, and its a.start alone, with the class start, fails the pins of a link back.
    ("a family page link back with a class", edit(CHATGPT, PROSE_TEST, PROSE_TEST.replace("<a ", '<a class="fresh" ')),
        (1, "a link back carries the class 'fresh'")),
    ("a family page further link back with a further class",
        edit(CHATGPT, '<a class="start" href="/install/#test">', '<a class="start fresh" href="/install/#test">'), 0),
    ("a family page whose only link back to #test is its a.start", ONLY_START,
        (1, "a link back carries the class 'start'")),
    ("a family page link back holding a span", edit(CHATGPT, PROSE_TEST, PROSE_TEST.replace(">Test it<", "><span>Test it</span><")),
        (1, "a span inside a link back is a span, " + TAG_GIVEN)),
    # The committed pages also put a link with no class in a paragraph in a div.callout, which the pins of a link back
    # allow: with the ChatGPT page's link to #get in its prose gone, the 1 in its callout is its required link back.
    ("a family page whose link back to #get sits in a callout",
        edit(CHATGPT, '<a href="/install/#get">Get Clean Language</a>.</p>', "Get Clean Language.</p>"), 0),
    # Nor may any of them carry an attribute that a pinned rule names (the gate's RULE_ATTRIBUTES): the print rules of
    # baseline.css set display: none for [data-preset] and [data-col-toggles].
    ("a family page heading with data-preset", edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1 data-preset>ChatGPT</h1>"),
        (1, "the <h1> carries the attribute 'data-preset', " + RULE_NAMED)),
    ("div.doc with data-col-toggles", edit(PAGE, '<div class="doc">', '<div class="doc" data-col-toggles>'),
        (1, "a div around the hero's h1 carries the attribute 'data-col-toggles', " + RULE_NAMED)),
    ("a family link whose label is in a span with data-preset",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", '><span data-preset="x">Claude</span><')),
        (1, "a span inside a family link carries the attribute 'data-preset', " + RULE_NAMED)),
    # Nor any other attribute that the committed pages do not give that element there (the gate's ATTRIBUTE_PIN): a
    # presentation attribute can colour, size or move it with no stylesheet change, whatever element carries it.
    ("a family page heading with an attribute no pinned rule names",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1 data-note="x">ChatGPT</h1>'),
        (1, "the <h1> carries the attribute 'data-note', " + GIVEN)),
    ("a family page heading in a font with the light background colour",
        wrap(CHATGPT, "<h1>", "</h1>", '<font color="#f6f4e7">', "</font>"),
        (1, "a font around the <h1> carries the attribute 'color', " + GIVEN)),
    # Nor any tag that the committed pages do not give an element there (the gate's TAG_PIN), with or without a class
    # or an attribute: a font or a marquee around a family page's h1, and a div or a bdi in a family link.
    ("a family page heading in a font with no attribute", wrap(CHATGPT, "<h1>", "</h1>", "<font>", "</font>"),
        (1, "a font around the <h1> is a font, " + TAG_GIVEN)),
    ("a family page heading in a marquee", wrap(CHATGPT, "<h1>", "</h1>", "<marquee>", "</marquee>"),
        (1, "a marquee around the <h1> is a marquee, " + TAG_GIVEN)),
    ("a div inside a family link", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><div>Claude</div><")),
        (1, "a div inside a family link is a div, " + TAG_GIVEN)),
    ("a family link label in a bdi", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><bdi>Claude</bdi><")),
        (1, "a bdi inside a family link is a bdi, " + TAG_GIVEN)),
    ("a step list holding a span, as committed", lambda root: edit(OTHER, steps_of(root, OTHER),
        STEPS + "<li><span>Save the file.</span></li></ol>")(root), 0),
    # Nor, on any element of the 6 pages, checked or not, an attribute that the committed pages give no element of
    # its tag (the gate's PAGE_ATTRIBUTES): a presentation attribute can size a box that moves a checked element.
    ("the rail's img with a height", edit(PAGE, '<div class="rail"><img ', '<div class="rail"><img height="3000" '),
        (1, "an img carries the attribute 'height', " + NONE_GIVEN)),
    ("a dir attribute on the label after the button row", edit(PAGE, SCOPE, SCOPE.replace('">', '" dir="rtl">')),
        (1, "a p carries the attribute 'dir', " + NONE_GIVEN)),
    ("a family page with a dir attribute on a label after its heading", edit(CHATGPT,
        '<p class="lbl accent blk">Team', '<p class="lbl accent blk" dir="rtl">Team'),
        (1, "a p carries the attribute 'dir', " + NONE_GIVEN)),
    ("a family page step list after <span hidden><div></span>", edit(OTHER, STEPS, "<span hidden><div></span>" + STEPS),
        (1, "a span carries the attribute 'hidden', " + NONE_GIVEN)),
    ("a family page step list after <p><div hidden></p>", edit(OTHER, STEPS, "<p><div hidden></p>" + STEPS),
        (1, "a div carries the attribute 'hidden', " + NONE_GIVEN)),
    ("an unknown element with an attribute below the steps", edit(OTHER, "</main>", '<x-note data-x="1"></x-note></main>'),
        (1, "a x-note carries the attribute 'data-x', " + NONE_GIVEN)),
    ("a nav link with a target, as committed pages give an a", edit(PAGE, '<a href="/standard/"', '<a target="_self" href="/standard/"'), 0),
    ("the body with bgcolor around a family page heading", edit(GEMINI, "<body>", '<body bgcolor="#f6f4e7">'),
        (1, "a body around the <h1> carries the attribute 'bgcolor', " + GIVEN)),
    ("div.doc with bgcolor around the hero's h1", edit(PAGE, '<div class="doc">', '<div class="doc" bgcolor="#000">'),
        (1, "a div around the hero's h1 carries the attribute 'bgcolor', " + GIVEN)),
    ("the pick label with align", edit(PAGE, PICK, PICK.replace('id="pick"', 'id="pick" align="right"')),
        (1, "the \"pick\" label carries the attribute 'align', " + GIVEN)),
    ("a family link with a title", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace('id="claude"', 'id="claude" title="x"')),
        (1, "a family link carries the attribute 'title', " + GIVEN)),
    ("a family page step list in a table with a width",
        wrap(COPILOT, STEPS, "</ol>", '<table width="1"><tr><td>', "</td></tr></table>"),
        (1, "a table around a step list carries the attribute 'width', " + GIVEN)),
    ("a family page link back with a target", edit(CHATGPT, PROSE_TEST, PROSE_TEST.replace("<a ", '<a target="_x" ')),
        (1, "a link back carries the attribute 'target', " + GIVEN)),
    ("a family page step with a link to the downloads with an id",
        edit(OTHER, '<a href="/instructions/">instructions page', '<a href="/instructions/" id="fresh">instructions page'),
        (1, "an a inside a step carries the attribute 'id', " + GIVEN)),
    # A hidden step, and a dir on a verified line, which a browser can show in another order, each fail as an attribute
    # that the committed pages do not give that element.
    ("a family page with 1 setup step hidden", edit(OTHER, STEPS + "<li>", STEPS + "<li hidden>"),
        (1, "a step carries the attribute 'hidden', " + GIVEN)),
    ("a family page with a dir attribute on its verified line",
        edit(CHATGPT, '<p class="verified">', '<p class="verified" dir="ltr">'),
        (1, "a verified line carries the attribute 'dir', " + GIVEN)),
    ("a family page step list hidden", edit(OTHER, '<ol class="steps">', '<ol class="steps" hidden>'), 1),
    ("a family page step list with the class vh", edit(CHATGPT, '<ol class="steps">', '<ol class="steps vh">'), 1),
    ("a family page step list with the class only-dark", edit(COPILOT, '<ol class="steps">', '<ol class="steps only-dark">'), 1),
    ("a family page step list with the class skip", edit(CLAUDE, '<ol class="steps">', '<ol class="skip steps">'), 1),
    ("a family page with no verified line", edit(COPILOT, '<p class="verified">', "<p>"), 1),
    ("a family page verified line with the class vh", edit(GEMINI, '<p class="verified">', '<p class="verified vh">'), 1),
    ("a family page heading hidden", edit(CLAUDE, "<h1>", '<h1 class="vh">'), 1),
    ("a family page heading inside a vh wrapper", both(
        edit(COPILOT, "<h1>", '<div class="vh"><h1>'), edit(COPILOT, "</h1>", "</h1></div>")), 1),
    ("a family page heading with the class visually-hidden", edit(OTHER, "<h1>", '<h1 class="visually-hidden">'), 1),
    ("a family page heading whose classes only contain vh", edit(CLAUDE, "<h1>", '<h1 class="vhx pre-vh">'), (1, PINNED)),
    ("a family page heading with the class only-dark", edit(CLAUDE, "<h1>", '<h1 class="only-dark">'), 1),
    ("a family page heading with the class skip", edit(GEMINI, "<h1>", '<h1 class="skip">'), 1),
    ("a family page heading whose classes only contain only-dark or skip", edit(CHATGPT, "<h1>", '<h1 class="only-darker skip-link">'),
        (1, PINNED)),
    ("a family page heading emptied", edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1>\u200b</h1>"), 1),
    ("a family page heading naming another family", edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1>Gemini</h1>"), 1),
    ("a family page heading naming its family only in a vh span",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1>Setup<span class="vh"> ChatGPT</span></h1>'), 1),
    ("the Claude and ChatGPT family pages swapped", swap(CLAUDE, CHATGPT), 1),
    # The committed pages put no element inside a family page's h1 (TAG_PIN), so a span or a br there fails.
    ("a family page heading naming its family in a span", edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1><span>ChatGPT</span></h1>"),
        (1, "a span inside the <h1> is a span, " + TAG_GIVEN)),
    # The name is compared without regard to case, with U+0000 and ZERO_WIDTH but U+00A0 deleted, and each run of
    # whitespace, U+00A0 included, and each br that no element hides read as a space.
    ("a family page heading naming its family in another case",
        edit(OTHER, "<h1>Other AI systems</h1>", "<h1>Other AI Systems</h1>"), 0),
    ("a family page heading naming its family with a soft hyphen", edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1>Chat&shy;GPT</h1>"), 0),
    ("a family page heading naming its family across a br",
        edit(OTHER, "<h1>Other AI systems</h1>", "<h1>Other AI<br>systems</h1>"), (1, "a br inside the <h1> is a br, " + TAG_GIVEN)),
    ("a family page heading naming its family across a no-break space",
        edit(OTHER, "<h1>Other AI systems</h1>", "<h1>Other AI\u00a0systems</h1>"), 0),
    ("a family page heading naming its family with U+034F inside it",
        edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1>Chat\u034fGPT</h1>"), 1),
    ("a family page heading joining its family's name across a hidden br",
        edit(OTHER, "<h1>Other AI systems</h1>", "<h1>Other AI<br hidden>systems</h1>"), 1),
    # The gate reads </br> as <br>, as a browser may.
    ("a family page heading naming its family across </br>",
        edit(OTHER, "<h1>Other AI systems</h1>", "<h1>Other AI</br>systems</h1>"), (1, "a br inside the <h1> is a br, " + TAG_GIVEN)),
    ("a family page heading joining its family's name across </br> in a hidden span",
        edit(OTHER, "<h1>Other AI systems</h1>", "<h1>Other AI<span hidden></br></span>systems</h1>"), 1),
    # A bidi control can show the name's letters in another order: Chat, U+202E, GPT and U+202C may show "ChatTPG".
    ("a family page heading whose name a right-to-left override reorders",
        edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1>Chat&#x202E;GPT&#x202C;</h1>"), (1, "holds a bidi control")),
    *[(f"a family page heading naming its family beside U+{code:04X}",
        edit(CHATGPT, "<h1>ChatGPT</h1>", f"<h1>ChatGPT{chr(code)}</h1>"), (1, "holds a bidi control"))
        for code in (0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A))],
    ("a family page heading naming its family beside a bidi control in a hidden span",
        edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1>ChatGPT<span hidden>" + chr(0x202E) + "</span></h1>"),
        (1, "a span inside the <h1> carries the attribute 'hidden', " + GIVEN)),
    # A bdo or a dir attribute can reorder the letters too: <bdo dir="rtl">GPT</bdo> may show "TPG".
    ("a family page heading whose name a bdo reverses in part",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1>Chat<bdo dir="rtl">GPT</bdo></h1>'), (1, "holds a bdo element or a dir")),
    ("a family page heading whose name a bdo reverses whole",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1><bdo dir="rtl">ChatGPT</bdo></h1>'), (1, "holds a bdo element or a dir")),
    ("a family page heading with a bdo and no dir",
        edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1>Chat<bdo>GPT</bdo></h1>"), (1, "holds a bdo element or a dir")),
    ("a family page heading with a dir attribute on a span inside it",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1>Chat<span dir="rtl">GPT</span></h1>'), (1, "holds a bdo element or a dir")),
    ("a family page heading with a dir attribute", edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1 dir="ltr">ChatGPT</h1>'),
        (1, "holds a bdo element or a dir")),
    # As on /install/, no element that starts before the h1 ends, shown or hidden, may be a bdo or carry dir.
    ("a family page heading naming its family beside a bdo in a hidden span",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1>ChatGPT<span hidden><bdo dir="rtl">x</bdo></span></h1>'), (1, H1_DIR)),
    ("a family page heading inside a bdo", wrap(OTHER, "<h1>", "</h1>", "<bdo>", "</bdo>"), (1, H1_DIR)),
    ("a family page's div.doc with a dir attribute", edit(CHATGPT, '<div class="doc">', '<div class="doc" dir="rtl">'),
        (1, H1_DIR)),
    ("a family page's main with a dir attribute", edit(GEMINI, MAIN, '<main id="main-content" dir="rtl">\n'), (1, H1_DIR)),
    ("a family page's body with a dir attribute", edit(CLAUDE, "<body>", '<body dir="rtl">'), (1, H1_DIR)),
    ("a family page's opening label with a dir attribute",
        edit(COPILOT, '<p class="lbl first">', '<p class="lbl first" dir="rtl">'), (1, H1_DIR)),
    ("a b with dir closed out of order before a family page heading",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<p><b dir="rtl"></p><h1>ChatGPT</h1>'), (1, H1_DIR)),
    ("a later html start tag with a dir attribute on a family page", edit(OTHER, "</main>", '</main><html dir="rtl">'),
        (1, PAGE_DIR)),
    ("a family page inside a hidden wrapper", edit(GEMINI, '<div class="doc">', '<div class="doc" inert>'), 1),
    ("the button row with popover", edit(PAGE, ROW, '<p popover><a class="btn inline" id="claude"'), 1),
    ("the button row inside a dialog without open", wrap(PAGE, ROW, ROW_END, "<dialog>", "</dialog>"), 1),
    ("the button row inside a closed details", wrap(PAGE, ROW, ROW_END, "<details><summary>Pick</summary>", "</details>"), 1),
    ("the button row inside a datalist", wrap(PAGE, ROW, ROW_END, "<datalist>", "</datalist>"), 1),
    ("the button row inside a noscript", wrap(PAGE, ROW, ROW_END, "<noscript>", "</noscript>"), 1),
    ("the button row inside an rp", wrap(PAGE, ROW, ROW_END, "<rp>", "</rp>"), 1),
    ("the button row inside a title", wrap(PAGE, ROW, ROW_END, "<title>", "</title>"), 1),
    ("the button row with data-popover", edit(PAGE, ROW, '<p data-popover><a class="btn inline" id="claude"'),
        (1, "the paragraph of family links carries the attribute 'data-popover', " + GIVEN)),
    # The pin refuses a dialog around the whole row, so the label of 1 link sits in it.
    ("a family link whose label is in an open dialog",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><dialog open>Claude</dialog><")),
        (1, "a dialog inside a family link carries the attribute 'open', " + GIVEN)),
    ("a family page heading with popover", edit(CLAUDE, "<h1>", '<h1 popover="manual">'), 1),
    ("a family page heading inside a dialog without open", wrap(CHATGPT, "<h1>", "</h1>", "<dialog>", "</dialog>"), 1),
    ("a family page heading inside a closed details", wrap(GEMINI, "<h1>", "</h1>", "<details>", "</details>"), 1),
    ("a family page heading inside a datalist", wrap(COPILOT, "<h1>", "</h1>", "<datalist>", "</datalist>"), 1),
    ("a family page heading inside a noscript", wrap(OTHER, "<h1>", "</h1>", "<noscript>", "</noscript>"), 1),
    ("a family page heading inside an rp", wrap(CLAUDE, "<h1>", "</h1>", "<rp>", "</rp>"), 1),
    ("a family page heading inside a title", wrap(CHATGPT, "<h1>", "</h1>", "<title>", "</title>"), 1),
    # The committed pages put no details or summary around a family page's h1 (TAG_PIN).
    ("a family page heading in the summary of a closed details",
        wrap(GEMINI, "<h1>", "</h1>", "<details><summary>", "</summary><p>More</p></details>"),
        (1, "a summary around the <h1> is a summary, " + TAG_GIVEN)),
    ("a family page heading after the summary of a closed details",
        wrap(COPILOT, "<h1>", "</h1>", "<details><summary>More</summary>", "</details>"), 1),
    ("a family page heading inside an open dialog", wrap(OTHER, "<h1>", "</h1>", '<dialog open="">', "</dialog>"),
        (1, "a dialog around the <h1> carries the attribute 'open', " + GIVEN)),
    ("a family page step list with popover", edit(OTHER, STEPS, '<ol class="steps" popover>'), 1),
    ("a family page step list inside a dialog without open", wrap(OTHER, STEPS, "</ol>", "<dialog>", "</dialog>"), 1),
    ("a family page step list inside a closed details",
        wrap(OTHER, STEPS, "</ol>", "<details><summary>Steps</summary>", "</details>"), 1),
    ("a family page step list inside a datalist", wrap(OTHER, STEPS, "</ol>", "<datalist>", "</datalist>"), 1),
    ("a family page step list inside a noscript", wrap(OTHER, STEPS, "</ol>", "<noscript>", "</noscript>"), 1),
    ("a family page step list inside an rp", wrap(OTHER, STEPS, "</ol>", "<rp>", "</rp>"), 1),
    ("a family page step list inside a title", wrap(OTHER, STEPS, "</ol>", "<title>", "</title>"), 1),
    ("a family page step list inside a template", wrap(OTHER, STEPS, "</ol>", "<template>", "</template>"), 1),
    ("a family page step list hidden until found", edit(OTHER, STEPS, '<ol class="steps" hidden="until-found">'), 1),
    ("a family page step list inside an open details",
        wrap(OTHER, STEPS, "</ol>", "<details open><summary>Steps</summary>", "</details>"),
        (1, "a details around a step list carries the attribute 'open', " + GIVEN)),
    ("a family page step list with data-popover", edit(OTHER, STEPS, '<ol class="steps" data-popover="auto">'),
        (1, "a step list carries the attribute 'data-popover', " + GIVEN)),
    # The gate ignores "/>" on an element that is not void, as a browser may, but for an svg and a shape (SVG_SHAPES)
    # directly in an svg, so each of these stays open and hides what follows.
    ("the button row after <div hidden/>", edit(PAGE, ROW, "<div hidden/>" + ROW), 1),
    ('the button row after <div class="vh"/>', edit(PAGE, ROW, '<div class="vh"/>' + ROW), 1),
    ("the button row after <details/>", edit(PAGE, ROW, "<details/>" + ROW), 1),
    # The button row holds only the family links and the whitespace between them, so any other element or text in
    # it fails, a br included; a family page case below keeps a void <img/> from holding what follows, and another
    # refuses a <br/>, a tag that the committed pages do not use (PAGE_TAGS).
    ("the button row with <br/> after its first link", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK + "<br/>"),
        (1, "holds the elements")),
    ("a div between 2 family links", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK + "<div></div>"), (1, "holds the elements")),
    ("a heading opening the button row's paragraph", edit(PAGE, ROW, '<p><h2>Pick</h2><a class="btn inline" id="claude"'),
        (1, "holds the elements")),
    ("an h2 between 2 family links", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK + "<h2>Pick</h2>"), (1, "holds the elements")),
    ("text between 2 family links", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK + " or "),
        (1, "text other than whitespace sits directly in the paragraph of family links")),
    ("a family page step list after <div hidden/>", edit(OTHER, STEPS, "<div hidden/>" + STEPS), 1),
    ('a family page step list after <div class="vh"/>', edit(GEMINI, STEPS, '<div class="vh"/>' + STEPS), 1),
    ("a family page step list after <details/>", edit(COPILOT, STEPS, "<details/>" + STEPS), 1),
    ("a family page step list after <br/>", edit(CLAUDE, STEPS, "<br/>" + STEPS), (1, "the page holds a br, " + PAGE_TAG)),
    ('a family page step list after <img alt=""/>', edit(CLAUDE, STEPS, '<img alt=""/>' + STEPS), 0),
    ("a family page heading whose only text is in a hidden span",
        edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1><span hidden>ChatGPT</span></h1>"), 1),
    ("a family page heading whose only text is a structured-data script",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1><script type="application/ld+json">"ChatGPT"</script></h1>'), 1),
    ("a family page heading whose only text is a MathML annotation", edit(CHATGPT, "<h1>ChatGPT</h1>",
        "<h1><math><semantics><mi></mi><annotation>ChatGPT</annotation></semantics></math></h1>"), 1),
    ("a family page heading with visible text and a hidden span",
        edit(CHATGPT, "<h1>ChatGPT</h1>", '<h1>ChatGPT<span class="vh"> setup</span></h1>'), (1, PINNED)),
    *[(f"a family page heading made only of U+{code:04X}", edit(CHATGPT, "<h1>ChatGPT</h1>", f"<h1>{chr(code)}</h1>"), 1)
        for code in (0x061C, *range(0x202A, 0x202F), *range(0x2066, 0x206A))],
    ("a family page heading made only of U+0000", edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1>\0</h1>"), 1),
    ("a family page heading closed by an h2 start tag", edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1><h2>ChatGPT</h2></h1>"), 1),
    ("a family page heading closed by an h2 end tag", edit(CHATGPT, "<h1>ChatGPT</h1>", "<h1></h2>ChatGPT</h1>"), 1),
    ("the button row with the class vh before a second class attribute",
        edit(PAGE, ROW, '<p class="vh" class="row"><a class="btn inline" id="claude"'), 1),
    ("the install page with a later hidden body start tag", edit(PAGE, "</main>", "</main><body hidden>"), 1),
    ("a family page with a later html start tag with the class vh", edit(CLAUDE, "</main>", '</main><html class="vh">'), 1),
    ("the install page with a frameset start tag", edit(PAGE, "</head>", "</head><frameset></frameset>"), 1),
    ("a family page with a second h1", edit(GEMINI, "</main>", "<h1>Again</h1></main>"), 1),
    # The 3 readings of html.parser that the gate's READING_PROBES test, on a family page: on Python 3.14.4 a
    # "</ script>" does not close a script and a title holds its markup as text, so neither h1 counts, while "--!>" ends
    # a comment, so the h1 after it counts.
    ("an h1 after a </ script> in a family page's JSON-LD",
        edit(CLAUDE, '"@type": "WebPage",', '"@type": "WebPage", "x": "</ script><h1>Again</h1>",'), 0),
    ("an h1 in a family page's title", edit(CLAUDE, "<title>", "<title><h1>Again</h1>"), 0),
    ("an h1 after a comment ended by --!> on a family page",
        edit(CLAUDE, "</main>", "<!-- an earlier heading --!><h1>Again</h1> --></main>"), (1, "2 <h1> elements")),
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
    ("a family page without its link back to #get", edit(OTHER, 'href="/install/#get"', 'href="/install/"', every=True), 1),
    ("a family page without its link to #test", edit(CLAUDE, 'href="/install/#test"', 'href="/install/"', every=True), 1),
    ("a family page whose only link to #test is inside a noscript", both(
        edit(CLAUDE, 'href="/install/#test"', 'href="/install/"', every=True),
        edit(CLAUDE, "</main>", '<noscript><a href="/install/#test">Test it</a></noscript></main>')), 1),
    ("a family page whose links back to #get are hidden", edit(GEMINI, 'href="/install/#get"', 'href="/install/#get" hidden', every=True), 1),
    ("a family page whose links back to #get are empty",
        edit(GEMINI, '<a href="/install/#get">Get Clean Language</a>', '<a href="/install/#get"></a>', every=True), 1),
    ("a family page whose links to #test are hidden", edit(CLAUDE, 'href="/install/#test"', 'href="/install/#test" hidden', every=True), 1),
    # The pins hold only the required link back for each target, so a further link to #get in a step passes, held by
    # the step's pins; a page whose only links to #get sit in steps has no link that passes the pins of a link back.
    ("a family page step that links back to #get", STEP_LINK, 0),
    ("a family page whose only link to #get sits in a step", both(
        edit(GEMINI, '<a href="/install/#get">Get Clean Language</a>', "Get Clean Language"),
        edit(GEMINI, GEMINI_STEP, GEMINI_STEP + ', from <a href="/install/#get">Get it</a>')),
        (1, "no link to /install/#get that reads as shown, with visible text, passes the pins of a link back")),
    ("a family page step that links back to #get with a class", edit(GEMINI, GEMINI_STEP,
        GEMINI_STEP + ', from <a class="start" href="/install/#get">Get Clean Language</a>'),
        (1, "an a inside a step carries the class 'start', " + PINNED)),
    ("a family page whose links back to #get are labelled only U+034F", edit(GEMINI,
        '<a href="/install/#get">Get Clean Language</a>', '<a href="/install/#get">' + chr(0x034F) + "</a>", every=True),
        (1, "every link to /install/#get reads as hidden or has no text that reads as visible")),
    # Each family link's visible label is its family's name in the gate's FAMILY_NAMES.
    ("a family link with another family's label", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", ">ChatGPT<")),
        (1, WRONG_LABEL)),
    ("a family link with its name and another family's", edit(PAGE, CLAUDE_LINK,
        CLAUDE_LINK.replace(">Claude<", ">Claude or ChatGPT<")), (1, WRONG_LABEL)),
    ("a family link labelled in another case, across a no-break space",
        edit(PAGE, OTHER_LINK, OTHER_LINK.replace(">Other AI systems<", ">Other AI\u00a0Systems<")), 0),
    ("a family link labelled only with U+034F", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", ">" + chr(0x034F) + "<")),
        (1, "the claude family link has no text that reads as visible")),
    *[(f"a family page step of only U+{code:04X}",
        lambda root, code=code: edit(OTHER, steps_of(root, OTHER), STEPS + f"<li>{chr(code)}</li></ol>")(root),
        (1, "a step list has no step (li) with text that reads as visible"))
        for code in (0x034F, 0x115F, 0x1160, 0x3164, 0xFFA0, 0x17B4, 0x180B, 0x180E, 0x2061, 0x2064, 0x206A, 0xFE0F,
                     0xE01EF, 0x1BCA0, 0x1D173, 0xE0041, 0x2065, 0xFFF0, 0xE0FFF, 0x2800)],
    ("a family page with an empty verified line", edit(GEMINI, '<p class="verified">', '<p class="verified"></p><p>'),
        (1, "a verified line has no text that reads as visible")),
    ("a family page with a verified line of only U+034F", lambda root: edit(GEMINI, span_of(root, GEMINI, VERIFIED, "</p>"),
        VERIFIED + chr(0x034F) + "</p>")(root), (1, "a verified line has no text that reads as visible")),
    ("an inline script", edit(PAGE, "</main>", "<script>alert(1)</script></main>"), 1),
    ("an inline script on a family page", edit(COPILOT, "</main>", "<script>alert(1)</script></main>"), 1),
    ("an inline style", edit(PAGE, '<p class="lbl first">', '<p style="x" class="lbl first">'), 1),
    ("an on* handler", edit(PAGE, '<p class="lbl first">', '<p onclick="x()" class="lbl first">'), 1),
    ("an on* handler on a family page", edit(OTHER, '<p class="lbl first">', '<p onclick="x()" class="lbl first">'), 1),
    ("I1: an application/x-javascript script",
        edit(PAGE, "</main>", '<script type="application/x-javascript">alert(1)</script></main>'), 1),
    ("I2B: src= inside another attribute's quoted value",
        edit(PAGE, "</main>", "<script title='src=\"/install/\"'>alert(1)</script></main>"), 1),
    ("I3: an event handler after a slash", edit(PAGE, "</main>", '<span/onclick="alert(1)">x</span></main>'), 1),
    ("P2: a handler after a </noscript> inside an attribute", edit(PAGE, "</main>",
        "<noscript><p title=\"</noscript><img src=x title='>' onerror=alert(1)>\"></p></noscript></main>"), 1),
    ("a script from another origin", edit(PAGE, "</head>", '<script src="https://example.com/x.js" defer></script>\n</head>'), 1),
    ("baseline.css without its version token", edit(PAGE, "baseline.css?v=", "baseline.css?x="), 1),
    ("baseline.css without its version token on a family page", edit(CHATGPT, "baseline.css?v=", "baseline.css?x="), 1),
    ("copy.js not loaded", edit(PAGE, "copy.js?v=", "copy-gone.js?v="), 1),
    ("copy.js not loaded on a family page", edit(OTHER, "copy.js?v=", "copy-gone.js?v="), 1),
    # The gate does not count a script inside noscript as a load: a browser with scripting on may read it as text,
    # and one with scripting off runs no script.
    ("copy.js loaded only inside a body noscript",
        both(edit(PAGE, COPY + "\n", ""), edit(PAGE, "<body>\n", "<body>\n<noscript>" + COPY + "</noscript>\n")), 1),
    ("copy.js loaded only inside a noscript on a family page",
        both(edit(OTHER, COPY + "\n", ""), edit(OTHER, "</main>", "</main><noscript>" + COPY + "</noscript>")), 1),
    ("select.js loaded", edit(PAGE, "</head>", f'<script src="/assets/baseline/select.js?v={PAGE_BASELINE}" defer></script>\n</head>'), 1),
    ("select.js loaded on a family page", edit(CLAUDE, "</head>", f'<script src="/assets/baseline/select.js?v={PAGE_BASELINE}" defer></script>\n</head>'), 1),
    ("a baseline script without its version token", edit(PAGE, "</head>", '<script src="/assets/baseline/rail.js" defer></script>\n</head>'), 1),
    ("a baseline script without defer", edit(PAGE, "</head>", f'<script src="/assets/baseline/rail.js?v={PAGE_BASELINE}"></script>\n</head>'), 1),
    ("a script from outside the baseline", edit(PAGE, "</head>", f'<script src="/assets/other.js?v={PAGE_BASELINE}" defer></script>\n</head>'), 1),
    ("the retired install script", edit(PAGE, "</head>", '<script src="/js/install.js?v=20260101-1" defer></script>\n</head>'), 1),
    ("a baseline script under the old draft path", edit(PAGE, "</head>", f'<script src="/draft/assets/baseline/rail.js?v={PAGE_BASELINE}" defer></script>\n</head>'), 1),
    ("select.js in an upper-case tag", edit(PAGE, "</head>", f'<SCRIPT SRC="{SELECT}" defer></SCRIPT>\n</head>'), 1),
    ("select.js with a space before the =", edit(PAGE, "</head>", f'<script src ="{SELECT}" defer></script>\n</head>'), 1),
    ("select.js after a > in a quoted value", edit(PAGE, "</head>", f'<script title=">" src="{SELECT}" defer></script>\n</head>'), 1),
    ("rail.js without defer in an upper-case tag", edit(PAGE, "</head>", f'<SCRIPT SRC="/assets/baseline/rail.js?v={PAGE_BASELINE}"></SCRIPT>\n</head>'), 1),
    ("rail.js with its token and defer", edit(PAGE, "</head>", f'<script src="/assets/baseline/rail.js?v={PAGE_BASELINE}" defer></script>\n</head>'), 0),
    ("the scheme.js tag missing", edit(PAGE, SCHEME + "\n", ""), 1),
    ("the scheme.js tag with defer", edit(PAGE, SCHEME, SCHEME.replace('"></script>', '" defer></script>')), 1),
    ("the scheme.js tag with async", edit(PAGE, SCHEME, SCHEME.replace('"></script>', '" async></script>')), 1),
    ("the scheme.js tag with src before data-cfasync", edit(PAGE, SCHEME,
        f'<script src="/assets/baseline/scheme.js?v={PAGE_BASELINE}" data-cfasync="false"></script>'), 1),
    ("the scheme.js tag after the first stylesheet", both(edit(PAGE, SCHEME + "\n", ""),
        edit(PAGE, "</head>", SCHEME + "\n</head>")), 1),
    ("the scheme.js tag twice", edit(PAGE, SCHEME, SCHEME + SCHEME), 1),
    ("a second scheme.js with defer", edit(PAGE, "</head>",
        f'<script src="/assets/baseline/scheme.js?v={PAGE_BASELINE}" defer></script>\n</head>'), 1),
    ("a second scheme.js in upper case with a character reference", edit(PAGE, "</head>",
        f'<SCRIPT SRC="/assets/baseline/sch&#101;me.js?v={PAGE_BASELINE}" defer></SCRIPT>\n</head>'), 1),
    ("a second scheme.js with spaces around =", edit(PAGE, "</head>",
        f'<script src = "/assets/baseline/scheme.js?v={PAGE_BASELINE}" defer></script>\n</head>'), 1),
    ("an upper-case stylesheet before the scheme.js tag", edit(PAGE, SCHEME,
        f'<LINK REL="stylesheet" HREF="/assets/baseline/fonts.css?v={PAGE_BASELINE}">\n' + SCHEME), 1),
    ("a stylesheet before the scheme.js tag as the first of 2 rel attributes", edit(PAGE, SCHEME,
        f'<LINK REL="stylesheet" REL="icon" HREF="/assets/baseline/fonts.css?v={PAGE_BASELINE}">\n' + SCHEME), 1),
    ("the scheme.js tag and the stylesheets moved into the body, in order", into_body(SCHEME), 1),
    ("the stylesheets moved into the body, after the scheme.js tag", into_body(FONTS), 1),
    ("the scheme.js tag and the stylesheets in a second head inside the body", into_body(SCHEME, "<head>\n", "</head>\n"), 1),
    ("a later stylesheet moved into the body, after the first", into_body(LATER), 1),
    ("a later stylesheet in upper case at the end of the body", edit(PAGE, "</body>",
        f'<LINK REL="stylesheet" HREF="/assets/baseline/baseline.css?v={PAGE_BASELINE}">\n</body>'), 1),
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
    # PR 213 replaced the family sections with family pages; this case moved from the claude section to its page.
    ("a family page heading hidden by the first of 2 class attributes", edit(CLAUDE, "<h1>",
        '<h1 class="visually-hidden" class="x">'), 1),
    ("fonts.css loaded only inside a comment", edit(PAGE, FONTS, "<!--" + FONTS + "-->"), 1),
    ("rail.js with another attribute", edit(PAGE, "</head>",
        f'<script src="/assets/baseline/rail.js?v={PAGE_BASELINE}" type="module" defer></script>\n</head>'), 1),
    # The load and switch checks hold on the family pages too.
    ("the scheme.js tag missing on a family page", edit(GEMINI, SCHEME + "\n", ""), 1),
    ("the scheme.js tag after the first stylesheet on a family page", both(edit(COPILOT, SCHEME + "\n", ""),
        edit(COPILOT, "</head>", SCHEME + "\n</head>")), 1),
    ("a later stylesheet at the end of the body on a family page", both(edit(OTHER, LATER + "\n", ""),
        edit(OTHER, "</body>", LATER + "\n</body>")), 1),
    ("a second element with data-scheme-toggle on a family page", edit(CHATGPT, "</main>",
        '<p><button class="scheme" type="button" data-scheme-toggle hidden><span class="vh">Dark mode</span></button></p></main>'), 1),
    # The rule pin reads only the 3 baseline stylesheets, so no other loads, site.css with its content token included.
    ("site.css without its content token", edit(PAGE, "</head>", '<link rel="stylesheet" href="/assets/site.css?w=1">\n</head>'), 1),
    ("site.css with its content token", edit(PAGE, "</head>", '<link rel="stylesheet" href="/assets/site.css?v=0123456789ab">\n</head>'),
        (1, OTHER_SHEET)),
    ("another baseline stylesheet on a family page", edit(GEMINI, "</head>",
        f'<link rel="stylesheet" href="/assets/baseline/print.css?v={PAGE_BASELINE}">\n</head>'), (1, OTHER_SHEET)),
    ("a baseline stylesheet with a media attribute", edit(PAGE, LATER, LATER.replace('">', '" media="all">')),
        (1, OTHER_SHEET)),
    # As for scripts, the text match also finds a tag that the parser reads as a comment or as text.
    ("another stylesheet only inside a comment", edit(PAGE, "</head>",
        '<!--<link rel="stylesheet" href="/assets/site.css?v=0123456789ab">-->\n</head>'), (1, OTHER_SHEET)),
    ("site.css without its token beside a token inside a comment", edit(PAGE, "</head>",
        '<!--<link rel="stylesheet" href="/assets/site.css?v=0123456789ab">--><link rel="stylesheet" href="/assets/site.css?w=1">\n</head>'), 1),
    # Until PR 218 this was a named residual: the gate matched the tag as text, so a tag in a comment counted.
    ("the tokened baseline.css tag only in a comment", decoy(PAGE), 1),
    ("the install page missing", remove(PAGE), 3),
    ("the headers file missing", remove(HEADERS), 3),
    ("a policy on another rule", edit(HEADERS, "/sitemap.xml\n", "/sitemap.xml\n  Content-Security-Policy: default-src 'none'\n"), 1),
    # Under a pattern that reaches_page() does not read as able to match an install page, only the branches for
    # X-Content-Security-Policy and for a detached policy refuse these lines.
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
    ("H5: a lower-case header name on a wider site-wide policy",
        edit(HEADERS, SITE_CSP, "  content-security-policy: default-src *" + NEXT_RULE), 1),
    ("H6: a comment decoy above a wider site-wide policy", lambda root: (
        edit(HEADERS, SITE_LINE, f"# Content-Security-Policy: {SHARED_CSP}\n" + SITE_LINE)(root),
        edit(HEADERS, SITE_CSP, "  Content-Security-Policy: default-src *" + NEXT_RULE)(root))[-1], 1),
    ("H7: an X-Content-Security-Policy decoy beside a wider site-wide policy",
        edit(HEADERS, SITE_CSP, f"  X-Content-Security-Policy: {SHARED_CSP}\n  Content-Security-Policy: default-src *" + NEXT_RULE), 1),
    ("an X-Content-Security-Policy line beside the shared policy",
        edit(HEADERS, SITE_CSP, f"  X-Content-Security-Policy: {SHARED_CSP}\n" + SITE_CSP), 1),
    ("the site-wide policy set twice", edit(HEADERS, SITE_CSP, f"  Content-Security-Policy: {SHARED_CSP}\n" + SITE_CSP), 1),
    ("the site-wide policy missing", edit(HEADERS, SITE_CSP, NEXT_RULE.lstrip("\n")), 1),
    ("R3 L2 (P4): the /* rule detaching its own policy after setting it",
        edit(HEADERS, SITE_CSP, f"  Content-Security-Policy: {SHARED_CSP}\n  ! Content-Security-Policy" + NEXT_RULE), 1),
    ("the headers gate missing", lambda root: (root / "tools/check-headers.py").unlink(), 3),
    ("the inline-code gate missing", lambda root: (root / "tools/check-inline-code.py").unlink(), 3),
    ("N3 (H1): /install/* detaching the policy", append(HEADERS, "\n/install/*\n  ! Content-Security-Policy\n"), 1),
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
    ("a Refresh header that sends the reader away from the install pages",
        append(HEADERS, "\n/install/*\n  Refresh: 0; url=/\n"), (1, INSTALL_HEADER)),
    ("a Link header under a family page", append(HEADERS, "\n/install/claude/\n  Link: </>; rel=preload\n"),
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
    # pattern of site/_headers: a redirect sends the reader away, and a rewrite (200) serves other content there.
    ("a redirect from every install page to the home page", append(REDIRECTS, "/install/* / 302\n"),
        (1, "site/_redirects line 37 has the source /install/*, " + REDIRECT)),
    ("a rewrite of a family page to the home page", append(REDIRECTS, "/install/claude/ / 200\n"), (1, REDIRECT)),
    ("a redirect under a placeholder", append(REDIRECTS, "/:page/* / 301\n"), (1, REDIRECT)),
    ("a redirect from /INSTALL to the home page, indented", append(REDIRECTS, "  /INSTALL / 302\n"), (1, REDIRECT)),
    ("a redirect from every page", edit(REDIRECTS, "/claude/download ", "/* / 302\n/claude/download "), (1, REDIRECT)),
    ("a redirect between 2 downloads", append(REDIRECTS, "/downloads/old.md /downloads/cleanlanguage-instructions.md 301\n"), 0),
    ("a redirect from the install pages only in a comment", append(REDIRECTS, "# /install/* / 302\n"), 0),
    # The fold of the family pages into /install/ sends each family page's path, with and without its closing slash,
    # to /install/ with the status 301 (FOLD_REDIRECTS); only those exact lines pass, and any other text still fails.
    ("the 10 fold redirects of the family pages to /install/",
        append(REDIRECTS, "".join(f"/install/{fam}{end} /install/ 301\n" for fam in
                                  ("claude", "chatgpt", "gemini", "copilot", "other-ai") for end in ("", "/"))), 0),
    ("a fold redirect with the status 302", append(REDIRECTS, "/install/claude/ /install/ 302\n"), (1, REDIRECT)),
    ("a fold redirect as a rewrite", append(REDIRECTS, "/install/claude/ /install/ 200\n"), (1, REDIRECT)),
    ("a fold redirect to another destination", append(REDIRECTS, "/install/claude/ / 301\n"), (1, REDIRECT)),
    ("a fold redirect to the family's anchor", append(REDIRECTS, "/install/claude/ /install/#claude 301\n"),
        (1, REDIRECT)),
    ("a fold redirect with a wildcard", append(REDIRECTS, "/install/claude/* /install/ 301\n"), (1, REDIRECT)),
    ("a fold redirect indented", append(REDIRECTS, " /install/claude/ /install/ 301\n"), (1, REDIRECT)),
    ("a fold redirect with 2 spaces between fields", append(REDIRECTS, "/install/claude/  /install/ 301\n"),
        (1, REDIRECT)),
    ("a fold redirect with a trailing space", append(REDIRECTS, "/install/claude/ /install/ 301 \n"), (1, REDIRECT)),
    ("a fold redirect in capitals", append(REDIRECTS, "/INSTALL/CLAUDE/ /install/ 301\n"), (1, REDIRECT)),
    ("a fold redirect of a family that does not exist", append(REDIRECTS, "/install/other/ /install/ 301\n"),
        (1, REDIRECT)),
    ("a fold redirect of /install/ itself", append(REDIRECTS, "/install/ /install/ 301\n"), (1, REDIRECT)),
    ("a fold redirect under a full URL", append(REDIRECTS, "https://cleanlanguage.ai/install/claude/ /install/ 301\n"),
        (1, REDIRECT)),
    ("the redirects file missing", remove(REDIRECTS), 3),
    ("the baseline pin missing", remove(".baseline/pin.toml"), (3, PIN_UNREAD)),
    ("the baseline pin malformed", edit(".baseline/pin.toml", 'version = "', 'version = "x'), (3, PIN_UNREAD)),
    # Nor may a source, or a pattern of site/_headers, match a file the install pages load: each sits under a first
    # segment of LOADED_SEGMENTS (assets), in any letter case.
    ("a rewrite of baseline.css to fonts.css",
        append(REDIRECTS, "/assets/baseline/baseline.css /assets/baseline/fonts.css 200\n"),
        (1, "site/_redirects line 37 has the source /assets/baseline/baseline.css, " + REDIRECT)),
    ("a redirect of copy.js to rail.js", append(REDIRECTS, "/assets/baseline/copy.js /assets/baseline/rail.js 302\n"),
        (1, REDIRECT)),
    ("a redirect of every asset, in capitals", append(REDIRECTS, "/ASSETS/* / 302\n"), (1, REDIRECT)),
    ("a redirect of the rail's img under a full URL",
        append(REDIRECTS, "https://cleanlanguage.ai/assets/baseline/logos/cleanlanguage.svg /x.svg 302\n"),
        (1, REDIRECT)),
    ("a redirect of an image the install pages do not load",
        append(REDIRECTS, "/images/old.png /images/cleanlanguage-card.png 301\n"), 0),
    ("a Content-Type header on the stylesheets",
        append(HEADERS, "\n/assets/baseline/*.css\n  Content-Type: text/plain\n"), (1, INSTALL_HEADER)),
    # Under LOADED_SEGMENTS a rule of site/_redirects passes only when its source is an exact path that nothing under
    # site/ occupies and that lies beneath no file, compared in any letter case, and it sends that source with the
    # status 301 to a file under /assets/baseline/logos/ that tools/check-baseline-pin.py pins, as written, with no
    # further field.
    ("1 exact redirect of a dropped logo, after the 14 release lines alone",
        write(REDIRECTS, RELEASE_LINES + "/assets/baseline/logos/aiqt-card.svg /assets/baseline/logos/aiqt.svg 301\n"),
        0),
    ("the committed redirects with all 22 logo lines, beside the whole committed site", whole_site, 0),
    ("a redirect of every asset", append(REDIRECTS, "/assets/* /assets/baseline/logos/aiqt.svg 302\n"),
        (1, "site/_redirects line 37 has the source /assets/*, " + REDIRECT)),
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
        (1, "site/_redirects line 37 has the source /assets/:d/baseline.css, " + NOT_EXACT)),
    # A placeholder as the whole of a segment after a segment of 7 or more characters, and a splat that ends a segment
    # of 21, each in place of 2 or more characters of the path of the font that the install pages load through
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
    ("a redirect of a logo the install pages load, beside the whole committed site",
        both(whole_site,
             append(REDIRECTS, "/assets/baseline/logos/cleanlanguage.svg /assets/baseline/logos/aiqt.svg 301\n")),
        (1, "has the source /assets/baseline/logos/cleanlanguage.svg, at or above which "
            "site/assets/baseline/logos/cleanlanguage.svg exists, " + OCCUPIED)),
    ("a redirect of a logo the install pages load, in another letter case, beside the whole committed site",
        both(whole_site,
             append(REDIRECTS, "/Assets/Baseline/Logos/CleanLanguage.SVG /assets/baseline/logos/aiqt.svg 301\n")),
        (1, "at or above which site/assets/baseline/logos/cleanlanguage.svg exists, " + OCCUPIED)),
    ("a redirect of baseline.css in capitals", append(REDIRECTS, "/ASSETS/BASELINE/BASELINE.CSS / 302\n"),
        (1, TARGET + "its status is 302, not 301")),
    # 1 case for each condition on what follows the source (target_problem()), each with an exact source that nothing
    # in the copy occupies, so that only that condition fails the rule.
    ("a dropped logo sent to another host", target("https://other.example/x.svg 301"),
        (1, "site/_redirects line 37 has the source /assets/baseline/logos/aiqt-zz.svg, " + TARGET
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
    ("a redirect with a backslash", append(REDIRECTS, "/assets/baseline/logos\\aiqt-old.svg /x.svg 301\n"),
        (1, NOT_EXACT)),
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
    ("a redirect with an empty segment", append(REDIRECTS, "/assets//baseline/logos/aiqt-old.svg /x.svg 301\n"),
        (1, "an empty segment or a trailing /")),
    ("a redirect with a percent sign", append(REDIRECTS, "/assets/baseline/logos/aiqt%2Dold.svg /x.svg 301\n"),
        (1, NOT_EXACT)),
    ("a redirect with a question mark", append(REDIRECTS, "/assets/baseline/logos/aiqt-old.svg?a=1 /x.svg 301\n"),
        (1, NOT_EXACT)),
    ("a redirect with a number sign", append(REDIRECTS, "/assets/baseline/logos/aiqt-old.svg#a /x.svg 301\n"),
        (1, NOT_EXACT)),
    ("a header rule for the source of a committed logo redirect",
        append(HEADERS, "\n/assets/baseline/logos/aiqt-card.svg\n  X-Robots-Tag: noindex\n"), (1, INSTALL_HEADER)),
    # site/_redirects ends a line only at a line feed, and a line that holds another character at which a reading may
    # end a line or a field fails, so a destination after such a character cannot go unjudged.
    *break_cases(),
    # The ends of the control range U+007F to U+009F in a comment line, where no rule is read, so that only the
    # refusal of the character can fail the file.
    ("a comment line of site/_redirects that holds U+0080", append(REDIRECTS, "# note\x80\n"), (1, BREAK.format(0x80))),
    ("a comment line of site/_redirects that holds U+009F", append(REDIRECTS, "# note\x9f\n"), (1, BREAK.format(0x9F))),
    ("the committed redirects with a space and no other whitespace between fields",
        append(REDIRECTS, "/downloads/old2.md   /downloads/cleanlanguage-instructions.md   301\n"), 0),
    # A browser may request /favicon.ico from the site's root for any page without a link, so a redirect of that path
    # fails, in any letter case, whatever its destination and status. The gate reads the first segment of the source,
    # after any https:// and host, so a source below the file and a source on the site's own host fail too.
    ("a redirect of /favicon.ico to another host", append(REDIRECTS, "/favicon.ico https://other.example/x.ico 301\n"),
        (1, "site/_redirects line 37 has the source /favicon.ico, " + REQUESTED)),
    ("a rewrite of /FAVICON.ICO to another file", append(REDIRECTS, "/FAVICON.ICO /x.ico 200\n"),
        (1, "site/_redirects line 37 has the source /FAVICON.ICO, " + REQUESTED)),
    ("a redirect of /favicon.ico/x, a path below the file", append(REDIRECTS, "/favicon.ico/x /y 301\n"),
        (1, "site/_redirects line 37 has the source /favicon.ico/x, " + REQUESTED)),
    ("a redirect of https://cleanlanguage.ai/favicon.ico, the file on a host",
        append(REDIRECTS, "https://cleanlanguage.ai/favicon.ico /y 301\n"),
        (1, "site/_redirects line 37 has the source https://cleanlanguage.ai/favicon.ico, " + REQUESTED)),
    # Every src on the 6 pages must be a path under LOADED_SEGMENTS, the first segments that check 7 reads in each
    # header and redirect rule.
    ("the rail's img loaded from another first segment",
        edit(PAGE, 'src="/assets/baseline/logos/cleanlanguage.svg" alt="A document',
             'src="/images/cleanlanguage-card.png" alt="A document'), (1, OUTSIDE_LOADS)),
    ("a family page script loaded by a relative path", edit(CLAUDE, 'src="/assets/baseline/copy.js', 'src="assets/baseline/copy.js'),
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
    # No end tag may close an element other than the innermost: a browser may keep the span open after the first, and
    # the div after the second, so each can hide the step list after it.
    ("a family page step list after <span class=\"vh\"><div></span>",
        edit(OTHER, STEPS, '<span class="vh"><div></span>' + STEPS), (1, "</span> closes <span> with <div> " + MISNESTED)),
    ("a family page step list after <p><div class=\"vh\"></p>", edit(OTHER, STEPS, '<p><div class="vh"></p>' + STEPS),
        (1, "</p> closes <p> with <div> " + MISNESTED)),
    # A browser may close <svg/> at once, so the div after it is not in an svg, and keep the span open past </span>.
    ("a family page step list after <span class=\"vh\"><svg/><div/></span>",
        edit(OTHER, STEPS, '<span class="vh"><svg/><div/></span>' + STEPS),
        (1, "</span> closes <span> with <div> " + MISNESTED)),
    # The HTML standard lets a page omit the end tag of a td where no more content follows in its tr, and a browser
    # may close the cell at </tr>, so a valid one-cell table without </td> passes (IMPLIED_ENDS).
    ("a family page with a one-cell table without </td>", edit(CHATGPT, "</main>", "<table><tr><td>Cell</tr></table></main>"),
        0),
    # The same omissions in each table part in its right parent pass (TABLE_PARTS).
    ("a family page with a table of p elements left open in each part", edit(CHATGPT, "</main>",
        "<table><caption><p>x</caption><thead><tr><th><p>y</tr></thead><tbody><tr><td><p>z</tr></tbody></table></main>"), 0),
    # A browser may ignore the start tag of a table part outside a table, so it may open each p in the span and ignore
    # </span> with the p open, and the step list after it can sit in the hiding span (TABLE_PARTS).
    ("a family page step list after <span class=\"vh\"><td><p>x</td></span>",
        edit(OTHER, STEPS, '<span class="vh"><td><p>x</td></span>' + STEPS), (1, "</td> closes <td> with <p> " + MISNESTED)),
    ("a family page step list after <span class=\"vh\"><th><p>x</th></span>",
        edit(OTHER, STEPS, '<span class="vh"><th><p>x</th></span>' + STEPS), (1, "</th> closes <th> with <p> " + MISNESTED)),
    ("a family page step list after <span class=\"vh\"><caption><p>x</caption></span>",
        edit(OTHER, STEPS, '<span class="vh"><caption><p>x</caption></span>' + STEPS),
        (1, "</caption> closes <caption> with <p> " + MISNESTED)),
    ("a family page step list after <span class=\"vh\"><tr><td><p>x</tr></span>",
        edit(OTHER, STEPS, '<span class="vh"><tr><td><p>x</tr></span>' + STEPS), (1, "</tr> closes <tr> with <td> " + MISNESTED)),
    ("a family page step list after <span class=\"vh\"><thead><tr><td><p>x</thead></span>",
        edit(OTHER, STEPS, '<span class="vh"><thead><tr><td><p>x</thead></span>' + STEPS),
        (1, "</thead> closes <thead> with <tr> " + MISNESTED)),
    # A browser may read a table start tag in a table, outside a cell or a caption, as that table's end, so the later
    # cell can be ignored and the p in it can keep the hiding span open past </span>, as above. In a row, the gate
    # refuses that cell only by its rule for a table start tag in a table. The second case puts the cell in a div in
    # the table, after such a start tag: a td whose parent is a div never counts as opened (TABLE_PARTS), so the gate
    # refuses it with or without that start tag.
    ("a family page step list after a table start tag in a table row, in a hiding span",
        edit(OTHER, STEPS, '<span class="vh"><table><tr><table></table><td><p>x</td></tr></table></span>' + STEPS),
        (1, "</td> closes <td> with <p> " + MISNESTED)),
    ("a family page step list after a cell in a div in a table, in a hiding span",
        edit(OTHER, STEPS, '<span class="vh"><table><div><table></table><td><p>x</td></table></span>' + STEPS),
        (1, "</td> closes <td> with <p> " + MISNESTED)),
    # A browser may close the first li at the second's start tag, so a list that omits the first's end tag passes, while
    # around a span it may keep the span open past </span>, and in a step list the tag pin allows no li in a step.
    ("a family page with <ul><li>a<li>b</ul>", edit(CHATGPT, "</main>", "<ul><li>a<li>b</ul></main>"), 0),
    ("a family page step list after <span class=\"vh\"><li>a<li>b</span>",
        edit(OTHER, STEPS, '<span class="vh"><li>a<li>b</span>' + STEPS), (1, "</span> closes <span> with <li> " + MISNESTED)),
    ("a family page step list that omits a step's </li>", edit(OTHER, STEPS, '<ol class="steps"><li>a<li>b</ol>' + STEPS),
        (1, TAG_GIVEN)),
    # A browser may move a div or a p out of an svg and keep it open, though its tag closes itself, so it may keep the
    # span open past </span>. Check 5 refuses that svg too; these show check 8's own refusal.
    ("a family page step list after <span class=\"vh\"><svg><div/></svg></span>",
        edit(OTHER, STEPS, '<span class="vh"><svg><div/></svg></span>' + STEPS), (1, "</svg> closes <svg> with <div> " + MISNESTED)),
    ("a family page step list after <span class=\"vh\"><svg><p/></svg></span>",
        edit(OTHER, STEPS, '<span class="vh"><svg><p/></svg></span>' + STEPS), (1, "</svg> closes <svg> with <p> " + MISNESTED)),
    # Every src, and every href of a link other than the canonical link, on the 6 pages is 1 of the files
    # tools/check-baseline-pin.py pins, read as a path from the site's root with no . or .. segment.
    ("a family page illustration outside the baseline pin", edit(CHATGPT, '<p class="verified">',
        '<img src="/assets/install-illustration.svg" alt=""><p class="verified">'),
        (1, "an img may load '/assets/install-illustration.svg', " + OUTSIDE_PIN)),
    # A file that the pin holds outside assets/baseline/, such as a build tool under .baseline/, is not 1 of the files
    # that the pages may load (pinned_files() keeps only the paths under assets/baseline/).
    ("a family page img of a build tool that the pin holds", edit(CHATGPT, '<p class="verified">',
        '<img src="/.baseline/build_card.js" alt=""><p class="verified">'),
        (1, "an img may load '/.baseline/build_card.js', " + OUTSIDE_PIN)),
    ("the rail's img loaded through a .. segment",
        edit(PAGE, 'src="/assets/baseline/logos/cleanlanguage.svg" alt="A document',
             'src="/assets/../images/cleanlanguage-card.png" alt="A document'), (1, OUTSIDE_PIN)),
    ("the rail's img loaded through a . segment",
        edit(PAGE, 'src="/assets/baseline/logos/cleanlanguage.svg" alt="A document',
             'src="/assets/./baseline/logos/cleanlanguage.svg" alt="A document'), (1, OUTSIDE_PIN)),
    ("the rail's img loaded through an encoded .. segment",
        edit(PAGE, 'src="/assets/baseline/logos/cleanlanguage.svg" alt="A document',
             'src="/assets/%2e%2e/images/cleanlanguage-card.png" alt="A document'), (1, OUTSIDE_PIN)),
    ("a family page script loaded from a file outside the baseline pin",
        edit(CLAUDE, 'src="/assets/baseline/copy.js?v=', 'src="/assets/baseline/copy2.js?v='), (1, OUTSIDE_PIN)),
    ("the rail's img loaded from another pinned file",
        edit(PAGE, 'src="/assets/baseline/logos/cleanlanguage.svg" alt="A document',
             'src="/assets/baseline/logos/cleanlanguage-favicon.svg" alt="A document'), 0),
    # Every element on the 6 pages, checked or not, shown or hidden, is of a tag that the committed pages use (the gate's
    # PAGE_TAGS).
    ("a marquee around the label after the button row", wrap(PAGE, SCOPE, SCOPE, "<marquee>", "</marquee>"),
        (1, "the page holds a marquee, " + PAGE_TAG)),
    ("a bdi in the label after the button row", edit(PAGE, SCOPE, SCOPE.replace(">Scope<", "><bdi>Scope</bdi><")),
        (1, "the page holds a bdi, " + PAGE_TAG)),
    ("a bdo without dir in the label after the button row",
        edit(PAGE, SCOPE, SCOPE.replace(">Scope<", "><bdo>Scope</bdo><")), (1, "the page holds a bdo, " + PAGE_TAG)),
    ("a family page with a section below its steps", edit(OTHER, "</main>", "<section></section></main>"),
        (1, "the page holds a section, " + PAGE_TAG)),
    # Check 5 allows only the 2 svg elements of the exact light and dark switch, so a larger width on 1 fails.
    ("the switch's moon svg with a larger width",
        edit(PAGE, '<svg class="moon" viewBox="0 0 24 24" width="24"', '<svg class="moon" viewBox="0 0 24 24" width="3000"'),
        (1, SWITCH)),
    # Every meta, link and base element on the 6 pages, at any depth, shown or hidden, and every such start tag that a
    # text match finds, is 1 that the committed pages carry, with its attributes and values (the gate's HEAD_PIN).
    ("a meta refresh before a family page heading", edit(CHATGPT, "<h1>ChatGPT</h1>", REFRESH + "<h1>ChatGPT</h1>"),
        (1, "site/install/chatgpt/index.html: " + REFRESH + " is not 1 of the meta, link and base elements")),
    ("a meta refresh in the head of the install page", edit(PAGE, "</head>", REFRESH + "\n</head>"), (1, HEAD_PINNED)),
    ("a meta refresh in a noscript", edit(CLAUDE, "</head>", "<noscript>" + REFRESH + "</noscript>\n</head>"),
        (1, HEAD_PINNED)),
    ("a meta refresh only in a comment", edit(COPILOT, "</head>", "<!--" + REFRESH + "-->\n</head>"), (1, HEAD_PINNED)),
    ("a meta refresh in capitals", edit(OTHER, "</head>", '<META HTTP-EQUIV="Refresh" CONTENT="0; URL=/">\n</head>'),
        (1, HEAD_PINNED)),
    ("a meta charset that also carries http-equiv refresh", edit(GEMINI, '<meta charset="utf-8">',
        '<meta charset="utf-8" http-equiv="refresh" content="0; url=/">'), (1, HEAD_PINNED)),
    # The text match stops at the quoted ">", so only the parsed element shows this meta's http-equiv.
    ("a meta refresh behind a quoted greater-than sign", edit(CLAUDE, '<meta charset="utf-8">',
        '<meta charset="utf-8" title=">" http-equiv="refresh" content="0; url=/">'), (1, HEAD_PINNED)),
    ("a meta http-equiv default-style on a family page", edit(GEMINI, "</head>",
        '<meta http-equiv="default-style" content="print">\n</head>'), (1, HEAD_PINNED)),
    ("a meta http-equiv content-security-policy on the install page", edit(PAGE, "</head>",
        '<meta http-equiv="content-security-policy" content="style-src \'none\'">\n</head>'), (1, HEAD_PINNED)),
    ("a base on a family page", edit(CLAUDE, "</head>", '<base href="/">\n</head>'),
        (1, '<base href="/"> is not 1 of the meta, link and base elements')),
    ("a viewport with another value", edit(COPILOT, "width=device-width, initial-scale=1", "width=4000"),
        (1, HEAD_PINNED)),
    ("a meta charset with another value", edit(OTHER, '<meta charset="utf-8">', '<meta charset="windows-1252">'),
        (1, HEAD_PINNED)),
    ("a meta color-scheme on the install page", edit(PAGE, "</head>", '<meta name="color-scheme" content="dark">\n</head>'),
        (1, HEAD_PINNED)),
    ("a link that preloads the home page", edit(CHATGPT, "</head>", '<link rel="prerender" href="/">\n</head>'),
        (1, HEAD_PINNED)),
    ("an icon with a further attribute", edit(PAGE, 'type="image/svg+xml">', 'type="image/svg+xml" sizes="any">'),
        (1, HEAD_PINNED)),
    ("a family page with another description and modified date", both(
        edit(GEMINI, '<meta name="description" content="', '<meta name="description" content="New. '),
        lambda root: edit(GEMINI, span_of(root, GEMINI, MODIFIED, '">'), MODIFIED + '2000-01-01">')(root)), 0),
]
# Faults the gate passes, and the words of the gate's docstring that name each (compared with runs of whitespace
# read as 1 space).
RESIDUALS = [
    ("a family page with 1 setup step dropped",
        edit(OTHER, STEPS + '<li><span>Save the file, or copy everything from the <a href="/instructions/">instructions page</a>.</span></li>', STEPS),
        "not its steps or their wording"),
    # A box that is neither a checked element, an ancestor nor an element it holds can cover or move 1, so the class
    # pin does not reach a class on it.
    ("p.meta with a further class", edit(PAGE, '<p class="meta">', '<p class="meta fresh">'),
        "``.fresh { margin-bottom: 300vh; }`` on ``p.meta``"),
]
# Faults to a copy of STYLESHEETS and PIN_FILE for stylesheet_problems(), the comparison of the committed stylesheets
# with RULE_PIN, and the words that its problems must hold, each in 1 of them; none for none. Each rule is named as
# that comparison names it: a pinned rule by its file name and preludes, a rule the pin does not hold by its text.
# BASELINE_SHEET is the stylesheet that the faults change. It is not named BASELINE, a name in VERSION_NAMES; see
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

    It normalizes only CSS whitespace and comments. Outside a string, each run of CSS whitespace reads as 1 space,
    and none at either end of a prelude or a block; a comment reads as nothing beside CSS whitespace, at either end of
    a prelude or a declaration, or beside a character of OWN_TOKENS (but a "(" after a NAME_CHAR), and as an empty
    comment, /**/, between any other 2 characters, so that the boundary it keeps between 2 tokens stays
    (var/**/(--pad) does not read as var(--pad), 1 function, and @media/**/screen reads as itself); a string stays as
    written, in its own quotes. So a comment ends at the first "*/" and opens nowhere inside a string, a string ends
    at its next unescaped quote and opens nowhere inside a comment, and no brace, ";" or comment opener in either
    delimits anything. It fails closed on what it does not model: an unclosed comment, a comment between 2 NAME_CHAR
    in a selector, a string that a line break, escaped or not, or its end leaves open, a backslash outside a string,
    "<!--" or "-->", an unquoted url() holding a quote, a "(", a brace, a backslash or a line break, a brace inside
    brackets or
    parentheses, unbalanced braces, brackets or parentheses, a rule inside a rule (CSS nesting), and an at-rule outside
    AT_RULES. The character before a comment is the last one read before it and before the empty comments that
    adjacent comments left, so a run of adjacent comments between 2 NAME_CHAR in a selector fails too."""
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
    pseudo-element) is taken to match, and a namespace makes the selector match. What sits in a string counts for
    nothing (blank_strings)."""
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
    stylesheets that css_rules() cannot read. It holds every rule that can_match() reads as able
    to match an element of classes, every keyframe among them (from, to or a percentage carries no class), every
    @font-face rule, and every rule that sets a custom property that a rule it holds names in var(), until no more
    is added."""
    problems: list[str] = []
    read: list[tuple[str, tuple[str, str, tuple[str, ...]]]] = []
    for relative, css in sheets:
        rules, problem = css_rules(css)
        if problem or not rules:
            problems.append(f"{relative} {problem or 'holds no rule'}; it cannot be read.")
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
    pins each whole stylesheet by its full sha256."""
    return [f"{hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]} {name}" for name, text in held]


def sheet_problems(sheets: list[tuple[str, str]], classes: dict[str, set[str]], pin: list[str]) -> list[str]:
    """For the stylesheets sheets, as (path, css) pairs read together: css_rules() can read each, and rule_pins() gives
    exactly the rules of pin, in its order; each rule it gives that pin does not hold there, and each rule of pin it
    does not give there, is a problem."""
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


def pinned_classes(gate) -> dict[str, set[str]]:
    """Each tag of the gate's CLASS_PIN with every class it may carry in any place there."""
    classes: dict[str, set[str]] = {}
    for maps in gate.CLASS_PIN.values():
        for held in maps:
            for tag, names in held.items():
                classes.setdefault(tag, set()).update(names)
    return classes


def committed_rules(root: Path = REPO_ROOT) -> tuple[list[str], list[str]]:
    """The rules of STYLESHEETS under root that rule_pins() holds for the gate's CLASS_PIN, and the problems of reading
    them."""
    try:
        classes = pinned_classes(load_gate())
    except (Exception, SystemExit) as error:
        return [], [f"CLASS_PIN could not be read from tools/{GATE.name}: {error!r}"]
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
    """The rules of STYLESHEETS under root that can_match() reads as able to match an element the gate's CLASS_PIN
    names are exactly those of PIN_FILE under root (RULE_PIN, for the committed tree)."""
    held, problems = committed_rules(root)
    try:
        pin = (root / PIN_FILE).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as error:
        return problems + [f"{PIN_FILE} could not be read: {error}"]
    return problems or [f"{problem} Update the pin only as the docstring of tools/{Path(__file__).name} says."
                        for problem in diff_problems(pin, held)]


def pin_case_problems(files: list[str] = STYLESHEETS + [PIN_FILE]) -> list[str]:
    """stylesheet_problems(), on a copy of files (STYLESHEETS and PIN_FILE by default) with the fault of each of
    PIN_CASES, gives problems that hold each of its words, or none where it gives none; a fault whose text the copy does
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
        problems += [f"the stylesheets no longer give the pinned rule {line.partition(' ')[2]!r} there, or give it "
                     "changed." for line in pin[first:last]]
        problems += [f"the stylesheets give the rule {text!r}, {ADDED}; can_match() reads it as able to "
                     "match an element the gate's CLASS_PIN names, or it sets a custom property that a pinned rule "
                     "uses." for _, text in held[start:end]]
    return problems


def paragraph_links(gate, parser) -> list:
    """Each link on a family page that can be its required link back as the committed pages give one, with the kind
    "a link back": a link to /install/#get or /install/#test outside every element of INERT_ELEMENTS, not hidden, with
    visible text and no class, which no li holds (a link in a step cannot pass the pins of a link back, which allow
    no li around it). The required link back is the first of them on each committed page, and a later 1 (in a
    div.callout, say) is the required link back once those before it are gone, so the pins of a link back must hold
    them all."""
    by_order = {element["order"]: element for element in parser.elements}
    links = []
    for anchor in parser.anchors:
        element = by_order[anchor["order"]]
        ancestors = [other["tag"] for position, other in gate.pin_positions(parser, element) if position == 1]
        if (anchor["href"] in ("/install/#get", "/install/#test") and not anchor["inert"] and not anchor["hidden"]
                and anchor["text"] and not anchor["classes"] and "li" not in ancestors):
            links.append(("a link back", element))
    return links


def checked_kinds(gate, relative: str, parser) -> list:
    """The checked elements of a page, each with its kind, as the gate's pins hold them: install_kinds() on the
    install page, and on a family page those of family_checked(), which holds only the required link back to each
    target, with each of paragraph_links(), which the pins of a link back must also hold."""
    if relative == PAGE:
        return gate.install_kinds(parser)
    kinds = gate.family_checked(relative, parser)[0]
    held = {element["order"] for kind, element in kinds if kind == "a link back"}
    return kinds + [link for link in paragraph_links(gate, parser) if link[1]["order"] not in held]


def class_pin_problems(pin: str = "CLASS_PIN", field: str = "classes", root: Path = REPO_ROOT,
                       loader=load_gate) -> list[str]:
    """The gate's CLASS_PIN (or ATTRIBUTE_PIN, with field "attrs") holds, for each kind, exactly the classes (or the
    attributes) the pages under root give that checked element, each of its ancestors and each element it holds, by
    tag, so that the pin cannot be widened unnoticed."""
    try:
        gate = loader()
        found = {kind: ({}, {}, {}) for kind in getattr(gate, pin)}
        for relative in (PAGE, CLAUDE, CHATGPT, GEMINI, COPILOT, OTHER):
            parser = gate.parse((root / relative).read_text(encoding="utf-8"))
            for kind, element in checked_kinds(gate, relative, parser):
                for position, other in gate.pin_positions(parser, element):
                    if other[field]:
                        found[kind][position].setdefault(other["tag"], set()).update(other[field])
    except (Exception, SystemExit) as error:
        return [f"{pin} of tools/{GATE.name} could not be checked: {error!r}"]
    problems: list[str] = []
    for kind, maps in getattr(gate, pin).items():
        recorded = tuple({tag: set(names) for tag, names in held.items()} for held in maps)
        if recorded != found[kind]:
            problems.append(f"{pin} of tools/{GATE.name} gives {kind} {recorded}; the committed pages give "
                            f"{found[kind]}.")
    return problems


def inventory_case_problems() -> list[str]:
    """The inventories of the gate's CLASS_PIN, ATTRIBUTE_PIN and TAG_PIN pass on a copy of the pages with STEP_LINK,
    a further link back to #get in a Gemini step, which the gate passes too (CASES): each reads, as the gate does, only
    the required link back to each target."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        STEP_LINK(root)
        found = class_pin_problems(root=root) + class_pin_problems("ATTRIBUTE_PIN", "attrs", root) + tag_pin_problems(root)
    return [f"with a further link back to #get in a Gemini step: {problem}" for problem in found]


def head_pin_problems(loader=load_gate) -> list[str]:
    """The gate's HEAD_PIN holds exactly the meta, link and base elements that the committed pages carry, by the
    gate's head_key(), each with every attribute it carries and that attribute's value, None only where
    FREE_HEAD_VALUES leaves it free, so that the pin cannot be widened unnoticed; the elements of 1 key carry the same
    attributes, with the same values where they are not free."""
    try:
        gate = loader()
        found: dict = {}
        problems: list[str] = []
        for relative in (PAGE, CLAUDE, CHATGPT, GEMINI, COPILOT, OTHER):
            for element in gate.parse((REPO_ROOT / relative).read_text(encoding="utf-8")).elements:
                if element["tag"] not in ("meta", "link", "base"):
                    continue
                key = gate.head_key(element["tag"], element["values"])
                free = FREE_HEAD_VALUES.get(key)
                values = {name: None if name == free else value for name, value in element["values"].items()}
                if found.setdefault(key, values) != values:
                    problems.append(f"{relative} carries {key} as {values}, another page as {found[key]}.")
    except (Exception, SystemExit) as error:
        return [f"HEAD_PIN of tools/{GATE.name} could not be checked: {error!r}"]
    if gate.HEAD_PIN != found:
        problems.append(f"HEAD_PIN of tools/{GATE.name} holds {gate.HEAD_PIN}; the committed pages carry {found}.")
    return problems + [f"FREE_HEAD_VALUES names {key}, which no committed page carries."
                       for key in FREE_HEAD_VALUES if key not in found]


def rule_attributes(held: list[tuple[str, str]]) -> set[str]:
    """The attributes that the attribute selectors of the rules of held name, read from each rule's name (its file
    name and preludes) with its strings blanked, in lower case."""
    return {name.lower() for rule, _ in held for name in ATTRIBUTE_NAME.findall(blank_strings(rule))}


def attribute_pin_problems() -> list[str]:
    """The gate's RULE_ATTRIBUTES holds exactly the attributes that the attribute selectors of the committed rules the
    rule pin holds name, HIDING_ATTRIBUTE aside, so that the gate cannot drop one unnoticed."""
    held, problems = committed_rules()
    if problems:
        return problems
    try:
        recorded = set(load_gate().RULE_ATTRIBUTES)
    except (Exception, SystemExit) as error:
        return [f"RULE_ATTRIBUTES could not be read from tools/{GATE.name}: {error!r}"]
    named = rule_attributes(held) - {HIDING_ATTRIBUTE}
    if recorded != named:
        return [f"RULE_ATTRIBUTES of tools/{GATE.name} holds {sorted(recorded)}; the pinned rules name {sorted(named)}."]
    return []


def header_pin_problems(loader=load_gate) -> list[str]:
    """The gate's INSTALL_HEADERS holds, for each URL pattern of the committed site/_headers that the gate's
    reaches_page() reads as able to match an install page or a file the pages load, exactly the headers and values
    that the file sets there, and no detach, so that the header pin cannot be widened unnoticed."""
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
                "pages load."]
    return []


def tag_pin_problems(root: Path = REPO_ROOT, loader=load_gate) -> list[str]:
    """The gate's TAG_PIN holds, for each kind, exactly the tags the pages under root give that checked element, each
    of its ancestors and each element it holds, so that the pin cannot be widened unnoticed."""
    try:
        gate = loader()
        found = {kind: (set(), set(), set()) for kind in gate.TAG_PIN}
        for relative in (PAGE, CLAUDE, CHATGPT, GEMINI, COPILOT, OTHER):
            parser = gate.parse((root / relative).read_text(encoding="utf-8"))
            for kind, element in checked_kinds(gate, relative, parser):
                for position, other in gate.pin_positions(parser, element):
                    found[kind][position].add(other["tag"])
        recorded = {kind: tuple(set(tags) for tags in held) for kind, held in gate.TAG_PIN.items()}
    except (Exception, SystemExit) as error:
        return [f"TAG_PIN of tools/{GATE.name} could not be checked: {error!r}"]
    return [f"TAG_PIN of tools/{GATE.name} gives {kind} {recorded[kind]}; the committed pages give {found[kind]}."
            for kind in recorded if recorded[kind] != found[kind]]


def page_attribute_pin_problems(loader=load_gate) -> list[str]:
    """The gate's PAGE_ATTRIBUTES holds, for each tag, exactly the attributes that the committed pages give an element
    of that tag, anywhere on them, and no tag whose elements carry none, so that the pin cannot be widened unnoticed."""
    try:
        gate = loader()
        found: dict[str, set[str]] = {}
        for relative in (PAGE, CLAUDE, CHATGPT, GEMINI, COPILOT, OTHER):
            for element in gate.parse((REPO_ROOT / relative).read_text(encoding="utf-8")).elements:
                if element["attrs"]:
                    found.setdefault(element["tag"], set()).update(element["attrs"])
        recorded = {tag: set(names) for tag, names in gate.PAGE_ATTRIBUTES.items()}
    except (Exception, SystemExit) as error:
        return [f"PAGE_ATTRIBUTES of tools/{GATE.name} could not be checked: {error!r}"]
    if recorded != found:
        return [f"PAGE_ATTRIBUTES of tools/{GATE.name} holds {recorded}; the committed pages give {found}."]
    return []


def page_tag_pin_problems(loader=load_gate) -> list[str]:
    """The gate's PAGE_TAGS holds exactly the tags of the elements of the committed pages, anywhere on them, so that
    the pin cannot be widened unnoticed."""
    try:
        gate = loader()
        found = {element["tag"] for relative in (PAGE, CLAUDE, CHATGPT, GEMINI, COPILOT, OTHER)
                 for element in gate.parse((REPO_ROOT / relative).read_text(encoding="utf-8")).elements}
        recorded = set(gate.PAGE_TAGS)
    except (Exception, SystemExit) as error:
        return [f"PAGE_TAGS of tools/{GATE.name} could not be checked: {error!r}"]
    if recorded != found or len(recorded) != len(gate.PAGE_TAGS):
        return [f"PAGE_TAGS of tools/{GATE.name} holds {sorted(gate.PAGE_TAGS)}; the committed pages give {sorted(found)}."]
    return []


def name_reading_problems(loader=load_gate) -> list[str]:
    """The gate's parse() and name_text(), run in this process on fragments, apart from the pins, read a family page
    heading as check 4 says: each br that no element hides, </br> included, reads as 1 space, a hidden br as nothing,
    and U+034F is kept, while has_visible_text() reads text of only U+034F or U+0000 as not visible."""
    expected = (
        ("<h1>Other AI<br>systems</h1>", "other ai systems"),
        ("<h1>Other AI</br>systems</h1>", "other ai systems"),
        ("<h1>Other AI<br hidden>systems</h1>", "other aisystems"),
        ("<h1>Other AI<span hidden><br></span>systems</h1>", "other aisystems"),
        ("<h1>Chat&shy;GPT</h1>", "chatgpt"),
        ("<h1>Chat\u034fGPT</h1>", "chat\u034fgpt"),
    )
    try:
        gate = loader()
        problems = [f"parse() and name_text() read {markup!r} as {gate.name_text(gate.parse(markup).h1[0]['chars'])!r}, "
                    f"not {name!r}." for markup, name in expected
                    if gate.name_text(gate.parse(markup).h1[0]["chars"]) != name]
        problems += [f"has_visible_text() reads {text!r} as visible." for text in ("\u034f", "\0", "\u200b\u034f")
                     if gate.has_visible_text(text)]
        # load_path() reads a load target as a path from the site's root, refusing a . or .. segment even where the
        # path it names is pinned, so its refusal does not rest on the pin alone.
        paths = ((f"/assets/baseline/copy.js?v={PAGE_BASELINE}", "assets/baseline/copy.js"), ("/assets/./baseline/copy.js", None),
                 ("/assets/baseline/../baseline/copy.js", None), ("assets/baseline/copy.js", None),
                 ("//host/assets/baseline/copy.js", None), ("/assets/%2e%2e/images/a.png", None))
        problems += [f"load_path() reads {target!r} as {gate.load_path(target)!r}, not {path!r}."
                     for target, path in paths if gate.load_path(target) != path]
    except (Exception, SystemExit) as error:
        return [f"the name reading of tools/{GATE.name} could not be checked: {error!r}"]
    return problems


# Fragments in which the gate's parse() reads a link to #get as hidden: by its own attribute; by a hiding ancestor; by a
# hiding class on an ancestor; by a details without open, which the gate reads as hiding all its content but its first
# summary child; by a noscript ancestor, 1 of HIDING_ELEMENTS; and, on a page that parse() hides as a whole, by a hiding
# body start tag before or after the link or by a frameset start tag.
HIDDEN_LINKS = (
    '<a href="/install/#get" hidden>Back</a>',
    '<div hidden><p><a href="/install/#get"><span>Back</span></a></p></div>',
    '<p class="vh"><a href="/install/#get">Back</a></p>',
    '<details><summary>More</summary><a href="/install/#get">Back</a></details>',
    '<noscript><a href="/install/#get">Back</a></noscript>',
    '<h1>Claude</h1><a href="/install/#get">Back</a><body hidden>',
    '<h1>Claude</h1><div><body hidden></body><a href="/install/#get">Back</a></div>',
    '<frameset><h1>Claude</h1><a href="/install/#get">Back</a>',
)


def hidden_link_problems(loader=load_gate) -> list[str]:
    """The gate's parse(), run in this process on the 8 fragments of HIDDEN_LINKS, gives no visible text to a link that
    it reads as hidden on a fragment that it does not hide as a whole, so on those fragments the filter of the links
    back on not hidden in family_checked() is implied by its filter on visible text; this fails if, on 1 of them, it
    gives such a link visible text. It reads only the anchors, h1 elements and page_hidden of the parser that parse()
    returns, and never calls family_checked(), which holds the 2 filters. On a fragment that parse() hides as a whole, a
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
                problems.append(f"parse() gives visible text to a link that it reads as hidden in {markup!r}, so the "
                                "filter of the links back on not hidden is no longer implied by the filter on visible "
                                "text.")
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
    checks = (class_pin_problems, head_pin_problems, header_pin_problems, tag_pin_problems, page_attribute_pin_problems,
              page_tag_pin_problems, name_reading_problems, end_tag_problems, loaded_segment_problems)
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
    "committed_rules": "of the gate, it reads only CLASS_PIN, which exiting_gate() leaves as the gate binds it",
    "attribute_pin_problems": ("of the gate, it reads only RULE_ATTRIBUTES and, through committed_rules(), CLASS_PIN, "
                               "which exiting_gate() leaves as the gate binds them"),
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


# Check 7: for each class of character that redirect_break() of the gate refuses (True) or allows (False), 1 character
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
READER_NAMES = ("die", "exact_path_problem", "fold", "list_folder", "load_path", "load_tool", "occupied",
                "path_segment", "pinned_files", "reaches_install", "redirect_break", "redirect_problems",
                "target_problem")
# Check 7: the other names of the gate that those functions read and that a statement of the gate binds, its constants
# and imports, as reader_names() derives them.
READER_GLOBALS = ("EXACT_SEGMENT", "FOLD_REDIRECTS", "LITERAL_SEGMENT", "LOADED_SEGMENTS", "Path", "REDIRECT_TARGETS",
                  "REPO_ROOT", "REQUESTED_FILES", "REUSED_NAMES", "functools", "os", "re", "stat", "sys", "types")
# Check 7: the sha256 of reader_pin_text() for each name of READER_NAMES and READER_GLOBALS, in UTF-8, recorded after a
# reviewer read the code and the value of each. A reviewer records a new digest only after reading the change.
READER_SHA256 = {
    "die": "392efc718af6e835c89ca360001dc95775121092b3e10dd75c9050a821bcd97b",
    "exact_path_problem": "b5267b698166b41e969641c17ccf3e9e65a84eefa5531a294a5f6c37c5d9ccd3",
    "fold": "74d25268877834150b1e50a9999490a6ae7c3ab9d0042822b442f7200e694813",
    "list_folder": "29368418d4f88c591b1cca2caca3ca78249da0286becc74689b5f76e277ab381",
    "load_path": "59548c43b2d8c758f8b9e3fdfbec24f31a98afa82c493196e8927b650287091b",
    "load_tool": "88e8cbae8e9db445cdc4e3bb185634f6a21f7140aa42aaa94941c4e0e7cdca46",
    "occupied": "28ea039c437cae7e67c7b9d61bd398d60b9b136aded480afaa8c3b10a2a67190",
    "path_segment": "5d9a1e5cbccfb7fb2823290a8dcaa4778e87c7b18f4f1ebddc7de6b9b6a0a861",
    "pinned_files": "3bd69b5a098bac275f719dff08f9a3dcc7794db1372361a76e072a653c09517f",
    "reaches_install": "be81c8b70d07bb5d0ac4db0b1d54f641558aae970eba6ab1a6d1e2f92c9cb8e7",
    "redirect_break": "775340540fd3db064acb684840f4eb493f12474e564b8e70ab788f809d1d8cac",
    "redirect_problems": "0b46f8f52f9dc7767ab97cf2fe31968f15182c83739a285256acdef5781635d6",
    "target_problem": "9ab8d4bcd7a3c5ca07cc7aa9ec13f69d4e24e6fb087e6f5a27015101ae5a22cd",
    "EXACT_SEGMENT": "8c6c96af990441a69281d416c0b374cdf4bc9351ab4cac03c0370b9b325e619d",
    "FOLD_REDIRECTS": "85a5eff27fd31e4a607516b94da7f2add4f64ed9e4ba74b57fd28c1dc3f15d9d",
    "LITERAL_SEGMENT": "da8c981cf383c8012d57b9730ef442cf3e9af548d13489a5aef74e8a711d90fd",
    "LOADED_SEGMENTS": "f2d981503e02ea36966dbfb4b710c5e38aacc7bcc313d4b8df38349d8de5f61a",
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
# binding_sites() reads each other string that a node other than an import or its aliases holds, but in a type comment,
# as a name that the node binds or declares, so that it fails closed: an entry left out here makes it find more, not
# less.
UNBOUND_FIELDS = frozenset({("Attribute", "attr"), ("Constant", "kind"), ("Constant", "value"),
                            ("Interpolation", "str"), ("MatchClass", "kwd_attrs"), ("TypeIgnore", "tag"),
                            ("keyword", "arg")})


def binding_sites(tree: ast.Module) -> dict[str, list[int]]:
    """Each name that the source of tree binds or declares anywhere, at any depth and in any scope, with the line of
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
    binding_form_problems() holds it, through the reader pin, with each form at each depth of BINDING_DEPTHS."""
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
    global; a function so read is read in turn, and each other such name is a global. A name that the gate binds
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
    """The statements at the top level of tree that bind name: a def or a class, an assignment to it and an import."""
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
    """A value of the gate that pin_value() does not write, since no text that it writes would hold what it reaches."""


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
    """A value of the gate as reader_pin_text() writes it: a pattern by its text and flags, a module or a class by its
    name, a path by its place in this repository and plain data (plain_data()) by repr(), each kind matched as the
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
    raise UnpinnableValue(f"its value, an object of {type(value).__module__}.{type(value).__qualname__}, is not plain "
                          "data, a pattern, a module, a class or a path, so no text that the pin writes holds what it "
                          "reaches")


def reader_pin_text(statement: ast.stmt, value) -> str:
    """What READER_SHA256 holds for a pinned name: the syntax tree of the statement of the gate that binds it, with no
    line numbers and with the docstring of a def or a class left out, and its value as the loaded gate holds it: the
    value of a name that a def binds by the type of each wrapper around it and by its defaults, and any other value by
    pin_value(), so that a value that a def does not bind does not pass as a function by having __wrapped__."""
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
    more; for a star import; for each name that the source binds other than exactly once, by a statement at its top
    level; for each function that the loaded gate binds to anything but the function that its def makes: a function,
    with that def's own code object, the gate's globals and no closure; for each name whose value pin_value() refuses
    (UnpinnableValue); and for each name whose reader_pin_text() does not hash to its digest in READER_SHA256. In place
    of all of these, 1 problem that names the error, if reading the source or loading the gate raises an exception or
    SystemExit: a source that does not parse or compile, a gate from which reader_names() cannot derive the names, or
    a gate whose code raises when it loads. each_name_control_problems() holds each of these rules for every name
    that it is stated for, and the problem that names the error as exactly 1 problem for a SyntaxError, a ValueError,
    a SystemExit and a KeyError. binding_form_problems() holds the rule of a binding exactly 1 time, by a statement at
    the top level, for every name with each form of BINDING_FORMS at each depth of BINDING_DEPTHS; a check that skips
    a binding by another trait of it, the traits that residual 4 of the module docstring names, or an error path that
    gives more than 1 problem for another error, is held by no finite set of gates (residual 4 of the module
    docstring)."""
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
            problems.append(f"tools/{GATE.name} binds {name} at lines {sites.get(name, [])}, not exactly once, by a "
                            "statement at its top level, so the pin cannot hold the binding that runs")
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
                problems.append(f"the loaded gate binds {name} to {value!r}, not to the function that its def at line "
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
# statement at the gate's top level that binds PIN_NAME and leaves its value as it was, so that the reader pin must
# fail by the lines at which binding_sites() finds PIN_NAME, not by its count of statements: each as True, put on the
# line of PIN_NAME's statement before it, or False, put after the gate's last line, its text, and the line of its text
# that binds PIN_NAME, counted from 1. On that line: an assignment expression, a comprehension and a lambda
# parameter; after the last line: an assignment inside a false conditional, a for over nothing and a parameter of a
# def.
GATE_BINDINGS = ((True, "({name} := ()); ", 1), (True, "[{name} for {name} in ()]; ", 1),
                 (True, "(lambda {name}: 0); ", 1), (False, "\nif False:\n    {name} = ()\n", 3),
                 (False, "\nfor {name} in ():\n    pass\n", 2), (False, "\ndef qz({name}):\n    pass\n", 2))
# Check 7: the kinds of scope that hold a statement, other than the top level, in which binding_form_problems() puts
# each form of BINDING_FORMS, each as its code, its words and its head, in which "{}" is z for the outer of 2 scopes
# and y for the inner: a def, an async def and a class. binding_depths() makes the depths of BINDING_DEPTHS from them.
BINDING_SCOPES = (("D", "a def", "def q{}():\n"), ("A", "an async def", "async def q{}():\n"),
                  ("C", "a class", "class Q{}:\n"))
# Check 7: for each need that an entry of BINDING_FORMS names, the codes of the innermost scopes, M for the top level
# and those of BINDING_SCOPES, in which Python compiles a form with that need, and the reason that it refuses the form
# in each other scope. binding_inventory_problems() holds each reason: each placement that it leaves out must fail to
# compile, and each other placement must compile.
BINDING_NEEDS = {"": ("MDAC", ""),
                 "async": ("A", "Python compiles an async for, an async with and an async list, set or dict "
                                "comprehension only where the innermost scope is an async def"),
                 "function": ("DA", "Python compiles a nonlocal statement only where a def or an async def that "
                                    "encloses it binds the name, and a class scope does not count")}


def binding_depths() -> tuple[tuple[str, str, str, int, str], ...]:
    """The depths at which binding_form_problems() puts each form of BINDING_FORMS, made from BINDING_SCOPES and not
    listed by hand: the top level, inside a false conditional, each kind of scope of BINDING_SCOPES alone at the top
    level and each nesting of 2 of them, the 1st named the outer; the module docstring states the count of depths.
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
    parent node that holds it, not listed form by form: each as its words, its text, which binds {name} exactly 1 time
    on each line that holds {name}, and its need, a key of BINDING_NEEDS. They are a name as the target, alone, inside
    a tuple, inside a list and starred, of an assignment, a for, an async for, a with and an async with, and alone,
    inside a tuple and inside a list, of a del statement; the 2nd target of a chained assignment, an augmented and an
    annotated assignment, an annotation with no value, an assignment expression and a type alias; each of the 5 kinds
    of parameter of a def, an async def and a lambda; each of the 3 kinds of type parameter of a def, an async def, a
    class and a type alias; the target of a list, a set, a dict and a generator comprehension, each sync and async; a
    capture, an as pattern, a star and the rest of a mapping pattern in each kind of pattern that holds a pattern (the
    case itself, a sequence, a value of a mapping, a class pattern by position and by keyword, an as pattern and an
    or pattern), a star only in a sequence, since Python compiles it nowhere else (INVENTORY_REFUSED); an import, a
    dotted import, a from import, each with and without an asname where Python has both; a def, an async def and a
    class; an except and an except* clause; and the global and the nonlocal statement, which declare a name and which
    binding_sites() reads as a binding. The star import binds names that the source does not name, so it is not here:
    the reader pin refuses it apart. The global statement comes 1st, since Python refuses a global statement at the top
    level after a binding of the name there; and the form of the nonlocal statement also assigns the name in the def
    that encloses it, since Python refuses a nonlocal statement with no such binding. binding_inventory_problems()
    holds that these forms hold every binding node in every parent node that the ast module gives for it."""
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
# holds only that each is a field of its class.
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
    each kind of FINAL_KINDS that is in none of the 3 tuples; unless reader_pin_text() raises it for a value with
    __wrapped__ that a statement other than a def binds; unless binding_sites() finds PIN_NAME bound or declared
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
    it, since it is otherwise no faithful stand-in for the committed gate, and that it has the layout of the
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
            problems.append(f"reader_pin_problems() gives {found!r} on {label}, so it is no faithful stand-in for "
                            f"tools/{GATE.name}")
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
                problems.append(f"{label} with {replacement!r} does not keep the comments of {label}, so the replaced "
                                "span reaches a comment beside the statement")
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
    of the parent that holds it, its own node class, with the context of a name node, and whether it is async. Each
    node of BINDING_NODES in each field of each class whose type admits it; each name node in each field of
    TARGET_FIELDS; and each statement of BINDING_STATEMENTS, whose parent is a block of statements ("block"). A node
    that holds arguments, a with item, a comprehension or a case stands in for it as the parent, so that a parameter of
    a def, of an async def and of a lambda, the target of an async and a sync comprehension of each kind and that of a
    with and an async with are each a member of its own."""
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
    out that Python compiles, naming the reason that BINDING_NEEDS gives. So a binding node left out of BINDING_FORMS in
    any parent that the ast module gives for it, sync or async, fails, as does a placement left out with no reason. It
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
            problems.append(f"{where} does not state {words!r}, the count that the pinned literals give")
    return problems


def binding_form_problems(names: tuple[str, ...] | None = None) -> list[str]:
    """The problems of binding_pin_problems(), which holds the generator against literals apart from it, so that a
    generator narrowed to fewer forms, depths or placements fails, and of binding_inventory_problems(); and, for each
    name of READER_NAMES and READER_GLOBALS, or of names if given, a problem unless binding_form_gate() of the name
    places exactly the pairs of binding_pairs(), each form at each depth at which Python compiles it, each exactly 1
    time, read from the tables apart from binding_placements(), so that a placement that binding_placements() leaves
    out fails; and unless reader_pin_problems(), given binding_form_gate() of the name, gives exactly 1 problem, the
    problem that the gate binds the name at lines other than once, by a statement at its top level, and names in it
    exactly the line of that statement and the line of each binding that a form of BINDING_FORMS adds at each depth of
    BINDING_DEPTHS, each as many times as it binds the name there, so that a binding check that skips any 1 form, at
    any 1 depth, for any 1 name, fails. Each problem names the form and the depth of each line that the reader pin does
    not name, and each line that it names and no binding gives. It holds the forms and the depths that those 2 tables
    give; a check that skips a binding by any other trait of it, the traits that residual 4 of the module docstring
    names, is not held by any finite set of such gates and rests on review (residual 4 of the module docstring).
    control_problems() holds its rules."""
    gate = f"tools/{GATE.name}"
    problems: list[str] = binding_pin_problems() + binding_inventory_problems()
    pairs = binding_pairs()
    for name in (*READER_NAMES, *READER_GLOBALS) if names is None else names:
        where = f"the committed gate with {name} bound by each binding form at each depth"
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
                             r"by a statement at its top level, so the pin cannot hold the binding that runs",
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
    slice, which is in none of the 3 tuples, and for map, whose bare subclass cannot be made with no arguments; with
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
    rebound to stand-ins that add a binding of LOADED_SEGMENTS after the result of the builder, a problem that each
    built base gate is no faithful stand-in; with both builders rebound to stand-ins that add a 2nd statement of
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
    that finds no problem, to 1 that gives each problem 2 times, to 1 that leaves out the 1st line that each problem
    names, to 1 that leaves out the last, to 1 that names line 0 too and to 1 that names the last line 2 times, a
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
    # function to the function that its def makes, with that def's own code object and the gate's globals, held with
    # READER_ROOT rebound in the loaded gate to a function with another code object and to 1 with other globals.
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
               [(f"the loaded gate binds {READER_ROOT} to ", ", not to the function that its def at line ")],
               load_gate=loading_with(change))
    expect("pin_value_problems() with builders that return their source", pin_value_problems,
           [(f"{label}, {name}() of tools/{GATE.name}, is not in the layout", "")
            for label, name in (("the shared-line gate", "shared_stand_in"), ("the reflowed gate", "reflowed_stand_in"))],
           pin_reflowed_gate=reflowed_stand_in, pin_shared_gate=shared_stand_in)

    def moved(name: str, change):
        """A stand-in for pin_shared_gate() named name: its result with the text from the start of the 1st of the 3
        statements that it moves to the end of their line replaced by change() of the texts of the 3 statements and of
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
    # that the built base gate stays a faithful stand-in and the problem for that part is the one that it must give.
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
           [("reader_pin_problems() gives ", f"on {label}, so it is no faithful stand-in")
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
    # binding, held with no problem, with each problem 2 times, with the 1st line of the gate's bindings, that of the
    # global statement at the top level, left out, with the line of the statement, the last, left out, with line 0
    # added and with the last line named 2 times, a problem for each name.
    form_gate = "on the committed gate with "
    for what, stand_in, start, inner in (
            ("that finds no problem", lambda source=None: [], f"reader_pin_problems() gives [] {form_gate}",
             ", not exactly 1 problem that names the lines"),
            ("that gives each problem 2 times", lambda source=None: real_reader(source) * 2,
             "reader_pin_problems() gives [", ", not exactly 1 problem that names the lines"),
            ("that leaves out the 1st line", relined(lambda lines: sorted(lines)[1:]),
             "reader_pin_problems() does not find ", " bound by a global statement at the top level, inside a false "),
            ("that leaves out the last line", relined(lambda lines: sorted(lines)[:-1]),
             "reader_pin_problems() does not name line ", ", the statement of "),
            ("that names line 0 too", relined(lambda lines: [0, *lines]),
             "reader_pin_problems() names line 0 of the committed gate with ", ", at which no form binds "),
            ("that names the last line 2 times", relined(lambda lines: [*lines, max(lines)]),
             "reader_pin_problems() names line ", ", or names it more times than forms bind it there")):
        expect(f"binding_form_problems() with a reader pin {what}", binding_form_problems,
               [(start, inner)] * len(pinned_names), reader_pin_problems=stand_in)
    # A committed gate that binds PIN_NAME by 0 statements, its statement renamed: pin_value_problems() and
    # binding_form_problems() must each name the count, not raise.
    def zero_controls() -> None:
        """The controls of a committed gate that binds PIN_NAME by 0 statements, built from GATE_BYTES, or a problem
        that names the count, with no control run, unless GATE_BYTES binds PIN_NAME by exactly 1 statement."""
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
                   [(f"the committed gate with {PIN_NAME} bound by each binding form at each depth could not be "
                     f"built: tools/{GATE.name} binds {PIN_NAME} by 0 statements at its top level, not by 1 "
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
    # Both sides of the rule of exactly 1 statement of PIN_NAME in pin_value_problems() and binding_form_gate().
    exactly("pin_value_problems() with a committed gate that binds PIN_NAME by 2 statements", pin_value_problems,
            [f"reader_pin_problems() gives ['{gate} binds {PIN_NAME} at lines ["] * 2,
            among="reader_pin_problems() gives ", GATE_BYTES=doubled)
    exactly("binding_form_gate() with a committed gate that binds PIN_NAME by 2 statements", built,
            [f"{gate} binds {PIN_NAME} by 2 statements at its top level, not by 1 statement"], GATE_BYTES=doubled)
    # A committed gate that does not parse: each check that parses it gives 1 problem that names the error.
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
             "binding form at each depth"], among="reader_pin_problems() ",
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
                            f"binds {PIN_NAME} by {count} statements, so its rule that the controls run only for "
                            "exactly 1 statement, with 1 problem that names the count otherwise, is not held")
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
               [(f"{name} of {gate} cannot be pinned: ", "")], load_gate=rebinding(name, lambda value, space: object()))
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
                   [(f"{gate} binds {name} at lines {sites}, not exactly once, by a statement at its top level", "")])
        unbound = b"".join((*rows[:start - 1], b"if True:\n", *(b"    " + each for each in rows[start - 1:end]),
                            *rows[end:]))
        what = f"the committed gate with the statement of {name} inside a true conditional"
        if name == READER_ROOT:
            exact(what, unbound, f"KeyError({name!r})")
        else:
            expect(f"reader_pin_problems() given {what}", lambda source=unbound: reader_pin_problems(source),
                   [(f"{gate} binds {name} at lines [{line + 1}], not exactly once, by a statement at its top level",
                     "")])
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
            expect(f"reader_pin_problems() with {name} bound to {what}", reader_pin_problems,
                   [(f"the loaded gate binds {name} to ", f", not to the function that its def at line {line} makes")],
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
    which a table part counts as opened; where a page leaves out an li's end tag before a sibling li; where a table
    start tag sits in a cell or a caption or after a table has ended; and for a self-closing svg, or circle or path
    directly in an svg. It reads 1
    where a browser may keep open an element that the parser closes (a p in a span, a b or an a, and a div around an
    open table cell, whose end tag a browser may ignore), where that parent is a table part outside the parents of
    TABLE_PARTS, which does not count as opened there, where a table start tag ends the table around it, where a
    self-closing tag in an svg is anything else or is not directly in it, and where the parser keeps any other element
    whose end tag a page omits before a sibling open around that sibling, as the gate's docstring states."""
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
                 # An end tag omitted before a sibling, other than an li directly in an li.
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
    """The gate's LOADED_SEGMENTS holds exactly the first path segments of the files the committed pages load: each
    src, each href of a link other than the canonical link, and each url() of STYLESHEETS, read from the address of
    its stylesheet, so that the redirect and header refusal of check 7 covers every 1 of them."""
    try:
        gate = loader()
        loads: set[str] = set()
        for relative in (PAGE, CLAUDE, CHATGPT, GEMINI, COPILOT, OTHER):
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
        unpinned = sorted(load for load in loads if gate.load_path(load) not in gate.pinned_files())
    except (Exception, SystemExit) as error:
        return [f"LOADED_SEGMENTS of tools/{GATE.name} could not be checked: {error!r}"]
    if any(not load.startswith("/") for load in loads):
        return [f"the committed pages load {sorted(load for load in loads if not load.startswith('/'))}, which is "
                "not a path from the site's root, so LOADED_SEGMENTS cannot cover it."]
    if unpinned:
        return [f"the committed pages or stylesheets load {unpinned}, which the gate's load_path() does not read as 1 "
                "of the files tools/check-baseline-pin.py pins."]
    if recorded != found:
        return [f"LOADED_SEGMENTS of tools/{GATE.name} holds {sorted(recorded)}; the committed pages load files under "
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


def workflow_path_problems(text: str | None = None) -> list[str]:
    """Each of the 2 path lists of WORKFLOW (pull_request and push) covers every file the gate, this test and the
    workflow read, and every path of the gate's SERVER_ENTRIES, as a file and at any depth under a directory, so that a
    change to any of them runs the workflow, and holds no negative pattern (1 that starts with !). GitHub reads the
    patterns in order, and a negative 1 excludes the paths it matches until a later pattern includes them again; this
    reads each positive pattern as a match on its own, so it fails closed on every negative pattern, wherever it sits
    and whatever it matches. A path list is the lines after a line that is only paths:, up to the first line, blank
    lines and comment lines aside, that is not indented deeper than it. Of those lines, this reads only an item
    written as - "PATTERN" or - 'PATTERN', with no backslash and no quote of that kind in the pattern and nothing after
    its closing quote but spaces and a comment that spaces set off, and refuses every other line, so an item it cannot
    read (unquoted, escaped, or with a doubled single quote), a negative pattern among them, fails instead of going
    unread. It reads no other form of a list: a paths: line with anything else on it (a flow sequence, an anchor, an
    alias or a comment), and items not indented deeper than paths:, hold no list here, so the workflow then has fewer
    than 2 path lists, and that fails."""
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
            *site_read_paths(), *promotion_read_paths()]
    for number, held in enumerate(lists, 1):
        problems += [f"path list {number} of {WORKFLOW} holds the negative pattern {pattern}; this test does not read "
                     "the order of the patterns, so it refuses every negative 1." for pattern in held if pattern[:1] == "!"]
        patterns = [glob_pattern(pattern) for pattern in held if pattern[:1] != "!"]
        problems += [f"path list {number} of {WORKFLOW} does not cover {path}, which the gate, its test or the "
                     "workflow reads."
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
        return [f"{WORKFLOW} lists site/_redirects {text.count(line)} times, not once in each path list."]
    # site/** covers site/_redirects too, so the removal takes both lines out.
    site_tree = '      - "site/**"\n'
    if text.count(site_tree) != 2:
        return [f"{WORKFLOW} lists site/** {text.count(site_tree)} times, not once in each path list."]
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
        return problems + [f"{WORKFLOW} lists functions/** {text.count(tree)} times, not once in each path list."]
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


# The build tool of the site, and the 2 tests whose set_mode() and MODES this file repeats for the promotion rehearsal
# (mode_copy_problems() holds the 3 copies alike).
BUILDER = "tools/build-site.py"
BUILD_TEST = "tools/test-build-site.py"
RELEASE_TEST = "tools/test-release-links.py"
MODE_COPIES = (BUILD_TEST, RELEASE_TEST)
# The edits of the negative controls of mode_copy_problems(), each a pattern that matches once in each file of
# MODE_COPIES and its replacement: the base of preview mode in set_mode(), and a third mode in MODES.
MODE_EDITS = (("the base of preview mode changed in set_mode()", r'else "/draft/"', 'else "/drafts/"'),
              ("a third mode added to MODES", r'(?m)^MODES = \("production", "preview"\)$',
               'MODES = ("production", "preview", "staging")'))
# The files and folders of this tree that promotion_root() copies into its scratch tree, beside the gate's own bytes:
# the inputs that a build of the site reads, the build tool and the gate's sibling tools.
PROMOTION_INPUTS = ("site", "site-src", "cleanlanguage/skills/cleanlanguage/SKILL.md",
                    "cleanlanguage/skills/cleanlanguage/references", ".baseline/pin.toml", "tools/sitemap-config.json",
                    BUILDER, "tools/vendor", "tools/check-headers.py", "tools/check-inline-code.py",
                    "tools/check-baseline-pin.py")
# The staged baseline copy of the preview build, and the live copy whose place it takes at promotion. Unit 8 of the
# gate's port (promotion) removes site/draft/ with the staged copy and site/install/<family>/ with CLAUDE, which
# promotion_root() and the put-back control of promotion_problems() read; that unit must change both reads in the
# same commit, or each run fails with FileNotFoundError, until unit 9 removes the rehearsal.
STAGED_BASELINE = "site/draft/assets/baseline"
LIVE_BASELINE = "site/assets/baseline"
# The line by which build-site.py --check names a file under site/ that the build does not generate and static_files
# does not list: a file that promotion removes with git rm.
STALE_LINE = re.compile(r"  - site/(.+) is not generated or listed in static_files; remove it or add it to the sources")
# That line for the crafted --check output of removal_control_problems(), with {} for the text after site/.
STALE_FORMAT = "  - site/{} is not generated or listed in static_files; remove it or add it to the sources"
# The first line of a --check run that finds a problem.
CHECK_HEADING = "Generated site problems found:"
# Why the rehearsal refuses to remove a file that --check names (stale_file()).
STALE_REFUSED = ("which the rehearsal does not remove: the text after site/ is not a relative path, with no empty, . "
                 "or .. part, to a regular file inside the resolved site/ of its copy that no link leads to")
# The crafted --check lines of removal_control_problems(), each with what it names, all of which the rehearsal must
# refuse: {outside} is the absolute path of a file outside the copy, so site/{outside} begins site//. The last names
# an allowed file before an absolute path, so that no file is removed before the line that is refused.
REMOVAL_CONTROLS = (("an absolute path", ("{outside}",)),
                    ("a path that climbs out of site/ by ..", ("../../outside/kept.txt",)),
                    ("a path through a link to a folder outside the copy", ("linked/kept.txt",)),
                    ("a path that is a link to a file outside the copy", ("linked.txt",)),
                    ("a path with a . part", ("./kept.html",)),
                    ("a path with an empty part", ("old//stale.html",)),
                    ("an allowed path before an absolute path", ("old/stale.html", "{outside}")))
# The longest that 1 build, 1 --check or 1 run of the gate in the rehearsal may take, in seconds.
PROMOTION_TIMEOUT = 600
# The reviewed output of the gate on the rehearsal's production build (promotion_problems()): its exit status, its
# lines on stdout and its lines on stderr, recorded from a real run of this test on the draft branch. Each unit of the
# gate's port removes the gaps that it closes and adds none; the list is empty, with exit 0, only once the production
# build passes the gate. Record a new value only after reading the gate's output that the failure line shows. Today
# the gate stops at its first check of the 5 family pages, which a production build no longer holds.
PROMOTION_GAPS = (3, (), ("check-install-page: site/install/claude/index.html does not exist",))
# 2 lines that the gate prints in no run, which the negative controls of promotion_problems() add.
UNLISTED_GAP = "check-install-page: a problem that PROMOTION_GAPS does not record"
SECOND_GAP = "check-install-page: a second problem that PROMOTION_GAPS does not record"
# The build modes of set_mode(), as BUILD_TEST defines them.
MODES = ("production", "preview")


def set_mode(root: Path, mode: str) -> None:
    """The set_mode() of BUILD_TEST and RELEASE_TEST, repeated here so that the promotion rehearsal puts its copy in
    production mode by the same text edits as the cases of those tests; mode_copy_problems() fails unless the 3 bodies
    are alike. It writes the copy's site-src/site.json base and preview members and its tools/sitemap-config.json
    draft-home exclusion for ``mode`` and raises AssertionError when these edits cannot put the copy in ``mode``."""
    if mode not in MODES:
        raise ValueError(f"unknown build mode {mode!r}")
    path = root / "site-src/site.json"
    text = path.read_text(encoding="utf-8")
    # A member followed by another loses its line; the last member loses its line and the comma before it.
    text = re.sub(r'\n  "(?:preview|provisional)": [^\n]*,(?=\n)', "", text)
    text = re.sub(r',\n  "(?:preview|provisional)": [^\n]*(?=\n\}\s*$)', "", text)
    base = "/" if mode == "production" else "/draft/"
    found = list(re.finditer(r'\n  "base": "[^"\n]*"(,?)\n', text))
    if len(found) != 1:
        raise AssertionError("site-src/site.json holds no single top-level base line")
    line = f'\n  "base": "{base}"' + (',\n  "preview": true' if mode == "preview" else "") + found[0].group(1) + "\n"
    text = text[:found[0].start()] + line + text[found[0].end():]
    config = json.loads(text)
    if config.get("base") != base or ("preview" in config) != (mode == "preview") or (
            mode == "preview" and config["preview"] is not True) or "provisional" in config:
        raise AssertionError(f"site-src/site.json cannot be put in {mode} mode by set_mode's text edits")
    path.write_text(text, encoding="utf-8")
    sitemap = root / "tools/sitemap-config.json"
    text = sitemap.read_text(encoding="utf-8")
    data = json.loads(text)
    exclude = [entry for entry in data["exclude"] if entry != "draft/index.html"] + (
        ["draft/index.html"] if mode == "preview" else [])
    # Only the exclude list's text is rewritten, with json.dumps's ", " separator, the committed file's own; every
    # other byte of the file is kept.
    found = list(re.finditer(r'("exclude": )\[[^\]]*\]', text))
    if len(found) != 1:
        raise AssertionError("tools/sitemap-config.json holds no single one-line exclude list")
    text = text[:found[0].start()] + found[0].group(1) + json.dumps(exclude) + text[found[0].end():]
    if json.loads(text) != {**data, "exclude": exclude}:
        raise AssertionError(f"tools/sitemap-config.json cannot be put in {mode} mode by set_mode's text edit")
    sitemap.write_text(text, encoding="utf-8")


def mode_definitions(source: str) -> dict[str, list[str]]:
    """The top-level set_mode() and MODES of source, each as ast.dump() writes it: set_mode() by its arguments and its
    body with any docstring left out, MODES by the value assigned to it."""
    found: dict[str, list[str]] = {"set_mode": [], "MODES": []}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name == "set_mode":
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            found["set_mode"].append(ast.dump(node.args) + ast.dump(ast.Module(body=body, type_ignores=[])))
        elif isinstance(node, ast.Assign) and [ast.unparse(target) for target in node.targets] == ["MODES"]:
            found["MODES"].append(ast.dump(node.value))
    return found


def mode_copy_problems(changed: tuple[str, str] | None = None) -> list[str]:
    """A problem unless this file and each file of MODE_COPIES define set_mode() and MODES exactly once at the top
    level, and unless the definitions of each name in those files are alike, by mode_definitions(), to this file's.
    changed, a path of MODE_COPIES and a text, gives the text that is read in place of that file, for the negative
    controls of promotion_problems(). A problem, too, when a file of MODE_COPIES or this file cannot be read or
    parsed."""
    own = f"tools/{Path(__file__).name}"
    try:
        held = {where: mode_definitions(changed[1] if changed is not None and changed[0] == where
                                        else (REPO_ROOT / where).read_text(encoding="utf-8")) for where in MODE_COPIES}
        ours = mode_definitions(Path(__file__).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError) as error:
        return [f"{', '.join(MODE_COPIES)} or {own} could not be read for set_mode() and MODES: {error!r}"]
    problems = [f"{where} defines {name} {len(found[name])} times at its top level, not 1"
                for where, found in (*held.items(), (own, ours)) for name in found if len(found[name]) != 1]
    return problems or [f"{name} of {where} differs from that of {own}; the rehearsal must put its copy in production "
                        "mode by the same text edits as those tests" for where in MODE_COPIES for name in ours
                        if held[where][name] != ours[name]]


def promotion_read_paths() -> list[str]:
    """The paths that the promotion rehearsal reads and that the workflow must cover: each file of MODE_COPIES, whose
    set_mode() it compares, each file of PROMOTION_INPUTS and every file under each folder of it, with a new file 2
    folders deep under each such folder. The gate's SERVER_ENTRIES, which it also copies, workflow_path_problems()
    requires on its own."""
    paths = list(MODE_COPIES)
    for relative in PROMOTION_INPUTS:
        source = REPO_ROOT / relative
        if source.is_dir():
            paths += [str(path.relative_to(REPO_ROOT)) for path in sorted(source.rglob("*")) if path.is_file()]
            paths.append(f"{relative}/a/b/new.txt")
        else:
            paths.append(relative)
    return paths


def promotion_run(root: Path, tool: str, *arguments: str) -> subprocess.CompletedProcess:
    """A run of the tool at root / tool as a separate process, with -I, in root, bounded by PROMOTION_TIMEOUT."""
    return subprocess.run([sys.executable, "-I", str(root / tool), *arguments], capture_output=True, text=True,
                          cwd=root, timeout=PROMOTION_TIMEOUT)


def server_entries() -> tuple[str, ...]:
    """The gate's SERVER_ENTRIES, read from the syntax tree of GATE_BYTES without running the gate: the value of its
    only top-level assignment to that name. ValueError unless there is exactly 1 and its value is a literal tuple of
    strings."""
    found = [node.value for node in ast.parse(GATE_BYTES).body if isinstance(node, ast.Assign)
             and [ast.unparse(target) for target in node.targets] == ["SERVER_ENTRIES"]]
    entries = ast.literal_eval(found[0]) if len(found) == 1 else None
    if not isinstance(entries, tuple) or not all(isinstance(entry, str) for entry in entries):
        raise ValueError(f"tools/{GATE.name} holds no single literal SERVER_ENTRIES tuple of strings")
    return entries


def promotion_stopped(what: str, result: subprocess.CompletedProcess) -> list[str]:
    """The problem that stops the rehearsal when a run of BUILDER, named by what after the tool, fails: the tool, its
    exit and its output."""
    return [f"{BUILDER}{what} exits {result.returncode} on the rehearsal's production copy: "
            f"{(result.stdout + result.stderr).strip()[:2000]}"]


def stale_file(site: Path, named: str) -> Path | None:
    """The file that a --check line names by named, the text after its site/, under site, the resolved site/ of the
    rehearsal's copy; None, so that the rehearsal refuses the line and removes nothing, unless named is a relative
    path whose parts, split at each /, are none of them empty, . or .., and unless site / named, resolved, is that
    same path, lies inside site and is a regular file. So an absolute path (site//etc/hosts, where pathlib would
    discard site), a path that climbs out of site/, and a path through a link, to a file or to a folder, are refused."""
    parts = named.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return None
    stale = site.joinpath(*parts)
    resolved = stale.resolve()
    if resolved != stale or resolved == site or not resolved.is_relative_to(site) or not resolved.is_file():
        return None
    return stale


def stale_removal_problems(root: Path, checked: subprocess.CompletedProcess) -> list[str]:
    """The removals of the rehearsal on its copy at root after checked, a run of BUILDER --check on it that did not
    pass. A problem that names the run unless it exits 1 with nothing on stderr, CHECK_HEADING as its first line and
    STALE_LINE as each other line. Else a problem for each line whose path stale_file() refuses, with STALE_REFUSED,
    and then no file is removed. Else it removes each named file, and each folder inside site/ that the removal leaves
    empty, as git rm would, and gives none."""
    lines = checked.stdout.splitlines()
    named = [STALE_LINE.fullmatch(line) for line in lines[1:]]
    if checked.returncode != 1 or lines[:1] != [CHECK_HEADING] or not all(named) or checked.stderr:
        return promotion_stopped(" --check", checked)
    site = (root / "site").resolve()
    stale = {match.group(1): stale_file(site, match.group(1)) for match in named}
    refused = [f"{BUILDER} --check names site/{text}, {STALE_REFUSED}" for text, path in stale.items() if path is None]
    if refused:
        return refused
    for path in stale.values():
        path.unlink()
        folder = path.parent
        while folder != site and folder.is_relative_to(site) and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
    return []


def tree_state(folder: Path) -> dict[str, str | bytes]:
    """Each entry under folder by its path relative to folder, with the target of a link, the bytes of a file, or
    "folder"; no link is followed."""
    state: dict[str, str | bytes] = {}
    for top, folders, files in os.walk(folder):
        for name in folders + files:
            path = Path(top) / name
            state[str(path.relative_to(folder))] = (f"a link to {os.readlink(path)}" if path.is_symlink() else
                                                    "folder" if path.is_dir() else path.read_bytes())
    return state


def removal_control_problems() -> list[str]:
    """The negative controls of stale_removal_problems(), on a small scratch tree rather than on a build: a copy at
    repo/ whose site/ holds kept.html, old/stale.html, a link linked to the folder outside/ beside repo/ and a link
    linked.txt to outside/kept.txt. Each of REMOVAL_CONTROLS, fed as the lines of a --check run that exits 1, must give
    a problem with STALE_REFUSED and leave every entry under the scratch tree, inside the copy and outside it, as it
    was; old/stale.html, fed alone, must be removed with the folder old/, and nothing else may change."""
    problems: list[str] = []
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch).resolve()
        root, outside = base / "repo", base / "outside"
        try:
            (root / "site" / "old").mkdir(parents=True)
            outside.mkdir()
            (root / "site" / "kept.html").write_text("kept\n", encoding="utf-8")
            (root / "site" / "old" / "stale.html").write_text("stale\n", encoding="utf-8")
            (outside / "kept.txt").write_text("outside\n", encoding="utf-8")
            (root / "site" / "linked").symlink_to(outside, target_is_directory=True)
            (root / "site" / "linked.txt").symlink_to(outside / "kept.txt")
            before = tree_state(base)
            for what, named in REMOVAL_CONTROLS:
                lines = [STALE_FORMAT.format(text.format(outside=outside / "kept.txt")) for text in named]
                found = stale_removal_problems(root, subprocess.CompletedProcess(
                    [], 1, "\n".join([CHECK_HEADING, *lines]) + "\n", ""))
                if not any(STALE_REFUSED in problem for problem in found):
                    problems.append(f"the removal control with {what} gives no refusal: {found!r}")
                if tree_state(base) != before:
                    problems.append(f"the removal control with {what} changes the scratch tree")
                    return problems
            found = stale_removal_problems(root, subprocess.CompletedProcess(
                [], 1, f"{CHECK_HEADING}\n{STALE_FORMAT.format('old/stale.html')}\n", ""))
            expected = {name: value for name, value in before.items() if name not in ("repo/site/old",
                                                                                     "repo/site/old/stale.html")}
            if found or tree_state(base) != expected:
                problems.append(f"the removal control with an allowed path gives {found!r} and does not remove only "
                                "site/old/stale.html and site/old/")
        except OSError as error:
            problems.append(f"the removal controls could not be set up or run: {error!r}")
    return problems


def promotion_root(scratch: Path) -> tuple[Path, list[str]]:
    """The scratch production build of the promotion rehearsal under scratch, with the problems that stopped it.

    It copies PROMOTION_INPUTS and the gate's own bytes, GATE_BYTES, to scratch / "repo", the live baseline copy
    under site/assets/baseline/ left out, and copies the staged baseline copy, STAGED_BASELINE, to its place, whole:
    tools/copy-baseline.py writes the same bytes at base /, since its pin's paths are relative to the output root, and
    it clears that folder before it writes. It copies, too, each of the gate's SERVER_ENTRIES that exists in this tree
    and is not yet in the copy, a link as a link, since promotion leaves them where they are and the gate reads them
    from its root. It puts the copy in production mode with set_mode() and runs BUILDER on it, then BUILDER --check.
    stale_removal_problems() removes each file that --check names as neither generated nor listed in static_files,
    and each folder that the removal leaves empty, as git rm would, and the rehearsal runs --check again. A build
    that fails, a --check line of any other kind, a named path that stale_file() refuses, or a second --check that
    fails stops it with a problem.

    It does not regenerate site/_redirects or site/sitemap.xml, as step 5 of promotion (unit 8 of the gate's port)
    does: the copy keeps this tree's files. The gate stops before it reads them today; the unit that adds the fold
    redirects (unit 6) must make the rehearsal write the production output of set-release-links.py's
    redirects_body(), and the sitemap unit (unit 7) the production sitemap, before either file counts in
    PROMOTION_GAPS."""
    root = scratch.resolve() / "repo"
    (root / "tools").mkdir(parents=True)
    (root / "tools" / GATE.name).write_bytes(GATE_BYTES)
    live = REPO_ROOT / LIVE_BASELINE
    for relative in PROMOTION_INPUTS:
        source, copied = REPO_ROOT / relative, root / relative
        copied.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, copied, symlinks=True,
                            ignore=lambda folder, names: [name for name in names if Path(folder) / name == live])
        else:
            shutil.copyfile(source, copied)
    shutil.copytree(REPO_ROOT / STAGED_BASELINE, root / LIVE_BASELINE, symlinks=True)
    for entry in server_entries():
        source, copied = REPO_ROOT / entry, root / entry
        if copied.exists() or copied.is_symlink() or not (source.exists() or source.is_symlink()):
            continue
        copied.parent.mkdir(parents=True, exist_ok=True)
        if source.is_symlink():
            copied.symlink_to(os.readlink(source))
        elif source.is_dir():
            shutil.copytree(source, copied, symlinks=True)
        else:
            shutil.copyfile(source, copied)
    set_mode(root, "production")
    built = promotion_run(root, BUILDER)
    if built.returncode != 0:
        return root, promotion_stopped("", built)
    checked = promotion_run(root, BUILDER, "--check")
    if checked.returncode != 0:
        removed = stale_removal_problems(root, checked)
        if removed:
            return root, removed
    again = promotion_run(root, BUILDER, "--check")
    return root, [] if again.returncode == 0 else promotion_stopped(" --check, after the removals,", again)


def promotion_gate(root: Path) -> tuple[int, tuple[str, ...], tuple[str, ...]]:
    """The gate's exit status, its lines on stdout and its lines on stderr, run on root as a separate process."""
    result = promotion_run(root, f"tools/{GATE.name}")
    return result.returncode, tuple(result.stdout.splitlines()), tuple(result.stderr.splitlines())


def promotion_gap_problems(found: tuple[int, tuple[str, ...], tuple[str, ...]],
                           gaps: tuple[int, tuple[str, ...], tuple[str, ...]] = PROMOTION_GAPS) -> list[str]:
    """A problem unless found, the gate's exit status and lines on stdout and on stderr, equals gaps: 1 for an exit
    status that differs, 1 for each line that gaps records and found lacks, 1 for each line that found holds and gaps
    does not record, and 1 for each stream whose lines are the same but in another order; each line counted as many
    times as it occurs. Where any is found, a last problem gives found whole, for review before it is recorded."""
    problems = [] if found[0] == gaps[0] else [
        f"the gate exits {found[0]} on the rehearsal's production build, not {gaps[0]}, as PROMOTION_GAPS records"]
    for stream, printed, recorded in (("stdout", found[1], gaps[1]), ("stderr", found[2], gaps[2])):
        lacking = collections.Counter(recorded) - collections.Counter(printed)
        added = collections.Counter(printed) - collections.Counter(recorded)
        for line, count in lacking.items():
            problems += [f"PROMOTION_GAPS records {line!r} on {stream}, which the gate does not print"] * count
        for line, count in added.items():
            problems += [f"the gate prints {line!r} on {stream}, which PROMOTION_GAPS does not record"] * count
        if not lacking and not added and printed != recorded:
            problems.append(f"the gate prints the lines that PROMOTION_GAPS records on {stream} in another order")
    return problems + ([f"the gate's whole output on the rehearsal's production build is {found!r}"]
                       if problems else [])


def with_lines(output: tuple[int, tuple[str, ...], tuple[str, ...]], stream: int,
               lines: tuple[str, ...]) -> tuple[int, tuple[str, ...], tuple[str, ...]]:
    """output, an exit status with lines on stdout and on stderr, with lines added at the end of stream, 1 for stdout
    and 2 for stderr."""
    return (output[0], *(output[index] + (lines if index == stream else ()) for index in (1, 2)))


def gap_controls(found: tuple[int, tuple[str, ...], tuple[str, ...]]) -> list[tuple[str, list[str]]]:
    """The negative controls of promotion_gap_problems(), each with what it changes, on found, the gate's output on
    the rehearsal's copy: for stdout and for stderr in turn, found with UNLISTED_GAP added; PROMOTION_GAPS with
    UNLISTED_GAP added; found with UNLISTED_GAP added twice and PROMOTION_GAPS with it added once, which a comparison
    of sets passes; and found with UNLISTED_GAP and SECOND_GAP added and PROMOTION_GAPS with them added in the other
    order, which a comparison that ignores order passes; and found with another exit status."""
    controls: list[tuple[str, list[str]]] = []
    for stream, name in ((1, "stdout"), (2, "stderr")):
        controls += [(f"the gate's output with an unlisted problem added on {name}",
                      promotion_gap_problems(with_lines(found, stream, (UNLISTED_GAP,)))),
                     (f"PROMOTION_GAPS with a gap on {name} that the gate does not give",
                      promotion_gap_problems(found, with_lines(PROMOTION_GAPS, stream, (UNLISTED_GAP,)))),
                     (f"a line on {name} that the gate prints twice and PROMOTION_GAPS records once",
                      promotion_gap_problems(with_lines(found, stream, (UNLISTED_GAP, UNLISTED_GAP)),
                                             with_lines(PROMOTION_GAPS, stream, (UNLISTED_GAP,)))),
                     (f"2 lines on {name} that the gate prints in another order than PROMOTION_GAPS records",
                      promotion_gap_problems(with_lines(found, stream, (UNLISTED_GAP, SECOND_GAP)),
                                             with_lines(PROMOTION_GAPS, stream, (SECOND_GAP, UNLISTED_GAP))))]
    return controls + [("the gate's output with another exit status",
                        promotion_gap_problems((found[0] + 1, found[1], found[2])))]


def promotion_problems() -> list[str]:
    """The promotion rehearsal: the problems with a production build of this tree, as promotion would leave it apart
    from site/_redirects and site/sitemap.xml, which it does not regenerate (promotion_root()), beside the gaps that
    PROMOTION_GAPS records as reviewed.

    It fails unless mode_copy_problems() finds none, unless removal_control_problems() finds none, unless
    promotion_root() builds the scratch production copy with no problem, and unless promotion_gap_problems() finds none
    in the gate's output on it. Its other negative controls must each give a problem that the committed state does not
    give: mode_copy_problems() given each file of MODE_COPIES with each edit of MODE_EDITS; promotion_gap_problems()
    given each control of gap_controls(); and the gate run again on the copy with the committed
    site/install/claude/index.html put back, a family page that promotion did not remove, which changes its output. It
    reads the build only through BUILDER and the gate only as a separate process, and it does not run
    tools/copy-baseline.py, which needs a verified version folder that this tree does not hold."""
    problems = list(mode_copy_problems())
    try:
        sources = {where: (REPO_ROOT / where).read_text(encoding="utf-8") for where in MODE_COPIES}
    except OSError as error:
        return problems + [f"a file of MODE_COPIES could not be read for the controls of mode_copy_problems(): "
                           f"{error!r}"]
    for where, source in sources.items():
        for what, pattern, replacement in MODE_EDITS:
            changed, count = re.subn(pattern, lambda match: replacement, source, count=1)
            if not count or not set(mode_copy_problems((where, changed))) - set(problems):
                problems.append(f"mode_copy_problems() finds no problem with {what} in {where}")
    problems += removal_control_problems()
    with tempfile.TemporaryDirectory() as scratch:
        try:
            root, stopped = promotion_root(Path(scratch))
            if stopped:
                return problems + stopped
            found = promotion_gate(root)
            gaps = promotion_gap_problems(found)
            controls = gap_controls(found)
            (root / CLAUDE).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO_ROOT / CLAUDE, root / CLAUDE)
            restored = promotion_gate(root)
            controls.append((f"{CLAUDE} put back", promotion_gap_problems(restored) if restored != found else []))
        except (AssertionError, KeyError, ValueError, SyntaxError, OSError, subprocess.SubprocessError) as error:
            return problems + [f"the rehearsal's production copy could not be made, built or checked: {error!r}"]
    problems += gaps
    return problems + [f"the negative control with {what} gives no problem that the committed state does not give"
                       for what, control in controls if not set(control) - set(gaps)]


def version_problems() -> list[str]:
    """The gate runs only on 3.14, and under another version, 3.9 or later, exits 3 before it prints a result line."""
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
                                "does not support, so the gate would exit 3 only after it reads the pages.")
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
    """The gate's docstring names exactly the scripts that ALLOWED_SCRIPTS holds."""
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
    writes the baseline version of the pages it tests as PAGE_BASELINE (page_baseline())."""
    text = Path(__file__).read_text(encoding="utf-8")
    return [f"line {text.count(chr(10), 0, match.start()) + 1} carries {match.group(0)!r}; write PAGE_BASELINE, or "
            "name the token in KEPT_TOKENS with the reason it is kept"
            for match in VERSION_LITERAL.finditer(text) if match.group(0) not in KEPT_TOKENS]


def unscoped_statements(node: ast.AST):
    """Each statement under node that no def or class under node holds, in the order of a depth-first walk. It calls
    and matches only objects of VERSION_CAPTURE, so a rebinding of a builtin or of the ast module made after the
    capture does not change it (version_capture_problems())."""
    held = {(owner, name): value for owner, name, value in VERSION_CAPTURE[2]}
    isinstance, next = held["builtins", "isinstance"], held["builtins", "next"]
    iter_child_nodes, statement = held["ast", "iter_child_nodes"], held["ast", "stmt"]
    scopes = (held["ast", "FunctionDef"], held["ast", "AsyncFunctionDef"], held["ast", "ClassDef"])
    pending = [iter_child_nodes(node)]
    while pending:
        child = next(pending[-1], None)
        if child is None:
            pending.pop()
            continue
        if isinstance(child, statement):
            yield child
        if not isinstance(child, scopes):
            pending.append(iter_child_nodes(child))


def version_binding_problems(source: str | None = None) -> list[str]:
    """The problems with the names of VERSION_NAMES in source, this file's own source by default, read from its syntax
    tree.

    The pinned assignment of a name is a statement that no def or class holds, whose only target is the name and
    whose value is the call that VERSION_NAMES gives the name, as ast.unparse() writes it: BASELINE =
    pinned_baseline() and PAGE_BASELINE = page_baseline(BASELINE). Each name must have exactly 1; a name with none is
    reported, and when a name has more than 1, each of them is reported by its line. Apart from each pinned
    assignment, each of these forms that binds, annotates, deletes or declares the name is reported by its own line,
    wherever it is in the source: a Name node in a store or delete context (a target of a plain, augmented,
    annotated, starred or := assignment, an annotation with no value, a for, comprehension or with target, a type
    alias, or a del), an import alias, a def, an async def, a class, an except name, a parameter, a type parameter, a
    match capture, or a global or nonlocal statement. Each star import is reported by its line.

    On this file's own source, negative controls run too. They are the 2nd layer that holds this check; the version
    pin, version_pin_problems(), is the 1st. For each name of VERSION_NAMES, 1 control is the source with the literal
    rebinding NAME = "0.0.0" added at its end. Each other is the source with the pinned assignment of 1 name changed
    in exactly 1 part, derived from the syntax tree of the call that VERSION_NAMES gives the name, with a literal that
    the call does not hold, '0.0.0' here, and the name _BASELINE_PAGE_BASELINE: the value made the literal, such as
    BASELINE = '0.0.0'; the value made the function not called, such as BASELINE = pinned_baseline; another function
    called with the same arguments, such as PAGE_BASELINE = str(BASELINE); the function name extended at the start or
    at the end, or made an attribute of another name, such as BASELINE = _pinned_baseline(),
    BASELINE = pinned_baseline_() and BASELINE = _.pinned_baseline(); the call wrapped in another call, such as
    BASELINE = str(pinned_baseline()), or with a method called on its result, such as
    BASELINE = pinned_baseline().strip(); the value made the call of the pinned assignment of each other name, such as
    PAGE_BASELINE = pinned_baseline(); each argument in turn made the literal, made the name, such as
    PAGE_BASELINE = page_baseline(_BASELINE_PAGE_BASELINE), or left out, such as PAGE_BASELINE = page_baseline();
    each keyword argument in turn made the literal, made the name or left out; the literal added as an extra
    argument, such as BASELINE = pinned_baseline('0.0.0'), or as an extra keyword argument, such as
    BASELINE = pinned_baseline(extra='0.0.0'); a starred or a double-starred argument added, such as
    BASELINE = pinned_baseline(*()) and BASELINE = pinned_baseline(**{}); a 2nd target added after the name or before
    it, such as BASELINE = _BASELINE_PAGE_BASELINE = pinned_baseline() and
    _BASELINE_PAGE_BASELINE = BASELINE = pinned_baseline(); the statement made an annotated assignment, such as
    BASELINE: object = pinned_baseline(), or made 2 pinned assignments on 1 line; and the statement put inside a def,
    an async def or a class, such as def _(): BASELINE = pinned_baseline(). For each name, 5 more controls add at the
    end of the source a binding form other than a plain rebinding: del NAME, a global NAME statement inside a def, a
    nonlocal NAME statement inside a def nested in a def, an import alias, import os as NAME, and a parameter,
    def _(NAME). With the calls pinned_baseline() and page_baseline(BASELINE), these are 26 controls for BASELINE and
    29 for PAGE_BASELINE, 55 in all. Each must give a problem that this file's own source does not give; a control
    that gives none is reported, by the name it targets, the part it varies and the assignment it puts in place, or by
    the rebinding or the binding form that it adds. The controls of a name with no pinned assignment, but those that
    add a rebinding or a binding form at the end, are not built; that name is reported already.

    What holds this check, and what remains. It calls and matches only objects of VERSION_CAPTURE, taken when this
    file is imported, before any other code of it runs: it reads this file with the open() and the __file__ held
    there and parses it with the compile() held there. So a later rebinding of a builtin, of a function or a class of
    the ast module, of Path or of __file__, through an assignment, globals(), setattr or exec, does not change the
    objects that it calls or matches. unparse(), walk() and iter_child_nodes() of the ast module, which it calls, are
    Python code that reads builtins and the globals of the ast module as it runs, so a rebinding of those can still
    change what they return; version_capture_problems(), which this check runs before it reads its source and again
    after its controls, reports each such rebinding, so the suite fails on it. The version pin fails on any edit of
    the code of this function, of unscoped_statements(), of version_capture_problems(), of VERSION_NAMES or of the
    statement of VERSION_CAPTURE, until a new digest is recorded in VERSION_PIN_SHA256, which shows in the diff. The
    pin does not hold a comment or a docstring, this one included, or layout. Neither layer can refuse an edit made
    together with its new digest, the capture block's included, an edit that weakens version_pin_problems() itself or
    its call in main(), or a route that the docstring of version_capture_problems() lists, such as a forged
    VERSION_CAPTURE or code that Python calls while the check runs; those rest on review (the docstrings of
    version_capture_problems() and version_pin_problems(), and residual 4 of the module docstring). The controls catch
    each weakening that 1 of them varies, and need no new digest to do so; no finite set of controls catches every
    weakening, such as a matcher that accepts the function name in another letter case or 1 other chosen value, or a
    scan that skips a binding form in a place that no control puts it, so those rest on the pin and on review.

    Nothing else is reported. The check reads the syntax tree and does not run the file, so a binding of the name that
    none of these forms makes passes with no report, such as globals()["NAME"] = value,
    setattr(sys.modules[__name__], "NAME", value), exec("NAME = value") or sys.modules[__name__].NAME = value. It
    also reads only the call that the pinned assignment makes, not what the called name holds when the assignment
    runs or what the function's body does, so each of these passes with no report and makes the name hold what it
    returns: a second def pinned_baseline() or page_baseline() placed before the pinned assignment, a rebinding such
    as pinned_baseline = lambda: "x" placed there, and a body of pinned_baseline() or page_baseline() that returns a
    literal."""
    held = {(owner, name): value for owner, name, value in VERSION_CAPTURE[2]}
    compile, enumerate, id, isinstance, len, next, open, range, repr, set, sorted = (
        held["builtins", name] for name in ("compile", "enumerate", "id", "isinstance", "len", "next", "open", "range",
                                            "repr", "set", "sorted"))
    syntax = held["types", "SimpleNamespace"](
        **{name: value for (owner, name), value in held.items() if owner == "ast"})
    file = held["this module", "__file__"]
    capture = [] if source is not None else version_capture_problems()
    if source is None:
        with open(file, "rb") as handle:
            text = handle.read().decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    else:
        text = source
    tree = compile(text, file, "exec", syntax.PyCF_ONLY_AST, dont_inherit=True)
    pinned: dict[str, list[syntax.Name]] = {name: [] for name in VERSION_NAMES}
    for statement in unscoped_statements(tree):
        if (isinstance(statement, syntax.Assign) and len(statement.targets) == 1
                and isinstance(statement.targets[0], syntax.Name) and statement.targets[0].id in pinned
                and isinstance(statement.value, syntax.Call)
                and syntax.unparse(statement.value) == VERSION_NAMES[statement.targets[0].id]):
            pinned[statement.targets[0].id].append(statement.targets[0])
    exempt = {id(target) for targets in pinned.values() for target in targets}
    problems = [f"{name} has no pinned assignment {name} = {VERSION_NAMES[name]} outside every def and class"
                for name, targets in pinned.items() if not targets]
    problems += [f"line {target.lineno} is 1 of {len(targets)} pinned assignments {name} = {VERSION_NAMES[name]}; "
                 "keep exactly 1" for name, targets in pinned.items() if len(targets) > 1 for target in targets]
    found: list[tuple[int, str]] = []
    for node in syntax.walk(tree):
        if isinstance(node, syntax.Name) and isinstance(node.ctx, (syntax.Store, syntax.Del)):
            names = [node.id]
        elif isinstance(node, (syntax.FunctionDef, syntax.AsyncFunctionDef, syntax.ClassDef, syntax.ExceptHandler,
                               syntax.MatchAs, syntax.MatchStar, syntax.TypeVar, syntax.ParamSpec,
                               syntax.TypeVarTuple)):
            names = [node.name]
        elif isinstance(node, syntax.MatchMapping):
            names = [node.rest]
        elif isinstance(node, syntax.alias) and node.name == "*":
            found.append((node.lineno, f"line {node.lineno} imports *; import each name it needs by name"))
            continue
        elif isinstance(node, syntax.alias):
            names = [node.asname or node.name.partition(".")[0]]
        elif isinstance(node, (syntax.Global, syntax.Nonlocal)):
            names = node.names
        elif isinstance(node, syntax.arg):
            names = [node.arg]
        else:
            continue
        if id(node) not in exempt:
            found += [(node.lineno, f"line {node.lineno} binds, annotates, deletes or declares {name}, which only its "
                       f"pinned assignment {name} = {VERSION_NAMES[name]} may bind; remove it or use another name")
                      for name in names if name in pinned]
    problems += [problem for _, problem in sorted(found)]
    if source is not None:
        return problems
    # The negative controls: for each name of VERSION_NAMES, a literal rebinding of it at the end of this file, and its
    # pinned assignment changed in exactly 1 part, each derived from the syntax tree of the call that VERSION_NAMES
    # gives the name: the value, the function, each argument and keyword argument, an extra argument, an extra keyword
    # argument, a starred argument, the targets, the form of the statement, or the scope that holds it. Each must give
    # a problem that this file does not. They are the 2nd layer; the version pin (version_pin_problems()) is the 1st.
    controls = [(f"with a literal rebinding of {name} at the end of this file", f'{text}\n{name} = "0.0.0"\n')
                for name in VERSION_NAMES]
    controls += [(f"with {form} at the end of this file", f"{text}\n{added}\n")
                 for name in VERSION_NAMES
                 for form, added in ((f"del {name}", f"del {name}"),
                                     (f"global {name} inside a def", f"def _():\n    global {name}"),
                                     (f"nonlocal {name} inside a nested def",
                                      f"def _():\n    def __():\n        nonlocal {name}"),
                                     (f"an import alias, import os as {name}", f"import os as {name}"),
                                     (f"a parameter, def _({name})", f"def _({name}):\n    pass"))]
    lines = text.split("\n")
    other = syntax.Name("_" + "_".join(VERSION_NAMES))
    for name, call in VERSION_NAMES.items():
        for target in pinned[name][:1]:
            statement = next(node for node in unscoped_statements(tree)
                             if isinstance(node, syntax.Assign) and node.targets[0] is target)
            head = lines[statement.lineno - 1].encode()[:statement.col_offset].decode()
            tail = lines[statement.end_lineno - 1].encode()[statement.end_col_offset:].decode()
            expected = compile(call, file, "eval", syntax.PyCF_ONLY_AST, dont_inherit=True).body
            args, keywords = expected.args, expected.keywords
            literal = syntax.Constant(next(f"0.0.{count}" for count in range(len(call) + 1)
                                           if repr(f"0.0.{count}") not in call))
            function = syntax.unparse(expected.func)
            extra = "_".join(["extra"] + [keyword.arg for keyword in keywords if keyword.arg])
            varied = [("the value, made a literal", syntax.unparse(literal)),
                      ("the value, made the function not called", function),
                      ("the function, another with the same arguments",
                       syntax.unparse(syntax.Call(syntax.Name("repr" if function == "str" else "str"), args,
                                                  keywords))),
                      ("the arguments, with an extra argument",
                       syntax.unparse(syntax.Call(expected.func, args + [literal], keywords))),
                      ("the keyword arguments, with an extra keyword argument",
                       syntax.unparse(syntax.Call(expected.func, args,
                                                  keywords + [syntax.keyword(extra, literal)]))),
                      ("the arguments, with a starred argument",
                       syntax.unparse(syntax.Call(expected.func,
                                                  args + [syntax.Starred(syntax.Tuple([], syntax.Load()),
                                                                         syntax.Load())],
                                                  keywords))),
                      ("the keyword arguments, with a double-starred argument",
                       syntax.unparse(syntax.Call(expected.func, args,
                                                  keywords + [syntax.keyword(None, syntax.Dict([], []))]))),
                      ("the value, the call wrapped in another call",
                       syntax.unparse(syntax.Call(syntax.Name("repr" if function == "str" else "str"), [expected],
                                                  []))),
                      ("the value, a method called on the result of the call",
                       syntax.unparse(syntax.Call(syntax.Attribute(expected, "strip"), [], [])))]
            varied += [(f"the function, its name {how}",
                        syntax.unparse(syntax.Call(compile(form, file, "eval", syntax.PyCF_ONLY_AST,
                                                           dont_inherit=True).body, args, keywords)))
                       for how, form in (("extended at the start", f"_{function}"),
                                         ("extended at the end", f"{function}_"),
                                         ("made an attribute of another name", f"_.{function}"))]
            varied += [(f"the value, made the call of the pinned assignment of {each}", value)
                       for each, value in VERSION_NAMES.items() if value != call]
            for index in range(len(args)):
                varied += [(f"argument {index + 1}, made a literal",
                            syntax.unparse(syntax.Call(expected.func, args[:index] + [literal] + args[index + 1:],
                                                       keywords))),
                           (f"argument {index + 1}, made another name",
                            syntax.unparse(syntax.Call(expected.func, args[:index] + [other] + args[index + 1:],
                                                       keywords))),
                           (f"argument {index + 1}, left out",
                            syntax.unparse(syntax.Call(expected.func, args[:index] + args[index + 1:], keywords)))]
            for index, keyword in enumerate(keywords):
                varied += [(f"keyword argument {keyword.arg or '**'}, made a literal",
                            syntax.unparse(syntax.Call(expected.func, args, keywords[:index]
                                                       + [syntax.keyword(keyword.arg, literal)]
                                                       + keywords[index + 1:]))),
                           (f"keyword argument {keyword.arg or '**'}, made another name",
                            syntax.unparse(syntax.Call(expected.func, args, keywords[:index]
                                                       + [syntax.keyword(keyword.arg, other)]
                                                       + keywords[index + 1:]))),
                           (f"keyword argument {keyword.arg or '**'}, left out",
                            syntax.unparse(syntax.Call(expected.func, args,
                                                       keywords[:index] + keywords[index + 1:])))]
            replacements = [(part, f"{name} = {value}") for part, value in varied]
            replacements += [("the targets, with a 2nd target after the name", f"{name} = {other.id} = {call}"),
                             ("the targets, with a 2nd target before the name", f"{other.id} = {name} = {call}"),
                             ("the statement, made an annotated assignment", f"{name}: object = {call}"),
                             ("the statement, made 2 pinned assignments", f"{name} = {call}; {name} = {call}")]
            replacements += [(f"the scope, inside {scope}", f"{scope}: {name} = {call}")
                             for scope in ("def _()", "async def _()", "class _")]
            for part, replacement in replacements:
                controls.append((f"of {name} that varies {part}, {replacement}",
                                 "\n".join(lines[:statement.lineno - 1] + [head + replacement + tail]
                                           + lines[statement.end_lineno:])))
    problems += [f"the negative control {what} gives no problem that this file does not give"
                 for what, control in controls if not set(version_binding_problems(control)) - set(problems)]
    return capture + problems + [problem for problem in version_capture_problems() if problem not in capture]


def version_capture_problems() -> list[str]:
    """A problem for each object of VERSION_CAPTURE that is no longer what it must be, each naming the object.

    Each builtin it holds must be the C function, or the immutable class, of the builtins module that has its name,
    and SimpleNamespace that of the types module: its exact type is read with type itself, taken from the syntax of a
    literal, (), not from a name, and compared by identity with the type of a C function, [].append, or with type. Each
    node class it holds must be the class of that name that Python's parser makes for a fixed source, read with the
    compile() it holds, so that no other class poses as it. Each function of the ast module it holds must be a Python
    function of that name whose globals are the namespace of the ast module. Each held object must still be the object
    that its owner binds to its name: a builtin in the builtins module, a function, class or constant in the ast module,
    Path in pathlib, SimpleNamespace in types, and ast, Path and __file__ in this module; and __file__ must be the
    file name of the code of this function. The builtins module must bind each name that it bound to the same object.
    The ast module and _ast_unparse, which holds the code of ast.unparse(), must each bind exactly the names that it
    bound, each to the same object; each class of either must keep its method resolution order and the names and
    values of its namespace, apart from the 2 caches of annotations that Python adds when they are first read; and
    each function of either, or of 1 of their classes, must keep its code and its defaults.
    version_binding_problems() runs this check before it reads its source and again after its controls, and reports
    each problem; the version pin holds the code of this check and the statement of VERSION_CAPTURE.

    What still rests on review, stated plainly. An edit of this file made together with its new digests in
    VERSION_PIN_SHA256 passes, and so does an edit of the capture block itself recorded in the same way: the version
    pin holds that statement, so any other edit of it fails. Code that runs before the capture block is not held: the
    imports above it, a module they load, and code outside this file, such as a site hook (residual 3 of the module
    docstring). A rebinding of VERSION_CAPTURE itself, through globals(), setattr or exec, to a forged tuple that
    agrees with each change that it hides is held only in part: the version pin holds the statement of VERSION_CAPTURE,
    not its value, and this check reads the forged tuple. It still refuses a forged builtin, a forged node class and a
    forged __file__, which it reads against anchors that no name holds, but not a forged function of the ast module or
    a forged record of the builtins module, of the ast module, of _ast_unparse, of their classes or of their
    functions. The functions of the ast module that the checking code calls, unparse(), walk() and iter_child_nodes(),
    are Python code that reads builtins, the globals of the ast module and of _ast_unparse and the objects they reach
    as it runs; this check reports a rebinding of any builtin and of any name of those 2 modules or of their classes,
    but not an in-place change of a mutable object that those functions reach and that the capture does not record,
    such as a closure cell, the function inside a staticmethod or a classmethod, or the namespace of another module,
    such as contextlib or enum, or of a class of another module. A change made by code that Python calls while the
    check runs, such as an audit hook, a trace or profile function, a finalizer or a callback of the garbage
    collector, and undone before this check runs again, is not seen, nor is a change made through ctypes or another
    route below Python. A C function is read by its name and type, not by its module, so a C function of another
    module that has the same name passes this check."""
    kind_of_class, c_function, python_function = ().__class__.__class__, [].append.__class__, (lambda: 0).__class__
    plain_list, plain_dict, plain_int = [].__class__, {}.__class__, (0).__class__
    _, owners, held, records, classes, functions = VERSION_CAPTURE
    problems: list[str] = []
    for owner, name, value in held:
        if owner not in ("builtins", "types"):
            continue
        if kind_of_class(value) is kind_of_class:
            genuine = value.__flags__ & 256 != 0 and f"{value.__module__}.{value.__qualname__}" == f"{owner}.{name}"
        else:
            genuine = owner == "builtins" and kind_of_class(value) is c_function and value.__name__ == name
        if not genuine:
            problems.append(f"the version capture holds {owner}.{name} as {value!r}, not the C function or the "
                            "immutable class of that name")
    spaces = {label: space for label, space in owners}
    problems += [f"the version capture holds the namespace of {label} as an object of "
                 f"{kind_of_class(space).__qualname__}, not a dict" for label, space in owners
                 if kind_of_class(space) is not plain_dict]
    if problems:
        return problems
    found = {(owner, name): value for owner, name, value in held}
    compile, len, range, vars = (found["builtins", name] for name in ("compile", "len", "range", "vars"))
    missing: list[str] = []
    for owner, name, value in held:
        now = spaces[owner].get(name, missing)
        if now is not value:
            shown = "binds nothing" if now is missing else f"binds {now!r}"
            problems.append(f"{owner}.{name} {shown}, not the object that the version capture took, {value!r}")
    if (lambda: 0).__code__.co_filename != found["this module", "__file__"]:
        problems.append(f"the version capture holds __file__ as {found['this module', '__file__']!r}, not the file "
                        f"name of this file's code, {(lambda: 0).__code__.co_filename!r}")
    kinds: dict[str, list[type]] = {}
    try:
        tree = compile("def f[T, *Ts, **P](a):\n    global g\n    nonlocal n\n    del d\n"
                       "    x = c(*e, k=1, **{})\n    y = (o.b, 'v')\nasync def h():\n    pass\nclass C:\n    pass\n"
                       "try:\n    pass\nexcept E as z:\n    pass\nmatch m:\n    case {**r}:\n        pass\n"
                       "    case [*s]:\n        pass\n    case q:\n        pass\nimport i as j\n",
                       "<version capture>", "exec", found["ast", "PyCF_ONLY_AST"], dont_inherit=True)
        root = kind_of_class(tree).__mro__[-2]
        pending = [tree]
        while pending:
            node = pending.pop()
            for kind in kind_of_class(node).__mro__:
                same = kinds.setdefault(kind.__name__, [])
                if not [each for each in same if each is kind]:
                    same.append(kind)
            for value in vars(node).values():
                pending += [item for item in (value if kind_of_class(value) is plain_list else [value])
                            if root in kind_of_class(item).__mro__]
    except Exception as error:
        problems.append(f"the version capture could not parse its fixed source with the compile() that it holds: "
                        f"{error!r}")
    for owner, name, value in held:
        if owner != "ast":
            continue
        if kind_of_class(value) is kind_of_class:
            same = kinds.get(name, [])
            if not (same and same[0] is value and len(same) == 1):
                problems.append(f"the version capture holds ast.{name} as {value!r}, not the 1 class of that name "
                                "that Python's parser makes")
        elif name == "PyCF_ONLY_AST":
            if kind_of_class(value) is not plain_int:
                problems.append(f"the version capture holds ast.PyCF_ONLY_AST as {value!r}, not an int")
        elif not (kind_of_class(value) is python_function and value.__name__ == name
                  and value.__globals__ is spaces["ast"]):
            problems.append(f"the version capture holds ast.{name} as {value!r}, not a function of that name of the "
                            "ast module")
    for label, items in records:
        space = spaces[label]
        problems += [f"{label}.{name} binds {space.get(name, missing)!r}, not {value!r} as when the version capture "
                     "took it" for name, value in items if space.get(name, missing) is not value]
        if label != "builtins":
            names = {name for name, _ in items}
            problems += [f"{label}.{name} is bound, which was not when the version capture took the module"
                         for name in space if name not in names]
    caches = ("__annotate_func__", "__annotations_cache__")
    for kind, order, items in classes:
        now = kind.__mro__
        if len(now) != len(order) or [index for index in range(len(now)) if now[index] is not order[index]]:
            problems.append(f"the class {kind!r} has the method resolution order {now!r}, not {order!r} as when the "
                            "version capture took it")
        space = vars(kind)
        names = {name for name, _ in items}
        problems += [f"the class {kind!r} binds {name} to {space.get(name, missing)!r}, not {value!r} as when the "
                     "version capture took it" for name, value in items
                     if name not in caches and space.get(name, missing) is not value]
        problems += [f"the class {kind!r} binds {name}, which it did not when the version capture took it"
                     for name in space if name not in names and name not in caches]
    problems += [f"the function {function!r} has other code or defaults than when the version "
                 "capture took it" for function, code, defaults, keywords in functions
                 if function.__code__ is not code or function.__defaults__ is not defaults
                 or function.__kwdefaults__ is not keywords]
    return problems


# The version pin: the names from which version_pin_names() derives the names of this file that version_pin_problems()
# pins: the table of the names that hold a baseline version, the scope walk, and version_binding_problems(), which
# holds the matcher and the negative controls. From them it derives VERSION_CAPTURE and version_capture_problems(),
# which those functions read, and ast, which an annotation of unscoped_statements() names.
VERSION_PIN_ROOTS = ("VERSION_NAMES", "unscoped_statements", "version_binding_problems")
# The version pin: the sha256 of reader_pin_text() for each name that version_pin_names() derives, in UTF-8, recorded
# after a reviewer read the code and the value of each. It lives in this file, beside the code that it pins; the
# docstring of version_pin_problems() states why and what that leaves. A reviewer records a new digest only after
# reading the change.
VERSION_PIN_SHA256 = {
    "VERSION_CAPTURE": "080b616a7819d47333c931754414905156b30d2bf7a5c426dc46e4741db6fc07",
    "VERSION_NAMES": "f75f4d80890c7265e7c208a9bbe28b2cd423b5656ec41140b9d06344209c2be8",
    "ast": "48861c4e7627ab0abc08ec24be6c33de0116ee2479fb2e6b2915201c2267c44d",
    "unscoped_statements": "ac7b6cd3eff9f8b3f0ea463fd4a401ff99fed1aca3761f30dc8774fc6467b22c",
    "version_binding_problems": "cb6518a34308034420626cc6f304debd8c8c5a7e6c2b2ad2ba3f45cc91dc623e",
    "version_capture_problems": "6e95f4cc520722d1a665469633beb134cd85d9e21f655b50345ce3f0c2dd9be4",
}


def version_pin_names(source: str) -> list[str]:
    """The names of source that the version pin holds, sorted, as reader_names() derives the names of the gate: each
    name of VERSION_PIN_ROOTS, and each name that a function defined at the top level of source and so derived reads
    as a global, in its body by the symbol table that Python's compiler builds and in its decorators, parameters and
    return annotation by the syntax tree, and that source binds at its top level or declares global; a function so
    read is read in turn. A name that source binds nowhere, such as a builtin or __file__, is not read."""
    tree = ast.parse(source)
    table = symtable.symtable(source, __file__, "exec")
    defs = {node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    tables = {(child.get_name(), child.get_lineno()): child for child in table.get_children()}
    module = {name for name in table.get_identifiers()
              if table.lookup(name).is_assigned() or table.lookup(name).is_imported()}
    module |= {name for node in ast.walk(tree) if isinstance(node, ast.Global) for name in node.names}
    found: list[str] = []
    todo = list(VERSION_PIN_ROOTS)
    while todo:
        name = todo.pop()
        if name in found:
            continue
        found.append(name)
        node = defs.get(name)
        if node is None:
            continue
        reads = scope_reads(tables[(name, node.lineno)])
        reads |= {child.id for part in (*node.decorator_list, node.args, node.returns)
                  if part is not None for child in ast.walk(part) if isinstance(child, ast.Name)}
        todo += sorted(reads & module)
    return sorted(found)


def version_pin_problems(source: str | None = None) -> list[str]:
    """The version pin: the 1st layer that holds version_binding_problems(), which its negative controls back as the
    2nd. Its source, this file's own source by default, is read once. A problem unless the names that
    version_pin_names() derives from it are exactly those of VERSION_PIN_SHA256, naming each that it lacks or holds
    more; for a star import; for each such name that the source binds other than exactly once, by a statement at its
    top level (binding_sites(), top_statements()); for each function that this module, as it runs, binds to anything
    but the function that the def of the source makes: a function with an equal code object, this module's globals
    and no closure; for each name whose value pin_value() refuses; and for each name whose reader_pin_text(), the
    syntax tree of its statement with any docstring left out and its value as this module holds it, does not hash to
    its digest in VERSION_PIN_SHA256. Of VERSION_CAPTURE, whose value pin_value() cannot write, it hashes the syntax
    tree of its statement with a fixed text in place of the value; version_capture_problems() holds the value. In
    place of all of these, 1 problem that names the error if the source does not parse or compile or the names cannot
    be derived.

    So any edit of the code of version_binding_problems(), unscoped_statements() or version_capture_problems(), its
    matcher, its scope walk, its negative controls or its check of the capture, any edit of VERSION_NAMES or of the
    statement of VERSION_CAPTURE, and any rebinding of 1 of the pinned names, at the top level, inside a def or a class
    or by a global statement, fails until a reviewer records the new digest, which shows in the diff. A change of a
    comment, of a docstring or of layout alone keeps the syntax tree and the digest, so it needs no new digest and is
    held by review alone.

    What this pin does not hold. It reads the syntax tree and writes a module or a class by its name, so it does not
    see a rebinding made through globals(), setattr or exec that leaves each pinned statement and the text of each
    pinned value as they were: a rebinding of VERSION_CAPTURE, of an attribute of a module or a class, such as
    ast.unparse or pathlib.Path, of a module or a class by another of the same name, of a builtin or of __file__. The
    checking code does not call those objects by name; it calls those that VERSION_CAPTURE took, and
    version_capture_problems() reports a later rebinding of each of them. A rebinding of VERSION_CAPTURE itself, held
    by that check only in part, and the other routes that its docstring lists rest on review. This check itself,
    version_pin_names() and the helpers they share with the reader pin, such as binding_sites(), top_statements(),
    reader_pin_text() and pin_value(), call builtins, modules and functions by name, so a rebinding of 1 of those can
    weaken this pin itself; that rests on review too.

    The digests live in this file, beside the code that they pin. The reader pin's digests live in this file too, but
    the code that they pin lives in the gate, so an edit of the gate alone cannot renew them. Here the code, its
    digests and this check all live in 1 file, so 1 edit of this file can change the matcher and its digest together,
    or weaken this check, version_pin_names() or a helper they share with the reader pin, which the pin does not hold,
    or the call of this check in main(), which check_call_problems() holds only against MAIN_CALL_PIN, a literal of
    this file too. No other place in this repository makes that harder: a digest kept in a file of its own is renewed
    by the same diff, with no rule in this repository that another reviewer approve it, and adds a file that may be
    missing. So the pin makes such an edit visible in review; it cannot refuse it (residual 4 of the module
    docstring)."""
    try:
        text = Path(__file__).read_text(encoding="utf-8") if source is None else source
        tree, code = ast.parse(text), compile(text, __file__, "exec", dont_inherit=True)
        names = version_pin_names(text)
    except (Exception, SystemExit) as error:
        return [f"the version pin could not read this file: {error!r}"]
    problems: list[str] = []
    if set(names) != set(VERSION_PIN_SHA256):
        problems.append(f"VERSION_PIN_SHA256 does not hold exactly the names that version_pin_names() derives, "
                        f"{names}: it lacks {sorted(set(names) - set(VERSION_PIN_SHA256))} and holds "
                        f"{sorted(set(VERSION_PIN_SHA256) - set(names))} more")
    if any(alias.name == "*" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) for alias in node.names):
        problems.append("this file holds a star import, which can bind any name that the version pin holds")
    sites = binding_sites(tree)
    for name in names:
        statements = top_statements(tree, name)
        if len(statements) != 1 or sites.get(name, []) != [statements[0].lineno]:
            problems.append(f"this file binds {name} at lines {sites.get(name, [])}, not exactly once, by a statement "
                            "at its top level, so the version pin cannot hold the binding that runs")
            continue
        statement, value = statements[0], globals().get(name)
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            first = statement.decorator_list[0].lineno if statement.decorator_list else statement.lineno
            made = [constant for constant in code.co_consts if isinstance(constant, types.CodeType)
                    and constant.co_name == name and constant.co_firstlineno == first]
            function = value
            while hasattr(function, "__wrapped__"):
                function = function.__wrapped__
            if not (len(made) == 1 and isinstance(function, types.FunctionType) and function.__code__ == made[0]
                    and function.__globals__ is globals() and function.__closure__ is None):
                problems.append(f"this module binds {name} to {value!r}, not to the function that its def at line "
                                f"{statement.lineno} makes")
        try:
            pinned = (ast.dump(statement) + "\nits value, held by version_capture_problems()\n"
                      if name == "VERSION_CAPTURE" else reader_pin_text(statement, value))
        except UnpinnableValue as error:
            problems.append(f"{name} of this file cannot be pinned: {error}")
            continue
        digest = hashlib.sha256(pinned.encode("utf-8")).hexdigest()
        if digest != VERSION_PIN_SHA256.get(name):
            problems.append(f"{name} of this file differs from its version pin: its sha256 is {digest}, not "
                            f"{VERSION_PIN_SHA256.get(name)}; record the new digest only after reading the change")
    return problems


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
        (1, "site/_redirects line 37 has the source /assets/old/aiqt-card.svg, " + UNEVALUATED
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
    and not read from the platform's name: it makes the folder qzcase there, then QZCASE, which only such a file
    system refuses as already there, and removes what it made. Any other OSError passes through."""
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
    """Each pair of entries of 1 folder under root whose names differ only in letter case, read with
    str.casefold(), 2 folders, 2 files or a folder and a file, as their 2 paths from root; os.walk() enters no link.
    A folder that cannot be listed raises its OSError, so that no twins below it go unread."""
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


def run_gate(name: str, root: Path, expected) -> list[str]:
    """The failure of the case name unless the gate, or the case's probe of PROBED, run on the copy at root as a
    separate process, exits with expected's code and, where expected is (code, words), its output holds those words."""
    command = [sys.executable, "-I", str(root / "tools" / GATE.name)]
    if name in PROBED:
        probe, paths = PROBED[name]
        command[2:2] = ["-c", probe]
        command += [str(root / path) for path in paths]
    result = subprocess.run(command, capture_output=True, text=True)
    code, words = expected if isinstance(expected, tuple) else (expected, "")
    if result.returncode != code or words not in result.stdout + result.stderr:
        return [f"{name}: exit {result.returncode}, expected {code}" + (f" and {words!r}" if words else "")
                + f": {(result.stdout + result.stderr).strip()[:300]}"]
    return []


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
    be listed; and fails each case of CASE_FOLDER_CASES whose copy holds none. So main()'s reading of the skip, its loop
    and its reading and refusal of twins cannot be changed unnoticed."""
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
                            "CASE_FOLDER_CASES may go unrun, with the reason FOLDED")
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
    unrun. So the 2nd look, and main()'s reading of it, cannot be changed unnoticed."""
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
    folds_on_second_look() itself, binds none of the names of those 4 functions, declares no name global or nonlocal,
    and sets or deletes no attribute, as those forms read in the syntax tree: main() passes the loop and the look
    itself, so a change of the defaults after this check reads them does not reach its call. It reads no other form,
    so an edit to main() that runs the cases, or reads those it left unrun, with another loop or look in such a form,
    as through globals() or under another name, and an edit that changes those functions or their defaults before this
    check runs, as in a check that main() calls first, are not caught and rest on review; so does a name of those 4
    functions bound again, or 1 of them changed, outside main() after this check runs. No case holds main()'s own use
    of what that call returns. A problem, too, unless main() calls check_call_problems() exactly 1 time, as
    check_call_problems(), which holds the call of each other check of main() and that of this check."""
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
MAIN_CHECKS = (("all {cases_run} cases", ("failures += looped",)),
               ("the {len(RESIDUALS)} named residuals", ("failures += looped",)),
               ("the docstring check of ALLOWED_SCRIPTS", ("statement_problems()",)),
               ("the scan of this file for literal versions", ("version_literal_problems()",)),
               ("version_binding_problems() and its version pin",
                ("version_binding_problems()", "version_pin_problems()")),
               ("the scratch copy", ("copy_problems()",)),
               ("the checks of CLASS_PIN, ATTRIBUTE_PIN, HEAD_PIN, RULE_ATTRIBUTES, INSTALL_HEADERS, TAG_PIN, "
                "PAGE_ATTRIBUTES, PAGE_TAGS",
                ("class_pin_problems()", "class_pin_problems('ATTRIBUTE_PIN', 'attrs')", "head_pin_problems()",
                 "attribute_pin_problems()", "header_pin_problems()", "tag_pin_problems()",
                 "page_attribute_pin_problems()", "page_tag_pin_problems()")),
               ("the inventories with a further link back in a step", ("inventory_case_problems()",)),
               ("the name reading", ("name_reading_problems()",)),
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
               ("the 2nd look", ("second_look_problems()",)),
               ("main()'s call of case_run_problems()", ("main_call_problems()",)),
               ("its {len(MAIN_CALLS)} calls of checks", ("check_call_problems()",)),
               ("the workflow's path lists", ("workflow_path_problems()", "workflow_case_problems()")),
               ("the promotion rehearsal", ("promotion_problems()",)),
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
    "statement_problems()", "version_literal_problems()", "version_binding_problems()", "version_pin_problems()",
    "copy_problems()",
    "class_pin_problems()", "class_pin_problems('ATTRIBUTE_PIN', 'attrs')", "head_pin_problems()",
    "attribute_pin_problems()", "header_pin_problems()", "tag_pin_problems()", "page_attribute_pin_problems()",
    "page_tag_pin_problems()", "inventory_case_problems()", "name_reading_problems()", "hidden_link_problems()",
    "hidden_link_exit_problems()", "gate_exit_problems()", "copy_exit_problems()", "in_process_run_problems()",
    "run_rule_case_problems()", "probe_name_problems()", "end_tag_problems()", "loaded_segment_problems()",
    "redirect_break_problems()", "checked_load_problems()", "reader_pin_problems()", "pin_value_problems()",
    "binding_form_problems()", "capture_problems()", "scope_sentence_problems()", "control_problems()",
    "each_name_control_problems()", "letter_case_problems()", "case_loop_problems()", "second_look_problems()",
    "main_call_problems()", "check_call_problems()", "workflow_path_problems()", "workflow_case_problems()",
    "promotion_problems()", "version_problems()", "sheet_case_problems()", "pin_case_problems()",
    "stylesheet_problems()"))


def check_call_problems(source: str | None = None) -> list[str]:
    """A problem unless there is exactly 1 main() in the syntax tree of source, this file by default, and unless it
    prints exactly 1 pass line, which starts with PASS_HEAD and ends with PASS_END; a problem for each part of that
    pass line, read from the syntax tree with each value that it formats written as {expression} and split at ", " and
    " and " where a phrase of MAIN_CHECKS ends, that is no phrase of MAIN_CHECKS, and for each phrase of MAIN_CHECKS
    that the pass line names other than exactly 1 time; and a problem for each call or statement that MAIN_CHECKS ties
    to a phrase that the pass line names and that main() makes other than exactly 1 time, as ast.unparse() writes it.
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
    failures: list[str] = statement_problems()
    failures += [f"the version literals: {problem}" for problem in version_literal_problems()]
    failures += [f"the version binding: {problem}" for problem in version_binding_problems()]
    failures += [f"the version pin: {problem}" for problem in version_pin_problems()]
    copied = copy_problems()
    failures += [f"the scratch copy: {problem}" for problem in copied]
    failures += [f"the class pin: {problem}" for problem in class_pin_problems()]
    failures += [f"the attribute pin: {problem}" for problem in class_pin_problems("ATTRIBUTE_PIN", "attrs")]
    failures += [f"the head pin: {problem}" for problem in head_pin_problems()]
    failures += [f"the pinned attributes: {problem}" for problem in attribute_pin_problems()]
    failures += [f"the pinned headers: {problem}" for problem in header_pin_problems()]
    failures += [f"the tag pin: {problem}" for problem in tag_pin_problems()]
    if not copied:
        failures += [f"the inventories: {problem}" for problem in inventory_case_problems()]
    failures += [f"the page attribute pin: {problem}" for problem in page_attribute_pin_problems()]
    failures += [f"the page tag pin: {problem}" for problem in page_tag_pin_problems()]
    failures += [f"the name reading: {problem}" for problem in name_reading_problems()]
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
    failures += [f"the controls of the pin's checks: {problem}" for problem in control_problems()]
    failures += [f"the controls of each name: {problem}" for problem in each_name_control_problems()]
    failures += [f"the checked load: {problem}" for problem in checked_load_problems()]
    failures += [f"the workflow paths: {problem}" for problem in workflow_path_problems() + workflow_case_problems()]
    failures += [f"the promotion rehearsal: {problem}" for problem in promotion_problems()]
    failures += [f"the stylesheets: {problem}"
                 for problem in sheet_case_problems() + pin_case_problems() + stylesheet_problems()]
    if not copied:
        failures += [f"the Python version: {problem}" for problem in version_problems()]
    doc = " ".join((ast.get_docstring(ast.parse(GATE_BYTES.decode("utf-8"))) or "").split())
    for name, _, words in RESIDUALS:
        if words not in doc:
            failures.append(f"{name}: the docstring of tools/{GATE.name} does not name it ({words!r}).")
    failures += [f"the letter-case guard: {problem}" for problem in letter_case_problems()]
    failures += [f"the case loop: {problem}" for problem in case_loop_problems()]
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
          f"ALLOWED_SCRIPTS, the scan of this file for literal versions, version_binding_problems() and its version "
          f"pin, "
          f"the scratch copy, the checks of CLASS_PIN, ATTRIBUTE_PIN, "
          f"HEAD_PIN, RULE_ATTRIBUTES, INSTALL_HEADERS, TAG_PIN, "
          f"PAGE_ATTRIBUTES, PAGE_TAGS, the inventories with a further link back in a step, the name reading, "
          f"the hidden links and their exit, the exits of the gate and of its copy, the in-process runs and their "
          f"rule, the probe names, "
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
          f"the case loop, the 2nd look, main()'s call of case_run_problems() and its {len(MAIN_CALLS)} calls of "
          f"checks, the "
          f"workflow's path lists, the promotion rehearsal, the Python version checks, the "
          f"{len(SHEET_CASES)} cases of the "
          f"stylesheet reader, the {len(PIN_CASES)} cases of the rule pin's comparison and the rule pin of the "
          "stylesheets passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
