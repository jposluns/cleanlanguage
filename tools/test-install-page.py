#!/usr/bin/env python3
"""Tests for tools/check-install-page.py: the install page's contract and the site-wide policy.

Each case copies the gate and the files it reads into a temporary repository
(under $TMPDIR) and, the committed tree aside, applies 1 fault there: it
changes or removes the install page, site/_headers,
site/_redirects, .baseline/pin.toml, the copy of the gate,
tools/check-headers.py or tools/check-inline-code.py (in 2 cases as another
user and 1 as root, adding a cached file of it too), or
adds a file that Cloudflare Pages may run or read: package.json,
functions/_middleware.js, site/_worker.js, site/_worker.js/index.js,
wrangler.json, wrangler.jsonc, wrangler.toml, runtime.txt, requirements.txt,
Pipfile or Gemfile. The copy holds the 3 stylesheets too. Its
site/_redirects and site/_headers, and the whole site/ that some cases copy,
are put into the unhosted state (no hosted zip, no .zip.sha256 sidecar, no
SHA256SUMS and none of their lines), whatever state the committed tree is in,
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
(holds_words()): 3 cases each hold 1 whole problem, a line of the output
after its start, and the case of the committed tree holds the pass message,
all that the gate writes when it passes; problem_set_problems() holds that
reading too. 1 case, of LOCKED_CASES, runs the gate through LOCK_PROBE in place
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
that each probe has its copy. 1 case gives a family link the class ``btn``
alone and expects the gate's refusal of it as not a button, so that the suite
fails if the gate accepts that link. 1 more check asserts that the gate's
docstring names exactly the scripts in ``ALLOWED_SCRIPTS``, and 1 that this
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
anchors, h1 elements and page_hidden of the parser that parse() returns, and
never calls the gate's route_checked(), which holds the 2 filters of the link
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
that the committed page gives each kind of checked element, each of its
ancestors and each element it holds, by tag, so that the class pin cannot be
widened unnoticed, and unless the gate's RULE_ATTRIBUTES (check 8) holds
exactly the attributes, ``hidden`` aside (HIDING_ATTRIBUTE), that the
attribute selectors of the rules rule_pins() holds name, read from each rule's
name with its strings blanked, so that the gate cannot drop one unnoticed,
and unless the gate's INSTALL_HEADERS (check 7) holds exactly the headers
and values that the committed site/_headers sets under each URL pattern that
the gate's reaches_page() reads as able to match an install page or a file
the page loads, so that the header pin cannot be widened unnoticed. It also
fails unless the gate's
ATTRIBUTE_PIN (check 8) holds exactly the attributes that the committed
page gives each kind of checked element, each of its ancestors and each
element it holds, by tag, and unless the gate's HEAD_PIN (check 9) holds
exactly the meta, link and base elements that the committed page carries, by
the gate's head_key(), each with its attributes and their values, None only
where FREE_HEAD_VALUES below leaves a value free, so that neither pin can be
widened unnoticed. It also fails unless the gate's TAG_PIN (check 8) holds
exactly the tags that the committed page gives each kind of checked
element, each of its ancestors and each element it holds; unless its
PAGE_ATTRIBUTES (check 8) holds exactly the attributes that it gives an
element of each tag anywhere on it, and its PAGE_TAGS (check 8) exactly the
tags of its elements; unless its LOADED_SEGMENTS (checks
6 and 7) holds exactly the first path segments of every file it loads (each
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
(check 8). The checks of CLASS_PIN, ATTRIBUTE_PIN and TAG_PIN read the checked
elements through the gate's install_kinds() and route_checked()
(checked_kinds()), as the gate holds them, so of the links whose href is
exactly /use/#test they
read only the required link back, the 1 link of the general part, which reads
as shown, with visible text, and passes the pins of a link back, and they must
also pass with a further link to the downloads in a
general step, which the gate passes (STEP_LINK). And it fails unless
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

It also pins the stylesheets the install page loads (fonts.css,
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
needs CLASS_PIN of the gate and the committed page changed together, which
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
GATE_SHA256 = "615a9f9fbf5c7663f6533c4e37bc8f5c645943b4dc216b2b208db2e672bd64b9"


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
    "?v=0123456789ab": "the stand-in content token of site.css, which is not a baseline version",
}
VERSION_LITERAL = re.compile(r"\?v=[0-9][^\"'\s<>]*")
PAGE = "site/install/index.html"
HEADERS = "site/_headers"
REDIRECTS = "site/_redirects"
# The 3 stylesheets are copied too, so that the copy holds the files under site/assets/baseline/ that the page links,
# and occupied() of check 7 finds them. The gate does not read their url(), and a stylesheet that the page links and
# the copy lacks does not fail it.
FILES = [PAGE, HEADERS, REDIRECTS, "site-src/release.json", "tools/check-headers.py",
         "tools/check-inline-code.py", "tools/check-baseline-pin.py", ".baseline/pin.toml",
         "site/assets/baseline/fonts.css", "site/assets/baseline/palettes.css", "site/assets/baseline/baseline.css",
         # The 3 Markdown downloads' files, whose SHA-256 the gate's markdown_checksums() compares with the
         # checksum each Markdown download shows (check 8).
         "site/downloads/cleanlanguage-instructions.md", "site/downloads/cleanlanguage-instructions-11k.md",
         "site/downloads/cleanlanguage-instructions-8k.md"]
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
OTHER_LINK = '<a class="btn inline" href="#other-ai">Other AI systems</a>'
CLAUDE_LINK = '<a class="btn inline" href="#claude">Claude</a>'
# The callout link of the committed page, the link in a div with the class "callout" to the route for other AI
# systems, the start tag of that callout with that of its paragraph, and the words that open each problem of the
# gate's rule for that link (its callout_link_problems()), which name it.
CALLOUT_LINK = '<a href="#other-ai">Other AI systems</a>'
CALLOUT_START = '<div class="callout"><p>'
CALLOUT_WHAT = ('the callout link (the link whose href is exactly #other-ai in a div with the class "callout", the '
                "link of that callout to the route for Other AI systems)")
CALLOUT_FORM = CALLOUT_WHAT + " is not in its 1 form and place"
CALLOUT_TEXT = CALLOUT_WHAT + ' reads as hidden, or its visible text is not "Other AI systems"'
SELECT = f"/assets/baseline/select.js?v={BASELINE}"
ROW = '<p><a class="btn inline" href="#claude"'
ROW_END = OTHER_LINK + "</p>"
# The hero's heading, the "pick" label and the whole button row that follows it, each a line of the committed
# install page.
HERO = "<h1>Install CleanLanguage</h1>"
PICK = '<p class="lbl blk" id="pick">Pick your AI</p>'
ROW_LINE = "<p>" + " ".join(f'<a class="btn inline" href="#{fam.lower()}">{fam}</a>'
                            for fam in ("Claude", "ChatGPT", "Gemini", "Copilot")) + " " + ROW_END
# The parent link of the committed install page, which the gate holds whole (its PARENT_LINK), and the words that open
# each problem of that rule (the gate's parent_link_problems()), which name the pinned element.
UP_LINK = '<p class="up"><a href="/">Home</a></p>'
UP_RULE = f"the parent link is not {UP_LINK}, read as shown and holding no other element or text: "
# Anchors of the committed page, each a start tag or a short label, so that a change of the page's sentences moves
# no case: the downloads label of the pinned opening, before the h2 with the "get" id, and the start tag of that
# h2; the labels of the plugin, of the chat assistants and of the other ways, each before its h2, with the start
# tags of the h2 elements with the "plugin" and the "chat" id; the start tag of the 1 callout label of the page,
# which stands in the general part with its callout, between the link to the test and the "pick" label, and is no
# checked element; and a label that the committed page does not hold, for the cases that add 1.
GET_LABEL = '<p class="lbl sec">Downloads</p>'
GET_START = '<h2 id="get">'
PLUGIN_LABEL = '<p class="lbl sec">Plugin</p>'
PLUGIN_START = '<h2 id="plugin">'
CHAT_LABEL = '<p class="lbl sec">Chat assistants</p>'
CHAT_START = '<h2 id="chat">'
WAYS_LABEL = '<p class="lbl sec">Other ways</p>'
CALLOUT_LABEL = '<p class="lbl accent blk">'
NOTE_LABEL = '<p class="lbl blk">Note</p>'
MAIN = '<main id="main-content">\n'
STEPS = '<ol class="steps">'
# The gate's messages for a bdo or a dir that starts before the button row ends, and for an html or body start tag
# with dir.
ROW_DIR = "an element that starts before the paragraph of family links ends is a bdo or carries dir"
PAGE_DIR = "an html or body start tag carries dir"
# The gate's messages for a class outside its CLASS_PIN, a later html or body start tag with attributes, and a
# stylesheet other than the 3 the rule pin reads (RULE_NAMED, below, holds the message for an attribute of its
# RULE_ATTRIBUTES).
PINNED = "which the committed page does not give"
LATER_TAG = "a later html or body start tag carries attributes"
OTHER_SHEET = "the only stylesheets that the rule pin reads"
# The gate's messages for an html or body start tag with attributes that is not an ancestor of every checked element,
# a page without the doctype, a Link header in site/_headers, and a header outside INSTALL_HEADERS under a URL pattern
# that the gate reads, failing closed, as able to match an install page; and the opening lines that the generator
# writes.
NOT_ANCESTOR = "an html or body start tag that is not an ancestor of every checked element carries attributes"
NO_DOCTYPE = "the page does not begin with <!doctype html>"
LINK_SET = "sets a Link header"
INSTALL_HEADER = "which this gate reads, failing closed, as able to match the install page"
# The gate's messages for an attribute outside its ATTRIBUTE_PIN, a meta, link or base element outside its HEAD_PIN,
# and a rule of site/_redirects whose source the gate reads, failing closed, as able to match an install page or a file
# the page loads.
GIVEN = "which the committed page does not give"
# The gate's message for an attribute of its RULE_ATTRIBUTES, which an attribute selector of a pinned stylesheet rule
# names: from baseline 1.18.0 those rules name 'open' (.navmenu[open] > summary::after) and 'data-th'
# (table.stack td[data-th]::before), so a checked element that carries either is refused by this branch, before ATTRIBUTE_PIN.
RULE_NAMED = "which a pinned stylesheet rule names (RULE_ATTRIBUTES)"
HEAD_PINNED = "(HEAD_PIN)"
REDIRECT = ("which this gate reads, failing closed, as able to match an install page or a file the install pages load; "
            "a rule that matches such a path can send the reader away")
# The gate's words, after REDIRECT, for the only rules that pass although reaches_install reads their source as able
# to match an install page: the exact 301 of each folded family page, with and without its trailing slash, each
# exactly once (INSTALL_REDIRECTS; the gate also requires all 10 and refuses any other rule whose destination
# reaches_install reads as able to reach the install page or a path under it).
ONLY_FOLDED = ('Only the 301 of each folded family page passes, exactly "/install/<family> /install/ 301" or '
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
    """The committed text of relative in the unhosted state, whatever state the committed tree is in: site/_redirects
    as unhosted_redirect_lines() derives it, site/_headers with no block whose URL pattern is 1 of HOSTED_RULE,
    and any other file as committed. On a committed tree in the unhosted state this is the committed text, byte for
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
# The gate's messages for a tag outside its TAG_PIN, an attribute outside its PAGE_ATTRIBUTES, a src outside its
# LOADED_SEGMENTS and 1 of its SERVER_ENTRIES that exists.
TAG_GIVEN = "a tag that the committed page does not give an element there (TAG_PIN)"
NONE_GIVEN = "which the committed page gives no"
OUTSIDE_LOADS = "(LOADED_SEGMENTS)"
SERVER_ENTRY = "exists; Cloudflare Pages may run it, or read it"
PIN_UNREAD = "check-install-page: tools/check-baseline-pin.py could not read the baseline pin"
# The gate's words for a load outside the baseline pin, an element of a tag that the committed page does not use, a
# family link whose label is not its family's name, and a switch that is not exactly the template's.
OUTSIDE_PIN = "which is not 1 of the files tools/check-baseline-pin.py pins"
PAGE_TAG = "a tag that the committed page does not use (PAGE_TAGS)"
WRONG_LABEL = "the claude family link's visible label is not \"Claude\""
SWITCH = "the page carries the light and dark switch 0 times"
MISNESTED = "open inside it; a browser may keep that element open, reopen it or ignore the end tag"
# The gate's words for a </p> that the parser meets while it holds no p open.
STRAY_P = "closes no open p, as the parser holds them; a browser can make an empty p element from such an end tag"
# The start tag of the check fold with that of its summary: the first details of the page that carries no
# attribute, which stands directly after the check label and holds the 3 check commands.
FOLD_START = "<details><summary>"
VERIFIED = '<p class="verified">'
MODIFIED = '<meta property="article:modified_time" content="'
REFRESH = '<meta http-equiv="refresh" content="0; url=/">'
DOCTYPE = "<!doctype html>\n"
HTML = '<html lang="en" class="site-cleanlanguage">\n'
# The scheme.js tag of template specification 7.33, with the pinned baseline version, as the committed pages carry it.
SCHEME = f'<script data-cfasync="false" src="/assets/baseline/scheme.js?v={BASELINE}"></script>'
COPY = f'<script src="/assets/baseline/copy.js?v={BASELINE}" defer></script>'
FONTS = f'<link rel="stylesheet" href="/assets/baseline/fonts.css?v={BASELINE}">'
LATER = f'<link rel="stylesheet" href="/assets/baseline/baseline.css?v={BASELINE}">'
STYLESHEETS = ["site/assets/baseline/fonts.css", "site/assets/baseline/palettes.css", "site/assets/baseline/baseline.css"]
# The rule pin: each rule of STYLESHEETS that rule_pins() keeps, as a digest of its text and its name (pin_lines()),
# 1 per line, in the order the stylesheets give them. Update it only as the docstring says.
PIN_FILE = "tools/install-page-rules.txt"
RULE_PIN = REPO_ROOT / PIN_FILE
# The workflow that runs this test and the gate, and the files it reads besides those of the gate and this test; each of
# its 2 path lists must cover all of them (workflow_path_problems).
WORKFLOW = ".github/workflows/install-page.yml"
WORKFLOW_ALSO = ("tools/check-python-version.py", ".python-version", WORKFLOW)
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
    the committed tree, then put it into the unhosted state, as make_root() does: no hosted zip, no .zip.sha256
    sidecar and no SHA256SUMS under site/downloads/, and site/_redirects and site/_headers as unhosted_text() gives
    them."""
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


# The start tag of a link whose href is exactly /use/#test: the first on the page is the general part's, its required
# link back to the test, so an unanchored edit of TEST_LINK changes it; the 2nd is the onward link of the moved "test"
# id.
TEST_LINK = '<a href="/use/#test">'
# The route headings of the folded page, each an h3 with its family's id.
CLAUDE_H3 = '<h3 id="claude">Claude</h3>'
CHATGPT_H3 = '<h3 id="chatgpt">ChatGPT</h3>'
GEMINI_H3 = '<h3 id="gemini">Gemini</h3>'
COPILOT_H3 = '<h3 id="copilot">Copilot</h3>'
OTHER_H3 = '<h3 id="other-ai">Other AI systems</h3>'
# A step list in the form of the committed general steps, for the cases that add 1.
ONE_STEP = STEPS + "<li><span>Save the file.</span></li></ol>"


def test_link(change):
    """Write change(link) over the general part's link to the test: the first link of the page whose start tag is
    TEST_LINK, from its start tag to its end tag, whatever words it holds now."""
    def apply(root: Path) -> None:
        link = span_of(root, PAGE, TEST_LINK, "</a>")
        edit(PAGE, link, change(link))(root)
    return apply


# The start tag of the p that keeps the moved "test" id, which holds its onward link and nothing else.
MOVED_TEST = '<p id="test">'


def moved_test(change):
    """Write change(link) over the onward link of the moved "test" id: all that its p holds, from the start tag of
    that p to its end tag, whatever words the link holds now."""
    def apply(root: Path) -> None:
        line = span_of(root, PAGE, MOVED_TEST, "</p>")
        link = line[len(MOVED_TEST):-len("</p>")]
        edit(PAGE, line, MOVED_TEST + change(link) + "</p>")(root)
    return apply


def move_test_link(place):
    """Take the general part's link to the test out of its paragraph, leaving the word it there, and apply
    place(link), a fault that writes the link elsewhere on the page."""
    def apply(root: Path) -> None:
        link = span_of(root, PAGE, TEST_LINK, "</a>")
        edit(PAGE, link, "it")(root)
        place(link)(root)
    return apply


def in_steps(change):
    """Write change(steps) over the general steps: the first step list of the page (steps_of), whatever its steps
    say now. A change that gives the steps back as they are is refused, as edit() refuses a text that the file does
    not hold."""
    def apply(root: Path) -> None:
        steps = steps_of(root, PAGE)
        changed = change(steps)
        if changed == steps:
            raise AssertionError(f"the change leaves the general steps of {PAGE} as they are")
        edit(PAGE, steps, changed)(root)
    return apply


def move_steps(root: Path) -> None:
    """Move the general steps to the end of the gemini route section: the form of a page whose routes hold their
    own step lists, with no step list in the general part."""
    steps = steps_of(root, PAGE)
    edit(PAGE, steps, "")(root)
    edit(PAGE, COPILOT_H3, steps + "\n" + COPILOT_H3)(root)


def after_get(markup: str):
    """Insert markup directly after the downloads heading, the h2 with the "get" id, whatever words it holds now."""
    def apply(root: Path) -> None:
        heading = span_of(root, PAGE, GET_START, "</h2>")
        edit(PAGE, heading, heading + markup)(root)
    return apply


def claude_paragraphs(new: str):
    """Write new over each paragraph of the claude route section, each a line of the page that is a p with no
    attribute, between the claude and the chatgpt route heading; the heading and the verified line stay. With an
    empty new the line goes too. A backslash and a digit in new give the paragraph that the line held."""
    def apply(root: Path) -> None:
        section = span_of(root, PAGE, CLAUDE_H3, CHATGPT_H3)
        changed = re.sub(r"(?m)^(<p>.*</p>)\n", new + "\n" if new else "", section)
        edit(PAGE, section, changed)(root)
    return apply


def unfold_check(root: Path) -> None:
    """Take the check fold away and keep what it holds: its summary becomes a paragraph, and the 3 check commands
    stand shown, directly in div.doc, after the check label and before the plugin heading, the form of a page that
    does not fold its check procedure."""
    path = root / PAGE
    text = path.read_text(encoding="utf-8")
    at = text.index(FOLD_START)
    rest = text[at:].replace(FOLD_START, "<p>", 1).replace("</summary>", "</p>", 1).replace("</details>", "", 1)
    path.write_text(text[:at] + rest, encoding="utf-8")


# A further link to the downloads in the last general step, which the gate passes, held by the pins of a step; the
# inventories of the pins pass with it too (inventory_case_problems): the first general step already puts an a
# with only href inside a step.
STEP_LINK = in_steps(lambda steps: steps.replace("</span></li></ol>",
                                                 ' See <a href="#get">the downloads above</a>.</span></li></ol>'))
# The 2 states of the {{release.sum_block}} token of the download block, for stand-in release values: the exact
# release state, as sum_tokens() of tools/build-site.py writes it when site-src/release.json carries a published
# checksum, and the placeholder state. The gate binds the page to site-src/release.json (its release_record and
# sum_block_problems): the page's first div.download, read as a parsed element in document order, must be byte for
# byte the whole skill download in the one state that record names, directly after the skill download's label and
# its line feed, on the page read through its sum_block_text() no code element may carry an id (PAGE_ATTRIBUTES),
# the id published-checksum included, and each check command names the recorded version's zip (download_problems).
# The gate reads no other text, link or comment of the page for the words published-checksum, a checksum or a zip
# name of another version (its docstring states that residual; check 6 of tools/check-release-links.py holds the
# bare zip names). So the code element carrying the
# published checksum passes only in the exact release form at that one place, with the recorded version and
# checksum, and only while the record carries one; sum_block() writes the skill zip link
# and a case's markup over the committed link and block, whichever state the committed page holds, and set_release()
# writes the record a case needs, so these cases
# hold in both states of the committed page. SUM_VERSION is a version that neither the committed page nor its
# record names, for the cases of a block or a zip name naming another version; every case that must pass names
# SITE_VERSION, the committed page's version, and RELEASE_STATE puts the record in the release state with
# SUM_CHECKSUM, so each near miss of the release state fails on the byte-for-byte binding itself, not on a version
# the page does not name.
SUM_VERSION = "1.0.99"
SUM_CHECKSUM = "0123456789abcdef" * 4
FORGED_CHECKSUM = "deadbeef" * 8
SITE_VERSION = re.search(r"sha256sum cleanlanguage-((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\.zip</pre>",
                         (REPO_ROOT / PAGE).read_text(encoding="utf-8")).group(1)
# The skill download's label with its line feed, and the rest of the skill download's div after the token (its
# closing paragraph and end tag), as the committed page holds them: the gate's SKILL_LABEL and the closing
# paragraph of its skill_download_div(). The forged-block cases write them around a release-state block away from
# the token's one place.
SKILL_LABEL = '<p class="lbl blk">The skill</p>\n'
SKILL_TAIL = ('<p>For AI assistants that can use skills, like Claude, ChatGPT, Gemini, and Copilot Studio. It installs the '
              'full standard so it is available in any chat.</p></div>')
# The closing sentence that the skill download held before it named Gemini, and the visible text that its zip link
# held before it said what a click does: the gate's byte pin refuses each, so its case fails unless that pin holds
# the new sentence and the new link text.
OLD_SKILL_SENTENCE = "like Claude, ChatGPT, and Copilot Studio."
NEW_SKILL_SENTENCE = "like Claude, ChatGPT, Gemini, and Copilot Studio."
ZIP_LINK_TEXT = f"Download the skill (cleanlanguage-{SITE_VERSION}.zip)<span"
OLD_ZIP_LINK_TEXT = f"cleanlanguage-{SITE_VERSION}.zip<span"


def skill_file(version: str = SUM_VERSION) -> str:
    """The skill download's opening and file line for a stand-in version, byte for byte as tools/build-site.py writes
    it: the download's div and the p.file that holds the skill zip link, which the gate's skill_download_div() pins
    as the opening of the token's one place."""
    return (f'<div class="download"><p class="file"><a href="https://github.com/jposluns/cleanlanguage/releases/'
            f'download/v{version}/cleanlanguage-{version}.zip" target="_blank" rel="noopener noreferrer">'
            f'Download the skill (cleanlanguage-{version}.zip)<span class="vh"> (opens in a new tab)</span></a></p>')


