"""Round-trip test for Starfield: compile, decompile with Champollion, compile again, compare what each function does.

python -I roundtrip.py --champollion <exe> --starfield <game folder> --pex-tools <folder> --work <new folder> [--source <folder>]

--starfield  the game folder, with the Creation Kit's Tools folder and its ContentResources.zip
--pex-tools  a folder with sf-pex-tools' pex_compare.py (https://github.com/taosecurity/sf-pex-tools), which reads .pex
--work       a folder that doesn't exist yet; everything is written there
--source     .psc files to test instead of scripts\\ beside this file; "official" tests the Creation Kit's own source

--no-lines     take the line numbers out of the compiled scripts first; Champollion uses them, and some mods lack them
--no-optimize  compile without -optimize

A .pex doesn't store CustomEvent lines, so they are copied from the original source before the second compile.
The decompiled ScriptObject.psc is compiled apart from the rest. It declares event names as plain strings, so scripts that
import it get no check of their event names; the rest imports the original one.
It also runs the program on a folder, a missing file, files it can't read or write, and script names that lead out of the
output folder.
Exit code: 0 passed, 1 a function changed, a script didn't recompile or the program did something wrong, 2 the test couldn't run.
"""
import argparse
import os
import re
import shutil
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


class Target(int):
    """The instruction that a jump goes to."""


def steps(pc, fn, casts):
    """What a function does, in order, with temporary variables replaced by the expression they hold.
    A cast to the type a value already has does nothing, so it is always left out. casts=False gives each
    jump the step it lands on, not its distance, and leaves out every cast except those to a number, which can change a result: the compiler type-checks the
    decompiled source, so any other cast that comes or goes is one between types it converts itself."""
    types = fn["variables"] | {n.lower(): t.lower() for n, t in fn["locals"] + fn["params"]}
    held, out, starts = {}, [], []

    def value(arg):
        kind, v = arg
        if kind == "ident":
            return held.get(v.lower(), v.lower())
        return f"{kind}:{v!r}"

    for at_code, (op, args) in enumerate(fn["code"]):
        starts.append(len(out))
        if op in ("jmp", "jmpt", "jmpf"):
            to = args[-1][1] if casts else Target(at_code + args[-1][1])
            out.append((op, *[value(a) for a in args[:-1]], to))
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
            elif op in ("ineg", "fneg") and args[1][0] in ("int", "float"):
                expr = f"{args[1][0]}:{-args[1][1]!r}"  # -1 is also stored as "minus, 1"
            else:
                expr = (op, *rest)
            temporary = pc._is_temporary(name) or name == "::nonevar"
            if temporary:
                held[name] = expr
            if op.startswith("call") or op == "try_lock_guards":
                out.append(("do", expr))
            if not temporary:
                out.append(("set", name, expr))
    starts.append(len(out))
    return [(*s[:-1], f"to step {starts[s[-1]]}") if isinstance(s[-1], Target) else s for s in out]


def remove_lines(pc, path):
    with open(path, "rb") as f:
        data = f.read()
    r = pc.Reader(data, path)

    def skip(names):
        r.p += 2 * names

    r.p = 16  # past the signature, version, game and compile time
    for _ in range(3):
        r.wstr()
    for _ in range(r.u16()):
        r.wstr()
    start = r.p
    if r.u8():
        r.u64()
        for _ in range(r.u16()):
            r.p += 7
            skip(r.u16())
        for _ in range(r.u16()):
            r.p += 10
            skip(r.u16())
        for _ in range(r.u16()):
            r.p += 4
            skip(r.u16())
    with open(path, "wb") as f:
        f.write(data[:start] + b"\0" + data[r.p:])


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


def renumber(found):
    """The compiler numbers variables that share a name (::mangled_i_5) in an order of its own: number them by first use."""
    names = {}
    return re.sub(r"::mangled_\w+", lambda m: names.setdefault(m[0], f"{m[0].rsplit('_', 1)[0]}_#{len(names)}"), str(found))


