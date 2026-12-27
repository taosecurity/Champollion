# Champollion

Champollion is a decompiler for the Papyrus script language used in Skyrim, Fallout 4, Fallout 76, and Starfield. It aims to produce a Papyrus Script file (.psc) from a .pex binary file. The decompiled script should recompile to a functionally equivalent PEX binary.

**For AI assistants:** start with [AGENTS.md](AGENTS.md).

## Example

Download the zip from this fork's [releases page](https://github.com/taosecurity/Champollion/releases), unpack it and open a command prompt in that folder. This decompiles every script in `MyScripts`:

```
> Champollion.exe MyScripts --no-debug-line -v -p Decompiled
MyScripts\ChampollionTest.pex decompiled to Decompiled\ChampollionTest.psc
MyScripts\ChampollionTestChild.pex decompiled to Decompiled\ChampollionTestChild.psc
2 files processed in 0.0018982 s
Decompiled scripts written to Decompiled
```

`Decompiled\ChampollionTestChild.psc` then holds:

```
ScriptName ChampollionTestChild Extends ChampollionTest

;-- Functions ---------------------------------------

Function ParentEvents()
  Self.RegisterForCustomEvent(Self, "TestEvent")
  Self.SendCustomEvent("TestEvent", None)
  Self.UnregisterForCustomEvent(Self, "TestEvent")
EndFunction
```

## Respect other authors

Decompile only scripts you have the right to read, such as your own or those of an author who allows it. A decompiled script still belongs to its author: get permission before you reuse any of it. Don't share decompiled game scripts.

## This is a modified version

This fork of [Orvid/Champollion](https://github.com/Orvid/Champollion) starts from its last commit (bc961a0, 2023-10-16) and was changed in December 2026 to fix faults found with Starfield scripts. `CHANGELOG.txt` lists the changes. `--version` shows `v1.3.2-starfield.4`.

The changes were tested with Starfield only. The fixes for parentheses, "and" and "or", array types, loops, event calls and the exit code also apply to Skyrim, Fallout 4 and Fallout 76 scripts, which weren't tested.

Found a mistake in this fork? [Open an issue here](https://github.com/taosecurity/Champollion/issues), not in the original project.

### Known limits

- A .pex doesn't store custom event declarations, parameter defaults or what a guard protects. Add `CustomEvent` lines yourself. Guards are written with `ProtectsFunctionLogic` so that they compile.
- A function with a value that Champollion can't place is replaced by a comment, "Skipped inoperative debug function", without an error. Use `--debug-funcs` to see it. Of the 4,740 scripts as they ship in the game, one has such a function (`RobotQuestRunner`): the game's build removed a debug-only call, so its value isn't in the .pex. None of the 1,760 mod and DLC scripts that decompile has one.
- With `-s`, a script name with characters that Windows doesn't allow in a file name ends the whole run.
- A custom event that is declared further up than the parent script, or in the parent of another sender's script, keeps the script name in front of it. Delete that name to compile the script.

### Test

`Test/starfield/roundtrip.py` compiles scripts, decompiles them, compiles the result and compares what each function does. It also checks how the program handles folders, missing files and output files. It needs the Creation Kit and [sf-pex-tools](https://github.com/taosecurity/sf-pex-tools). `Test/starfield/foreach.py` does the same for scripts built with the Caprica compiler. Run either with `--help` for the options.

## Usage

Champollion is a CLI-only program.

### Parameters

`Champollion <files or directories> [-p <output directory>] [-a [<assembly directory>]] [-c] [-t]`

| Short                     | Long                         | Description                                                  |
| ------------------------- | ---------------------------- | ------------------------------------------------------------ |
| -p *output directory*     | --psc *output directory*     | Set the output directory, where Champollion will write the decompiled files |
| -a [*assembly directory*] | --asm [*assembly directory*] | Champollion will write an assembly version of the PEX file in the given directory, if one. The assembly file is an human readable version of the content of the PEX file |
| -c                        | --comment                    | The decompiled file will be annotated with the assembly instruction corresponding to the decompiled code lines. |
| -t                        | --threaded                   | Champollion will parallelize the decompilation. It is useful when decompiling a directory containing many PEX files. |
| -r                        | --recursive                  | Recursively scan specified directory(s) for pex files to decompile|
| -s                        | --recreate-subdirs           | Recreates directory structure for script in root of output directory (Fallout 4 and Starfield, default false) |
| -e                        | --header                     | Write header to decompiled psc file                          |
| -g                        | --trace                      | Trace the decompilation and output results to rebuild log    |
|                           | --no-dump-tree               | Do not dump tree for each node during decompilation tracing (requires --trace) |
|                           | --debug-funcs                | Decompile inoperative debug and compiler-generated functions (default false) |
|                           | --no-debug-line              | Do not comment with debug info line numbers on script lines (default false) |
| -i                        | --print-info                 | Print header info from the specified PEX file(s) and exit    |
|                           | --print-compile-time         | Print the compile time of the script in format of {filename}: {time_integer} and exit |
| -v                        | --verbose                    | Verbose output                                               |
| -V                        | --version                    | Output version number                                        |
| -h                        | --help                       | Print help message                                           |


## Build Dependencies

* Boost and fmt (`vcpkg.json` installs both)
* CMake
* A C++20 compiler

This version was built with Visual Studio 2022 Build Tools. That compiler doesn't find the pinned Boost 1.80 by itself, so name the library. In a developer command prompt, with `VCPKG` standing for the vcpkg folder:

```
cmake -S . -B build -A x64 -DCHAMPOLLION_USE_STATIC_RUNTIME:BOOL=TRUE -DVCPKG_TARGET_TRIPLET=x64-windows-static -DCMAKE_TOOLCHAIN_FILE=VCPKG/scripts/buildsystems/vcpkg.cmake -DBoost_PROGRAM_OPTIONS_LIBRARY_RELEASE=build/vcpkg_installed/x64-windows-static/lib/boost_program_options-vc144-mt.lib -DBoost_PROGRAM_OPTIONS_LIBRARY_DEBUG=build/vcpkg_installed/x64-windows-static/debug/lib/boost_program_options-vc144-mt-gd.lib
cmake --build build --config Release
```

## Credits and license

Champollion was written by the authors below. Richard Bejtlich (taosecurity) made the changes in this fork, with Claude Code.

Copyright (c) 2022 Nikita Lita

Copyright (c) 2015 Orvid King

Copyright (c) 2013 Paul-Henry Perrin

See LICENSE for the LGPL V3 license, which also covers this fork. The released program contains Boost, fmt and glob: see `THIRD-PARTY-NOTICES.txt`.