def release_sum(version: str = SUM_VERSION, checksum: str = SUM_CHECKSUM) -> str:
    """The release state of the {{release.sum_block}} token for stand-in values, as sum_tokens() writes it."""
    return (
        f'<p class="lbl size">zip, version {version}, SHA-256</p>'
        f'<p>The published checksum for version {version} is:</p>'
        f'<code class="sum" id="published-checksum">{checksum}</code>'
        f'<p>The same value is in the <a href="https://github.com/jposluns/cleanlanguage/releases/download/'
        f'v{version}/cleanlanguage-{version}.zip.sha256" target="_blank" rel="noopener noreferrer">published '
        f'checksum file<span class="vh"> (opens in a new tab)</span></a>, if you would rather compare files than read.</p>'
    )


RELEASE_SUM = release_sum()
PLACEHOLDER_SUM = (
    f'<p class="lbl size">zip, version {SITE_VERSION}</p><p>The checksum for version {SITE_VERSION} appears here after '
    'that version is published, once a separate site update adds it; compare the checksum of your file with it then.</p>'
)
# The release record of a case, written over site-src/release.json in the copy, in the shape
# tools/set-release-links.py writes it; RELEASE_STATE is the release state every release-state case that binds to
# the record uses, with the committed page's version.
RELEASE_JSON = "site-src/release.json"


def set_release(version: str, checksum: str):
    def apply(root: Path) -> None:
        (root / RELEASE_JSON).write_text(
            f'{{\n  "version": "{version}",\n  "tag": "v{version}",\n  "checksum": "{checksum}"\n}}\n',
            encoding="utf-8")
    return apply


RELEASE_STATE = set_release(SITE_VERSION, SUM_CHECKSUM)


def strip_downloads(root: Path) -> None:
    """Remove every download (each div.download line) from the page, for the case that the downloads are required."""
    path = root / PAGE
    lines = [line for line in path.read_text(encoding="utf-8").split("\n") if '<div class="download">' not in line]
    path.write_text("\n".join(lines), encoding="utf-8")


def strip_download(marker: str):
    """Remove each download (a div.download line) whose line holds marker, for the cases that each of the 4
    downloads is required."""
    def apply(root: Path) -> None:
        path = root / PAGE
        lines = [line for line in path.read_text(encoding="utf-8").split("\n")
                 if not ('<div class="download">' in line and marker in line)]
        path.write_text("\n".join(lines), encoding="utf-8")
    return apply


def strip_sums(root: Path) -> None:
    """Remove every Markdown checksum (each code.sum with its 64 hex digits) from the page, for the case that each
    Markdown download shows its checksum."""
    path = root / PAGE
    text = re.sub(r'<code class="sum">[0-9a-f]{64}</code>', "", path.read_text(encoding="utf-8"))
    path.write_text(text, encoding="utf-8")


def strip_command(root: Path) -> None:
    """Remove the check procedure's Linux command (the check-linux pre line) from the page, for the case that each
    command of the gate's CHECK_COMMANDS is required."""
    path = root / PAGE
    lines = [line for line in path.read_text(encoding="utf-8").split("\n") if '<pre id="check-linux"' not in line]
    path.write_text("\n".join(lines), encoding="utf-8")


def strip_install_redirects(root: Path) -> None:
    """Remove the 10 301 lines of the 5 folded family pages from site/_redirects, for the case that all 10 are
    required."""
    path = root / REDIRECTS
    lines = [line for line in path.read_text(encoding="utf-8").split("\n") if " /install/ 301" not in line]
    path.write_text("\n".join(lines), encoding="utf-8")


def sum_block(markup: str, version: str = SUM_VERSION):
    """Write the skill download's file line for ``version`` (skill_file) and ``markup`` in place of the committed
    skill zip link and {{release.sum_block}}, whichever state the copy holds: the rewritten region runs from the
    skill download's div to the paragraph that follows the token in site-src/pages/install.html, so a case controls
    the zip link whose version the release-state pin ties the block's to."""
    def apply(root: Path) -> None:
        path = root / PAGE
        text = path.read_text(encoding="utf-8")
        start = text.index('<div class="download">')
        end = text.index("<p>For AI assistants", start)
        path.write_text(text[:start] + skill_file(version) + markup + text[end:], encoding="utf-8")
    return apply


# The gate's messages for a first download that is not the recorded state of the sum block at its one place, and
# for a Markdown checksum that is not its own file's SHA-256. The gate runs no scan of forged text and links
# anywhere else on the page, so no case here plants one there.
NOT_RECORDED = "byte for byte the skill download in the"
FORGED_MD_SUM = "the SHA-256 of site/downloads/cleanlanguage-instructions.md"
# The gate's messages for the kept sum-element allow rules, for a moved section's old id without its onward link,
# for one that holds a 2nd link and for one that is not in the 1 form of a moved id (moved_id_problems), for a
# download that does not stand directly in div.doc, after the downloads heading and before the next h2, and
# for a Markdown download that is not in its 1 form (download_problems).
SUM_NOT_CODE = 'carries the class "sum" but is not a code'
SUM_HIDDEN = 'a checksum element (a code with the class "sum") reads as hidden'
SUM_OUTSIDE = 'sits outside every download (div.download)'
MOVED_LINK = "holds no link whose href is exactly"
MOVED_EXTRA = "links (a elements), not the 1 link whose href is exactly"
MOVED_FORM = "is not in the 1 form of a moved id"
DOWNLOAD_PLACE = "a download (div.download) does not stand directly in div.doc, after the downloads heading"
MD_FORM = "is not in the 1 form of a Markdown download"
# The start tag of each Markdown download's link, which the page holds exactly once, and the checksum element of a
# Markdown download as a pattern; the cases of the 1 form of a Markdown download find a download by them.
MD_FULL = '<a href="/downloads/cleanlanguage-instructions.md">'
MD_11K = '<a href="/downloads/cleanlanguage-instructions-11k.md">'
MD_8K = '<a href="/downloads/cleanlanguage-instructions-8k.md">'
MD_SUM = re.compile(r'<code class="sum">([0-9a-f]{64})</code>')
# The 2 elements, 1 in the other, in which the cases of the place of a download and of a moved id put it.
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


def sum_as(markup: str):
    """Write markup over the checksum element of the first Markdown download, with that download's own SHA-256, as
    the page shows it, in place of each {digest}."""
    return change_line(MD_FULL, lambda line: MD_SUM.sub(lambda match: markup.format(digest=match.group(1)), line, 1))


def forge_markdown_sum(value: str):
    """Write value over the first Markdown download's checksum (its code.sum with 64 hex digits), for the cases
    that each Markdown checksum must be the SHA-256 of its own committed file."""
    def apply(root: Path) -> None:
        path = root / PAGE
        text = path.read_text(encoding="utf-8")
        match = re.search(r'(<code class="sum">)[0-9a-f]{64}(</code>)', text)
        path.write_text(text[:match.start()] + match.group(1) + value + match.group(2) + text[match.end():],
                        encoding="utf-8")
    return apply


# A forged download box, outside any div.download, that shows a checksum-shaped value in a code.sum, which the kept
# sum-element allow rule refuses wherever it sits.
FORGED_BOX = ('<div class="callout"><p class="file"><a href="https://evil.example/cleanlanguage-{version}.zip" '
              'target="_blank" rel="noopener noreferrer">cleanlanguage-{version}.zip'
              '<span class="vh"> (opens in a new tab)</span></a></p>'
              '<p class="lbl size">zip, version {version}, SHA-256</p>'
              '<p>The published checksum for version {version} is:</p>'
              '<code class="sum">{checksum}</code></div>')


def after_skill(markup: str):
    """Insert markup directly after the skill download's closing tail, below the downloads and outside every one."""
    return edit(PAGE, SKILL_TAIL, SKILL_TAIL + markup)


def md_digest(root: Path) -> str:
    """The first Markdown download's own SHA-256 in the copy."""
    return hashlib.sha256((root / "site/downloads/cleanlanguage-instructions.md").read_bytes()).hexdigest()


def stray_sum(root: Path) -> None:
    """A shown code.sum outside every download, carrying the first Markdown download's own SHA-256: the value is a
    true digest and no check reads the text around it, so only the sum-element allow rule of rendered_problems()
    refuses it."""
    after_skill(f'<code class="sum">{md_digest(root)}</code>')(root)


def hidden_sum(root: Path) -> None:
    """A hidden 2nd code.sum inside the first Markdown download, carrying that download's own SHA-256: the shown
    checksum count of download_problems() skips it, so of the rules for a sum element only the hidden-sum rule of
    rendered_problems() refuses it, which is the message that its case expects; the 1 form of a Markdown download
    refuses the added element too."""
    digest = md_digest(root)
    edit(PAGE, f'<code class="sum">{digest}</code>',
         f'<code class="sum">{digest}</code><code class="sum vh">{digest}</code>')(root)


def skill_download_fourth(root: Path) -> None:
    """Move the whole skill download, label aside, behind the 3 Markdown downloads, and open each Markdown
    download's div with a spaced class ('<div class="download ">'), which the parser still reads as div.download;
    the page's first div.download is then a Markdown one, so the skill download is away from the token's one
    place."""
    path = root / PAGE
    text = path.read_text(encoding="utf-8")
    start = text.index(SKILL_LABEL)
    end = text.index(SKILL_TAIL, start) + len(SKILL_TAIL)
    skill = text[start:end]
    text = text[:start] + text[end + 1:]
    text = text.replace('<div class="download"><p class="file"><a href="/downloads/',
                        '<div class="download "><p class="file"><a href="/downloads/')
    text = text.replace('<p class="lbl blk" id="check">', skill + '\n<p class="lbl blk" id="check">', 1)
    path.write_text(text, encoding="utf-8")


def crowd_markdown(root: Path) -> None:
    """Crowd the 3 Markdown download links into 1 div.download with 1 shared checksum, and follow it with 2 empty
    div.download elements, so the page still holds 4 downloads and each link sits in a p.file in a download."""
    path = root / PAGE
    text = path.read_text(encoding="utf-8")
    kept, files, sum_line = [], [], None
    for line in text.split("\n"):
        if '<div class="download"><p class="file"><a href="/downloads/' in line:
            files.append(re.search(r'<p class="file">.*?</p>', line).group(0))
            if sum_line is None:
                sum_line = re.search(r'<code class="sum">[0-9a-f]{64}</code>', line).group(0)
            continue
        kept.append(line)
    crowd = ('<div class="download">' + "".join(files) + sum_line
             + '</div><div class="download"></div><div class="download"></div>')
    text = "\n".join(kept).replace('<p class="lbl blk" id="check">', crowd + '\n<p class="lbl blk" id="check">', 1)
    path.write_text(text, encoding="utf-8")


def double_sum(root: Path) -> None:
    """Write the first Markdown download's checksum (its code.sum with 64 hex digits) twice, for the case that each
    Markdown download holds exactly 1."""
    path = root / PAGE
    text = path.read_text(encoding="utf-8")
    match = re.search(r'<code class="sum">[0-9a-f]{64}</code>', text)
    path.write_text(text[:match.end()] + match.group(0) + text[match.end():], encoding="utf-8")


def move_line(marker: str, before: str | None):
    """Move the page line that holds marker: to directly before the line that holds before, or, with None, to
    directly after the family-links row, for the cases that each check command stands directly in the check fold
    and nowhere else, and for the cases of the order of the page's parts."""
    def apply(root: Path) -> None:
        path = root / PAGE
        lines = path.read_text(encoding="utf-8").split("\n")
        moved = next(line for line in lines if marker in line)
        lines.remove(moved)
        if before is not None:
            lines.insert(next(index for index, line in enumerate(lines) if before in line), moved)
        else:
            lines.insert(next(index for index, line in enumerate(lines) if OTHER_LINK in line) + 1, moved)
        path.write_text("\n".join(lines), encoding="utf-8")
    return apply


def move_downloads(count: int, before: str, also: tuple[str, ...] = ()):
    """Move the skill download's label, the first count downloads (each a line of the page that starts with its
    div.download start tag) and each line that holds a marker of also, in their order and each on a line of its
    own, to directly before the first place where the page holds before, for the cases that each download stands
    directly in div.doc, after the downloads heading and before the next h2. The label stays directly before the
    skill download, so the byte pin of check 8 holds wherever the 2 land."""
    def apply(root: Path) -> None:
        path = root / PAGE
        lines = path.read_text(encoding="utf-8").split("\n")
        downloads = [line for line in lines if line.startswith('<div class="download">')][:count]
        moved = [line for line in lines
                 if line + "\n" == SKILL_LABEL or line in downloads or any(marker in line for marker in also)]
        if len(downloads) != count or len(moved) != 1 + count + len(also):
            raise AssertionError(f"the page does not hold the label, {count} downloads and {also!r} on lines of "
                                 "their own")
        text = "\n".join(line for line in lines if line not in moved)
        if before not in text:
            raise AssertionError(f"{before!r} is not in {PAGE}")
        path.write_text(text.replace(before, "\n".join(moved) + "\n" + before, 1), encoding="utf-8")
    return apply


class Whole(str):
    """Words that a case gives as a whole message of the gate, not as a part of its output (holds_words()): with the
    code 0 all that the gate writes but its last line feed, and with any other code 1 whole problem, the line that
    PROBLEM_LINE starts."""


# All that the gate writes when it passes, but its last line feed.
PASS_MESSAGE = Whole("Every check of this gate passes.\nThis gate does not scan the page's other text and links for "
                     "forged checksums, sentence copies, zip names, versions or download offers.")