def compare(job):
    name, first, second, tools = job
    sys.path.insert(0, tools)
    import pex_compare as pc
    a, b = functions(pc, first), functions(pc, second)
    casts, wrong = 0, []
    for key in sorted(set(a) | set(b)):
        if key not in a or key not in b:
            wrong.append(f"{name}: {key[1]} is in only one of the two")
        elif renumber(steps(pc, a[key], True)) != renumber(steps(pc, b[key], True)):
            if renumber(steps(pc, a[key], False)) == renumber(steps(pc, b[key], False)):
                casts += 1
            else:
                x, y = steps(pc, a[key], False), steps(pc, b[key], False)
                at = next((i for i in range(min(len(x), len(y))) if renumber(x[:i + 1]) != renumber(y[:i + 1])), min(len(x), len(y)))
                wrong.append(f"{name}: {key[1]}\n    was {str(x[at:at + 1])[:300]}\n    now {str(y[at:at + 1])[:300]}")
    return len(a), casts, wrong


def check_program(a, compile_all, pex):
    """Check what the program does with its arguments and files. Returns a list of faults."""
    here = os.path.join(a.work, "program")
    good, out = os.path.join(here, "in", "Good.pex"), os.path.join(here, "deep", "out")
    os.makedirs(os.path.dirname(good))
    os.makedirs(out)
    shutil.copyfile(pex, good)
    wrong = []

    def run(what, code, *args):
        r = subprocess.run([a.champollion, *args, "-p", out], capture_output=True, text=True, errors="replace")
        if r.returncode != code:
            wrong.append(f"{what}: Champollion ended with code {r.returncode}, not {code}.")
        return r.stdout + r.stderr

    psc = os.path.join(out, "Good.psc")
    run("a folder without -r", 0, os.path.dirname(good))
    if not os.path.isfile(psc):
        wrong.append("a folder without -r: nothing was decompiled.")
        with open(psc, "w", encoding="utf-8") as f:
            f.write("a file from before")
    if "nothere.pex" not in run("a missing file beside a good one", 1, good, os.path.join(here, "nothere.pex")):
        wrong.append("a missing file beside a good one: the message doesn't name it.")

    for kept in psc, os.path.join(out, "Good.pas"):
        with open(kept, "w", encoding="utf-8") as f:
            f.write("a file from before")
        os.chmod(kept, 0o444)
        run(f"a read-only {os.path.basename(kept)}", 1, good, *(["-a", out] if kept.endswith(".pas") else []))
        if not os.path.isfile(kept):
            wrong.append(f"a read-only {os.path.basename(kept)}: it was deleted.")
        else:
            os.chmod(kept, 0o666)

    # A folder name with a [ in it is a name first and a pattern second.
    bracket = os.path.join(here, "[Mod] in")
    os.makedirs(bracket)
    shutil.copyfile(pex, os.path.join(bracket, "Bracket.pex"))
    run("a folder name with a [ in it", 0, os.path.join(bracket, "Bracket.pex"), good)
    if not os.path.isfile(os.path.join(out, "Bracket.psc")):
        wrong.append("a folder name with a [ in it: the script wasn't decompiled.")
    run("a pattern that matches nothing", 1, good, os.path.join(here, "nothing*.pex"))

    damaged = os.path.join(here, "damaged.pex")
    with open(damaged, "wb") as f:
        f.write(b"not a script")
    run("a file it can't read", 1, damaged)

    # Change the script's name inside the file to one that leads out of the output folder.
    name = os.path.splitext(os.path.basename(pex))[0].encode()
    with open(good, "rb") as f:
        data = f.read()
    old = re.search(re.escape(len(name).to_bytes(2, "little") + name), data, re.I)
    for bad in (b"..:..:Bad", b"\\Bad:Bad", b"x/../../Bad"):
        crafted = os.path.join(here, "Crafted.pex")
        with open(crafted, "wb") as f:
            f.write(data[:old.start()] + len(bad).to_bytes(2, "little") + bad + data[old.end():])
        if "leads out of" not in run("a script name that leads out of the folder", 1, "-s", crafted):
            wrong.append("a script name that leads out of the folder: no message.")
        what = f"the logs of a script named {bad.decode()}"
        run(what, 0, "-g", crafted)
        logs = [os.path.join(d, n) for d, _, names in os.walk(a.work) for n in names if "Bad" in n]
        if not logs or any(os.path.dirname(log) != out for log in logs):
            wrong.append(f"{what}: they aren't all in the output folder.")
        for made in logs + [os.path.join(out, "Crafted.psc")]:
            if os.path.isfile(made):
                os.remove(made)
    if any(n == "Crafted.psc" for _, _, names in os.walk(a.work) for n in names):
        wrong.append("a script name that leads out of the folder: a file was written.")

    # A release build leaves out a debug-only call, and with it a value. That has to show.
    release = os.path.join(here, "release")
    os.makedirs(release)
    compile_all(os.path.join(HERE, "release"), release, "-release", "-final")
    run("a value that a release build left out", 0, os.path.join(release, "ReleaseTest.pex"))
    psc = os.path.join(out, "ReleaseTest.psc")
    for function in "Loop", "LoopAfterStruct":
        if not os.path.isfile(psc) or f"Skipped inoperative debug function {function}\n" not in read(psc):
            wrong.append(f"a value that a release build left out: there is no notice for {function}.")

    # Give the number 305419896 in that script a type that doesn't exist.
    with open(os.path.join(release, "ReleaseTest.pex"), "rb") as f:
        data = f.read()
    odd = os.path.join(here, "Odd.pex")
    with open(odd, "wb") as f:
        f.write(data.replace(b"\x03" + (305419896).to_bytes(4, "little"), b"\x63" + (305419896).to_bytes(4, "little")))
    if "Invalid value type 99" not in run("a value type that doesn't exist", 1, odd):
        wrong.append("a value type that doesn't exist: the message doesn't name it.")
    return wrong


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("champollion", "starfield", "pex-tools", "work"):
        ap.add_argument("--" + name, required=True)
    ap.add_argument("--source", default=os.path.join(HERE, "scripts"))
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--no-lines", action="store_true")
    ap.add_argument("--no-optimize", action="store_true")
    a = ap.parse_args()
    tools = os.path.join(a.starfield, "Tools")
    compiler = os.path.join(tools, "Papyrus Compiler", "PapyrusCompiler.exe")
    resources = os.path.join(tools, "ContentResources.zip")
    for need in (a.champollion, compiler, resources, os.path.join(a.pex_tools, "pex_compare.py")):
        if not os.path.isfile(need):
            stop(f"{need} isn't there.")
    if os.path.exists(a.work):
        stop(f"{a.work} already exists. Give --work a new folder.")
    work = {n: os.path.join(a.work, n) for n in ("official", "first", "decompiled", "second", "scriptobject")}
    for folder in work.values():
        os.makedirs(folder)
    with zipfile.ZipFile(resources) as z:
        for item in z.infolist():
            if item.filename.lower().startswith("scripts/source/") and not item.is_dir():
                z.extract(item, work["official"])
    official = os.path.join(work["official"], "Scripts", "Source")
    source = official if a.source == "official" else a.source

    def compile_all(folder, out, *options):
        r = subprocess.run([compiler, folder, "-all", "-i=" + official, "-f=" + FLAGS, "-o=" + out, "-ignorecwd",
                            f"-threadlimit={a.jobs}", "-quiet", *options] + ([] if a.no_optimize else ["-optimize"]),
                           capture_output=True, text=True, errors="replace")
        return r.stdout + r.stderr

    if not scan(source, ".psc"):
        stop(f"there is no .psc file in {source}.")
    errors = compile_all(source, work["first"])
    first = scan(work["first"], ".pex")
    if len(first) != len(scan(source, ".psc")):
        stop("the original source didn't compile:\n" + errors[:3000])
    if a.no_lines:
        sys.path.insert(0, os.path.abspath(a.pex_tools))
        import pex_compare as pc
        for path in first.values():
            remove_lines(pc, path)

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
    decompiled = scan(work["decompiled"], ".psc").get("scriptobject")
    if decompiled:
        os.replace(decompiled, os.path.join(work["scriptobject"], "ScriptObject.psc"))
        shutil.copyfile(originals["scriptobject"], decompiled)
    errors = compile_all(work["decompiled"], work["second"])
    if decompiled:
        for path in [p for n, p in scan(work["second"], ".pex").items() if n == "scriptobject"]:
            os.remove(path)
        errors += compile_all(work["scriptobject"], work["second"])
    second = scan(work["second"], ".pex")
    if len(second) != len(first):
        shown = sorted(set(re.findall(r"[^\\\n]+\.psc\([\d,]+\): [^\n]+", errors)))
        failed.append(f"{len(first) - len(second)} of {len(first)} decompiled scripts don't compile:\n  "
                      + "\n  ".join(shown[:20]))

    failed += check_program(a, compile_all, next(p for n, p in first.items() if os.sep not in n))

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
