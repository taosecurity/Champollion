"""Round-trip test for Starfield: compile, decompile with Champollion, compile again, compare what each function does.

python -I roundtrip.py --champollion <exe> --starfield <game folder> --pex-tools <folder> --work <new folder> [--source <folder>]

--starfield  the game folder, with the Creation Kit's Tools folder and its ContentResources.zip
--pex-tools  a folder with sf-pex-tools' pex_compare.py (https://github.com/taosecurity/sf-pex-tools), which reads .pex
--work       a folder that doesn't exist yet; everything is written there
--source     .psc files to test instead of scripts\\ beside this file; "official" tests the Creation Kit's own source

A .pex doesn't store CustomEvent lines, so they are copied from the original source before the second compile.
Exit code: 0 passed, 1 a function changed or a script didn't recompile, 2 the test couldn't run.
"""
import argparse
import os
import re
import subprocess
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
FLAGS = "Starfield_Papyrus_Flags.flg"
# Where each instruction puts its result (0 unless listed), and those that have no result.
RESULT = {"callmethod": 2, "callparent": 1, "callstatic": 2, "propget": 2, "array_findelement": 1,
          "array_rfindelement": 1, "array_findstruct": 1, "array_rfindstruct": 1, "array_getallmatchingstructs": 1}
NO_RESULT = {"return", "propset", "array_setelement", "struct_set", "array_add", "array_insert", "array_removelast",
             "array_remove", "array_clear", "lock_guards", "unlock_guards"}


def stop(text):
    print("Can't run: " + text)
    sys.exit(2)


def scan(root, ext):
    found = {}
    for folder, _, names in os.walk(root):
        for name in names:
            if name.lower().endswith(ext):
                full = os.path.join(folder, name)
                found[os.path.relpath(full, root).lower()[:-len(ext)]] = full
    return found


def read(path):
    with open(path, encoding="utf-8", errors="surrogateescape") as f:
        return f.read()


def steps(pc, fn, casts):
    """What a function does, in order, with temporary variables replaced by the expression they hold.
    A cast to the type a value already has does nothing, so it is always left out. casts=False also leaves out jump
    distances and every cast except those to a number, which can change a result: the compiler type-checks the
    decompiled source, so any other cast that comes or goes is one between types it converts itself."""
    types = fn["variables"] | {n.lower(): t.lower() for n, t in fn["locals"] + fn["params"]}
    held, out = {}, []

    def value(arg):
        kind, v = arg
        if kind == "ident":
            return held.get(v.lower(), v.lower())
        return f"{kind}:{v!r}"

    for op, args in fn["code"]:
        if op in ("jmp", "jmpt", "jmpf"):
            shown = [value(a) for a in args[:-1]] + ([args[-1][1]] if casts else [])
            out.append((op, *shown))
        elif op in NO_RESULT:
            out.append((op, *[value(a) for a in args]))
        else:
            at = RESULT.get(op, 0)
            name = str(args[at][1]).lower()
            rest = [value(a) for i, a in enumerate(args) if i != at]
            if op == "assign":
                expr = rest[0]
            elif op == "cast":
                to, (kind, v) = types.get(name), args[1]
                same = to == (types.get(v.lower()) if kind == "ident" else kind)
                kept = not same and (casts or to in ("int", "float"))
                expr = ("cast", to, rest[0]) if kept else rest[0]
            else:
                expr = (op, *rest)
            temporary = pc._is_temporary(name) or name == "::nonevar"
            if temporary:
                held[name] = expr
            if op.startswith("call") or op == "try_lock_guards":
                out.append(("do", expr))
            if not temporary:
                out.append(("set", name, expr))
    return out


def functions(pc, path):
    objects = []
    with open(path, "rb") as f:
        pc.read_pex_bytes(f.read(), os.path.basename(path), objects)
    out = {}
    for o in objects:
        variables = {v["name"].lower(): v["type"].lower() for v in o["variables"]}
        for f in o["functions"]:
            out[f["state"].lower(), f["name"].lower(), f["kind"]] = f | {"variables": variables}
    return out