CASES = [
    ("the committed tree", None, (0, PASS_MESSAGE)),
    ("a family link pointing elsewhere", edit(PAGE, 'href="#chatgpt"', 'href="#gemini"'),
        (1, "the gemini family link appears 2 times")),
    ("a family link removed", edit(PAGE, CLAUDE_LINK + " ", ""),
        (1, Whole(f"{PAGE}: the claude family link appears 0 times; it must appear exactly once, as the 1 link whose "
                  "href is exactly #claude that is no callout link."))),
    ("a family link duplicated", edit(PAGE, OTHER_LINK, OTHER_LINK + ' <a class="btn inline" href="#copilot">Copilot</a>'),
        (1, "the copilot family link appears 2 times")),
    ("a family link that is not a button", edit(PAGE, '<a class="btn inline" href="#copilot"', '<a href="#copilot"'), 1),
    # A button needs both classes, so a family link with btn alone fails.
    ("a family link with the class btn only", edit(PAGE, '<a class="btn inline" href="#copilot"', '<a class="btn" href="#copilot"'),
        (1, "the copilot family link is not a button (the classes btn and inline)")),
    # The callout link (the gate's callout_link_problems()): beside the 5 family links the page holds exactly 1
    # link whose href is exactly #other-ai in a div with the class "callout", in 1 form and place and
    # with that family's name as its text. A gate without a part of that rule gives none of its words, so the cases
    # of that part fail on it. The first is the page as it stood before the words became a link. A link to
    # #other-ai outside a callout, and a link to another family's route heading in a callout, still count as family
    # links.
    ("the callout without its link, its words plain", edit(PAGE, CALLOUT_LINK, "Other AI systems"),
        (1, CALLOUT_WHAT + " appears 0 times")),
    ("the callout with its link twice", edit(PAGE, CALLOUT_LINK, CALLOUT_LINK + " and " + CALLOUT_LINK),
        (1, CALLOUT_WHAT + " appears 2 times")),
    ("the callout link moved out of the callout into a paragraph of its own",
        both(edit(PAGE, CALLOUT_LINK, "Other AI systems"),
             edit(PAGE, CALLOUT_LABEL, "<p>" + CALLOUT_LINK + "</p>\n" + CALLOUT_LABEL)),
        (1, "the other-ai family link appears 2 times")),
    ("a 2nd link to the other-ai route outside the callout, beside the callout link",
        edit(PAGE, CALLOUT_LABEL, "<p>" + CALLOUT_LINK + "</p>\n" + CALLOUT_LABEL),
        (1, "the other-ai family link appears 2 times")),
    ("a link to another family's route heading in the callout, beside the callout link",
        edit(PAGE, CALLOUT_LINK, CALLOUT_LINK + ' or <a href="#gemini">Gemini</a>'),
        (1, "the gemini family link appears 2 times")),
    ("the callout link pointing to another family's route heading",
        edit(PAGE, CALLOUT_LINK, '<a href="#gemini">Other AI systems</a>'),
        (1, "the gemini family link appears 2 times")),
    ("the callout link with the classes of a button",
        edit(PAGE, CALLOUT_LINK, '<a class="btn inline" href="#other-ai">Other AI systems</a>'), (1, CALLOUT_FORM)),
    ("the callout link with an element in it",
        edit(PAGE, CALLOUT_LINK, '<a href="#other-ai"><strong>Other AI systems</strong></a>'), (1, CALLOUT_FORM)),
    ("the callout link 1 level deeper in its paragraph",
        edit(PAGE, CALLOUT_LINK, "<strong>" + CALLOUT_LINK + "</strong>"), (1, CALLOUT_FORM)),
    ("the callout link in a paragraph with a class",
        edit(PAGE, CALLOUT_START, '<div class="callout"><p class="fresh">'), (1, CALLOUT_FORM)),
    ("the callout link in a callout with a 2nd class",
        edit(PAGE, CALLOUT_START, '<div class="callout fresh"><p>'), (1, CALLOUT_FORM)),
    ("the callout link in a callout inside another element of div.doc",
        change_line(CALLOUT_START, lambda line: BOX[0] + line + BOX[1]), (1, CALLOUT_FORM)),
    ("the callout and its label moved into the first route section, after the first route heading",
        move(PAGE, CALLOUT_LABEL, PICK, CHATGPT_H3), (1, CALLOUT_FORM)),
    ("the callout and its label moved above the plugin label, before the chat-assistant heading",
        move(PAGE, CALLOUT_LABEL, PICK, PLUGIN_LABEL), (1, CALLOUT_FORM)),
    ("the callout link with other words as its text",
        edit(PAGE, CALLOUT_LINK, '<a href="#other-ai">the last section</a>'), (1, CALLOUT_TEXT)),
    ("the callout link with a further word in its text",
        edit(PAGE, CALLOUT_LINK, '<a href="#other-ai">Other AI systems below</a>'), (1, CALLOUT_TEXT)),
    ("the callout link emptied, its words after it",
        edit(PAGE, CALLOUT_LINK, '<a href="#other-ai"></a>Other AI systems'), (1, CALLOUT_TEXT)),
    ("the callout link whose only text is in a vh span",
        edit(PAGE, CALLOUT_LINK, '<a href="#other-ai"><span class="vh">Other AI systems</span></a>'),
        (1, CALLOUT_TEXT)),
    # A hiding body start tag anywhere hides the whole page, the callout link with its text and form as they were.
    ("the callout link hidden by a later body start tag", edit(PAGE, "</main>", "</main><body hidden>"),
        (1, CALLOUT_TEXT)),
    ("the callout link with a right-to-left override in its text",
        edit(PAGE, CALLOUT_LINK, '<a href="#other-ai">Other AI&#x202E; systems</a>'),
        (1, CALLOUT_WHAT + " holds a bidi control")),
    ("the callout link with a bdo around its text",
        edit(PAGE, CALLOUT_LINK, '<a href="#other-ai"><bdo dir="rtl">Other AI systems</bdo></a>'),
        (1, CALLOUT_WHAT + " holds a bidi control")),
    # The callout link's text is compared as a family link's label is, without regard to case.
    ("the callout link's text in another letter case",
        edit(PAGE, CALLOUT_LINK, '<a href="#other-ai">other AI systems</a>'), 0),
    # The skill download's byte pin (the gate's skill_download_div()) holds the zip link's visible text, which says
    # what a click does and keeps the zip's name, and the closing sentence, which names Gemini too: the page as it
    # stood before each change fails.
    ("the skill zip link with the bare zip name as its text", edit(PAGE, ZIP_LINK_TEXT, OLD_ZIP_LINK_TEXT),
        (1, NOT_RECORDED)),
    ("the skill download's closing sentence without Gemini", edit(PAGE, NEW_SKILL_SENTENCE, OLD_SKILL_SENTENCE),
        (1, NOT_RECORDED)),
    # HTML splits class names on ASCII whitespace only: btn U+00A0 inline is 1 class, and x U+00A0 vh is not vh.
    ("a family link whose btn and inline are joined by a no-break space",
        edit(PAGE, '<a class="btn inline" href="#copilot"', '<a class="btn inline" href="#copilot"'), 1),
    ("a route heading whose 1 class joins x and vh by a no-break space",
        edit(PAGE, CLAUDE_H3, '<h3 id="claude" class="x vh">Claude</h3>'),
        (1, "a route heading carries the class 'x\\xa0vh'")),
    ("header.mast with a no-break space in its class",
        edit(PAGE, '<header class="mast">', '<header class="mast x">'), 1),
    ("a family link with aria-current", edit(PAGE, 'href="#claude">Claude', 'href="#claude" aria-current="page">Claude'), 1),
    ("a family link hidden", edit(PAGE, 'href="#gemini">Gemini', 'href="#gemini" hidden>Gemini'), 1),
    ("a family link aria-hidden", edit(PAGE, 'href="#gemini">Gemini', 'href="#gemini" aria-hidden="TRUE">Gemini'), 1),
    ("a family link with the class vh", edit(PAGE, '<a class="btn inline" href="#gemini"', '<a class="btn inline vh" href="#gemini"'), 1),
    ("the button row with the class vh", edit(PAGE, ROW, '<p class="vh"><a class="btn inline" href="#claude"'), 1),
    ("the button row with the class only-dark",
        edit(PAGE, ROW, '<p class="only-dark"><a class="btn inline" href="#claude"'), 1),
    ("the button row with the class skip",
        edit(PAGE, ROW, '<p class="skip"><a class="btn inline" href="#claude"'), 1),
    ("a family link outside the button row", both(
        edit(PAGE, " " + OTHER_LINK, ""), edit(PAGE, OTHER_H3, f"<p>{OTHER_LINK}</p>\n" + OTHER_H3)),
        (1, "comes after the first route heading")),
    # The downloads, the check, the plugin and the chat-assistant heading come first: a family link before the
    # "chat" id fails. The opening pin holds every element of div.doc up to the downloads heading, so the link sits
    # in the nav, which the pin does not read. The 2nd case holds the changed demand apart: the label and the row,
    # moved up together to the end of the plugin part, stand after the "get" id and before the "chat" id.
    ("a family link before the chat id", both(
        edit(PAGE, CLAUDE_LINK + " ", ""),
        edit(PAGE, '<nav class="nav" aria-label="Site">', '<nav class="nav" aria-label="Site">' + CLAUDE_LINK)),
        (1, 'comes before the "chat" id')),
    ("the pick label and the button row moved up together to the end of the plugin part, before the chat id",
        both(edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""),
             edit(PAGE, CHAT_LABEL, PICK + "\n" + ROW_LINE + "\n" + CHAT_LABEL)),
        (1, 'the claude family link comes before the "chat" id')),
    # The opening of the page's content is pinned (the gate's BODY_OPENING, MAIN_OPENING and DOC_OPENING), so any
    # element moved or added there fails, shown or hidden, whatever its class.
    ("the h1 moved after the get id", both(edit(PAGE, HERO + "\n", ""),
        after_get("\n" + HERO)), 1),
    # The parent link (p.up) is the first pinned element of DOC_OPENING, so a page without it, or with a second
    # one, fails the opening pin.
    ("the parent link removed", edit(PAGE, '<p class="up"><a href="/">Home</a></p>', ""),
        (1, ("the opening of the page's content is not",))),
    ("the parent link duplicated", edit(PAGE, '<p class="up"><a href="/">Home</a></p>',
        '<p class="up"><a href="/">Home</a></p><p class="up"><a href="/">Home</a></p>'),
        (1, ("the opening of the page's content is not",))),
    # The parent link is held whole (the gate's PARENT_LINK): a p whose class attribute is exactly up, read as shown,
    # that holds exactly 1 link, read as shown, to the home page (/) with the text Home, and no other element or text. A pin of
    # the shape alone (a p.up that holds 1 a) passes each of these 5, so each is bound to a problem of that rule.
    ("the parent link to another page", edit(PAGE, UP_LINK, '<p class="up"><a href="/details/">Details</a></p>'),
        (1, UP_RULE + "its link carries the attributes {'href': '/details/'}")),
    ("the parent link's p with the classes up and vh", edit(PAGE, UP_LINK, '<p class="up vh"><a href="/">Home</a></p>'),
        (1, UP_RULE + "its p carries the attributes {'class': 'up vh'}")),
    ("the parent link to another site", edit(PAGE, UP_LINK, '<p class="up"><a href="https://example.org/">Home</a></p>'),
        (1, UP_RULE + "its link carries the attributes {'href': 'https://example.org/'}")),
    ("the parent link with no address and no text", edit(PAGE, UP_LINK, '<p class="up"><a></a></p>'),
        (1, UP_RULE + "its link has the text '' read as visible, not 'Home'")),
    ("the parent link to the install page itself", edit(PAGE, UP_LINK, '<p class="up"><a href="/install/">Install</a></p>'),
        (1, UP_RULE + "its link carries the attributes {'href': '/install/'}")),
    # The other 4 sub-rules of the pin, each bound to its own words: text in the p beside the link, an element in the
    # link, and the link or the p read as hidden. Each of the last 2 also fails the attribute sub-rule, in other words.
    ("text beside the parent link in its p", edit(PAGE, UP_LINK, '<p class="up">Back to <a href="/">Home</a></p>'),
        (1, UP_RULE + "text other than whitespace sits in its p outside the link.")),
    ("an element in the parent link", edit(PAGE, UP_LINK, '<p class="up"><a href="/"><span>Home</span></a></p>'),
        (1, UP_RULE + "its link holds the elements ['span'], not text alone.")),
    ("the parent link hidden alone", edit(PAGE, UP_LINK, '<p class="up"><a href="/" hidden>Home</a></p>'),
        (1, UP_RULE + "its link reads as hidden in the static markup.")),
    ("the parent link's p hidden", edit(PAGE, UP_LINK, '<p class="up" hidden><a href="/">Home</a></p>'),
        (1, UP_RULE + "its p reads as hidden in the static markup.")),
    ("the callout label and its callout moved above the h1", move(PAGE, CALLOUT_LABEL, PICK, HERO), 1),
    ("the callout label moved above the h1 with its callout, the label given the class first", both(
        move(PAGE, CALLOUT_LABEL, PICK, HERO),
        edit(PAGE, CALLOUT_LABEL, CALLOUT_LABEL.replace("lbl accent blk", "lbl accent blk first"))), 1),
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
    # baseline.css declares only padding-top for the class first (.lbl.first), 0.9rem at top level and 0 inside its
    # @media (max-width: 1000px) rules, so a label without it is correct.
    ("the opening label without the class first", edit(PAGE, '<p class="lbl first">Install</p>', '<p class="lbl">Install</p>'), 0),
    ("the hero's h1 hidden", edit(PAGE, HERO, HERO.replace("<h1>", '<h1 class="vh">')), (1, "the hero's h1 reads as hidden")),
    ("the hero's h1 emptied", edit(PAGE, HERO, "<h1></h1>"), (1, "the hero's h1 reads as hidden or has no text")),
    ("the pick label hidden", edit(PAGE, PICK, PICK.replace("lbl blk", "lbl blk vh")), (1, 'the "pick" label reads as hidden')),
    ("the hero's h1 with a bdo", edit(PAGE, HERO, HERO.replace("<h1>Install", '<h1><bdo dir="rtl">Install</bdo>')),
        (1, "the hero's h1 holds a bdo element or a dir")),
    ("the hero's h1 with a dir attribute", edit(PAGE, HERO, HERO.replace("<h1>", '<h1 dir="rtl">')),
        (1, "the hero's h1 holds a bdo element or a dir")),
    # A bidi control, a bdo or a dir can reorder the letters of the hero's h1, the pick label or a family link's label.
    ("the hero's h1 with a right-to-left override", edit(PAGE, HERO, HERO.replace("Install Clean", "Install &#x202E;Clean")),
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
    # A route heading sits after the row ends, so a dir near it is refused by PAGE_ATTRIBUTES (no element of the
    # committed page carries dir) and a bdo by PAGE_TAGS, beside the heading's own bidi refusal below.
    ("a dir attribute on a label after the first route heading",
        edit(PAGE, WAYS_LABEL, WAYS_LABEL.replace('">', '" dir="rtl">')),
        (1, "a p carries the attribute 'dir', " + NONE_GIVEN)),
    # A browser may add the attributes of a later html or body start tag to the page's own element.
    ("a later body start tag with a dir attribute", edit(PAGE, "</main>", '</main><body dir="rtl">'), (1, PAGE_DIR)),
    # The class pin reads the page's own html and body; a browser may add a later tag's attributes to them, so a later
    # html or body start tag may carry none.
    ("a later body start tag with a class", edit(PAGE, "</main>", '</main><body class="fresh">'), (1, LATER_TAG)),
    ("a later html start tag with a class", edit(PAGE, "</main>", '</main><html class="fresh">'), (1, LATER_TAG)),
    ("a later body start tag with no attribute", edit(PAGE, "</main>", "</main><body>"), 0),
    # Nor may an html or body start tag that is not an ancestor of every checked element, as the parser holds it open,
    # carry any, the first of each included: on a page whose opening body is gone, a browser may open the body itself.
    ("the opening body gone, with a later body start tag with data-preset",
        both(edit(PAGE, "<body>\n", ""), edit(PAGE, "</main>", "</main><body data-preset>")), (1, NOT_ANCESTOR)),
    ("the opening body gone, with a later body start tag with a class",
        both(edit(PAGE, "<body>\n", ""), edit(PAGE, "</main>", '</main><body class="fresh">')), (1, NOT_ANCESTOR)),
    # With the opening body gone, the opening pin fails on its own; the later body start tag carries no attribute, so
    # check 8's rule for a non-ancestor html or body start tag with attributes adds nothing here.
    ("the opening body gone, with a later body start tag with no attribute",
        both(edit(PAGE, "<body>\n", ""), edit(PAGE, "</main>", "</main><body>")),
        (1, "the opening of the page's content is not")),
    # With its opening html start tag gone, a page's head is not html > head, which check 6 refuses, and a later html
    # start tag with an attribute is not an ancestor of every checked element, which check 8 refuses.
    ("the opening html gone, with a later html start tag with a class",
        both(edit(PAGE, HTML, ""), edit(PAGE, "</main>", '</main><html class="fresh">')), (1, NOT_ANCESTOR)),
    # Without the doctype a browser may match class names without regard to case; the class pin and the rule pin do not.
    ("the install page without its doctype", edit(PAGE, DOCTYPE, ""), (1, NO_DOCTYPE)),
    ("the pick label emptied", edit(PAGE, PICK, PICK.replace(">Pick your AI<", "><")),
        (1, 'the "pick" label has no text that reads as visible')),
    ("the pick label of only U+200B", edit(PAGE, PICK, PICK.replace(">Pick your AI<", ">" + chr(0x200B) + "<")),
        (1, 'the "pick" label has no text that reads as visible')),
    # Text sitting directly in div.doc, div.wrap, main or the body before the downloads heading sits above the
    # pinned opening; below that heading, bare text between the pick label and the button row fails (row_problems),
    # while bare text after the row passes.
    ("bare text above the h1", edit(PAGE, HERO, "Note.\n" + HERO), (1, "text sits directly in the body")),
    ("bare text in main before div.wrap", edit(PAGE, MAIN, MAIN + "Note.\n"), (1, "text sits directly in the body")),
    ("bare text in the body before main", edit(PAGE, "<main", "Note.\n<main"), (1, "text sits directly in the body")),
    ("bare text between the pick label and the button row", edit(PAGE, PICK, PICK + "\nChoose one."),
        (1, 'text other than whitespace sits between the "pick" label and the paragraph of family links')),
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
    # The "Pick your AI" label is p.lbl with the pick id: the pinned label rules style it, so the pick element must
    # keep the class lbl (row_problems), while CLASS_PIN alone would let a checked element carry fewer classes.
    ("the pick label without the class lbl", edit(PAGE, PICK, PICK.replace("lbl blk", "blk")),
        (1, 'the "pick" label does not carry the class lbl')),
    # div.doc then holds only the pinned opening's first 2 elements; the gate must say so, not crash.
    ("div.doc closed after the h1", edit(PAGE, HERO, HERO + '</div><div class="doc">'),
        (1, "the opening of the page's content is not")),
    ("main replaced by a div", both(edit(PAGE, MAIN, '<div id="main-content">\n'), edit(PAGE, "</main>", "</div>")), 1),
    # The "pick" id on another element: the row no longer directly follows the element with the id.
    ("the pick id moved to the callout label", both(edit(PAGE, PICK, PICK.replace(' id="pick"', "")),
        edit(PAGE, CALLOUT_LABEL, CALLOUT_LABEL.replace('">', '" id="pick">'))),
        (1, 'does not come directly after the "pick" label')),
    ("the button row moved down, past the first route heading", both(edit(PAGE, "\n" + ROW_LINE, ""),
        edit(PAGE, CLAUDE_H3, CLAUDE_H3 + "\n" + ROW_LINE)), (1, "comes after the first route heading")),
    # Moved up together above the callout label, the label and the row stay after the general steps and the link to
    # the test and before the first route heading, with the row directly after the label, so the gate passes them
    # there. Moved up above the general steps, they leave the general part without its step list and its link.
    ("the pick label and the button row moved up together, still after the general steps and the link to the test",
        both(edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""), edit(PAGE, CALLOUT_LABEL,
             PICK + "\n" + ROW_LINE + "\n" + CALLOUT_LABEL)), 0),
    ("the pick label and the button row moved up together above the general steps",
        both(edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""), edit(PAGE, STEPS, PICK + "\n" + ROW_LINE + "\n" + STEPS)),
        (1, "holds 0 step lists")),
    ("the pick label and the button row moved above the h1",
        both(edit(PAGE, PICK + "\n" + ROW_LINE + "\n", ""), edit(PAGE, HERO, PICK + "\n" + ROW_LINE + "\n" + HERO)), 1),
    # The gate must say that the h1 is missing: a crash on the missing h1 also exits 1. Exactly 1 h1 is required,
    # so a 2nd h1 fails wherever it sits, shown or hidden.
    ("the install page with no h1 and no label above the pick label", both(edit(PAGE, '<p class="lbl first">Install</p>',
        "<p>Install</p>"), edit(PAGE, HERO, "<p>Install Clean Language</p>")),
        (1, "0 <h1> elements; exactly 1 is required")),
    ("a second h1 below the routes", edit(PAGE, "</main>", "<h1>Again</h1></main>"),
        (1, "2 <h1> elements; exactly 1 is required")),
    # No element may sit between the pick label and the row, shown or hidden.
    ("a paragraph without a label between the pick label and the button row", edit(PAGE, PICK, PICK + "\n<p>Choose one.</p>"),
        (1, 'does not come directly after the "pick" label')),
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
    # The committed page puts no element inside a family link (TAG_PIN).
    ("a family link whose label is in a span", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><span>Claude</span><")),
        (1, "a span inside a family link is a span, " + TAG_GIVEN)),
    ("a family link with a label and a hidden span",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", '>Claude<span class="vh"> setup</span><')), (1, PINNED)),
    ("the family links out of order", edit(PAGE, CLAUDE_LINK + ' <a class="btn inline" href="#chatgpt">ChatGPT</a>',
        '<a class="btn inline" href="#chatgpt">ChatGPT</a> ' + CLAUDE_LINK),
        (1, "the family links are not in the order")),
    ("data-picker reintroduced", edit(PAGE, '<p class="lbl first">', '<p data-picker class="lbl first">'),
        (1, ("the retired selector attribute appears on <p data-picker>",
             "a p carries the attribute 'data-picker', " + NONE_GIVEN))),
    ("data-family-link reintroduced", edit(PAGE, CLAUDE_LINK, '<a class="btn inline" data-family-link="claude" href="#claude">Claude</a>'),
        (1, ("the retired selector attribute appears on <a data-family-link>",
             "carries the attribute 'data-family-link', which the committed page"))),
    ("data-family-section reintroduced", edit(PAGE, '<p class="lbl first">', '<p data-family-section="claude" class="lbl first">'),
        (1, ("the retired selector attribute appears on <p data-family-section>",
             "a p carries the attribute 'data-family-section', " + NONE_GIVEN))),
    ("a picker reset below the routes", edit(PAGE, "</main>", '<button class="btn" type="button" data-picker-reset hidden>x</button></main>'),
        (1, ("the retired selector attribute appears on <button data-picker-reset>",
             "a button carries the attribute 'data-picker-reset', " + NONE_GIVEN))),
    ("data-picker-status reintroduced", edit(PAGE, '<p class="lbl first">', '<p data-picker-status class="lbl first">'),
        (1, ("the retired selector attribute appears on <p data-picker-status>",
             "a p carries the attribute 'data-picker-status', " + NONE_GIVEN))),
    ("the get id renamed", edit(PAGE, '<h2 id="get">', '<h2 id="cl-get">'),
        (1, 'the id "get" is missing outside every element of INERT_ELEMENTS')),
    ("the pick id removed", edit(PAGE, 'id="pick"', 'id="pick-gone"'),
        (1, ('the id "pick" is missing outside every element of INERT_ELEMENTS',))),
    ("the technical id removed", edit(PAGE, '<details id="technical">', "<details>"),
        (1, ('the id "technical" is missing outside every element of INERT_ELEMENTS',))),
    ("a duplicate id on the install page", edit(PAGE, '<h2 id="other-ways">', '<h2 id="other-ways"><span id="get"></span>'),
        (1, ('the id "get" appears 2 times', "a span carries the attribute 'id', " + NONE_GIVEN))),
    # A browser with scripting on may render no markup inside noscript, so neither an id nor a link there counts.
    ("the technical id only inside a noscript", both(
        edit(PAGE, '<details id="technical">', "<details>"),
        edit(PAGE, "</main>", '<noscript><span id="technical"></span></noscript></main>')),
        (1, ('the id "technical" is missing outside every element of INERT_ELEMENTS',
             "the page holds a noscript, " + PAGE_TAG,
             "a span carries the attribute 'id', " + NONE_GIVEN,
             'the element with the "technical" id does not come after the heading of the other ways',
             'the first element with the "technical" id is a span, not a details'))),
    ("a duplicate id on a verified line", edit(PAGE, VERIFIED, '<p class="verified" id="main-content">'),
        (1, ('the id "main-content" appears 2 times', "a verified line carries the attribute 'id', " + GIVEN))),
    # Each route section is an h3 with its family's id; a missing id, a duplicate heading, another id on an h3 and
    # headings out of order each fail (route_checked), since tools/build-site.py counts each h3 with an id as an
    # assistant setup section.
    ("a family id removed from its h3", edit(PAGE, GEMINI_H3, "<h3>Gemini</h3>"),
        (1, "an h3 carries no id; every h3 on the page is a route heading")),
    ("an h3 with an id outside the families", edit(PAGE, '<p class="lbl sec">Plugin</p>',
        '<h3 id="fresh">Notes</h3>\n<p class="lbl sec">Plugin</p>'), (1, "an h3 carries the id 'fresh', not a family's id")),
    ("a route heading duplicated", edit(PAGE, CLAUDE_H3, CLAUDE_H3 + CLAUDE_H3),
        (1, "the claude route heading (an h3 with the id \"claude\") appears 2 times")),
    ("the gemini and copilot route headings swapped", both(
        edit(PAGE, GEMINI_H3, '<h3 id="qztmp">tmp</h3>'), edit(PAGE, COPILOT_H3, GEMINI_H3),
        edit(PAGE, '<h3 id="qztmp">tmp</h3>', COPILOT_H3)), (1, "the route headings are not in the order")),
    ("the claude and chatgpt route headings' ids swapped", both(
        edit(PAGE, CLAUDE_H3, '<h3 id="chatgpt">Claude</h3>'), edit(PAGE, CHATGPT_H3, '<h3 id="claude">ChatGPT</h3>')),
        (1, "route heading does not name")),
    # The general part, from the chat-assistant heading to the "pick" label, holds exactly 1 step list, the general
    # steps, directly in div.doc (route_checked). A route section needs none and may hold 1.
    ("the general part with no step list", edit(PAGE, STEPS, "<ol>"),
        (1, "holds 0 step lists")),
    ("the general part with a 2nd step list", edit(PAGE, STEPS, ONE_STEP + STEPS),
        (1, "holds 2 step lists")),
    ("the general steps moved into a route section", move_steps,
        (1, "holds 0 step lists")),
    ("the general steps inside a div", wrap(PAGE, STEPS, "</ol>", "<div>", "</div>"),
        (1, "does not stand directly in the element that holds that heading")),
    ("a further step list in a route section", edit(PAGE, COPILOT_H3, ONE_STEP + "\n" + COPILOT_H3), 0),
    ("the general part with an empty step list", edit(PAGE, STEPS, STEPS + "</ol><ol>"),
        (1, "a step list has no step (li) with text that reads as visible")),
    # Each route section has at least 1 paragraph, a p with no class, read as shown with visible text
    # (route_checked): a section with none, with only a hidden or only an empty paragraph, with its paragraphs in
    # a closed details or with a label in their place fails.
    ("a route section with no paragraph", claude_paragraphs(""),
        (1, "the claude route section has no paragraph (a p with no class)")),
    ("a route section whose paragraphs are hidden", claude_paragraphs("<p hidden>Use the skill.</p>"),
        (1, "the claude route section has no paragraph (a p with no class)")),
    ("a route section whose paragraphs are empty", claude_paragraphs("<p></p>"),
        (1, "the claude route section has no paragraph (a p with no class)")),
    ("a route section whose paragraphs sit in a closed details",
        claude_paragraphs(r"<details><summary>More</summary>\1</details>"),
        (1, "the claude route section has no paragraph (a p with no class)")),
    ("a route section with a label in place of its paragraphs",
        claude_paragraphs('<p class="lbl blk">Use the skill.</p>'),
        (1, "the claude route section has no paragraph (a p with no class)")),
    ("a route section with 1 short paragraph in place of its paragraphs",
        claude_paragraphs("<p>Use the skill.</p>"), 0),
    # The h2 elements of the page carry exactly the ids of the gate's SECTION_IDS, each once and in that order, each
    # directly in div.doc, shown and with visible text; the technical fold, a details, stands between the last 2,
    # each moved id after the last, and each route heading before the heading of the other ways (section_problems,
    # moved_id_problems and route_checked).
    ("an h2 without its id", edit(PAGE, PLUGIN_START, "<h2>"), (1, "the h2 elements of the page carry the ids")),
    ("a further h2 in a route section", edit(PAGE, COPILOT_H3, "<h2>Notes</h2>\n" + COPILOT_H3),
        (1, "the h2 elements of the page carry the ids")),
    ("the plugin and the chat h2 with their ids exchanged", both(
        edit(PAGE, PLUGIN_START, '<h2 id="qztmp">'), edit(PAGE, CHAT_START, PLUGIN_START),
        edit(PAGE, '<h2 id="qztmp">', CHAT_START)), (1, "the h2 elements of the page carry the ids")),
    ("the chat id on the label before its h2", both(
        edit(PAGE, CHAT_START, "<h2>"), edit(PAGE, CHAT_LABEL, CHAT_LABEL.replace('">', '" id="chat">'))),
        (1, "the h2 elements of the page carry the ids")),
    *[(f"the page without the {gid} id", edit(PAGE, f' id="{gid}"', ""),
        (1, f'the id "{gid}" is missing outside every element of INERT_ELEMENTS'))
        for gid in ("check", "plugin", "chat", "other-ways", "moved")],
    ("the check id inside a noscript only", both(
        edit(PAGE, ' id="check"', ""),
        edit(PAGE, "</main>", '<noscript><p id="check">Check</p></noscript></main>')),
        (1, 'the id "check" is missing outside every element of INERT_ELEMENTS')),
    ("the plugin h2 inside a div", change_line(PLUGIN_START, lambda line: "<div>" + line + "</div>"),
        (1, 'the h2 with the "plugin" id does not stand directly in the element that holds the downloads heading')),
    ("the other-ways h2 hidden", edit(PAGE, '<h2 id="other-ways">', '<h2 id="other-ways" hidden>'),
        (1, 'the h2 with the "other-ways" id reads as hidden in the static markup')),
    ("the moved h2 emptied", change_line('<h2 id="moved">', lambda line: '<h2 id="moved"></h2>'),
        (1, 'the h2 with the "moved" id has no text that reads as visible')),
    ("the technical fold moved before the other-ways heading", move_line('<details id="technical">', WAYS_LABEL),
        (1, 'the element with the "technical" id does not come after the heading of the other ways')),
    ("the technical fold replaced by a paragraph with its id",
        change_line('<details id="technical">', lambda line: line.replace(
            '<details id="technical"><summary>', '<p id="technical">').replace("</summary><p>", " ").replace(
            "</p></details>", "</p>")),
        (1, 'the first element with the "technical" id is a p, not a details')),
    ("the technical fold replaced by a pre with its id",
        change_line('<details id="technical">', lambda line: line.replace(
            '<details id="technical"><summary>', '<pre id="technical">').replace("</summary><p>", " ").replace(
            "</p></details>", "</pre>")),
        (1, 'the first element with the "technical" id is a pre, not a details')),
    ("the technical fold replaced by a main with its id",
        change_line('<details id="technical">', lambda line: line.replace(
            '<details id="technical"><summary>', '<main id="technical">').replace("</summary><p>", " ").replace(
            "</p></details>", "</main>")),
        (1, 'the first element with the "technical" id is a main, not a details')),
    ("a moved section id moved before the moved heading", move_line('<p id="test">', '<h2 id="moved">'),
        (1, 'the element with the id "test" comes before the heading of the moved sections')),
    ("a route heading moved after the other-ways heading", move_line(OTHER_H3, '<details id="technical">'),
        (1, "the other-ai route heading comes after the heading of the other ways")),
    ("a step list whose 1 step is empty",
        lambda root: edit(PAGE, steps_of(root, PAGE), STEPS + "<li><span></span></li></ol>")(root),
        (1, ("a step list has no step (li) with text that reads as visible",))),
    ("a step list whose steps are only in a hidden li",
        lambda root: edit(PAGE, steps_of(root, PAGE), STEPS + "<li hidden><span>Save the file.</span></li></ol>")(root),
        (1, ("a step list has no step (li) with text that reads as visible",
             "carries the attribute 'hidden', which the committed page"))),
    # Text in a list inside a step counts for that step too, unless it is hidden; but the committed page puts no list
    # inside a step (TAG_PIN), and a step list inside a step carries a class that it does not give an ol there
    # (CLASS_PIN).
    ("a step whose only text is in a nested list", lambda root: edit(PAGE, steps_of(root, PAGE),
        STEPS + "<li><ol><li>Save the file.</li></ol></li></ol>")(root), (1, "an ol inside a step is an ol, " + TAG_GIVEN)),
    ("a step whose only text is hidden in a nested list", lambda root: edit(PAGE, steps_of(root, PAGE),
        STEPS + "<li><ol><li><span hidden>Save the file.</span></li></ol></li></ol>")(root),
        (1, "a step list has no step (li) with text that reads as visible")),
    ("a step list nested in a step", lambda root: edit(PAGE, steps_of(root, PAGE),
        STEPS + "<li>" + STEPS + "<li>Save the file.</li></ol></li></ol>")(root),
        (1, "an ol inside a step list carries the class 'steps'")),
    # Each checked element, each of its ancestors and each element it holds carries only the classes the committed
    # page gives it there (the gate's CLASS_PIN), so that no stylesheet rule outside the rule pin reaches it by a class.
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
    ("a route heading with a class", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt" class="fresh">ChatGPT</h3>'),
        (1, "a route heading carries the class 'fresh'")),
    ("a route heading naming its family in a span with a class",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt"><span class="fresh">ChatGPT</span></h3>'),
        (1, "a span inside a route heading carries the class 'fresh'")),
    ("a verified line with a further class", edit(PAGE, VERIFIED, '<p class="verified fresh">'),
        (1, "a verified line carries the class 'fresh'")),
    ("a step list with a further class", edit(PAGE, STEPS, '<ol class="steps fresh">'),
        (1, "a step list carries the class 'fresh'")),
    ("a step with a class", edit(PAGE, STEPS + "<li>", STEPS + '<li class="fresh">'),
        (1, "a step carries the class 'fresh'")),
    # The pins hold the required link back to the test, the 1 link of the general part whose href is exactly
    # /use/#test, which on the
    # committed page is a link with no class in a paragraph; a link that fails the pins of a link back cannot be it,
    # and a replacement link in the committed form passes. A 2nd link to the test in the general part fails, in a
    # paragraph or in a step; a link to the test in a route section is outside that part and passes.
    ("a link back with a class", test_link(lambda link: link.replace("<a ", '<a class="fresh" ')),
        (1, "a link back carries the class 'fresh'")),
    ("a link back holding a span",
        test_link(lambda link: link.replace(TEST_LINK, TEST_LINK + "<span>").replace("</a>", "</span></a>")),
        (1, "a span inside a link back is a span, " + TAG_GIVEN)),
    ("a further link to the test in the general part",
        test_link(lambda link: link + ', <a href="/use/#test">or test it later</a>'),
        (1, "holds 2 links whose href is exactly /use/#test")),
    ("a further link to the test in a general step",
        in_steps(lambda steps: steps.replace(
            "</span></li></ol>", ' <a href="/use/#test">Test it</a>.</span></li></ol>')),
        (1, "holds 2 links whose href is exactly /use/#test")),
    ("a further link to the test in a route section",
        edit(PAGE, COPILOT_H3, '<p><a href="/use/#test">Test it</a></p>\n' + COPILOT_H3), 0),
    ("the link back replaced by another plain link",
        test_link(lambda link: 'later: <a href="/use/#test">run the test</a>'), 0),
    # Nor may any of them carry an attribute that a pinned rule names (the gate's RULE_ATTRIBUTES): the print rules of
    # baseline.css set display: none for [data-preset] and [data-col-toggles].
    ("a route heading with data-preset", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt" data-preset>ChatGPT</h3>'),
        (1, "a route heading carries the attribute 'data-preset', " + RULE_NAMED)),
    ("div.doc with data-col-toggles", edit(PAGE, '<div class="doc">', '<div class="doc" data-col-toggles>'),
        (1, "a div around the hero's h1 carries the attribute 'data-col-toggles', " + RULE_NAMED)),
    ("a family link whose label is in a span with data-preset",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", '><span data-preset="x">Claude</span><')),
        (1, "a span inside a family link carries the attribute 'data-preset', " + RULE_NAMED)),
    # Nor any other attribute that the committed page does not give that element there (the gate's ATTRIBUTE_PIN): a
    # presentation attribute can colour, size or move it with no stylesheet change, whatever element carries it.
    ("a route heading with an attribute no pinned rule names",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt" data-note="x">ChatGPT</h3>'),
        (1, "a route heading carries the attribute 'data-note', " + GIVEN)),
    ("a route heading in a font with the light background colour",
        wrap(PAGE, CHATGPT_H3, CHATGPT_H3, '<font color="#f6f4e7">', "</font>"),
        (1, "a font around a route heading carries the attribute 'color', " + GIVEN)),
    # Nor any tag that the committed page does not give an element there (the gate's TAG_PIN), with or without a class
    # or an attribute: a font or a marquee around a route heading, and a div or a bdi in a family link.
    ("a route heading in a font with no attribute", wrap(PAGE, CHATGPT_H3, CHATGPT_H3, "<font>", "</font>"),
        (1, "a font around a route heading is a font, " + TAG_GIVEN)),
    ("a route heading in a marquee", wrap(PAGE, CHATGPT_H3, CHATGPT_H3, "<marquee>", "</marquee>"),
        (1, "a marquee around a route heading is a marquee, " + TAG_GIVEN)),
    ("a div inside a family link", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><div>Claude</div><")),
        (1, "a div inside a family link is a div, " + TAG_GIVEN)),
    ("a family link label in a bdi", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><bdi>Claude</bdi><")),
        (1, "a bdi inside a family link is a bdi, " + TAG_GIVEN)),
    ("a step list holding a span, as committed", lambda root: edit(PAGE, steps_of(root, PAGE),
        STEPS + "<li><span>Save the file.</span></li></ol>")(root), 0),
    # Nor, on any element of the page, checked or not, an attribute that the committed page gives no element of
    # its tag (the gate's PAGE_ATTRIBUTES): a presentation attribute can size a box that moves a checked element.
    ("the rail's img with a height", edit(PAGE, '<div class="rail"><img ', '<div class="rail"><img height="3000" '),
        (1, "an img carries the attribute 'height', " + NONE_GIVEN)),
    ("a dir attribute on the plugin label", edit(PAGE, PLUGIN_LABEL, PLUGIN_LABEL.replace('">', '" dir="rtl">')),
        (1, "a p carries the attribute 'dir', " + NONE_GIVEN)),
    ("a step list after <span hidden><div></span>", edit(PAGE, STEPS, "<span hidden><div></span>" + STEPS),
        (1, "a span carries the attribute 'hidden', " + NONE_GIVEN)),
    ("a step list after <p><div hidden></p>", edit(PAGE, STEPS, "<p><div hidden></p>" + STEPS),
        (1, "a div carries the attribute 'hidden', " + NONE_GIVEN)),
    ("an unknown element with an attribute below the routes", edit(PAGE, "</main>", '<x-note data-x="1"></x-note></main>'),
        (1, "a x-note carries the attribute 'data-x', " + NONE_GIVEN)),
    ("a nav link with a target, as the committed page gives an a", edit(PAGE, '<a href="/details/"', '<a target="_self" href="/details/"'), 0),
    ("the body with bgcolor", edit(PAGE, "<body>", '<body bgcolor="#f6f4e7">'),
        (1, "carries the attribute 'bgcolor', " + GIVEN)),
    ("div.doc with bgcolor around the hero's h1", edit(PAGE, '<div class="doc">', '<div class="doc" bgcolor="#000">'),
        (1, "a div around the hero's h1 carries the attribute 'bgcolor', " + GIVEN)),
    ("the pick label with align", edit(PAGE, PICK, PICK.replace('id="pick"', 'id="pick" align="right"')),
        (1, "the \"pick\" label carries the attribute 'align', " + GIVEN)),
    ("a family link with a title", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace('href="#claude"', 'href="#claude" title="x"')),
        (1, "a family link carries the attribute 'title', " + GIVEN)),
    ("a step list in a table with a width",
        wrap(PAGE, STEPS, "</ol>", '<table width="1"><tr><td>', "</td></tr></table>"),
        (1, "a table around a step list carries the attribute 'width', " + GIVEN)),
    ("a link back with a target", test_link(lambda link: link.replace("<a ", '<a target="_x" ')),
        (1, "a link back carries the attribute 'target', " + GIVEN)),
    ("a step with a link to the downloads with an id",
        in_steps(lambda steps: steps.replace('<a href="#get">', '<a href="#get" id="fresh">', 1)),
        (1, "an a inside a step carries the attribute 'id', " + GIVEN)),
    # The committed general steps hold no strong, so 1 in a step fails the tag pin; a route section's paragraph,
    # which is no checked element, may hold a strong.
    ("a strong in a step", in_steps(lambda steps: steps.replace("<li><span>", "<li><span><strong>Now</strong> ", 1)),
        (1, "a strong inside a step is a strong, " + TAG_GIVEN)),
    # A hidden step, and a dir on a verified line, which a browser can show in another order, each fail as an attribute
    # that the committed page does not give that element.
    ("a step list with 1 step hidden", edit(PAGE, STEPS + "<li>", STEPS + "<li hidden>"),
        (1, "a step carries the attribute 'hidden', " + GIVEN)),
    ("a verified line with a dir attribute",
        edit(PAGE, VERIFIED, '<p class="verified" dir="ltr">'),
        (1, "a verified line carries the attribute 'dir', " + GIVEN)),
    # A step list that any hiding hides fails, a closed details included: a reader cannot see its steps.
    ("a step list hidden", edit(PAGE, STEPS, '<ol class="steps" hidden>'),
        (1, "a step list reads as hidden in the static markup or sits in a closed details")),
    ("a step list with the class vh", edit(PAGE, STEPS, '<ol class="steps vh">'),
        (1, ("a step list reads as hidden in the static markup or sits in a closed details",
             "carries the class 'vh', " + GIVEN))),
    ("a step list with the class only-dark", edit(PAGE, STEPS, '<ol class="steps only-dark">'),
        (1, ("a step list reads as hidden in the static markup or sits in a closed details",
             "carries the class 'only-dark', " + GIVEN))),
    ("a step list with the class skip", edit(PAGE, STEPS, '<ol class="skip steps">'),
        (1, ("a step list reads as hidden in the static markup or sits in a closed details",
             "carries the class 'skip', " + GIVEN))),
    ("a route section with no verified line", edit(PAGE, VERIFIED, "<p>"),
        (1, 'the claude route section has no <p class="verified"> line')),
    ("a verified line with the class vh", edit(PAGE, VERIFIED, '<p class="verified vh">'),
        (1, ("a verified line reads as hidden in the static markup",
             'the claude route section has no <p class="verified"> line',
             "a verified line carries the class 'vh', " + GIVEN))),
    ("a route heading hidden", edit(PAGE, CLAUDE_H3, '<h3 id="claude" class="vh">Claude</h3>'),
        (1, ("the claude route heading reads as hidden in the static markup",
             "the claude route heading has no text that reads as visible",
             "a h3 carries the attribute 'class', " + NONE_GIVEN,
             "a route heading carries the class 'vh', " + GIVEN,
             "a route heading carries the attribute 'class', " + GIVEN))),
    ("a route heading inside a vh wrapper", wrap(PAGE, COPILOT_H3, COPILOT_H3, '<div class="vh">', "</div>"),
        (1, ("the copilot route heading reads as hidden in the static markup",
             "the copilot route heading has no text that reads as visible",
             "a div around a route heading carries the class 'vh', " + GIVEN))),
    ("a route heading with the class visually-hidden", edit(PAGE, OTHER_H3, '<h3 id="other-ai" class="visually-hidden">Other AI systems</h3>'),
        (1, ("the other-ai route heading reads as hidden in the static markup",
             "the other-ai route heading has no text that reads as visible",
             "a h3 carries the attribute 'class', " + NONE_GIVEN,
             "a route heading carries the class 'visually-hidden', " + GIVEN,
             "a route heading carries the attribute 'class', " + GIVEN))),
    ("a route heading whose classes only contain vh", edit(PAGE, CLAUDE_H3, '<h3 id="claude" class="vhx pre-vh">Claude</h3>'), (1, PINNED)),
    ("a route heading with the class only-dark", edit(PAGE, CLAUDE_H3, '<h3 id="claude" class="only-dark">Claude</h3>'),
        (1, ("the claude route heading reads as hidden in the static markup",
             "the claude route heading has no text that reads as visible",
             "a h3 carries the attribute 'class', " + NONE_GIVEN,
             "a route heading carries the class 'only-dark', " + GIVEN,
             "a route heading carries the attribute 'class', " + GIVEN))),
    ("a route heading with the class skip", edit(PAGE, GEMINI_H3, '<h3 id="gemini" class="skip">Gemini</h3>'),
        (1, ("the gemini route heading reads as hidden in the static markup",
             "the gemini route heading has no text that reads as visible",
             "a h3 carries the attribute 'class', " + NONE_GIVEN,
             "a route heading carries the class 'skip', " + GIVEN,
             "a route heading carries the attribute 'class', " + GIVEN))),
    ("a route heading whose classes only contain only-dark or skip",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt" class="only-darker skip-link">ChatGPT</h3>'), (1, PINNED)),
    ("a route heading emptied", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">​</h3>'),
        (1, ("the chatgpt route heading has no text that reads as visible",))),
    ("a route heading naming another family", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">Gemini</h3>'),
        (1, 'the chatgpt route heading does not name "ChatGPT"')),
    ("a route heading naming its family only in a vh span",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">Setup<span class="vh"> ChatGPT</span></h3>'),
        (1, ('the chatgpt route heading does not name "ChatGPT" in text that reads as visible',
             "a span inside a route heading is a span, " + TAG_GIVEN,
             "a span inside a route heading carries the class 'vh', " + GIVEN,
             "a span inside a route heading carries the attribute 'class', " + GIVEN))),
    # The committed page puts no element inside a route heading (TAG_PIN), so a span or a br there fails.
    ("a route heading naming its family in a span", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt"><span>ChatGPT</span></h3>'),
        (1, "a span inside a route heading is a span, " + TAG_GIVEN)),
    # The name is compared without regard to case, with U+0000 and ZERO_WIDTH but U+00A0 deleted, and each run of
    # whitespace, U+00A0 included, and each br that no element hides read as a space; the heading may hold more than
    # the name, so the gate reads containment.
    ("a route heading naming its family in another case",
        edit(PAGE, OTHER_H3, '<h3 id="other-ai">Other AI Systems</h3>'), 0),
    ("a route heading naming its family beside more text",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">ChatGPT setup</h3>'), 0),
    ("a route heading naming its family with a soft hyphen", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">Chat&shy;GPT</h3>'), 0),
    ("a route heading naming its family across a br",
        edit(PAGE, OTHER_H3, '<h3 id="other-ai">Other AI<br>systems</h3>'),
        (1, "a br inside a route heading is a br, " + TAG_GIVEN)),
    ("a route heading naming its family across a no-break space",
        edit(PAGE, OTHER_H3, '<h3 id="other-ai">Other AI systems</h3>'), 0),
    ("a route heading naming its family with U+034F inside it",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">Chat͏GPT</h3>'), 1),
    ("a route heading joining its family's name across a hidden br",
        edit(PAGE, OTHER_H3, '<h3 id="other-ai">Other AI<br hidden>systems</h3>'), 1),
    # The gate reads </br> as <br>, as a browser may.
    ("a route heading naming its family across </br>",
        edit(PAGE, OTHER_H3, '<h3 id="other-ai">Other AI</br>systems</h3>'),
        (1, "a br inside a route heading is a br, " + TAG_GIVEN)),
    ("a route heading joining its family's name across </br> in a hidden span",
        edit(PAGE, OTHER_H3, '<h3 id="other-ai">Other AI<span hidden></br></span>systems</h3>'), 1),
    # A bidi control can show the name's letters in another order: Chat, U+202E, GPT and U+202C may show "ChatTPG".
    ("a route heading whose name a right-to-left override reorders",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">Chat&#x202E;GPT&#x202C;</h3>'), (1, "holds a bidi control")),
    *[(f"a route heading naming its family beside U+{code:04X}",
        edit(PAGE, CHATGPT_H3, f'<h3 id="chatgpt">ChatGPT{chr(code)}</h3>'), (1, "holds a bidi control"))
        for code in (0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A))],
    ("a route heading naming its family beside a bidi control in a hidden span",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">ChatGPT<span hidden>' + chr(0x202E) + "</span></h3>"),
        (1, "a span inside a route heading carries the attribute 'hidden', " + GIVEN)),
    # A bdo or a dir attribute can reorder the letters too: <bdo dir="rtl">GPT</bdo> may show "TPG".
    ("a route heading whose name a bdo reverses in part",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">Chat<bdo dir="rtl">GPT</bdo></h3>'), (1, "holds a bdo element or a dir")),
    ("a route heading whose name a bdo reverses whole",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt"><bdo dir="rtl">ChatGPT</bdo></h3>'), (1, "holds a bdo element or a dir")),
    ("a route heading with a bdo and no dir",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">Chat<bdo>GPT</bdo></h3>'), (1, "holds a bdo element or a dir")),
    ("a route heading with a dir attribute on a span inside it",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">Chat<span dir="rtl">GPT</span></h3>'), (1, "holds a bdo element or a dir")),
    ("a route heading with a dir attribute", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt" dir="ltr">ChatGPT</h3>'),
        (1, "holds a bdo element or a dir")),
    ("a later html start tag with a dir attribute", edit(PAGE, "</main>", '</main><html dir="rtl">'),
        (1, PAGE_DIR)),
    ("the content inside an inert div.doc", edit(PAGE, '<div class="doc">', '<div class="doc" inert>'), 1),
    ("the button row with popover", edit(PAGE, ROW, '<p popover><a class="btn inline" href="#claude"'), 1),
    ("the button row inside a dialog without open", wrap(PAGE, ROW, ROW_END, "<dialog>", "</dialog>"), 1),
    ("the button row inside a closed details", wrap(PAGE, ROW, ROW_END, "<details><summary>Pick</summary>", "</details>"), 1),
    ("the button row inside a datalist", wrap(PAGE, ROW, ROW_END, "<datalist>", "</datalist>"), 1),
    ("the button row inside a noscript", wrap(PAGE, ROW, ROW_END, "<noscript>", "</noscript>"), 1),
    ("the button row inside an rp", wrap(PAGE, ROW, ROW_END, "<rp>", "</rp>"), 1),
    ("the button row inside a title", wrap(PAGE, ROW, ROW_END, "<title>", "</title>"), 1),
    ("the button row with data-popover", edit(PAGE, ROW, '<p data-popover><a class="btn inline" href="#claude"'),
        (1, "the paragraph of family links carries the attribute 'data-popover', " + GIVEN)),
    # The pin refuses a dialog around the whole row, so the label of 1 link sits in it.
    ("a family link whose label is in an open dialog",
        edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", "><dialog open>Claude</dialog><")),
        (1, "a dialog inside a family link carries the attribute 'open', " + RULE_NAMED)),
    ("a route heading with popover", edit(PAGE, CLAUDE_H3, '<h3 id="claude" popover="manual">Claude</h3>'), 1),
    ("a route heading inside a dialog without open", wrap(PAGE, CHATGPT_H3, CHATGPT_H3, "<dialog>", "</dialog>"), 1),
    ("a route heading inside a closed details", wrap(PAGE, GEMINI_H3, GEMINI_H3, "<details>", "</details>"), 1),
    ("a route heading inside a datalist", wrap(PAGE, COPILOT_H3, COPILOT_H3, "<datalist>", "</datalist>"), 1),
    ("a route heading inside a noscript", wrap(PAGE, OTHER_H3, OTHER_H3, "<noscript>", "</noscript>"), 1),
    ("a route heading inside an rp", wrap(PAGE, CLAUDE_H3, CLAUDE_H3, "<rp>", "</rp>"), 1),
    ("a route heading inside a title", wrap(PAGE, CHATGPT_H3, CHATGPT_H3, "<title>", "</title>"), 1),
    # The committed page puts no details or summary around a route heading (TAG_PIN).
    ("a route heading in the summary of a closed details",
        wrap(PAGE, GEMINI_H3, GEMINI_H3, "<details><summary>", "</summary><p>More</p></details>"),
        (1, "a summary around a route heading is a summary, " + TAG_GIVEN)),
    ("a route heading after the summary of a closed details",
        wrap(PAGE, COPILOT_H3, COPILOT_H3, "<details><summary>More</summary>", "</details>"), 1),
    ("a route heading inside an open dialog", wrap(PAGE, OTHER_H3, OTHER_H3, '<dialog open="">', "</dialog>"),
        (1, "a dialog around a route heading carries the attribute 'open', " + RULE_NAMED)),
    # The committed page folds no step list, so a step list in a closed details fails wherever it stands, in the
    # general part and in the copilot route section alike, a step whose only text sits in a closed details has no
    # text that reads as visible, and a details with open carries an attribute that a pinned stylesheet rule names.
    ("the general steps inside a closed details with a summary",
        wrap(PAGE, STEPS, "</ol>", "<details><summary>Steps</summary>", "</details>"),
        (1, "a step list reads as hidden in the static markup or sits in a closed details")),
    ("a step list inside a closed details with a summary, in the copilot route section",
        edit(PAGE, OTHER_H3, "<details><summary>Steps</summary>" + ONE_STEP + "</details>\n" + OTHER_H3),
        (1, "a step list reads as hidden in the static markup or sits in a closed details")),
    ("a details around a step list",
        edit(PAGE, OTHER_H3, "<details><summary>Steps</summary>" + ONE_STEP + "</details>\n" + OTHER_H3),
        (1, "a details around a step list is a details, " + TAG_GIVEN)),
    ("a step whose only text sits in a closed details",
        in_steps(lambda steps: STEPS + "<li><details>Save the file.</details></li></ol>"),
        (1, "a step list has no step (li) with text that reads as visible")),
    ("a step list with popover", edit(PAGE, STEPS, '<ol class="steps" popover>'), 1),
    ("a step list inside a dialog without open", wrap(PAGE, STEPS, "</ol>", "<dialog>", "</dialog>"), 1),
    ("a step list inside a datalist", wrap(PAGE, STEPS, "</ol>", "<datalist>", "</datalist>"), 1),
    ("a step list inside a noscript", wrap(PAGE, STEPS, "</ol>", "<noscript>", "</noscript>"), 1),
    ("a step list inside an rp", wrap(PAGE, STEPS, "</ol>", "<rp>", "</rp>"), 1),
    ("a step list inside a title", wrap(PAGE, STEPS, "</ol>", "<title>", "</title>"), 1),
    ("a step list inside a template", wrap(PAGE, STEPS, "</ol>", "<template>", "</template>"), 1),
    ("a step list hidden until found", edit(PAGE, STEPS, '<ol class="steps" hidden="until-found">'), 1),
    ("a step list inside an open details",
        wrap(PAGE, STEPS, "</ol>", "<details open><summary>Steps</summary>", "</details>"),
        (1, "a details around a step list carries the attribute 'open', " + RULE_NAMED)),
    ("a step list with data-popover", edit(PAGE, STEPS, '<ol class="steps" data-popover="auto">'),
        (1, "a step list carries the attribute 'data-popover', " + GIVEN)),
    # The downloads stand outside any fold, each with its checksum value directly under it, with the check
    # procedure's label directly under the download lines: a download or that label in a details, open or closed,
    # hidden, or removed fails, and so do a page without the skill download and the 3 Markdown downloads, each
    # offered by exactly 1 shown link in a p.file in a download, a Markdown download without a shown checksum
    # (code.sum), and a check label that does not come directly after the last download. The check fold, 1 closed
    # details with a shown summary, comes directly after that label, and each check command (a pre of
    # CHECK_COMMANDS) stands directly in it, exactly once, with text whose only hiding is that fold, which names
    # the recorded zip (download_problems).
    ("the skill download inside a closed details",
        wrap(PAGE, '<div class="download">', "available in any chat.</p></div>",
             "<details><summary>Downloads</summary>", "</details>"),
        (1, "a download (div.download) reads as hidden in the static markup or sits in a details")),
    ("the skill download inside an open details",
        wrap(PAGE, '<div class="download">', "available in any chat.</p></div>",
             "<details open><summary>Downloads</summary>", "</details>"),
        (1, "a download (div.download) reads as hidden in the static markup or sits in a details")),
    ("every download removed", strip_downloads, (1, "the page has no download (div.download)")),
    ("the check label hidden", edit(PAGE, '<p class="lbl blk" id="check">', '<p class="lbl blk vh" id="check">'),
        (1, 'the check procedure\'s label (the element with the "check" id) reads as hidden')),
    ("the check label inside a closed details",
        wrap(PAGE, '<p class="lbl blk" id="check">', "Check your download</p>",
             "<details><summary>Check</summary>", "</details>"),
        (1, 'the check procedure\'s label (the element with the "check" id) reads as hidden in the static markup or '
            "sits in a details")),
    ("the check label removed", edit(PAGE, '<p class="lbl blk" id="check">Check your download</p>\n', ""),
        (1, 'the check procedure\'s label (the element with the "check" id) is missing')),
    ("the skill download removed", strip_download("releases/download/"),
        (1, "the page holds 3 downloads (div.download), not 4")),
    ("the 3 Markdown downloads removed", strip_download("/downloads/cleanlanguage-instructions"),
        (1, "the page holds 1 downloads (div.download), not 4")),
    ("every Markdown checksum removed", strip_sums,
        (1, 'holds no checksum (a code with the class "sum") read as shown with visible text')),
    ("a download link hidden by the class vh on its p.file",
        edit(PAGE, '<p class="file"><a href="/downloads/cleanlanguage-instructions-8k.md">',
             '<p class="file vh"><a href="/downloads/cleanlanguage-instructions-8k.md">'),
        (1, 'the download link whose href is exactly "/downloads/cleanlanguage-instructions-8k.md" reads as hidden')),
    ("the check label moved below the other-ai route", both(
        edit(PAGE, '<p class="lbl blk" id="check">Check your download</p>\n', ""),
        edit(PAGE, '<h3 id="other-ai">Other AI systems</h3>',
             '<h3 id="other-ai">Other AI systems</h3>\n<p class="lbl blk" id="check">Check your download</p>')),
        (1, "does not come directly after the last download")),
    ("an element between the downloads and the check label",
        edit(PAGE, '<p class="lbl blk" id="check">', '<p class="lbl blk">Note</p><p class="lbl blk" id="check">'),
        (1, "does not come directly after the last download")),
    ("a check command inside a 2nd closed details in the check fold",
        wrap(PAGE, '<pre id="check-win"', "</pre>", "<details><summary>Windows</summary>", "</details>"),
        (1, "the check procedure's check-win command does not stand directly in the check fold")),
    # A 2nd closed details inside a check command keeps its text outside its first summary hidden once the check
    # fold is opened, so that text is no folded text of the command. A reader then sees the text of that first
    # summary, and the gate does not keep it either, failing closed.
    *[(f"the text of the {cid} command inside a 2nd closed details in its pre",
       change_line(f'<pre id="{cid}"', lambda line: re.sub(r"</button>(.*)</pre>",
                                                           r"</button><details>\1</details></pre>", line)),
       (1, f"the check procedure's {cid} command has no text that a reader sees once the check fold is opened"))
      for cid in ("check-win", "check-mac", "check-linux")],
    ("the check procedure with no fold, its commands shown", unfold_check,
        (1, "is not the check fold")),
    ("the check fold with open", edit(PAGE, FOLD_START, "<details open><summary>"),
        (1, "is not the check fold")),
    ("the check fold hidden", edit(PAGE, FOLD_START, '<details class="vh"><summary>'),
        (1, "is not the check fold")),
    ("an element between the check label and the check fold", edit(PAGE, FOLD_START, NOTE_LABEL + FOLD_START),
        (1, "is not the check fold")),
    ("the check fold with a paragraph in place of its summary",
        both(edit(PAGE, FOLD_START, "<details><p>"), edit(PAGE, "</summary>", "</p>")),
        (1, "the check fold (the details directly after the check procedure's label, the element with the \"check\" "
            "id) holds no summary")),
    ("the check fold with its summary hidden", edit(PAGE, FOLD_START, '<details><summary class="vh">'),
        (1, "the check fold (the details directly after the check procedure's label, the element with the \"check\" "
            "id) holds no summary")),
    ("the check fold with an empty summary",
        lambda root: edit(PAGE, span_of(root, PAGE, FOLD_START, "</summary>"), FOLD_START + "</summary>")(root),
        (1, "the check fold (the details directly after the check procedure's label, the element with the \"check\" "
            "id) holds no summary")),
    ("a check command in the check fold with the class vh",
        edit(PAGE, '<pre id="check-mac" class="hascopy">', '<pre id="check-mac" class="hascopy vh">'),
        (1, "the check procedure's check-mac command has no text that a reader sees once the check fold is opened")),
    ("a check command in the check fold with no text but its button's",
        change_line('<pre id="check-mac"', lambda line: re.sub(r"</button>.*</pre>", "</button></pre>", line)),
        (1, "the check procedure's check-mac command has no text that a reader sees once the check fold is opened")),
    ("a check command naming the recorded zip in a hidden span only",
        change_line('<pre id="check-linux"', lambda line: line.replace(
            f"cleanlanguage-{SITE_VERSION}.zip", f"<span hidden>cleanlanguage-{SITE_VERSION}.zip</span>download.zip")),
        (1, "the check procedure's check-linux command does not name cleanlanguage-")),
    # A br in the check fold reads as a space in the folded text, so a zip name that a br splits is not named.
    ("a check command whose zip name a br splits",
        change_line('<pre id="check-win"', lambda line: line.replace(
            f"cleanlanguage-{SITE_VERSION}.zip", f"cleanlanguage-<br>{SITE_VERSION}.zip")),
        (1, ("the check procedure's check-win command does not name cleanlanguage-",
             "the page holds a br, " + PAGE_TAG))),
    ("a check command removed", strip_command,
        (1, 'the check procedure\'s check-linux command (a pre with the id "check-linux") appears 0 times')),
    # The gate ignores "/>" on an element that is not void, as a browser may, but for an svg and a shape (SVG_SHAPES)
    # directly in an svg, so each of these stays open and hides what follows.
    ("the button row after <div hidden/>", edit(PAGE, ROW, "<div hidden/>" + ROW),
        (1, "the claude family link reads as hidden in the static markup")),
    ('the button row after <div class="vh"/>', edit(PAGE, ROW, '<div class="vh"/>' + ROW),
        (1, "the claude family link reads as hidden in the static markup")),
    ("the button row after <details/>", edit(PAGE, ROW, "<details/>" + ROW),
        (1, "the claude family link reads as hidden in the static markup")),
    # The button row holds only the family links and the whitespace between them, so any other element or text in
    # it fails, a br included; a case below keeps a void <img/> from holding what follows, and another
    # refuses a <br/>, a tag that the committed page does not use (PAGE_TAGS).
    ("the button row with <br/> after its first link", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK + "<br/>"),
        (1, "holds the elements")),
    ("a div between 2 family links", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK + "<div></div>"), (1, "holds the elements")),
    ("a heading opening the button row's paragraph", edit(PAGE, ROW, '<p><h2>Pick</h2><a class="btn inline" href="#claude"'),
        (1, "holds the elements")),
    ("an h2 between 2 family links", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK + "<h2>Pick</h2>"), (1, "holds the elements")),
    ("text between 2 family links", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK + " or "),
        (1, "text other than whitespace sits directly in the paragraph of family links")),
    ("a step list after <div hidden/>", edit(PAGE, STEPS, "<div hidden/>" + STEPS),
        (1, "a step list reads as hidden in the static markup or sits in a closed details")),
    ('a step list after <div class="vh"/>', edit(PAGE, STEPS, '<div class="vh"/>' + STEPS),
        (1, "a step list reads as hidden in the static markup or sits in a closed details")),
    ("a step list after <details/>", edit(PAGE, STEPS, "<details/>" + STEPS),
        (1, "a step list reads as hidden in the static markup or sits in a closed details")),
    ("a step list after <br/>", edit(PAGE, STEPS, "<br/>" + STEPS), (1, "the page holds a br, " + PAGE_TAG)),
    ('a step list after <img alt=""/>', edit(PAGE, STEPS, '<img alt=""/>' + STEPS), 0),
    ("a route heading whose only text is in a hidden span",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt"><span hidden>ChatGPT</span></h3>'),
        (1, ("the chatgpt route heading has no text that reads as visible",
             "a span carries the attribute 'hidden', " + NONE_GIVEN,
             "a span inside a route heading is a span, " + TAG_GIVEN,
             "a span inside a route heading carries the attribute 'hidden', " + GIVEN))),
    ("a route heading whose only text is a structured-data script",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt"><script type="application/ld+json">"ChatGPT"</script></h3>'), 1),
    ("a route heading whose only text is a MathML annotation", edit(PAGE, CHATGPT_H3,
        '<h3 id="chatgpt"><math><semantics><mi></mi><annotation>ChatGPT</annotation></semantics></math></h3>'), 1),
    ("a route heading with visible text and a hidden span",
        edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">ChatGPT<span class="vh"> setup</span></h3>'), (1, TAG_GIVEN)),
    *[(f"a route heading made only of U+{code:04X}", edit(PAGE, CHATGPT_H3, f'<h3 id="chatgpt">{chr(code)}</h3>'), 1)
        for code in (0x061C, *range(0x202A, 0x202F), *range(0x2066, 0x206A))],
    ("a route heading made only of U+0000", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt">\0</h3>'), 1),
    ("a route heading closed by an h2 start tag", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt"><h2>ChatGPT</h2></h3>'), 1),
    ("a route heading closed by an h2 end tag", edit(PAGE, CHATGPT_H3, '<h3 id="chatgpt"></h2>ChatGPT</h3>'), 1),
    ("the button row with the class vh before a second class attribute",
        edit(PAGE, ROW, '<p class="vh" class="row"><a class="btn inline" href="#claude"'), 1),
    ("the install page with a later hidden body start tag", edit(PAGE, "</main>", "</main><body hidden>"), 1),
    ("a later html start tag with the class vh", edit(PAGE, "</main>", '</main><html class="vh">'), 1),
    ("the install page with a frameset start tag", edit(PAGE, "</head>", "</head><frameset></frameset>"), 1),
    # The 3 readings of html.parser that the gate's READING_PROBES test: on Python 3.14.4 a
    # "</ script>" does not close a script and a title holds its markup as text, so neither h1 counts, while "--!>"
    # ends a comment, so an h1 after it counts and fails as a second h1, and an element after it counts and sits
    # between the pick label and the row.
    ("an h1 after a </ script> in the page's JSON-LD",
        edit(PAGE, '"@type": "WebPage",', '"@type": "WebPage", "x": "</ script><h1>Again</h1>",'), 0),
    ("an h1 in the page's title", edit(PAGE, "<title>", "<title><h1>Again</h1>"), 0),
    ("an h1 after a comment ended by --!>", edit(PAGE, PICK, PICK + '\n<!-- a spacer --!><h1>Again</h1> -->'),
        (1, "2 <h1> elements; exactly 1 is required")),
    ("an element after a comment ended by --!>, between the pick label and the button row",
        edit(PAGE, PICK, PICK + '\n<!-- a spacer --!><p>Choose one.</p> -->'),
        (1, 'does not come directly after the "pick" label')),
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
    # The general part needs exactly 1 link to /use/#test, which is shown, has visible text and passes the pins of a
    # link back; the first edit of the address hits it, the page's first.
    ("the general part without its link to the test", edit(PAGE, 'href="/use/#test"', 'href="/use/"'),
        (1, "holds 0 links whose href is exactly /use/#test")),
    ("the general part whose only test link is inside a noscript",
        test_link(lambda link: "<noscript>" + link + "</noscript>"),
        (1, "holds 0 links whose href is exactly /use/#test")),
    ("the link to the test moved from the general part into a route section",
        move_test_link(lambda link: edit(PAGE, COPILOT_H3, f"<p>{link}</p>\n" + COPILOT_H3)),
        (1, "holds 0 links whose href is exactly /use/#test")),
    ("the general part whose test link is hidden", edit(PAGE, 'href="/use/#test"', 'href="/use/#test" hidden'),
        (1, "reads as hidden or has no text that reads as visible")),
    ("the general part whose test link is empty", test_link(lambda link: TEST_LINK + "</a>"),
        (1, "reads as hidden or has no text that reads as visible")),
    ("the general part whose test link is labelled only U+034F",
        test_link(lambda link: TEST_LINK + chr(0x034F) + "</a>"),
        (1, "reads as hidden or has no text that reads as visible")),
    ("the general part whose test link fails the pins of a link back",
        test_link(lambda link: link.replace("<a ", '<a class="start" ')),
        (1, "a link back carries the class 'start', " + PINNED)),
    ("the general part whose only test link sits in a step",
        move_test_link(lambda link: in_steps(
            lambda steps: steps.replace("</span></li></ol>", f" Then {link}.</span></li></ol>"))),
        (1, "a li around a link back is a li, " + TAG_GIVEN)),
    # A further link to the downloads in a step passes, held by the step's pins (STEP_LINK; the first general step
    # holds such a link as committed), and a link with a class there fails the pins of a step.
    ("a step that links to the downloads", STEP_LINK, 0),
    ("a step that links to the downloads with a class",
        in_steps(lambda steps: steps.replace(
            "</span></li></ol>", ' See <a class="start" href="#get">the downloads above</a>.</span></li></ol>')),
        (1, "an a inside a step carries the class 'start', " + PINNED)),
    # Each family link's visible label is its family's name in the gate's FAMILY_NAMES.
    ("a family link with another family's label", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", ">ChatGPT<")),
        (1, WRONG_LABEL)),
    ("a family link with its name and another family's", edit(PAGE, CLAUDE_LINK,
        CLAUDE_LINK.replace(">Claude<", ">Claude or ChatGPT<")), (1, WRONG_LABEL)),
    ("a family link labelled in another case, across a no-break space",
        edit(PAGE, OTHER_LINK, OTHER_LINK.replace(">Other AI systems<", ">Other AI Systems<")), 0),
    ("a family link labelled only with U+034F", edit(PAGE, CLAUDE_LINK, CLAUDE_LINK.replace(">Claude<", ">" + chr(0x034F) + "<")),
        (1, "the claude family link has no text that reads as visible")),
    *[(f"a step of only U+{code:04X}",
        lambda root, code=code: edit(PAGE, steps_of(root, PAGE), STEPS + f"<li>{chr(code)}</li></ol>")(root),
        (1, "a step list has no step (li) with text that reads as visible"))
        for code in (0x034F, 0x115F, 0x1160, 0x3164, 0xFFA0, 0x17B4, 0x180B, 0x180E, 0x2061, 0x2064, 0x206A, 0xFE0F,
                     0xE01EF, 0x1BCA0, 0x1D173, 0xE0041, 0x2065, 0xFFF0, 0xE0FFF, 0x2800)],
    ("an empty verified line", edit(PAGE, VERIFIED, '<p class="verified"></p><p>'),
        (1, "a verified line has no text that reads as visible")),
    ("a verified line of only U+034F", lambda root: edit(PAGE, span_of(root, PAGE, VERIFIED, "</p>"),
        VERIFIED + chr(0x034F) + "</p>")(root), (1, "a verified line has no text that reads as visible")),
    ("an inline script", edit(PAGE, "</main>", "<script>alert(1)</script></main>"), 1),
    ("an inline style", edit(PAGE, '<p class="lbl first">', '<p style="x" class="lbl first">'), 1),
    ("an on* handler", edit(PAGE, '<p class="lbl first">', '<p onclick="x()" class="lbl first">'), 1),
    ("I1: an application/x-javascript script",
        edit(PAGE, "</main>", '<script type="application/x-javascript">alert(1)</script></main>'), 1),
    ("I2B: src= inside another attribute's quoted value",
        edit(PAGE, "</main>", "<script title='src=\"/install/\"'>alert(1)</script></main>"), 1),
    ("I3: an event handler after a slash", edit(PAGE, "</main>", '<span/onclick="alert(1)">x</span></main>'), 1),
    ("P2: a handler after a </noscript> inside an attribute", edit(PAGE, "</main>",
        "<noscript><p title=\"</noscript><img src=x title='>' onerror=alert(1)>\"></p></noscript></main>"), 1),
    ("a script from another origin", edit(PAGE, "</head>", '<script src="https://example.com/x.js" defer></script>\n</head>'), 1),
    ("baseline.css without its version token", edit(PAGE, "baseline.css?v=", "baseline.css?x="), 1),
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
    # PR 213 replaced the family sections with family pages, and site template 1.2 folded the pages back into
    # /install/; this case stayed with the heading it guards.
    ("a route heading hidden by the first of 2 class attributes", edit(PAGE, CLAUDE_H3,
        '<h3 id="claude" class="visually-hidden" class="x">Claude</h3>'), 1),
    ("fonts.css loaded only inside a comment", edit(PAGE, FONTS, "<!--" + FONTS + "-->"), 1),
    ("rail.js with another attribute", edit(PAGE, "</head>",
        f'<script src="/assets/baseline/rail.js?v={BASELINE}" type="module" defer></script>\n</head>'), 1),
    # The rule pin reads only the 3 baseline stylesheets, so no other loads, site.css with its content token included.
    ("site.css without its content token", edit(PAGE, "</head>", '<link rel="stylesheet" href="/assets/site.css?w=1">\n</head>'), 1),
    ("site.css with its content token", edit(PAGE, "</head>", '<link rel="stylesheet" href="/assets/site.css?v=0123456789ab">\n</head>'),
        (1, OTHER_SHEET)),
    ("another baseline stylesheet", edit(PAGE, "</head>",
        f'<link rel="stylesheet" href="/assets/baseline/print.css?v={BASELINE}">\n</head>'), (1, OTHER_SHEET)),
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
    # only exception is the exact 301 of each folded family page, "/install/<family> /install/ 301" and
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
    # segment of LOADED_SEGMENTS (assets), in any letter case.
    ("a rewrite of baseline.css to fonts.css",
        append(REDIRECTS, "/assets/baseline/baseline.css /assets/baseline/fonts.css 200\n"),
        (1, "site/_redirects line 53 has the source /assets/baseline/baseline.css, " + REDIRECT)),
    ("a redirect of copy.js to rail.js", append(REDIRECTS, "/assets/baseline/copy.js /assets/baseline/rail.js 302\n"),
        (1, REDIRECT)),
    ("a redirect of every asset, in capitals", append(REDIRECTS, "/ASSETS/* / 302\n"), (1, REDIRECT)),
    ("a redirect of the rail's img under a full URL",
        append(REDIRECTS, "https://cleanlanguage.ai/assets/baseline/logos/cleanlanguage.svg /x.svg 302\n"),
        (1, REDIRECT)),
    ("a redirect of an image the install page does not load",
        append(REDIRECTS, "/images/old.png /images/cleanlanguage-card.png 301\n"), 0),
    ("a Content-Type header on the stylesheets",
        append(HEADERS, "\n/assets/baseline/*.css\n  Content-Type: text/plain\n"), (1, INSTALL_HEADER)),
    # Under LOADED_SEGMENTS a rule of site/_redirects passes only when its source is an exact path that nothing under
    # site/ occupies and that lies beneath no file, compared in any letter case, and it sends that source with the
    # status 301 to a file under /assets/baseline/logos/ that tools/check-baseline-pin.py pins, as written, with no
    # further field.
    ("1 exact redirect of a dropped logo, after the 30 release lines alone",
        write(REDIRECTS, RELEASE_LINES + "/assets/baseline/logos/aiqt-card.svg /assets/baseline/logos/aiqt.svg 301\n"),
        0),
    ("the committed redirects with all 22 logo lines, beside the whole committed site", whole_site, 0),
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
    ("a redirect of a logo the install page loads, beside the whole committed site",
        both(whole_site,
             append(REDIRECTS, "/assets/baseline/logos/cleanlanguage.svg /assets/baseline/logos/aiqt.svg 301\n")),
        (1, "has the source /assets/baseline/logos/cleanlanguage.svg, at or above which "
            "site/assets/baseline/logos/cleanlanguage.svg exists, " + OCCUPIED)),
    ("a redirect of a logo the install page loads, in another letter case, beside the whole committed site",
        both(whole_site,
             append(REDIRECTS, "/Assets/Baseline/Logos/CleanLanguage.SVG /assets/baseline/logos/aiqt.svg 301\n")),
        (1, "at or above which site/assets/baseline/logos/cleanlanguage.svg exists, " + OCCUPIED)),
    ("a redirect of baseline.css in capitals", append(REDIRECTS, "/ASSETS/BASELINE/BASELINE.CSS / 302\n"),
        (1, TARGET + "its status is 302, not 301")),
    # 1 case for each condition on what follows the source (target_problem()), each with an exact source that nothing
    # in the copy occupies, so that only that condition fails the rule.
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
    # An interior empty segment fails path_segment() itself, so the source is read, failing closed, as able to
    # match the install page or a file the page loads, before the exact-path reading sees it.
    ("a redirect with an empty segment", append(REDIRECTS, "/assets//baseline/logos/aiqt-old.svg /x.svg 301\n"),
        (1, "able to match an install page or a file the install pages load")),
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
        edit(PAGE, 'src="/assets/baseline/logos/cleanlanguage.svg" alt="A document',
             'src="/images/cleanlanguage-card.png" alt="A document'), (1, OUTSIDE_LOADS)),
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
    # No end tag may close an element other than the innermost: a browser may keep the span open after the first, and
    # the div after the second, so each can hide the step list after it.
    ("a step list after <span class=\"vh\"><div></span>",
        edit(PAGE, STEPS, '<span class="vh"><div></span>' + STEPS), (1, "</span> closes <span> with <div> " + MISNESTED)),
    ("a step list after <p><div class=\"vh\"></p>", edit(PAGE, STEPS, '<p><div class="vh"></p>' + STEPS),
        (1, "</p> closes <p> with <div> " + MISNESTED)),
    # A </p> where the parser holds no p open: a browser can make an empty p element from it, which the parser does
    # not read, so it fails in each place: in a Markdown checksum, directly in a download, and directly in div.doc,
    # after the p of a moved id and before the p of the parent link.
    ("a </p> with no p open in a Markdown checksum", sum_as('<code class="sum">{digest}</p></code>'), (1, STRAY_P)),
    ("a </p> with no p open directly in a Markdown download",
        change_line(MD_11K, lambda line: line.replace('<div class="download">', '<div class="download"></p>')),
        (1, STRAY_P)),
    ("a </p> with no p open directly in div.doc after the p of a moved id",
        change_line('<p id="test">', lambda line: line + "</p>"), (1, STRAY_P)),
    ("a </p> with no p open directly in div.doc before the p of the parent link",
        edit(PAGE, '<p class="up">', '</p><p class="up">'), (1, STRAY_P)),
    # A browser may close <svg/> at once, so the div after it is not in an svg, and keep the span open past </span>.
    ("a step list after <span class=\"vh\"><svg/><div/></span>",
        edit(PAGE, STEPS, '<span class="vh"><svg/><div/></span>' + STEPS),
        (1, "</span> closes <span> with <div> " + MISNESTED)),
    # The HTML standard lets a page omit the end tag of a td where no more content follows in its tr, and the end-tag
    # check passes that omission (IMPLIED_ENDS and TABLE_PARTS, which the in-process fragment checks hold), but with
    # the spelling table moved to /use/ the committed page holds no table, so a table anywhere on it fails the
    # page tag pin, with or without that omission.
    ("a one-cell table without </td>", edit(PAGE, "</main>", "<table><tr><td>Cell</tr></table></main>"),
        (1, "the page holds a table, " + PAGE_TAG)),
    ("a table of p elements left open in each part", edit(PAGE, "</main>",
        "<table><caption><p>x</caption><thead><tr><th><p>y</tr></thead><tbody><tr><td><p>z</tr></tbody></table></main>"),
        (1, "the page holds a table, " + PAGE_TAG)),
    # The same omission of a p's end tag where no more content follows in a parent of P_PARENTS passes (IMPLIED_ENDS).
    ("a p left open in a div", edit(PAGE, "</main>", "<div><p>Note</div></main>"), 0),
    # A browser may ignore the start tag of a table part outside a table, so it may open each p in the span and ignore
    # </span> with the p open, and the step list after it can sit in the hiding span (TABLE_PARTS).
    ("a step list after <span class=\"vh\"><td><p>x</td></span>",
        edit(PAGE, STEPS, '<span class="vh"><td><p>x</td></span>' + STEPS), (1, "</td> closes <td> with <p> " + MISNESTED)),
    ("a step list after <span class=\"vh\"><th><p>x</th></span>",
        edit(PAGE, STEPS, '<span class="vh"><th><p>x</th></span>' + STEPS), (1, "</th> closes <th> with <p> " + MISNESTED)),
    ("a step list after <span class=\"vh\"><caption><p>x</caption></span>",
        edit(PAGE, STEPS, '<span class="vh"><caption><p>x</caption></span>' + STEPS),
        (1, "</caption> closes <caption> with <p> " + MISNESTED)),
    ("a step list after <span class=\"vh\"><tr><td><p>x</tr></span>",
        edit(PAGE, STEPS, '<span class="vh"><tr><td><p>x</tr></span>' + STEPS), (1, "</tr> closes <tr> with <td> " + MISNESTED)),
    ("a step list after <span class=\"vh\"><thead><tr><td><p>x</thead></span>",
        edit(PAGE, STEPS, '<span class="vh"><thead><tr><td><p>x</thead></span>' + STEPS),
        (1, "</thead> closes <thead> with <tr> " + MISNESTED)),
    # A browser may read a table start tag in a table, outside a cell or a caption, as that table's end, so the later
    # cell can be ignored and the p in it can keep the hiding span open past </span>, as above. In a row, the gate
    # refuses that cell only by its rule for a table start tag in a table. The second case puts the cell in a div in
    # the table, after such a start tag: a td whose parent is a div never counts as opened (TABLE_PARTS), so the gate
    # refuses it with or without that start tag.
    ("a step list after a table start tag in a table row, in a hiding span",
        edit(PAGE, STEPS, '<span class="vh"><table><tr><table></table><td><p>x</td></tr></table></span>' + STEPS),
        (1, "</td> closes <td> with <p> " + MISNESTED)),
    ("a step list after a cell in a div in a table, in a hiding span",
        edit(PAGE, STEPS, '<span class="vh"><table><div><table></table><td><p>x</td></table></span>' + STEPS),
        (1, "</td> closes <td> with <p> " + MISNESTED)),
    # A browser may close the first li at the second's start tag, so a list that omits the first's end tag passes, while
    # around a span it may keep the span open past </span>, and in a step list the tag pin allows no li in a step.
    ("a list written <ul><li>a<li>b</ul>", edit(PAGE, "</main>", "<ul><li>a<li>b</ul></main>"), 0),
    ("a step list after <span class=\"vh\"><li>a<li>b</span>",
        edit(PAGE, STEPS, '<span class="vh"><li>a<li>b</span>' + STEPS), (1, "</span> closes <span> with <li> " + MISNESTED)),
    ("a step list that omits a step's </li>", edit(PAGE, STEPS, '<ol class="steps"><li>a<li>b</ol>' + STEPS),
        (1, TAG_GIVEN)),
    # A browser may move a div or a p out of an svg and keep it open, though its tag closes itself, so it may keep the
    # span open past </span>. Check 5 refuses that svg too; these show check 8's own refusal.
    ("a step list after <span class=\"vh\"><svg><div/></svg></span>",
        edit(PAGE, STEPS, '<span class="vh"><svg><div/></svg></span>' + STEPS), (1, "</svg> closes <svg> with <div> " + MISNESTED)),
    ("a step list after <span class=\"vh\"><svg><p/></svg></span>",
        edit(PAGE, STEPS, '<span class="vh"><svg><p/></svg></span>' + STEPS), (1, "</svg> closes <svg> with <p> " + MISNESTED)),
    # Every src, and every href of a link other than the canonical link, on the page is 1 of the files
    # tools/check-baseline-pin.py pins, read as a path from the site's root with no . or .. segment.
    ("an illustration outside the baseline pin", edit(PAGE, VERIFIED,
        '<img src="/assets/install-illustration.svg" alt="">' + VERIFIED),
        (1, "an img may load '/assets/install-illustration.svg', " + OUTSIDE_PIN)),
    # A file that the pin holds outside assets/baseline/, such as a build tool under .baseline/, is not 1 of the files
    # that the page may load (pinned_files() keeps only the paths under assets/baseline/).
    ("an img of a build tool that the pin holds", edit(PAGE, VERIFIED,
        '<img src="/.baseline/build_card.js" alt="">' + VERIFIED),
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
    ("copy.js loaded from a file outside the baseline pin",
        edit(PAGE, 'src="/assets/baseline/copy.js?v=', 'src="/assets/baseline/copy2.js?v='), (1, OUTSIDE_PIN)),
    ("the rail's img loaded from another pinned file",
        edit(PAGE, 'src="/assets/baseline/logos/cleanlanguage.svg" alt="A document',
             'src="/assets/baseline/logos/cleanlanguage-favicon.svg" alt="A document'), 0),
    # Every element on the page, checked or not, shown or hidden, is of a tag that the committed page uses (the gate's
    # PAGE_TAGS).
    ("a marquee around the plugin label", wrap(PAGE, PLUGIN_LABEL, PLUGIN_LABEL, "<marquee>", "</marquee>"),
        (1, "the page holds a marquee, " + PAGE_TAG)),
    ("a bdi in the plugin label", edit(PAGE, PLUGIN_LABEL, PLUGIN_LABEL.replace(">Plugin<", "><bdi>Plugin</bdi><")),
        (1, "the page holds a bdi, " + PAGE_TAG)),
    ("a bdo without dir in the plugin label",
        edit(PAGE, PLUGIN_LABEL, PLUGIN_LABEL.replace(">Plugin<", "><bdo>Plugin</bdo><")),
        (1, "the page holds a bdo, " + PAGE_TAG)),
    ("a section below the routes", edit(PAGE, "</main>", "<section></section></main>"),
        (1, "the page holds a section, " + PAGE_TAG)),
    ("a section in a hidden span below the routes",
        edit(PAGE, "</main>", '<span hidden><section></section></span></main>'),
        (1, ("the page holds a section, " + PAGE_TAG, "a span carries the attribute 'hidden', " + NONE_GIVEN))),
    # Check 5 allows only the 2 svg elements of the exact light and dark switch, so a larger width on 1 fails.
    ("the switch's moon svg with a larger width",
        edit(PAGE, '<svg class="moon" viewBox="0 0 24 24" width="24"', '<svg class="moon" viewBox="0 0 24 24" width="3000"'),
        (1, SWITCH)),
    # Every meta, link and base element on the page, at any depth, shown or hidden, and every such start tag that a
    # text match finds, is 1 that the committed page carries, with its attributes and values (the gate's HEAD_PIN).
    ("a meta refresh before a route heading", edit(PAGE, CHATGPT_H3, REFRESH + CHATGPT_H3),
        (1, "site/install/index.html: " + REFRESH + " is not 1 of the meta, link and base elements")),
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
    ("a link that preloads the home page", edit(PAGE, "</head>", '<link rel="prerender" href="/">\n</head>'),
        (1, HEAD_PINNED)),
    ("an icon with a further attribute", edit(PAGE, 'type="image/svg+xml">', 'type="image/svg+xml" sizes="any">'),
        (1, HEAD_PINNED)),
    ("the install page with another description and modified date", both(
        edit(PAGE, '<meta name="description" content="', '<meta name="description" content="New. '),
        lambda root: edit(PAGE, span_of(root, PAGE, MODIFIED, '">'), MODIFIED + '2000-01-01">')(root)), 0),
    # The {{release.sum_block}} token passes only in the one state that site-src/release.json records, byte for
    # byte, at the token's one place: the page's first div.download, read as a parsed element in document order, so
    # a comment, another attribute order or other spacing cannot move or stand in for it, directly after the skill
    # download's label and its line feed, with the recorded version in the zip link and in all the block's places
    # and the recorded checksum in the release state (the gate's sum_block_problems and sum_block_text). At that
    # place, any near miss, a state the record does not name and a zip link or block naming another version fail
    # (sum_block_problems). Away from that place, a whole forged release-state download and a release-state block
    # fail wherever they stay parsed elements: by the id on the block's code, which PAGE_ATTRIBUTES gives no code,
    # or by the download rules (a 2nd link to the skill zip, a first download that is not the recorded state). A
    # block inside an HTML comment is not read: the parser drops comments and no check scans the raw markup, so no
    # case plants one there (the gate's docstring states that residual).
    ("the sum block in its release state, with the record in that state",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION), version=SITE_VERSION)), 0),
    ("the sum block in its placeholder state",
        both(set_release(SITE_VERSION, "0" * 64), sum_block(PLACEHOLDER_SUM, version=SITE_VERSION)), 0),
    ("a release-state sum block while site-src/release.json holds the placeholder",
        both(set_release(SITE_VERSION, "0" * 64), sum_block(release_sum(SITE_VERSION), version=SITE_VERSION)),
        (1, NOT_RECORDED + " placeholder state")),
    ("a release-state sum block near the placeholder while site-src/release.json holds the placeholder",
        both(set_release(SITE_VERSION, "0" * 64),
             sum_block(release_sum(SITE_VERSION, "0" * 63 + "1"), version=SITE_VERSION)),
        (1, NOT_RECORDED + " placeholder state")),
    ("a release-state sum block whose checksum is not the recorded one",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION, FORGED_CHECKSUM), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("the placeholder state while site-src/release.json records a checksum",
        both(RELEASE_STATE, sum_block(PLACEHOLDER_SUM, version=SITE_VERSION)), (1, NOT_RECORDED + " release state")),
    # The count of duplicated ids reads the page as served, before the recorded release state is replaced (the
    # gate's served_id_problems), so a 2nd element with the id of the checksum's code fails beside that state.
    ("a 2nd published-checksum id on a paragraph before the skill label, beside the recorded release state",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION), version=SITE_VERSION),
             edit(PAGE, SKILL_LABEL, '<p id="published-checksum">The checksum is below.</p>\n' + SKILL_LABEL)),
        (1, 'the id "published-checksum" appears 2 times')),
    ("a release-state sum block naming a version the record does not name, in its link and block alike",
        both(RELEASE_STATE, sum_block(RELEASE_SUM)),
        (1, NOT_RECORDED)),
    ("a forged release-state skill download after the get heading, beside the placeholder state",
        both(sum_block(PLACEHOLDER_SUM, version=SITE_VERSION),
             after_get(skill_file(SITE_VERSION) + release_sum(SITE_VERSION) + SKILL_TAIL)),
        (1, "a code carries the attribute 'id', " + NONE_GIVEN)),
    # A forged whole release-state download with its own label, before the committed label, makes the page offer the
    # skill zip twice and hold a 5th download, which download_problems refuses, and puts a download that is not the
    # recorded state first, which sum_block_problems refuses.
    ("a forged release-state skill download with its own label, before the skill download's label",
        both(sum_block(PLACEHOLDER_SUM, version=SITE_VERSION),
             edit(PAGE, SKILL_LABEL,
                  SKILL_LABEL + skill_file(SITE_VERSION) + release_sum(SITE_VERSION) + SKILL_TAIL + "\n" + SKILL_LABEL)),
        (1, "each offer their file by exactly 1 link")),
    ("a forged release-state skill download directly before the real one, under the one label",
        edit(PAGE, SKILL_LABEL, SKILL_LABEL + skill_file(SITE_VERSION) + release_sum(SITE_VERSION) + SKILL_TAIL + "\n"),
        (1, NOT_RECORDED)),
    ("the skill download moved behind the Markdown downloads, their divs opened with a spaced class",
        both(both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION), version=SITE_VERSION)), skill_download_fourth),
        (1, NOT_RECORDED)),
    ("a release-state sum block naming 9.9.9 beside a commented check command and a reordered live one",
        both(both(sum_block(release_sum("9.9.9", FORGED_CHECKSUM), version="9.9.9"),
                  edit(PAGE, '<pre id="check-linux" class="hascopy">', '<pre class="hascopy" id="check-linux">')),
             after_get('<!-- <pre id="check-linux" class="hascopy"><button class="copy" '
                  'type="button" data-copy="check-linux" hidden>Copy</button>sha256sum cleanlanguage-9.9.9.zip</pre> -->')),
        (1, NOT_RECORDED)),
    ("an element added inside the skill download after the release-state block",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION) + "<p>injected</p>", version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block with another id on its code",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace('id="published-checksum"', 'id="published-sum"'),
                                      version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block with a 65th checksum digit",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(SUM_CHECKSUM, SUM_CHECKSUM + "0"),
                                      version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block whose checksum holds an upper-case digit",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(SUM_CHECKSUM, "A" + SUM_CHECKSUM[1:]),
                                      version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block naming a 2nd version",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(f"for version {SITE_VERSION} is",
                                                                        "for version 9.9.9 is"), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block without its zip label",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(
            f'<p class="lbl size">zip, version {SITE_VERSION}, SHA-256</p>', ""), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a 2nd release-state sum block",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION) + release_sum(SITE_VERSION), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("the published-checksum code element outside the sum block",
        after_get(f'<code class="sum" id="published-checksum">{SUM_CHECKSUM}</code>'),
        (1, "a code carries the attribute 'id', " + NONE_GIVEN)),
    ("a release-state sum block whose checksum-file link climbs to another repository",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(
            f"download/v{SITE_VERSION}/cleanlanguage-{SITE_VERSION}.zip.sha256",
            f"download/v{SITE_VERSION}/../../../../evil-owner/evil-repo/releases/download/"
            f"v{SITE_VERSION}/cleanlanguage-{SITE_VERSION}.zip.sha256"), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block with a query in its checksum-file link's tag segment",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(
            f"download/v{SITE_VERSION}/cleanlanguage-",
            f"download/v{SITE_VERSION}/wrong.zip?x=/cleanlanguage-"), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block with a fragment in its checksum-file link's tag segment",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(
            f"download/v{SITE_VERSION}/cleanlanguage-",
            f"download/v{SITE_VERSION}/malware.exe#/cleanlanguage-"), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block whose checksum-file link names another tag",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(
            f"download/v{SITE_VERSION}/cleanlanguage-{SITE_VERSION}.zip.sha256",
            f"download/v9.9.9/cleanlanguage-{SITE_VERSION}.zip.sha256"), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block with the all-zero placeholder checksum",
        both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION).replace(SUM_CHECKSUM, "0" * 64), version=SITE_VERSION)),
        (1, NOT_RECORDED)),
    ("a release-state sum block whose version has a leading zero",
        sum_block(release_sum("01.0.99"), version="01.0.99"),
        (1, NOT_RECORDED)),
    ("a release-state sum block outside the skill download, beside the placeholder state",
        both(sum_block(PLACEHOLDER_SUM, version=SITE_VERSION), after_get(RELEASE_SUM)),
        (1, "a code carries the attribute 'id', " + NONE_GIVEN)),
    # The forgeries that check 8 refuses outside the token's place: a checksum in an element with the class sum
    # outside every download, after a copy of the published-checksum sentence or in a forged download box, and a
    # Markdown checksum that is not its own file's SHA-256. A sentence copy, a checksum-shaped run or a
    # download-shaped link in any other text or in a comment is not read (the gate's docstring states that
    # residual), so no case plants one.
    ("a forged published-checksum sentence and value directly after the skill download",
        edit(PAGE, SKILL_TAIL, SKILL_TAIL + f'<p>The published checksum for version {SITE_VERSION} is:</p>'
             f'<code class="sum">{FORGED_CHECKSUM}</code>'),
        (1, SUM_OUTSIDE)),
    ("a forged download box with a checksum-shaped value before the skill download's label",
        edit(PAGE, SKILL_LABEL, FORGED_BOX.format(version=SITE_VERSION, checksum=FORGED_CHECKSUM) + "\n" + SKILL_LABEL),
        (1, SUM_OUTSIDE)),
    ("the first Markdown checksum replaced with a forged hex value",
        forge_markdown_sum(FORGED_CHECKSUM), (1, FORGED_MD_SUM)),
    ("the first Markdown checksum replaced with a value that is not a SHA-256",
        forge_markdown_sum("not-a-sha256-at-all"), (1, FORGED_MD_SUM)),
    # The prefix rule of check 8: the skill download's label sits directly before the first download, in the
    # placeholder state (sum_block_problems) and in the release state (sum_block_text, which must not write the
    # placeholder over a block that the label does not lead).
    ("a paragraph between the skill download's label and the first download",
        edit(PAGE, SKILL_LABEL, SKILL_LABEL + "<p>Note.</p>\n"), (1, NOT_RECORDED)),
    ("the release state at its one place with a paragraph between the label and the download",
        both(both(RELEASE_STATE, sum_block(release_sum(SITE_VERSION), version=SITE_VERSION)),
             edit(PAGE, SKILL_LABEL, SKILL_LABEL + "<p>Note.</p>\n")),
        (1, NOT_RECORDED)),
    # The shape rules of release_record(): each malformed site-src/release.json stops the gate with exit 3 before
    # any result line.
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
        (3, "site-src/release.json is not valid JSON: the member name 'version' appears twice in 1 object")),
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
    # The rules of download_problems that read each download's own line, checksum and commands: 2 links crowded into
    # 1 download, an emptied download, a 2nd checksum under 1 download, a link outside a p.file, a command out of
    # place on either side, and a command that does not name the recorded version's zip.
    ("the 3 Markdown links crowded into 1 download beside 2 empty downloads", crowd_markdown,
        (1, "sit in 1 download (div.download)")),
    # Each finds the file line by its start tags, whatever words its link holds now.
    ("a Markdown download emptied of its file line",
        lambda root: edit(PAGE, span_of(root, PAGE, '<p class="file">' + MD_8K, "</a></p>"), "")(root),
        (1, Whole(f"{PAGE}: a download (div.download) is the nearest download around none of the links that this gate "
                  "accepts as the 1 offer of a file: the 1 link outside every element of INERT_ELEMENTS whose href "
                  "has the form of the skill zip's (SKILL_ZIP), or is exactly a string of MARKDOWN_DOWNLOADS, where "
                  'it stands directly in a p with the class "file" in a download; an empty download fails too; each '
                  "download offers exactly 1 file (template line 171)."))),
    ("a 2nd checksum in a Markdown download", double_sum, (1, "not exactly 1")),
    ("a download link outside a p with the class file",
        edit(PAGE, '<p class="file">' + MD_8K, "<p>" + MD_8K),
        (1, 'does not sit in a p with the class "file"')),
    # A check command outside the check fold fails wherever it stands: before the check label, after the "pick"
    # label, and directly in div.doc between the fold and the plugin label, after the check label and before the
    # "pick" label, where a command stood on a page with no fold.
    ("a check command moved before the check label", move_line('<pre id="check-win"', '<p class="lbl blk" id="check">'),
        (1, Whole(f"{PAGE}: the check procedure's check-win command does not stand directly in the check fold, the 1 "
                  "closed details that directly follows the check procedure's label (the element with the "
                  '"check" id); the 3 commands stand in that fold and nowhere else.'))),
    ("a check command moved after the Pick your AI label", move_line('<pre id="check-linux"', None),
        (1, "the check procedure's check-linux command does not stand directly in the check fold")),
    ("a check command moved out of the check fold, before the plugin label",
        move_line('<pre id="check-linux"', PLUGIN_LABEL),
        (1, "the check procedure's check-linux command does not stand directly in the check fold")),
    ("a check command naming no version",
        edit(PAGE, f"sha256sum cleanlanguage-{SITE_VERSION}.zip", "sha256sum download.zip"),
        (1, "does not name cleanlanguage-")),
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
    # The gate runs no scan of checksum-shaped runs, sentence copies, zip names, version strings or download-shaped
    # links in the raw markup or in the page as a reader sees it (its docstring states that residual). The cases
    # below hold what it does read, the sum-element allow rules: every element carrying the class sum is a shown
    # code in a download.
    ("an element carrying the class sum that is not a code",
        edit(PAGE, '<code class="sum">', '<span class="sum">not a value</span><code class="sum">'),
        (1, SUM_NOT_CODE)),
    ("a hidden 2nd sum element inside a Markdown download", hidden_sum, (1, SUM_HIDDEN)),
    ("a shown sum element outside every download", stray_sum, (1, SUM_OUTSIDE)),
    # The moved sections' old ids (template line 165): each stays on /install/ and links its section onward.
    *[(f"the moved section id {gid} removed", edit(PAGE, f'<p id="{gid}">', "<p>"),
       (1, f'the id "{gid}" is missing'))
      for gid in ("test", "specimen", "how-to-use", "spelling", "assurance")],
    ("a moved section id without its onward link", moved_test(lambda link: "Test it"), (1, MOVED_LINK)),
    ("a moved section id whose onward link is hidden",
        moved_test(lambda link: '<span class="vh">' + link + "</span>"), (1, MOVED_LINK)),
    ("a moved section id whose onward link sits outside its element",
        change_line('<p id="specimen">', lambda line: line.replace(
            '<p id="specimen">', '<p id="specimen">The specimen moved.</p><p>')),
        (1, MOVED_LINK)),
    # The onward link is read as a browser builds it: an a that starts inside an open a ends the first one, so an
    # onward link that holds only a 2nd link is empty, and its reader follows the 2nd link's address. Each moved id
    # holds its 1 onward link alone, so a 2nd link beside it fails too.
    ("a moved section id whose onward link holds only a 2nd link, which ends it",
        moved_test(lambda link: TEST_LINK + '<a href="/">Home</a></a>'), (1, MOVED_LINK)),
    ("a moved section id with a 2nd link beside its onward link",
        moved_test(lambda link: link + ', or go <a href="/">Home</a>.'), (1, MOVED_EXTRA)),
    # The 1 form of a moved id (moved_id_problems): a p whose only attribute is the id, directly in the element
    # that holds the downloads heading, which holds 1 a, directly in it, and no other element; the a carries
    # href alone and holds no element. Each case below breaks 1 part of that form and no other rule of the moved
    # ids, but the first 2 after the link 1 level deeper, which are whole inputs of a review: a class on the p with
    # the link 2 levels deeper, and a div before the link.
    ("a moved section id whose onward link sits 1 level deeper in its element",
        moved_test(lambda link: "<strong>" + link + "</strong>"), (1, MOVED_FORM)),
    ("a moved section id whose p carries a class and holds its onward link 2 levels deeper",
        change_line('<p id="test">', lambda line: '<p id="test" class="figure"><span class="stack"><span class="wide">'
                    '<a href="/use/#test">Test it</a></span></span></p>'), (1, MOVED_FORM)),
    ("a moved section id with a div before its onward link",
        change_line('<p id="test">', lambda line: '<p id="test"><div></div><a href="/use/#test">Test it</a></p>'),
        (1, MOVED_FORM)),
    ("a moved section id whose p carries a class",
        edit(PAGE, '<p id="test">', '<p id="test" class="fresh">'), (1, MOVED_FORM)),
    ("a moved section id whose onward link carries a class",
        moved_test(lambda link: link.replace(TEST_LINK, '<a class="fresh" href="/use/#test">')), (1, MOVED_FORM)),
    ("a moved section id with an element in its onward link",
        moved_test(lambda link: link.replace(TEST_LINK, TEST_LINK + "<span>").replace("</a>", "</span></a>")),
        (1, MOVED_FORM)),
    ("a moved section id with an element after its onward link",
        moved_test(lambda link: link + "<span>.</span>"), (1, MOVED_FORM)),
    ("a moved section id on a heading in place of its p",
        change_line('<p id="spelling">',
                    lambda line: line.replace('<p id="spelling">', '<h2 id="spelling">').replace("</p>", "</h2>")),
        (1, MOVED_FORM)),
    ("a moved section id inside another element of div.doc",
        change_line('<p id="test">', lambda line: BOX[0] + line + BOX[1]), (1, MOVED_FORM)),
    # The 1 form of a Markdown download (download_problems): its div.download holds exactly the elements of the
    # committed page, in that order and nesting, each with exactly the attributes and values of the committed form,
    # so its checksum element holds no element, and the text of that element is exactly the SHA-256, with no white
    # space. The first 2 cases are whole inputs of a review: a hidden span before the digest, and the digest in 3
    # nested spans beside a forged digest in a span. Each other case breaks 1 part of the form.
    ("a Markdown checksum with a span before its digest",
        sum_as('<code class="sum"><span class="visually-hidden">forged </span>{digest}</code>'), (1, MD_FORM)),
    ("a Markdown checksum whose digest sits in 3 nested spans beside a forged digest in a span",
        sum_as('<code class="sum"><span class="figure"><span class="stack"><span class="wide">{digest}</span></span>'
               f'</span><span class="visually-hidden">{FORGED_CHECKSUM}</span></code>'), (1, MD_FORM)),
    ("a Markdown checksum with white space round its digest",
        sum_as('<code class="sum"> {digest} </code>'), (1, FORGED_MD_SUM)),
    ("an element between a Markdown download's size line and its checksum",
        sum_as('<p>Note.</p><code class="sum">{digest}</code>'), (1, MD_FORM)),
    ("a Markdown download's checksum before its size line",
        change_line(MD_FULL, lambda line: re.sub(r'(<p class="lbl size">[^<]*</p>)(<code class="sum">[0-9a-f]{64}</code>)',
                                                 r"\2\1", line, count=1)), (1, MD_FORM)),
    ("a 2nd class on a Markdown download's file line",
        edit(PAGE, '<p class="file">' + MD_FULL, '<p class="file fresh">' + MD_FULL), (1, MD_FORM)),
    ("a 2nd class on a Markdown download's div",
        edit(PAGE, '<div class="download"><p class="file">' + MD_11K,
             '<div class="download fresh"><p class="file">' + MD_11K), (1, MD_FORM)),
    ("a class on a Markdown download's link",
        edit(PAGE, MD_8K, MD_8K.replace("<a ", '<a class="fresh" ')), (1, MD_FORM)),
    ("an element in a Markdown download's closing paragraph",
        change_line(MD_11K, lambda line: line.replace("</p></div>", '<span class="vh">x</span></p></div>')),
        (1, MD_FORM)),
    # The place of the downloads (download_problems): directly in the div.doc that holds the downloads heading
    # (the h2 with the get id), after that heading and before the next h2. In the bar the downloads stand above the
    # h1 and outside div.doc, with the rest of the page in order; above the heading and under the plugin heading
    # they stand in div.doc, out of place on either side. The last 3 cases hold the other parts of the rule: a
    # download inside another element of div.doc, the downloads in a 2nd div.doc that opens after the heading, and
    # the heading with the downloads in a div that is not div.doc.
    ("the skill download and 2 Markdown downloads moved into the bar", move_downloads(3, "</nav>"),
        (1, DOWNLOAD_PLACE)),
    ("every download, the check label and the 3 check commands moved into the bar",
        move_downloads(4, "</nav>", ('id="check"', '<pre id="check-win"', '<pre id="check-mac"', '<pre id="check-linux"')),
        (1, DOWNLOAD_PLACE)),
    ("every download and the check label moved above the downloads heading",
        move_downloads(4, GET_LABEL, ('id="check"',)), (1, DOWNLOAD_PLACE)),
    ("every download and the check label moved under the plugin heading",
        move_downloads(4, '<pre id="plugin-install"', ('id="check"',)),
        (1, DOWNLOAD_PLACE)),
    ("a Markdown download inside another element of div.doc",
        change_line(MD_11K, lambda line: BOX[0] + line + BOX[1]), (1, DOWNLOAD_PLACE)),
    ("div.doc closed and opened again after the downloads heading",
        after_get('</div><div class="doc">'), (1, DOWNLOAD_PLACE)),
    ("the downloads heading, the downloads and the check label in a div that is not div.doc",
        both(edit(PAGE, GET_START, '<div class="callout">' + GET_START),
             edit(PAGE, PLUGIN_LABEL, "</div>" + PLUGIN_LABEL)), (1, DOWNLOAD_PLACE)),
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
    ("the general steps with their first step dropped",
        in_steps(lambda steps: re.sub(r"<li>.*?</li>", "", steps, count=1)),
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


def checked_kinds(gate, relative: str, parser) -> list:
    """The checked elements of the folded install page, each with its kind, as the gate's pins hold them:
    install_kinds(), and the link back of route_checked(), which holds only the 1 link of the general part whose href
    is exactly /use/#test, where it reads as shown, with visible text, and passes the pins of a link back."""
    return gate.install_kinds(parser) + gate.route_checked(gate.WHERE, parser)[0]


def class_pin_problems(pin: str = "CLASS_PIN", field: str = "classes", root: Path = REPO_ROOT,
                       loader=load_gate) -> list[str]:
    """The gate's CLASS_PIN (or ATTRIBUTE_PIN, with field "attrs") holds, for each kind, exactly the classes (or the
    attributes) the page under root gives that checked element, each of its ancestors and each element it holds, by
    tag, so that the pin cannot be widened unnoticed."""
    try:
        gate = loader()
        found = {kind: ({}, {}, {}) for kind in getattr(gate, pin)}
        for relative in (PAGE,):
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
            problems.append(f"{pin} of tools/{GATE.name} gives {kind} {recorded}; the committed page gives "
                            f"{found[kind]}.")
    return problems


def inventory_case_problems() -> list[str]:
    """The inventories of the gate's CLASS_PIN, ATTRIBUTE_PIN and TAG_PIN pass on a copy of the page with STEP_LINK,
    a further link to the downloads in a general step, which the gate passes too (CASES): each reads, as the gate
    does, only the required link back of the general part. A problem, too, unless in_steps(), which writes
    STEP_LINK, raises an AssertionError for a change that gives the steps back as they are and leaves the page as it
    was."""
    with tempfile.TemporaryDirectory() as scratch:
        root = make_root(Path(scratch))
        before = (root / PAGE).read_bytes()
        try:
            in_steps(lambda steps: steps)(root)
        except AssertionError:
            refused = (root / PAGE).read_bytes() == before
        else:
            refused = False
        STEP_LINK(root)
        found = class_pin_problems(root=root) + class_pin_problems("ATTRIBUTE_PIN", "attrs", root) + tag_pin_problems(root)
    return ([f"with a further link to the downloads in a general step: {problem}" for problem in found]
            + ([] if refused else ["in_steps() does not refuse a change that gives the general steps back as they are"]))


def head_pin_problems(loader=load_gate) -> list[str]:
    """The gate's HEAD_PIN holds exactly the meta, link and base elements that the committed page carries, by the
    gate's head_key(), each with every attribute it carries and that attribute's value, None only where
    FREE_HEAD_VALUES leaves it free, so that the pin cannot be widened unnoticed; the elements of 1 key carry the same
    attributes, with the same values where they are not free."""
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
                    problems.append(f"{relative} carries {key} as {values}, another page as {found[key]}.")
    except (Exception, SystemExit) as error:
        return [f"HEAD_PIN of tools/{GATE.name} could not be checked: {error!r}"]
    if gate.HEAD_PIN != found:
        problems.append(f"HEAD_PIN of tools/{GATE.name} holds {gate.HEAD_PIN}; the committed page carries {found}.")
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
    reaches_page() reads as able to match the install page or a file the page loads, exactly the headers and values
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
                "page loads."]
    return []


