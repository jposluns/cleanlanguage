# SPDX-License-Identifier: Apache-2.0
#
# Automatic updates of the plugins from jposluns/plugins: may the question be asked, and saving the answer.
# The same program as auto_update.py, for Windows PowerShell 5.1 and PowerShell 7 on Windows.
#
#     & 'FOLDER\auto_update.ps1' check    prints ASK or SILENT, changes nothing (also without a word after the name)
#     & 'FOLDER\auto_update.ps1' yes      saves "autoUpdate": true
#     & 'FOLDER\auto_update.ps1' no       saves "autoUpdate": false
#
# yes and no make the same checks again. They print one line that starts with SAVED, NOT SAVED or CANNOT TELL.
# Nothing from a settings file is ever printed. No network. In doubt the answer is SILENT.
# The line is written to standard output at once. If that fails, the exit code is 1. In Constrained Language mode, and
# in a host that is not the console, the line goes out through the pipeline.
# This program never prints MENU: it needs no tool besides PowerShell, so none can be missing.
#
# The settings folder comes from the place of this file: CONFIG\plugins\cache\jposluns\... No other folder is used.
# The one change: the key autoUpdate in extraKnownMarketplaces.jposluns of CONFIG\settings.json. All other bytes stay.
#
# Stricter than auto_update.py (SILENT, or NOT SAVED), in the words of SPEC.md:
# - very deep nesting: more than 500 objects and lists in each other
# - a number of more than 4,300 digits: a whole number, as in Python 3.14
# - a path of more than 259 characters on Windows, which can say that it is not there although it is
# - a system whose managed places are not known: here, any but Windows
# - a file that another program has open for writing
# - a relative path in CLAUDE_CONFIG_DIR or CLAUDE_PROJECT_DIR
# - a folder that is reached by another path: CONFIG in CLAUDE_CONFIG_DIR, or the home folder. Only paths are compared.
# - special rights or attributes: settings.json is encrypted, offline or sparse, or has an attribute not known here
# These belong to the checks themselves, and the model does not make them on Windows: settings.json belongs to the user
# or, for an administrator, to the group of administrators; settings.json and its folder are no reparse point of any
# kind (a junction or a cloud file too). Two doubts are of PowerShell only: Constrained Language mode, and a session
# whose current place is no folder, for example Env:.
#
# Limits:
# - On Windows it has run only in automatic tests with made-up settings, in Windows PowerShell 5.1 and PowerShell 7.
# - A change that another program makes between the last reading and the swap, or later through a file that it had
#   already opened, is lost. That moment is longer than in auto_update.py.
# - That settings.json is still the same file is seen by its times, attributes, rights and bytes, not by its number.
# - A second name of settings.json (hard link) is seen only through LinkType of Get-Item. If that says nothing because
#   of an error, the second name is not noticed; it then keeps the old settings.
# - Whether a new file can be made in the settings folder is not known before it is tried: ASK, and then NOT SAVED.
# - The swap is ReplaceFile of Windows, which first gives the old file another name, .settings-*.old. If it stops
#   halfway, settings.json is gone for a moment, and the program gives the old file its name back. If that fails too, or
#   if the process is ended just then, the settings are in that file; the line names it if it still can. A new file that
#   could not be taken away either is then not named, so that nobody deletes the wrong one.
# - Windows keeps the access list, the named streams, the encryption and the compression of the old file. The program
#   compares the access list and the attributes afterwards. The owner can change from the group of administrators to
#   the user. Audit rules and labels are not looked at.
# - If the process is ended halfway, a copy of the settings, .settings-*.tmp or .old, can stay in the settings
#   folder. Ctrl+C is not ignored: the new file is then taken away, but no line is printed.
# - After a power cut just behind the swap, the old file can be back although SAVED was printed.
# - If the line cannot be printed, the answer can be saved all the same. .NET does not report a reader that is gone:
#   then the exit code is 0. On the way through the pipeline, PowerShell itself can write to standard error.
# - The project is looked for in the current folder, in all above it (there without the settings.json of the home
#   folder) and in CLAUDE_PROJECT_DIR. Run elsewhere without that variable, its settings are not seen.
# - The managed folder is looked for on drive C only.
#
# Only ASCII signs, and no text over more than one line: so every code page and both kinds of line ends will do.

