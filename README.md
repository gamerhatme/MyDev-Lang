The reason why MyDev exists is because I wanted a
language that is easy to test and look for errors.
I also made this because I wanted people to learn Python a lot easier,
since MyDev is mostly built in Python. It is also built in Electron.js, JS, and TS.
📖 MyDev Language Syntax Reference

MyDev uses an end-delimited block syntax paired with familiar expressions (+, -, *, /, ==, and, or), lists, dictionaries, and $VAR string interpolation.

1. Comments & Variables

• Comments: Start any line with # or //.
• Assign Variables: Use set or let.
• Append to Lists: Use push <list_name>, <value>.
• String Interpolation: Reference variables inside "..." or '...' strings using $VAR.
text
# Single-line comment
// Alternative comment style

set name = "MyDev"
let count = 10
set items = [1, 2]
push items, 3

log "Welcome to $name! Items: $items"
Use code with caution.

2. Output & Built-In Variables

• Print to Console: Use log or print (prefixes output with [.mydev] ).
• Built-In Constants & CLI Arguments:
	• true, false, null
	• 1, 2, ... — Positional command-line arguments
	• ARGC — Number of command-line arguments passed
	• ARGS — List of all command-line arguments
	• @ — All command-line arguments joined as a single string
	• BACKEND, MOD_ID — Runtime environment identifiers
text
log "Script args ($ARGC): $@"
print count + 5
Use code with caution.

3. Control Flow (end-Terminated Blocks)

Blocks do not require colons (:) or strict indentation—every block closes with end.

Conditionals (if / elif / else / end)

text
if count > 10
    log "Greater than 10"
elif count == 10
    log "Exactly 10"
else
    log "Less than 10"
end
Use code with caution.

Loops (while, for, repeat)

All loops support break and continue. repeat automatically tracks the current zero-based iteration in $LOOP_INDEX.
text
# While loop
while count > 0
    set count = count - 1
end

# For-each loop
for item in items
    log "Item: $item"
end

# Repeat N times
repeat 3
    log "Iteration: $LOOP_INDEX"
end
Use code with caution.

4. Functions (fn ... end)

Define reusable functions with fn name(param1, param2) and return values using return.
text
fn add(a, b)
    return a + b
end

set total = add(4, 6)
log "Total: $total"
Use code with caution.

5. Built-In Functions & Daemon (dorisd) Commands


Core & Type Helpers

• len(x) — Length of a string, list, or dictionary
• str(x), int(x), float(x) — Type conversions
• round(x) — Round a number

File System & JSON Helpers

(Respects MYDEV_MOD_PERMS sandbox permissions when running as a mod)
• read_file(path) — Read UTF-8 text from a file
• write_file(path, text) — Write text to a file (creates parent directories automatically)
• append_file(path, text) — Append text to a file
• file_exists(path) — Returns true if the file exists
• delete_file(path) — Deletes a file if it exists
• json_parse(str) — Parse a JSON string into a dictionary or list
• json_stringify(obj) — Serialize an object into a JSON string

Daemon (dorisd) Commands & CLI Flags

• In-Script Commands: audit, mods, reload, emit <event> <json_payload>
• CLI Usage:bash
mydev [--quiet] <SCRIPT> [args...]
mydev --status
mydev --reload
mydev --stop
Use code with caution.

I have only published this for Linux, but I will publish it for Windows and Mac soon. Here is how to install MyDev:

Linux aarch64 (deb):

Download the .deb from Releases and install it

Linux amd64 (all amd64 linux files):

Download the .zip from Releases and install it

Windows:

Download the windows .zip from Releases and install the .exe

MacOS:

Download the .zip with the dmg, open the disk image, then move the mydev binary into /usr/local/bin, then bypass Apple's Gatekeeper Quarantine by running sudo xattr -dr com.apple.quarantine /usr/local/bin/mydev, then run mydev --help. If it works, eject the disk image in Finder, then run mydev, and see if it works.

Linux (rpm, pkg.tar.zst) aarch64:

Download the RAW file from the build folder in Code, and install it.


Link to Github Pages:

https://gamerhatme.github.io/MyDev-Lang

