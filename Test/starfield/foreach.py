"""Check Champollion on scripts that the Caprica compiler built, whose ForEach keeps values in temporaries.

Compile caprica\\*.psc with Caprica (or take the .pex files in --pex), decompile, compile the result with Caprica
and compare what every function does. Exit code 0 means every function does the same.

    python foreach.py --champollion <exe> --caprica <Caprica.exe> --official <official Scripts\\Source folder>
                      --pex-tools <sf-pex-tools folder> --work <new folder> [--pex <folder>]
"""
import argparse
import os
import re
import subprocess
import sys

import roundtrip as rt


def result_of(op):
    if op in ("callmethod", "callstatic", "propget"):
        return 2
    if op == "callparent" or op.startswith(("array_find", "array_rfind", "array_getall")):
        return 1
    if op in ("return", "propset", "array_setelement", "struct_set", "array_add", "array_insert", "array_removelast",
              "array_remove", "array_clear", "lock_guards", "unlock_guards") or op.startswith("jmp"):
        return -1
    return 0


def name_loop_temporaries(code):
    """Rename each temporary that a loop reads before it writes it, from its last write before the loop to the loop's end."""
    def writes(i, name):
        op, args = code[i]
        k = result_of(op)
        return 0 <= k < len(args) and args[k] == ("ident", name)
    ranges = {}
    for last, (op, args) in enumerate(code):
        if op != "jmp" or args[0][1] >= 0:
            continue
        first = last + args[0][1]
        for i in range(first, last):
            for k, (kind, name) in enumerate(code[i][1]):
                if kind == "ident" and name.lower().startswith("::temp") and not name.endswith("_var") \
                        and k != result_of(code[i][0]) and not any(writes(j, name) for j in range(first, i)):
                    begin = max((j for j in range(first) if writes(j, name)), default=None)
                    if begin is not None:
                        ranges[name, begin] = max(last, ranges.get((name, begin), 0))
    new = [(op, list(args)) for op, args in code]
    for n, ((name, begin), end) in enumerate(ranges.items()):
        for i in range(begin, end + 1):
            for k, arg in enumerate(code[i][1]):
                if arg == ("ident", name) and (i > begin or k == result_of(code[i][0])):
                    new[i][1][k] = ("ident", f"::mangled_loopvar_{n}")
    return new, len(ranges)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("champollion", "caprica", "official", "pex-tools", "work"):
        ap.add_argument("--" + name, required=True)
    ap.add_argument("--pex")
    a = ap.parse_args()
    if os.path.exists(a.work):
        rt.stop(f"{a.work} already exists. Give --work a new folder.")
    sys.path.insert(0, a.pex_tools)
    import pex_compare as pc
    first, text, second = (os.path.join(a.work, n) for n in ("first", "decompiled", "second"))
    for folder in (first, text, second):
        os.makedirs(folder)
    # Caprica 0.3.0 doesn't know the newest keywords. Imports only need signatures, so take the keywords out of a copy.
    imports = os.path.join(a.work, "imports")
    for name, path in rt.scan(a.official, ".psc").items():
        source = re.sub(r"(?i)\b(protected|selfonly|private|requiresguard[ \t]*\([^)]*\))", "", rt.read(path))
        source = re.sub(r"(?im)^[ \t]*(guard|lockguard|endlockguard)\b.*$", "", source)
        source = re.sub(r"(?im)^[ \t]*trylockguard\b.*$", "If True", source)
        source = re.sub(r"(?im)^[ \t]*elsetrylockguard\b.*$", "ElseIf True", source)
        source = re.sub(r"(?im)^[ \t]*endtrylockguard\b.*$", "EndIf", source)
        target = os.path.join(imports, os.path.relpath(path, a.official))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(source)

    def compile_all(folder, out):
        r = subprocess.run([a.caprica, ".", "-R", "-i", f"{folder};{imports}", "-f",
                            os.path.join(a.official, rt.FLAGS), "-o", out, "--ignorecwd",
                            "--enable-language-extensions=1"], cwd=folder, capture_output=True, text=True, errors="replace")
        if r.returncode:
            print(f"Caprica ended with code {r.returncode}:\n{(r.stdout + r.stderr)[-3000:]}")

    if a.pex:
        first = a.pex
    else:
        compile_all(os.path.join(rt.HERE, "caprica"), first)
    r = subprocess.run([a.champollion, first, "-r", "-d", "--no-debug-line", "-p", text], capture_output=True, text=True)
    print(f"Champollion ended with code {r.returncode}")
    # A known limit, not what this test is about: the cast that the compiler adds to the sender of a remote event is
    # written out, and no compiler accepts it there.
    for path in rt.scan(text, ".psc").values():
        source = rt.read(path)
        with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(re.sub(r"(egisterForRemoteEvent\(.*) as ScriptObject, ", r"\1, ", source))
    compile_all(text, second)
    count = loops = bad = 0
    for folder, _, names in os.walk(first):
        for name in names:
            if not name.lower().endswith(".pex"):
                continue
            path = os.path.join(folder, name)
            again = os.path.join(second, os.path.relpath(path, first))
            if not os.path.isfile(again):
                print(f"{name}: not recompiled")
                bad += 1
                continue
            old, new = rt.functions(pc, path), rt.functions(pc, again)
            for key in sorted(set(old) | set(new)):
                count += 1
                if key not in old or key not in new:
                    print(f"{name}: {key[1]} is in only one of the two")
                    bad += 1
                    continue
                code, n = name_loop_temporaries(old[key]["code"])
                loops += n
                for args in (args for _, args in new[key]["code"]):
                    for k, (kind, value) in enumerate(args):
                        if kind == "ident" and str(value).startswith("loopVar"):
                            args[k] = ("ident", "::mangled_loopvar_" + value[7:])
                x, y = (str(rt.renumber(rt.steps(pc, f, False))) for f in (old[key] | {"code": code}, new[key]))
                if x != y:
                    at = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), 0)
                    print(f"{name}: {key[1]}\n    was {x[max(0, at - 90):at + 160]}\n    now {y[max(0, at - 90):at + 160]}")
                    bad += 1
    print(f"{count} functions compared, {loops} loop temporaries, {bad} different.")
    print("FAILED" if bad or r.returncode or not loops else "PASSED")
    return 1 if bad or r.returncode or not loops else 0


if __name__ == "__main__":
    sys.exit(main())