& {
    param($words)
    Set-StrictMode -Version 2.0
    $ErrorActionPreference = 'Stop'

    # ---- the lines

    $noSwitch = ' If no such switch is shown there, automatic updates may be switched off or managed on this computer.'
    $savedLines = @{
        'true'  = 'SAVED: the setting for automatic updates of all plugins from jposluns/plugins is now on.'
        'false' = 'SAVED: the setting for automatic updates of all plugins from jposluns/plugins is now off.'
    }
    $notSaved = 'NOT SAVED: this answer was not saved. To choose: type /plugin, open Marketplaces, then jposluns, ' +
        'and turn auto-update on or off.' + $noSwitch
    $cannotTell = 'CANNOT TELL: it is not certain that the answer is saved. To see it or to choose: type /plugin, ' +
        'open Marketplaces, then jposluns, and turn auto-update on or off.' + $noSwitch
    $copyLeft = ' A copy of the settings, {0}, was left in the settings folder. It can be deleted.'
    $former = ' Your former settings are in your Claude Code settings folder, in the file {0}.'  # the old file
    $withAnswer = ' Your settings, with this answer added, are in your Claude Code settings folder, ' +
        'in the file {0}.'  # the new one
    $rename = ' Rename it to settings.json.'
    $renameIf = ' Rename it to settings.json only if that file is damaged.'

    # ---- the word. Up to the look at the language mode, nothing of .NET is called.

    $word = ''
    if ($words.Length -eq 0) {
        $word = 'check'
    } elseif ($words.Length -eq 1 -and $words[0] -is [string]) {
        foreach ($one in 'check', 'yes', 'no') {
            # The length too: -ceq can pass over signs that are not seen.
            if ($words[0].Length -eq $one.Length -and $words[0] -ceq $one) { $word = $one }
        }
    }
    $line = 'SILENT'
    if ($word -ceq 'yes' -or $word -ceq 'no') { $line = $notSaved }
    if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') { return $line }

    # ---- reading JSON

    $doubt = 'doubt'  # what is thrown when a check does not hold; it is never printed
    $deepest = 500  # lists and objects in each other
    $longest = 4300  # digits of a whole number: newer versions of Python take no more
    $latin = [Text.Encoding]::GetEncoding(28591)  # each byte becomes one sign with the same number
    $utf8 = [Text.Encoding]::UTF8
    # The names that this program looks at. The reader checks everything, and notes only these.
    $noted = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach ($one in 'extraKnownMarketplaces', 'jposluns', 'source', 'repo', 'url', 'autoUpdate', 'env',
        'DISABLE_UPDATES', 'DISABLE_AUTOUPDATER', 'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC') {
        $null = $noted.Add($one)
    }
    # The bytes that are not simply passed over in a text: control signs, the quote, the backslash, all above 127.
    $stops = [char[]](@(0..31) + 34 + 92 + @(128..255))

    # The text between two quotes, with what is written with a backslash put right. The reader has checked it.
    function Get-Text([byte[]]$raw, [int]$from, [int]$length) {
        $written = $utf8.GetString($raw, $from, $length)
        $text = [Text.StringBuilder]::new()
        [int]$i = 0
        while ($true) {
            [int]$at = $written.IndexOf([char]92, $i)
            if ($at -lt 0) { break }
            $null = $text.Append($written, $i, $at - $i)
            [int]$sign = $written[$at + 1]
            $i = $at + 2
            if ($sign -eq 117) {  # u
                $sign = [Convert]::ToInt32($written.Substring($i, 4), 16)
                $i += 4
            } elseif ($sign -eq 98) { $sign = 8  # b
            } elseif ($sign -eq 102) { $sign = 12  # f
            } elseif ($sign -eq 110) { $sign = 10  # n
            } elseif ($sign -eq 114) { $sign = 13  # r
            } elseif ($sign -eq 116) { $sign = 9 }  # t
            $null = $text.Append([char]$sign)
        }
        $null = $text.Append($written, $i, $written.Length - $i)
        return $text.ToString()
    }

    # Follows the grammar of JSON from the first byte to the last, and throws at the first thing that is not allowed.
    # Gives a note about the whole value. A note says what a value is, where its key starts (at), where it starts
    # (begin) and ends (end: just behind it), its text, how many keys it has, and the notes of the known keys in it.
    # past: how many signs, texts, numbers and words have been read when it has ended. The note about the whole also
    # holds how many there are (count), and where each of them starts (starts).
    function Read-Json([byte[]]$raw) {
        [int]$size = $raw.Length
        [string]$signs = $latin.GetString($raw)  # sign number i is byte number i
        $closers = [int[]]::new($deepest + 1)  # for each open list or object, the byte that closes it
        $keys = [object[]]::new($deepest + 1)  # for each open object, the keys so far
        $notes = [object[]]::new($deepest + 1)  # for each open object, its note, if it has one
        $starts = [int[]]::new($size + 1)
        [int]$count = 0
        $top = @{ kind = ''; at = 0; begin = 0; end = 0; past = 0; text = ''; many = 0; known = @{} }
        $note = $top  # the note of the value that comes next, if it has one
        [int]$depth = 0
        [int]$i = 0
        [int]$b = 0
        [int]$begin = 0
        # What may come next: 1 a value, 2 a value or the end of the list, 3 a key, 4 a key or the end of the object,
        # 5 what stands behind a value, 6 a colon.
        [int]$next = 1
        while ($true) {
            while ($i -lt $size) {
                $b = $raw[$i]
                if ($b -gt 32 -or ($b -ne 32 -and $b -ne 10 -and $b -ne 13 -and $b -ne 9)) { break }
                $i++
            }
            if ($i -ge $size) { break }
            $starts[$count] = $i
            $count++

            if ($next -eq 6) {
                if ($b -ne 58) { throw $doubt }
                $i++
                $next = 1
                continue
            }
            if ($next -eq 5 -and $b -eq 44 -and $depth -gt 0) {  # a comma
                $i++
                if ($closers[$depth] -eq 125) { $next = 3 } else { $next = 1 }
                continue
            }
            if ($next -eq 5 -or ($next -eq 4 -and $b -eq 125) -or ($next -eq 2 -and $b -eq 93)) {  # an end
                if ($depth -eq 0 -or $b -ne $closers[$depth]) { throw $doubt }
                $i++
                if ($null -ne $notes[$depth]) {
                    $notes[$depth].end = $i
                    $notes[$depth].past = $count
                    if ($null -ne $keys[$depth]) { $notes[$depth].many = $keys[$depth].Count }
                }
                $keys[$depth] = $null
                $notes[$depth] = $null
                $depth--
                $next = 5
                continue
            }

            $begin = $i
            $kind = ''
            $text = ''
            if ($b -eq 34) {  # a text
                $plain = $true
                $i++
                while ($true) {
                    $i = $signs.IndexOfAny($stops, $i)
                    if ($i -lt 0) { throw $doubt }  # the text does not end
                    $b = $raw[$i]
                    if ($b -eq 34) { break }
                    if ($b -lt 32) { throw $doubt }
                    if ($b -eq 92) {
                        $plain = $false
                        if ($i + 2 -ge $size) { throw $doubt }
                        $b = $raw[$i + 1]
                        if ($b -eq 117) {
                            if ($i + 6 -ge $size) { throw $doubt }
                            for ([int]$k = $i + 2; $k -lt $i + 6; $k++) {
                                $b = $raw[$k]
                                if (-not (($b -ge 48 -and $b -le 57) -or ($b -ge 65 -and $b -le 70) -or
                                        ($b -ge 97 -and $b -le 102))) { throw $doubt }
                            }
                            $i += 6
                        } elseif ($b -eq 34 -or $b -eq 92 -or $b -eq 47 -or $b -eq 98 -or $b -eq 102 -or
                            $b -eq 110 -or $b -eq 114 -or $b -eq 116) {
                            $i += 2
                        } else { throw $doubt }
                        continue
                    }
                    # UTF-8: how many bytes follow, and between what the first of them must lie
                    [int]$more = 0
                    [int]$low = 128
                    [int]$high = 191
                    if ($b -ge 194 -and $b -le 223) { $more = 1
                    } elseif ($b -ge 224 -and $b -le 239) {
                        $more = 2
                        if ($b -eq 224) { $low = 160 }  # else a longer form than needed
                        if ($b -eq 237) { $high = 159 }  # else half of a surrogate pair
                    } elseif ($b -ge 240 -and $b -le 244) {
                        $more = 3
                        if ($b -eq 240) { $low = 144 }  # else a longer form than needed
                        if ($b -eq 244) { $high = 143 }  # else behind the last sign
                    } else { throw $doubt }
                    if ($i + $more -ge $size) { throw $doubt }
                    $b = $raw[$i + 1]
                    if ($b -lt $low -or $b -gt $high) { throw $doubt }
                    for ([int]$k = $i + 2; $k -le $i + $more; $k++) {
                        $b = $raw[$k]
                        if ($b -lt 128 -or $b -gt 191) { throw $doubt }
                    }
                    $i += $more + 1
                }
                $i++
                if ($next -ge 3 -or $null -ne $note) {
                    if ($plain) { $text = $utf8.GetString($raw, $begin + 1, $i - $begin - 2)
                    } else { $text = Get-Text $raw ($begin + 1) ($i - $begin - 2) }
                }
                if ($next -ge 3) {  # it is a key
                    if ($null -eq $keys[$depth]) {
                        $keys[$depth] = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
                    }
                    if (-not $keys[$depth].Add($text)) { throw $doubt }  # doubled
                    $note = $null
                    if ($null -ne $notes[$depth] -and $noted.Contains($text)) {
                        $note = @{ kind = ''; at = $begin; begin = 0; end = 0; past = 0; text = ''; many = 0 }
                        $note.known = @{}
                        $notes[$depth].known[$text] = $note
                    }
                    $next = 6
                    continue
                }
                $kind = 'text'
            } elseif ($next -ge 3) { throw $doubt  # no key
            } elseif ($b -eq 123 -or $b -eq 91) {  # an object or a list starts
                if ($depth -ge $deepest) { throw $doubt }
                $depth++
                $i++
                if ($b -eq 123) {
                    $closers[$depth] = 125
                    $kind = 'object'
                    $next = 4
                } else {
                    $closers[$depth] = 93
                    $kind = 'list'
                    $next = 2
                }
                if ($null -ne $note) {
                    $note.kind = $kind
                    $note.begin = $begin
                    if ($b -eq 123) { $notes[$depth] = $note }
                    $note = $null
                }
                continue
            } elseif ($b -eq 45 -or ($b -ge 48 -and $b -le 57)) {  # a number
                $kind = 'number'
                if ($b -eq 45) { $i++ }
                $from = $i
                if ($i -ge $size) { throw $doubt }
                $b = $raw[$i]
                if ($b -lt 48 -or $b -gt 57) { throw $doubt }
                $i++
                if ($b -ne 48) {
                    while ($i -lt $size -and $raw[$i] -ge 48 -and $raw[$i] -le 57) { $i++ }
                }
                if ($i - $from -gt $longest -and ($i -ge $size -or
                        ($raw[$i] -ne 46 -and $raw[$i] -ne 101 -and $raw[$i] -ne 69))) { throw $doubt }
                if ($i -lt $size -and $raw[$i] -eq 46) {  # a point, and at least one digit
                    $i++
                    $from = $i
                    while ($i -lt $size -and $raw[$i] -ge 48 -and $raw[$i] -le 57) { $i++ }
                    if ($i -eq $from) { throw $doubt }
                }
                if ($i -lt $size -and ($raw[$i] -eq 101 -or $raw[$i] -eq 69)) {  # e, a sign, and at least one digit
                    $i++
                    if ($i -lt $size -and ($raw[$i] -eq 43 -or $raw[$i] -eq 45)) { $i++ }
                    $from = $i
                    while ($i -lt $size -and $raw[$i] -ge 48 -and $raw[$i] -le 57) { $i++ }
                    if ($i -eq $from) { throw $doubt }
                }
            } else {
                if ($b -eq 116) { $kind = 'true' } elseif ($b -eq 102) { $kind = 'false'
                } elseif ($b -eq 110) { $kind = 'null' } else { throw $doubt }
                if ([string]::CompareOrdinal($signs, $i, $kind, 0, $kind.Length) -ne 0) { throw $doubt }
                $i += $kind.Length
            }
            if ($null -ne $note) {
                $note.kind = $kind
                $note.begin = $begin
                $note.end = $i
                $note.past = $count
                $note.text = $text
                $note = $null
            }
            $next = 5
        }
        if ($next -ne 5 -or $depth -ne 0) { throw $doubt }
        $top.starts = $starts
        $top.count = $count
        return $top
    }

    # ---- what the settings say

    # Whether an object has one of the names in $noted as a key. The names there differ in more than case.
    function Test-Key($note, [string]$name) {
        if ($note.kind -cne 'object') { throw $doubt }
        return $note.known.ContainsKey($name)
    }

    # Whether a settings file has an entry for jposluns, of any kind.
    function Test-Entry($top) {
        if (-not (Test-Key $top 'extraKnownMarketplaces')) { return $false }
        return (Test-Key $top.known['extraKnownMarketplaces'] 'jposluns')
    }

    # Automatic updates are not switched off under env. A value that is empty or null does not count.
    function Assert-NoSwitch($top) {
        if (-not (Test-Key $top 'env')) { return }
        foreach ($name in 'DISABLE_UPDATES', 'DISABLE_AUTOUPDATER', 'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC') {
            if (Test-Key $top.known['env'] $name) {
                $value = $top.known['env'].known[$name]
                if ($value.kind -ceq 'null' -or ($value.kind -ceq 'text' -and $value.text.Length -eq 0)) { continue }
                throw $doubt
            }
        }
    }

    # The entry for jposluns, if it holds exactly so many keys, and source is one of the two known ones.
    function Get-Entry($top, [int]$count) {
        if (-not (Test-Entry $top)) { throw $doubt }
        $entry = $top.known['extraKnownMarketplaces'].known['jposluns']
        if (-not (Test-Key $entry 'source') -or $entry.many -ne $count) { throw $doubt }
        $source = $entry.known['source']
        if (-not (Test-Key $source 'source') -or $source.many -ne 2) { throw $doubt }
        foreach ($pair in @('github', 'repo', 'jposluns/plugins'),
            @('git', 'url', 'https://github.com/jposluns/plugins.git')) {
            if (Test-Key $source $pair[1]) {
                $kind = $source.known['source']
                $place = $source.known[$pair[1]]
                if ($kind.kind -ceq 'text' -and [string]::Equals($kind.text, $pair[0]) -and
                    $place.kind -ceq 'text' -and [string]::Equals($place.text, $pair[2])) { return $entry }
            }
        }
        throw $doubt
    }

    # Whether the answer is there, and is this one.
    function Test-Answer($top, [string]$value) {
        $entry = Get-Entry $top 2
        return ((Test-Key $entry 'autoUpdate') -and $entry.known['autoUpdate'].kind -ceq $value)
    }

    # ---- the change

    function Test-SameBytes([byte[]]$one, [int]$from, [byte[]]$two, [int]$start, [int]$count) {
        return [string]::Equals($latin.GetString($one, $from, $count), $latin.GetString($two, $start, $count))
    }

    # The same bytes with the key added behind the value of source, written the way the file is written there.
    # entry: the note of the entry, from the reading of these bytes. Assert-Added looks at what comes out.
    function Add-Answer([byte[]]$raw, $entry, [string]$value) {
        $source = $entry.known['source']
        [int]$spot = $source.end
        [int]$gap = $source.at - $entry.begin - 1  # the white space between { and "source"
        $colon = ': '
        if ($raw[$source.begin - 1] -eq 58) { $colon = ':' }
        [byte[]]$added = $latin.GetBytes(',' + $latin.GetString($raw, $entry.begin + 1, $gap) + '"autoUpdate"' +
            $colon + $value)
        $new = [byte[]]::new($raw.Length + $added.Length)
        [Array]::Copy($raw, 0, $new, 0, $spot)
        [Array]::Copy($added, 0, $new, $spot, $added.Length)
        [Array]::Copy($raw, $spot, $new, $spot + $added.Length, $raw.Length - $spot)
        return , $new
    }

    # The new file holds the old one and exactly the answer. Equal bytes before and behind the addition say nothing
    # about its place, so the same reader reads the new file as a whole. It is good JSON. The entry holds source and
    # this answer. All signs, texts, numbers and words of the old file are there, in the same order and with the same
    # bytes, and in one place more there are exactly four: a comma, the key, a colon and the answer. That comma stands
    # directly behind the brace that ends the value of source.
    # raw: the old bytes; top: the reading of them.
    function Assert-Added([byte[]]$raw, $top, [byte[]]$new, [string]$value) {
        $now = Read-Json $new
        if (-not (Test-Answer $now $value)) { throw $doubt }
        [int]$past = (Get-Entry $top 1).known['source'].past
        [int]$end = (Get-Entry $now 2).known['source'].end
        [int]$more = $new.Length - $raw.Length
        if ($new[$end - 1] -ne 125 -or $now.count -ne $top.count + 4 -or
            -not (Test-SameBytes $raw 0 $new 0 $end) -or
            -not (Test-SameBytes $raw $end $new ($end + $more) ($raw.Length - $end))) { throw $doubt }
        $added = $latin.GetString($new, $end, $more)
        foreach ($blank in ' ', "`t", "`r", "`n") { $added = $added.Replace($blank, '') }
        if (-not [string]::Equals($added, ',"autoUpdate":' + $value)) { throw $doubt }
        [int[]]$old = $top.starts
        [int[]]$starts = $now.starts
        for ([int]$k = 0; $k -lt $past; $k++) { if ($old[$k] -ne $starts[$k]) { throw $doubt } }
        if ($starts[$past] -ne $end) { throw $doubt }
        for ([int]$k = $past; $k -lt $top.count; $k++) {
            if ($old[$k] + $more -ne $starts[$k + 4]) { throw $doubt }
        }
    }

    # ---- files and folders

    # Whether something has this name, a link to nothing too. Any other trouble than "not there" is a doubt, and so is
    # a path so long that Windows can say "not there" although it is, and a folder around it that is a link to nothing:
    # what would be in it is not known. Exists of .NET does not tell such a link from a good one on Windows.
    function Test-There([string]$path) {
        if ($path.Length -gt 259) { throw $doubt }
        try {
            $null = [IO.File]::GetAttributes($path)
            return $true
        } catch [IO.FileNotFoundException], [IO.DirectoryNotFoundException] { $null = 0 }
        $around = [IO.Path]::GetDirectoryName($path)
        try {
            Assert-Leads $around
        } catch [IO.FileNotFoundException], [IO.DirectoryNotFoundException] {
            if (Test-Link $around) { throw $doubt }
        }
        return $false
    }

    # Whether something is a link: a reparse point of any kind. If nothing has this name, it is none.
    function Test-Link([string]$path) {
        try {
            return (([int][IO.File]::GetAttributes($path) -band 0x400) -ne 0)
        } catch [IO.FileNotFoundException], [IO.DirectoryNotFoundException] {
            return $false
        }
    }

    # Something has this name, and if it is a link, it leads to a folder that can be listed.
    function Assert-Leads([string]$path) {
        $facts = [int][IO.File]::GetAttributes($path)
        if (($facts -band 0x400) -ne 0) { $null = [IO.Directory]::GetFileSystemEntries($path) }
    }

    # The bytes of a file, if there are not more than that. The length is asked of the open file, so a link does not
    # hide it; it is looked at again behind the reading.
    function Read-Bytes([string]$path, [int]$most) {
        $file = [IO.File]::OpenRead($path)
        try { $length = $file.Length } finally { $file.Dispose() }
        if ($length -gt $most) { throw $doubt }
        [byte[]]$raw = [IO.File]::ReadAllBytes($path)
        if ($raw.Length -gt $most) { throw $doubt }
        return , $raw
    }

    # The JSON in a file that is not the person's own settings.json: it may have twice the size.
    function Read-Other([string]$path) {
        return (Read-Json (Read-Bytes $path 2000000))
    }

    # The parts of a path that names a folder from the drive (or the server) on. Any other path is a doubt: .NET has a
    # current folder of its own and would go from there.
    function Split-Whole([string]$path) {
        $mark = [IO.Path]::DirectorySeparatorChar
        $root = [IO.Path]::GetPathRoot($path)
        if ($root.Length -lt 3 -and ($mark -ne '/' -or $root -cne '/')) { throw $doubt }
        return , [IO.Path]::GetFullPath($path).TrimEnd($mark).Split($mark)
    }

    # Whether two whole paths name the same folder. Names that differ in case only are the same name, unless the folder
    # around them holds both, as a folder marked as case-sensitive can.
    function Test-SameFolder([string]$one, [string]$two) {
        $mark = [string][IO.Path]::DirectorySeparatorChar
        $a = Split-Whole $one
        $b = Split-Whole $two
        if ($a.Length -ne $b.Length) { return $false }
        for ($i = 0; $i -lt $a.Length; $i++) {
            if (-not [string]::Equals($a[$i], $b[$i], [StringComparison]::OrdinalIgnoreCase)) { return $false }
        }
        for ($i = 1; $i -lt $a.Length; $i++) {
            if ([string]::Equals($a[$i], $b[$i])) { continue }
            $around = [string]::Join($mark, $a, 0, $i) + $mark
            $same = 0
            foreach ($path in [IO.Directory]::GetFileSystemEntries($around)) {
                $name = [IO.Path]::GetFileName($path)
                if ([string]::Equals($name, $a[$i], [StringComparison]::OrdinalIgnoreCase)) { $same++ }
            }
            if ($same -ne 1) { throw $doubt }
        }
        return $true
    }

    # The owner and the access list of a file. The inherited rules are not told from the others, since the swap may
    # write them down in another way. Without Windows there is none of this: that happens in tests only.
    function Get-Rights([string]$path) {
        try {
            if ($PSVersionTable.PSVersion.Major -ge 6) {
                $list = [IO.FileSystemAclExtensions]::GetAccessControl([IO.FileInfo]::new($path))
            } else {
                $list = [IO.File]::GetAccessControl($path)
            }
        } catch [PlatformNotSupportedException] {
            return @{ owner = ''; closed = $true; rules = @(''); own = 0 }
        }
        $sid = [Security.Principal.SecurityIdentifier]
        $rules = @(foreach ($rule in $list.GetAccessRules($true, $true, $sid)) {
                $kind = [int]$rule.AccessControlType
                '{0} {1} {2}' -f $rule.IdentityReference.Value, $kind, [int]$rule.FileSystemRights
            })
        $own = @($list.GetAccessRules($true, $false, $sid)).Length  # those that are not inherited
        return @{
            owner = $list.GetOwner($sid).Value; closed = $list.AreAccessRulesProtected; rules = $rules; own = $own
        }
    }

    # Whether both files give the same rights. A swap can leave a rule twice; that changes nothing. The order counts
    # only if a rule denies something: Windows takes the first one that fits.
    function Test-SameRules([object[]]$one, [object[]]$two) {
        foreach ($rule in $one) { if ($two -cnotcontains $rule) { return $false } }
        foreach ($rule in $two) { if ($one -cnotcontains $rule) { return $false } }
        $lists = @(foreach ($rules in $one, $two) {
                $seen = @()
                foreach ($rule in $rules) { if ($seen -cnotcontains $rule) { $seen += $rule } }
                $seen -join ', '
            })
        return (-not $lists[0].Contains(' 1 ') -or $lists[0] -ceq $lists[1])
    }

    # The file has only the rights that it inherits from its folder from now on.
    function Set-Inherited([string]$path) {
        $list = [Security.AccessControl.FileSecurity]::new()
        $list.SetAccessRuleProtection($false, $false)
        if ($PSVersionTable.PSVersion.Major -ge 6) {
            [IO.FileSystemAclExtensions]::SetAccessControl([IO.FileInfo]::new($path), $list)
        } else {
            [IO.File]::SetAccessControl($path, $list)
        }
    }

    # The file belongs to the user or, for an administrator, to the group of administrators.
    function Assert-Owner($rights) {
        if ($rights.owner -ceq '') { return }
        $user = [Security.Principal.WindowsIdentity]::GetCurrent()
        try {
            if ($rights.owner -ceq $user.User.Value) { return }
            foreach ($group in $user.Groups) {
                if ($group.Value -ceq 'S-1-5-32-544' -and $rights.owner -ceq $group.Value) { return }
            }
        } finally { $user.Dispose() }
        throw $doubt
    }

    # Only the user has rights to this file from now on.
    function Set-Private([string]$path) {
        try {
            $list = [Security.AccessControl.FileSecurity]::new()
        } catch [PlatformNotSupportedException] {
            return
        }
        $user = [Security.Principal.WindowsIdentity]::GetCurrent()
        try {
            $list.SetAccessRuleProtection($true, $false)
            $list.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($user.User,
                    [Security.AccessControl.FileSystemRights]::FullControl,
                    [Security.AccessControl.AccessControlType]::Allow))
        } finally { $user.Dispose() }
        if ($PSVersionTable.PSVersion.Major -ge 6) {
            [IO.FileSystemAclExtensions]::SetAccessControl([IO.FileInfo]::new($path), $list)
        } else {
            [IO.File]::SetAccessControl($path, $list)
        }
        $rights = Get-Rights $path
        if (-not $rights.closed -or $rights.rules.Length -ne 1) { throw $doubt }
    }

    # ---- the checks

    # CONFIG, from the place of this file.
    function Get-Folder([string]$own) {
        $mark = [string][IO.Path]::DirectorySeparatorChar
        $parts = Split-Whole $own
        $spots = @(for ($i = 1; $i -lt $parts.Length - 3; $i++) {
                if ([string]::Equals($parts[$i], 'plugins') -and [string]::Equals($parts[$i + 1], 'cache') -and
                    [string]::Equals($parts[$i + 2], 'jposluns')) { $i }
            })
        if ($spots.Length -ne 1 -or $spots[0] -lt 2) { throw $doubt }  # also if CONFIG would be a whole drive
        $folder = [string]::Join($mark, $parts, 0, $spots[0])
        $facts = [int][IO.File]::GetAttributes($folder)
        if (($facts -band 0x10) -eq 0 -or ($facts -band 0x400) -ne 0) { throw $doubt }  # no folder, or a link
        if ($folder.Length + 47 -gt 259) { throw $doubt }  # with the names of the two files that a swap needs
        $named = [Environment]::GetEnvironmentVariable('CLAUDE_CONFIG_DIR')
        if ($named -and -not (Test-SameFolder $named $folder)) { throw $doubt }
        return $folder
    }

    # The policy texts in the registry, for the computer and for the user. Without the key or the value there is none.
    function Get-Policy {
        foreach ($hive in [Microsoft.Win32.RegistryHive]::LocalMachine, [Microsoft.Win32.RegistryHive]::CurrentUser) {
            $root = [Microsoft.Win32.RegistryKey]::OpenBaseKey($hive, [Microsoft.Win32.RegistryView]::Registry64)
            try {
                $key = $root.OpenSubKey('SOFTWARE\Policies\ClaudeCode', $false)
                if ($null -eq $key) { continue }
                try { $rule = $key.GetValue('Settings', $null) } finally { $key.Dispose() }
                if ($null -eq $rule) { continue }
                if ($rule -isnot [string]) { throw $doubt }
                $rule
            } finally { $root.Dispose() }
        }
    }

    # No sign that an organization manages Claude Code. places: its folders; rules: its texts in the registry.
    function Assert-NoOrganization([string]$folder, [object[]]$places, [object[]]$rules) {
        foreach ($place in $places) {
            foreach ($name in 'managed-settings.json', 'managed-settings.d', 'managed-mcp.json') {
                if (Test-There ([IO.Path]::Combine($place, $name))) { throw $doubt }
            }
        }
        foreach ($rule in $rules) {
            $rule = $rule.Trim()
            if ($rule.Length -ne 0 -and -not [string]::Equals($rule, '{}')) { throw $doubt }
        }
        $kept = [IO.Path]::Combine($folder, 'remote-settings.json')  # what an organization's server sent
        if (Test-There $kept) {
            $top = Read-Other $kept
            if ($top.kind -cne 'object' -or $top.many -ne 0) { throw $doubt }
        }
    }

    # Claude Code's own record of the lists: a choice made in its menu can stand only there.
    function Assert-NoRecord([string]$folder) {
        $path = [IO.Path]::Combine($folder, 'plugins', 'known_marketplaces.json')
        if (Test-There $path) {
            $top = Read-Other $path
            if ((Test-Key $top 'jposluns') -and (Test-Key $top.known['jposluns'] 'autoUpdate')) { throw $doubt }
        }
    }

    # The home folder, as Python finds it on Windows.
    function Get-Home {
        $own = [Environment]::GetEnvironmentVariable('USERPROFILE')
        if ($own) { return $own }
        return ([Environment]::GetEnvironmentVariable('HOMEDRIVE') + [Environment]::GetEnvironmentVariable('HOMEPATH'))
    }

    # No project may name the list or switch updates off. Which folder is the project is not known here: the current
    # one and all above it count, and the one in CLAUDE_PROJECT_DIR.
    function Assert-NoProject([string]$folder) {
        if ($PWD.Provider.Name -cne 'FileSystem') { throw $doubt }
        $here = $PWD.ProviderPath
        $null = Split-Whole $here
        $places = @(while ($here) {
                $here
                $here = [IO.Path]::GetDirectoryName($here)
            })
        $above = $places.Length  # places[1] to places[above - 1] lie above the current folder
        $named = [Environment]::GetEnvironmentVariable('CLAUDE_PROJECT_DIR')
        if ($named) {
            $null = Split-Whole $named
            Assert-Leads $named
            $places += $named
        }
        for ($i = 0; $i -lt $places.Length; $i++) {
            $claude = [IO.Path]::Combine($places[$i], '.claude')
            foreach ($name in 'settings.json', 'settings.local.json') {
                $path = [IO.Path]::Combine($claude, $name)
                if (-not (Test-There $path)) { continue }
                if ($name -ceq 'settings.json' -and
                    (Test-SameFolder $places[$i] (Get-Home)) -and
                    (($i -ge 1 -and $i -lt $above) -or (Test-SameFolder $claude $folder))) {
                    continue  # in the home folder this is the person's own file, not a project's
                }
                $top = Read-Other $path
                if (Test-Entry $top) { throw $doubt }
                Assert-NoSwitch $top
            }
        }
    }

    # The settings file and the entry. Gives the bytes, the entry, and what the system says about the file.
    function Get-Settings([string]$folder) {
        $path = [IO.Path]::Combine($folder, 'settings.json')
        $facts = [int][IO.File]::GetAttributes($path)
        # Known and harmless: hidden, system, archive, normal, compressed, not indexed. Anything else is a doubt: a
        # folder, a link, read-only, encrypted, offline or only in the cloud, for example.
        if (($facts -band (-bnot 0x28A6)) -ne 0) { throw $doubt }
        if ((Get-Item -LiteralPath $path -Force).LinkType) { throw $doubt }  # a second name (hard link)
        $rights = Get-Rights $path
        Assert-Owner $rights
        # Opened as for writing, so that a file that refuses this is found; nothing is written.
        [IO.File]::Open($path, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite,
            [IO.FileShare]'ReadWrite, Delete').Dispose()
        $info = [IO.FileInfo]::new($path)
        $times = '{0} {1}' -f $info.CreationTimeUtc.Ticks, $info.LastWriteTimeUtc.Ticks
        [byte[]]$raw = Read-Bytes $path 1000000
        $top = Read-Json $raw
        $entry = Get-Entry $top 1  # also a doubt if autoUpdate is there already, with any value
        Assert-NoSwitch $top
        return @{
            folder = $folder; raw = $raw; top = $top; entry = $entry; facts = $facts; times = $times
            owner = $rights.owner; rules = $rights.rules -join ', '
            inherits = -not $rights.closed -and $rights.own -eq 0; each = $rights.rules
        }
    }

    # All checks, from the place of this file on. Every trouble is a doubt. The first three lines always take effect.
    function Get-Look([string]$own) {
        $onWindows = [Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT  # THE SYSTEM
        $places = @('C:\Program Files\ClaudeCode')  # PLACES OF AN ORGANIZATION
        $rules = @(Get-Policy)  # THE REGISTRY
        if (-not $onWindows) { throw $doubt }
        $folder = Get-Folder $own
        Assert-NoOrganization $folder $places $rules
        foreach ($name in 'DISABLE_UPDATES', 'DISABLE_AUTOUPDATER', 'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC') {
            if ([Environment]::GetEnvironmentVariable($name)) { throw $doubt }
        }
        Assert-NoRecord $folder
        Assert-NoProject $folder
        return (Get-Settings $folder)
    }

    # ---- saving

    # Another program, such as a virus scanner, can hold a file for a moment: five tries, in one second.
    function Wait-Moment([int]$try) {
        if ($try -gt 0) { [Threading.Thread]::Sleep(250) }
    }

    # Takes a file away. Gives whether it is certain that it is gone.
    function Remove-Left([string]$folder, [string]$name) {
        $path = [IO.Path]::Combine($folder, $name)
        for ($i = 0; $i -lt 5; $i++) {
            Wait-Moment $i
            try {
                [IO.File]::Delete($path)
                if (-not (Test-There $path)) { return $true }
            } catch { $null = 0 }
        }
        return $false
    }

    # What stands under the name settings.json after trouble. The number of the error is not trusted. If nothing is
    # there and the old file has its other name, it gets its own one back, with a move that never writes over a file.
    # Gives: old or new, for exactly these bytes; other, for other bytes; there, if it cannot be read; gone; unknown.
    function Get-State([string]$folder, [string]$aside, [byte[]]$old, [byte[]]$new) {
        $path = [IO.Path]::Combine($folder, 'settings.json')
        $kept = [IO.Path]::Combine($folder, $aside)
        $state = 'unknown'
        for ($i = 0; $i -lt 5; $i++) {
            Wait-Moment $i
            try {
                if (-not (Test-There $path)) {
                    $state = 'gone'
                    [IO.File]::Move($kept, $path)
                }
                $state = 'there'
                [byte[]]$now = Read-Bytes $path 2000000
                if ($now.Length -eq $old.Length -and (Test-SameBytes $now 0 $old 0 $old.Length)) { return 'old' }
                if ($now.Length -eq $new.Length -and (Test-SameBytes $now 0 $new 0 $new.Length)) { return 'new' }
                return 'other'
            } catch { $null = 0 }
        }
        return $state
    }

    # The first of these files that is there, or nothing.
    function Get-Kept([string]$folder, [string[]]$names) {
        foreach ($name in $names) {
            if (-not $name) { continue }
            try { if (Test-There ([IO.Path]::Combine($folder, $name))) { return $name } } catch { return $null }
        }
        return $null
    }

    # The end of every swap, a good one too: takes away what is not needed, and gives the line. new: the name of the new
    # file, if it still has it; aside: the name for the old one. A file that can be the only one with the settings is
    # never taken away, and the line never says of it that it can be deleted.
    function Close-Swap([string]$folder, [string]$new, [string]$aside, [byte[]]$old, [byte[]]$bytes, [string]$line) {
        $only = $null
        if ($line -ceq $cannotTell) {
            $state = Get-State $folder $aside $old $bytes
            if ($state -ceq 'gone' -or $state -ceq 'unknown') {
                $only = Get-Kept $folder ($aside, $new)
                if ($null -eq $only) { return $line }
            } elseif ($new -or $state -ceq 'other' -or $state -ceq 'there') {  # it failed, or somebody wrote behind it
                if ($state -ceq 'old') { $line = $notSaved }
                if ($state -ceq 'other' -or $state -ceq 'there') {
                    try {
                        if (Test-There ([IO.Path]::Combine($folder, $aside))) { $only = $aside }
                        if ($null -eq $only -and $new) {
                            if (Test-There ([IO.Path]::Combine($folder, $new))) { $only = $new }
                        }
                    } catch { return $line }  # it may be there: nothing is taken away
                }
            }
        }
        foreach ($name in $new, $aside) {
            if (-not $name -or $name -ceq $only) { continue }
            if (-not (Remove-Left $folder $name) -and $null -eq $only) { $line += $copyLeft -f $name }
        }
        if ($null -ne $only) {
            $text = $former
            if ($only -ceq $new) { $text = $withAnswer }
            $line += $text -f $only
            # Without a condition only if it is known that there is no settings.json.
            if ($state -ceq 'gone') { $line += $rename } else { $line += $renameIf }
        }
        return $line
    }

    # Gives the line to print. It names no cause.
    function Save-Answer([string]$own, [string]$value) {
        $line = $notSaved
        $new = ''  # the name of the new file, as long as it has it
        $aside = ''  # the name for the old file, from the swap on
        try {
            $first = Get-Look $own
            $folder = $first.folder
            $path = [IO.Path]::Combine($folder, 'settings.json')
            [byte[]]$bytes = Add-Answer $first.raw $first.entry $value
            $name = '.settings-' + [Guid]::NewGuid().ToString('N') + '.tmp'
            $temp = [IO.Path]::Combine($folder, $name)
            [IO.File]::Open($temp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None).Dispose()
            $new = $name
            # A file that was moved here can have other inherited rules than its folder gives. Then nothing is saved.
            if ($first.inherits -and -not (Test-SameRules (Get-Rights $temp).rules $first.each)) { throw $doubt }
            Set-Private $temp  # while it is still empty
            $file = [IO.File]::Open($temp, [IO.FileMode]::Open, [IO.FileAccess]::Write, [IO.FileShare]::None)
            try {
                $file.Write($bytes, 0, $bytes.Length)
                $file.Flush($true)
            } finally { $file.Dispose() }
            # The attributes that can simply be set. Windows sees to the compression at the swap.
            $facts = $first.facts -band 0x2026
            if ($facts -eq 0) { $facts = 0x80 }
            [IO.File]::SetAttributes($temp, [IO.FileAttributes]$facts)
            [byte[]]$there = Read-Bytes $temp $bytes.Length
            if ($there.Length -ne $bytes.Length -or
                -not (Test-SameBytes $there 0 $bytes 0 $bytes.Length)) { throw $doubt }
            Assert-Added $first.raw $first.top $there $value
            # The usual file has only inherited rights. The new one gets the same now, since it is whole: the swap
            # could leave the private rule in it. For a file with rules of its own, the swap sees to them.
            if ($first.inherits) {
                Set-Inherited $temp
                if (-not (Test-SameRules (Get-Rights $temp).rules $first.each)) { throw $doubt }
            }
            $name = '.settings-' + [Guid]::NewGuid().ToString('N') + '.old'
            $kept = [IO.Path]::Combine($folder, $name)
            $null = 0  # JUST BEFORE THE LAST LOOK
            $second = Get-Look $own
            if (-not [string]::Equals($second.folder, $folder)) { throw $doubt }
            foreach ($what in 'facts', 'times', 'owner', 'rules', 'inherits') {
                if ($second[$what] -cne $first[$what]) { throw $doubt }
            }
            if ($second.raw.Length -ne $first.raw.Length -or
                -not (Test-SameBytes $second.raw 0 $first.raw 0 $first.raw.Length)) { throw $doubt }
            if (Test-There $kept) { throw $doubt }  # the swap would write over it
            $aside = $name
            $line = $cannotTell
            [IO.File]::Replace($temp, $path, $kept)
            $new = ''
            $rights = Get-Rights $path
            if ($first.inherits -and ($rights.closed -or $rights.own -ne 0)) {
                Set-Inherited $path  # the swap can write the inherited rules down as the file's own
                $rights = Get-Rights $path
            }
            $facts = [int][IO.File]::GetAttributes($path)
            [byte[]]$there = Read-Bytes $path 2000000
            # The answer is in $bytes, as Assert-Added has seen. Other bytes are read for it.
            $saved = $there.Length -eq $bytes.Length -and (Test-SameBytes $there 0 $bytes 0 $bytes.Length)
            if (-not $saved) { $saved = Test-Answer (Read-Json $there) $value }
            # Without archive and normal: the swap itself may set these.
            if ($saved -and (($facts -bxor $first.facts) -band (-bnot 0xA0)) -eq 0 -and
                (-not $first.inherits -or (-not $rights.closed -and $rights.own -eq 0)) -and
                (Test-SameRules $rights.rules $first.each)) { $line = $savedLines[$value] }
        } catch {
            $null = 0  # the line for this stands already
        } finally {
            if ($aside) {
                $line = Close-Swap $folder $new $aside $first.raw $bytes $line
            } elseif ($new -and -not (Remove-Left $folder $new)) { $line += $copyLeft -f $new }
        }
        return $line
    }

    # ---- the start

    $before = $null
    if ($Error.Count -gt 0) { $before = $Error[0] }
    try {
        if ($word -ceq 'check') {
            $null = Get-Look $PSCommandPath
            $line = 'ASK'
        } elseif ($word -cne '') {
            $value = 'false'
            if ($word -ceq 'yes') { $value = 'true' }
            $line = Save-Answer $PSCommandPath $value
        }
    } catch {
        $null = 0  # the line for a doubt stands already
    }
    # Straight to standard output: there trouble can be seen, and no line is broken at the width of a window.
    $printed = $true
    if ($Host.Name -ceq 'ConsoleHost') {
        try {
            [Console]::Out.WriteLine($line)
            [Console]::Out.Flush()
        } catch { $printed = $false }
    } else { $line }
    # PowerShell notes also the errors that were caught. A session that goes on is to find its list as it was.
    while ($Error.Count -gt 0 -and -not [object]::ReferenceEquals($Error[0], $before)) { $Error.RemoveAt(0) }
    if (-not $printed) { exit 1 }
} $args
exit 0
