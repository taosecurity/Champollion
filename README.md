# Champollion

Champollion is a decompiler for the Papyrus script language used in Skyrim, Fallout 4, Fallout 76, and Starfield. It aims to produce a Papyrus Script file (.psc) from a .pex binary file. The decompiled script should recompile to a functionally equivalent PEX binary.

## This is a modified version

This fork of [Orvid/Champollion](https://github.com/Orvid/Champollion) starts from its last commit (bc961a0, 2023-10-16) and was changed in December 2026 to fix faults found with Starfield scripts. `CHANGELOG.txt` lists the changes. `--version` shows `v1.3.2-starfield.4`.

The changes were tested with Starfield only. The fixes for parentheses, "and" and "or", array types, loops, event calls and the exit code also apply to Skyrim, Fallout 4 and Fallout 76 scripts, which weren't tested.

### Known limits

- A .pex doesn't store custom event declarations, parameter defaults or what a guard protects. Add `CustomEvent` lines yourself. Guards are written with `ProtectsFunctionLogic` so that they compile.
- A function with a value that Champollion can't place is replaced by a comment, "Skipped inoperative debug function", without an error. Use `--debug-funcs` to see it. Of the 4,740 scripts as they ship in the game, one has such a function (`RobotQuestRunner`): the game's build removed a debug-only call, so its value isn't in the .pex. None of the 1,760 mod and DLC scripts that decompile has one.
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

## Copyright

Copyright (c) 2022 Nikita Lita

Copyright (c) 2015 Orvid King

Copyright (c) 2013 Paul-Henry Perrin

See LICENSE for the LGPL V3 license.
