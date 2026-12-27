# AGENTS.md: Champollion (Starfield fixes) for AI assistants

Plain steps for an AI assistant helping someone use this fork of Champollion. Every command in steps 3 to 5 was run on v1.3.2-starfield.4 before release. The [README](README.md) has the full description.

## 1. What it is for

Champollion turns compiled Papyrus scripts (`.pex`) back into source (`.psc`). Use it to recover the source of the user's own mod, or to read a script whose author allows it.

- Ask whose scripts they are. Don't help to reuse another author's script without that author's permission.
- Don't put decompiled game scripts in a repository, a release or a message.
- To compare two builds of a script, use [sf-pex-tools](https://github.com/taosecurity/sf-pex-tools) instead. It doesn't need source.

## 2. Prerequisites

- 64-bit Windows. The released program needs nothing else.
- To build it yourself, follow "Build Dependencies" in the README.
- Scripts inside a `.ba2` archive must be extracted first, for example with `ba2_extract.py` from sf-pex-tools.

## 3. Install and prove it

1. Download the zip from https://github.com/taosecurity/Champollion/releases and unpack it.
2. Run this in that folder:

```
Champollion.exe --version
```

It prints `Champollion PEX decompiler v1.3.2-starfield.4` and ends with exit code 0.

## 4. Common tasks

Decompile one script into a folder:

```
Champollion.exe MyScript.pex --no-debug-line -p Decompiled
```

Decompile a folder and its subfolders:

```
Champollion.exe MyScripts -r --no-debug-line -p Decompiled
```

The same, with the output in folders that follow the scripts' namespaces:

```
Champollion.exe MyScripts -r -s --no-debug-line -p Decompiled
```

Show the game, version and compile time of a script without decompiling it:

```
Champollion.exe MyScript.pex -i
```

## 5. Inputs, outputs and exit codes

- **Inputs:** `.pex` files, folders, or patterns such as `*.pex`. Input files are never changed.
- **Outputs:** one `.psc` for each script in the `-p` folder, or in the current folder without `-p`. **An existing `.psc` with the same name is overwritten**, so never point `-p` at a folder with the user's source.
- **Exit codes:** 0 when every script was decompiled, 1 when a file is missing, can't be read or can't be written.
- **Messages:** errors go to the screen and name the file. `-v` also lists each file that was written. `-g` writes a log for each function (`rebuild-*.txt`) into the output folder.

## 6. Limits

- Comments, the original layout and `CustomEvent` lines aren't in a `.pex`. Add the `CustomEvent` lines by hand before compiling.
- Search the output for `Skipped inoperative debug function`. A function with that comment is missing, because a value it needs isn't in the `.pex`. `--debug-funcs` shows what there is.
- Compile the result and compare it with the original before relying on it.
- Tested with Starfield only. It uses no network.