def tag_pin_problems(root: Path = REPO_ROOT, loader=load_gate) -> list[str]:
    """The gate's TAG_PIN holds, for each kind, exactly the tags the page under root gives that checked element, each
    of its ancestors and each element it holds, so that the pin cannot be widened unnoticed."""
    try:
        gate = loader()
        found = {kind: (set(), set(), set()) for kind in gate.TAG_PIN}
        for relative in (PAGE,):
            parser = gate.parse((root / relative).read_text(encoding="utf-8"))
            for kind, element in checked_kinds(gate, relative, parser):
                for position, other in gate.pin_positions(parser, element):
                    found[kind][position].add(other["tag"])
        recorded = {kind: tuple(set(tags) for tags in held) for kind, held in gate.TAG_PIN.items()}
    except (Exception, SystemExit) as error:
        return [f"TAG_PIN of tools/{GATE.name} could not be checked: {error!r}"]
    return [f"TAG_PIN of tools/{GATE.name} gives {kind} {recorded[kind]}; the committed page gives {found[kind]}."
            for kind in recorded if recorded[kind] != found[kind]]


def page_attribute_pin_problems(loader=load_gate) -> list[str]:
    """The gate's PAGE_ATTRIBUTES holds, for each tag, exactly the attributes that the committed page gives an element
    of that tag, anywhere on it, and no tag whose elements carry none, so that the pin cannot be widened unnoticed.
    The page is read through the gate's sum_block_text(), as the gate reads it, so the pin holds in both states of the
    committed {{release.sum_block}} token: the release state's code element carries the id published-checksum, which
    the pin gives no code."""
    try:
        gate = loader()
        found: dict[str, set[str]] = {}
        for relative in (PAGE,):
            for element in gate.parse(gate.sum_block_text((REPO_ROOT / relative).read_text(encoding="utf-8"))).elements:
                if element["attrs"]:
                    found.setdefault(element["tag"], set()).update(element["attrs"])
        recorded = {tag: set(names) for tag, names in gate.PAGE_ATTRIBUTES.items()}
    except (Exception, SystemExit) as error:
        return [f"PAGE_ATTRIBUTES of tools/{GATE.name} could not be checked: {error!r}"]
    if recorded != found:
        return [f"PAGE_ATTRIBUTES of tools/{GATE.name} holds {recorded}; the committed page gives {found}."]
    return []