def compare(job):
    name, first, second, tools = job
    sys.path.insert(0, tools)
    import pex_compare as pc
    a, b = functions(pc, first), functions(pc, second)
    casts, wrong = 0, []
    for key in sorted(set(a) | set(b)):
        if key not in a or key not in b:
            wrong.append(f"{name}: {key[1]} is in only one of the two")
        elif steps(pc, a[key], True) != steps(pc, b[key], True):
            if steps(pc, a[key], False) == steps(pc, b[key], False):
                casts += 1
            else:
                x, y = steps(pc, a[key], False), steps(pc, b[key], False)
                at = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
                wrong.append(f"{name}: {key[1]}\n    was {str(x[at:at + 1])[:300]}\n    now {str(y[at:at + 1])[:300]}")
    return len(a), casts, wrong


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("champollion", "starfield", "pex-tools", "work"):
        ap.add_argument("--" + name, required=True)
    ap.add_argument("--source", default=os.path.join(HERE, "scripts"))
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    tools = os.path.join(a.starfield, "Tools")
    compiler = os.path.join(tools, "Papyrus Compiler", "PapyrusCompiler.exe")
    resources = os.path.join(tools, "ContentResources.zip")
    for need in (a.champollion, compiler, resources, os.path.join(a.pex_tools, "pex_compare.py")):
        if not os.path.isfile(need):
            stop(f"{need} isn't there.")
    if os.path.exists(a.work):
        stop(f"{a.work} already exists. Give --work a new folder.")
    work = {n: os.path.join(a.work, n) for n in ("official", "first", "decompiled", "second")}
    for folder in work.values():
        os.makedirs(folder)
    with zipfile.ZipFile(resources) as z:
        for item in z.infolist():
            if item.filename.lower().startswith("scripts/source/") and not item.is_dir():
                z.extract(item, work["official"])
    official = os.path.join(work["official"], "Scripts", "Source")
    source = official if a.source == "official" else a.source

    def compile_all(folder, out):
        r = subprocess.run([compiler, folder, "-all", "-i=" + official, "-f=" + FLAGS, "-o=" + out, "-optimize",
                            "-ignorecwd", f"-threadlimit={a.jobs}", "-quiet"], capture_output=True, text=True,
                           errors="replace")
        return r.stdout + r.stderr

    errors = compile_all(source, work["first"])
    first = scan(work["first"], ".pex")
    if len(first) != len(scan(source, ".psc")):
        stop("the original source didn't compile:\n" + errors[:3000])

    run = subprocess.run([a.champollion, work["first"], "-r", "-s", "-t", "-d", "--no-debug-line", "-p",
                          work["decompiled"]], capture_output=True, text=True, errors="replace")
    failed = []
    if run.returncode:
        failed.append(f"Champollion ended with code {run.returncode}:\n{(run.stdout + run.stderr)[:1000]}")
    originals = scan(source, ".psc")
    for name, path in scan(work["decompiled"], ".psc").items():
        events = re.findall(r"(?mi)^[ \t]*(customevent[ \t]+\w+)", read(originals[name]))
        if events:
            with open(path, "a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(events) + "\n")
    errors = compile_all(work["decompiled"], work["second"])
    second = scan(work["second"], ".pex")
    if len(second) != len(first):
        shown = sorted(set(re.findall(r"[^\\\n]+\.psc\([\d,]+\): [^\n]+", errors)))
        failed.append(f"{len(first) - len(second)} of {len(first)} decompiled scripts don't compile:\n  "
                      + "\n  ".join(shown[:20]))

    damaged = os.path.join(a.work, "damaged.pex")
    with open(damaged, "wb") as f:
        f.write(b"not a script")
    if subprocess.run([a.champollion, damaged, "-p", a.work], capture_output=True).returncode != 1:
        failed.append("Champollion didn't end with code 1 for a file it can't read.")

    jobs = [(n, first[n], second[n], os.path.abspath(a.pex_tools)) for n in sorted(first) if n in second]
    with ProcessPoolExecutor(a.jobs) as pool:
        results = list(pool.map(compare, jobs, chunksize=max(1, len(jobs) // 60)))
    wrong = [w for r in results for w in r[2]]
    failed += wrong
    for line in failed:
        print(line)
    print(f"{len(first)} scripts, {len(jobs)} recompiled, {sum(r[0] for r in results)} functions compared: "
          f"{len(wrong)} changed, {sum(r[1] for r in results)} differ only in casts.")
    print("FAILED" if failed else "PASSED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