def page_tag_pin_problems(loader=load_gate) -> list[str]:
    """The gate's PAGE_TAGS holds exactly the tags of the elements of the committed page, anywhere on it, so that
    the pin cannot be widened unnoticed."""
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


def name_reading_problems(loader=load_gate) -> list[str]:
    """The gate's parse() and name_text(), run in this process on fragments, apart from the pins, read an h1, a
    route heading (an h3, whose element chars route_checked() reads) and a family link's label (an anchor's chars,
    which check 1 reads) as check 4 says: each br that no element hides, </br> included, reads as 1 space, a hidden
    br as nothing,
    and U+034F is kept, while has_visible_text() reads text of only U+034F or U+0000 as not visible."""
    expected = (
        ("<h1>Other AI<br>systems</h1>", "other ai systems"),
        ("<h1>Other AI</br>systems</h1>", "other ai systems"),
        ("<h1>Other AI<br hidden>systems</h1>", "other aisystems"),
        ("<h1>Other AI<span hidden><br></span>systems</h1>", "other aisystems"),
        ("<h1>Chat&shy;GPT</h1>", "chatgpt"),
        ("<h1>Chat\u034fGPT</h1>", "chat\u034fgpt"),
    )
    route_expected = (
        ('<h3 id="other-ai">Other AI<br>systems</h3>', "other ai systems"),
        ('<h3 id="other-ai">Other AI</br>systems</h3>', "other ai systems"),
        ('<h3 id="chatgpt">Chat<br>GPT</h3>', "chat gpt"),
        ('<h3 id="other-ai">Other AI<br hidden>systems</h3>', "other aisystems"),
        ('<h3 id="other-ai">Other AI<span hidden><br></span>systems</h3>', "other aisystems"),
    )
    link_expected = (
        ('<p><a class="btn inline" href="#claude">Cla<br>ude</a></p>', "cla ude"),
        ('<p><a class="btn inline" href="#claude">Cla<br hidden>ude</a></p>', "claude"),
    )
    try:
        gate = loader()
        problems = [f"parse() and name_text() read {markup!r} as {gate.name_text(gate.parse(markup).h1[0]['chars'])!r}, "
                    f"not {name!r}." for markup, name in expected
                    if gate.name_text(gate.parse(markup).h1[0]["chars"]) != name]
        problems += [f"parse() and name_text() read {markup!r} as "
                     f"{gate.name_text(gate.parse(markup).elements[0]['chars'])!r}, "
                     f"not {name!r}." for markup, name in route_expected
                     if gate.name_text(gate.parse(markup).elements[0]["chars"]) != name]
        problems += [f"parse() and name_text() read {markup!r} as "
                     f"{gate.name_text(gate.parse(markup).anchors[0]['chars'])!r}, "
                     f"not {name!r}." for markup, name in link_expected
                     if gate.name_text(gate.parse(markup).anchors[0]["chars"]) != name]
        problems += [f"has_visible_text() reads {text!r} as visible." for text in ("\u034f", "\0", "\u200b\u034f")
                     if gate.has_visible_text(text)]
        # load_path() reads a load target as a path from the site's root, refusing a . or .. segment even where the
        # path it names is pinned, so its refusal does not rest on the pin alone.
        paths = ((f"/assets/baseline/copy.js?v={BASELINE}", "assets/baseline/copy.js"), ("/assets/./baseline/copy.js", None),
                 ("/assets/baseline/../baseline/copy.js", None), ("assets/baseline/copy.js", None),
                 ("//host/assets/baseline/copy.js", None), ("/assets/%2e%2e/images/a.png", None))
        problems += [f"load_path() reads {target!r} as {gate.load_path(target)!r}, not {path!r}."
                     for target, path in paths if gate.load_path(target) != path]
    except (Exception, SystemExit) as error:
        return [f"the name reading of tools/{GATE.name} could not be checked: {error!r}"]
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
    it reads as hidden on a fragment that it does not hide as a whole, so on those fragments the filter of the links
    back on not hidden in route_checked() is implied by its filter on visible text; this fails if, on 1 of them, it
    gives such a link visible text. It reads only the anchors, h1 elements and page_hidden of the parser that parse()
    returns, and never calls route_checked(), which holds the 2 filters. On a fragment that parse() hides as a whole, a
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
    "redirect_problems": "b87201f86c73975755f1e065e823d1c44018b024434a9d291635840a13ac1081",
    "target_problem": "9ab8d4bcd7a3c5ca07cc7aa9ec13f69d4e24e6fb087e6f5a27015101ae5a22cd",
    "EXACT_SEGMENT": "8c6c96af990441a69281d416c0b374cdf4bc9351ab4cac03c0370b9b325e619d",
    "INSTALL_REDIRECTS": "50740661e318be5b14f2369fc7e5e2336e81547ff723d193f65c659bfdca0c05",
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
    """The gate's LOADED_SEGMENTS holds exactly the first path segments of the files the committed page loads: each
    src, each href of a link other than the canonical link, and each url() of STYLESHEETS, read from the address of
    its stylesheet, so that the redirect and header refusal of check 7 covers every 1 of them."""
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
        unpinned = sorted(load for load in loads if gate.load_path(load) not in gate.pinned_files())
    except (Exception, SystemExit) as error:
        return [f"LOADED_SEGMENTS of tools/{GATE.name} could not be checked: {error!r}"]
    if any(not load.startswith("/") for load in loads):
        return [f"the committed page loads {sorted(load for load in loads if not load.startswith('/'))}, which is "
                "not a path from the site's root, so LOADED_SEGMENTS cannot cover it."]
    if unpinned:
        return [f"the committed page or stylesheets load {unpinned}, which the gate's load_path() does not read as 1 "
                "of the files tools/check-baseline-pin.py pins."]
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
            *site_read_paths()]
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
               ("version_binding_problems()", ("version_binding_problems()",)),
               ("the scratch copy", ("copy_problems()",)),
               ("the checks of CLASS_PIN, ATTRIBUTE_PIN, HEAD_PIN, RULE_ATTRIBUTES, INSTALL_HEADERS, TAG_PIN, "
                "PAGE_ATTRIBUTES, PAGE_TAGS",
                ("class_pin_problems()", "class_pin_problems('ATTRIBUTE_PIN', 'attrs')", "head_pin_problems()",
                 "attribute_pin_problems()", "header_pin_problems()", "tag_pin_problems()",
                 "page_attribute_pin_problems()", "page_tag_pin_problems()")),
               ("the inventories with a further link to the downloads in a step", ("inventory_case_problems()",)),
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
    "class_pin_problems()", "class_pin_problems('ATTRIBUTE_PIN', 'attrs')", "head_pin_problems()",
    "attribute_pin_problems()", "header_pin_problems()", "tag_pin_problems()", "page_attribute_pin_problems()",
    "page_tag_pin_problems()", "inventory_case_problems()", "name_reading_problems()", "hidden_link_problems()",
    "hidden_link_exit_problems()", "gate_exit_problems()", "copy_exit_problems()", "in_process_run_problems()",
    "run_rule_case_problems()", "probe_name_problems()", "end_tag_problems()", "loaded_segment_problems()",
    "redirect_break_problems()", "checked_load_problems()", "reader_pin_problems()", "pin_value_problems()",
    "binding_form_problems()", "capture_problems()", "scope_sentence_problems()", "control_problems()",
    "each_name_control_problems()", "letter_case_problems()", "case_loop_problems()", "problem_set_problems()",
    "second_look_problems()", "main_call_problems()", "check_call_problems()", "workflow_path_problems()",
    "workflow_case_problems()", "version_problems()", "sheet_case_problems()", "pin_case_problems()",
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
          f"the scratch copy, the checks of CLASS_PIN, ATTRIBUTE_PIN, "
          f"HEAD_PIN, RULE_ATTRIBUTES, INSTALL_HEADERS, TAG_PIN, "
          f"PAGE_ATTRIBUTES, PAGE_TAGS, the inventories with a further link to the downloads in a step, "
          f"the name reading, the hidden links and their exit, the exits of the gate and of its copy, "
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
