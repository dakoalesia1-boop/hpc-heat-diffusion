#!/usr/bin/env python3
"""Recompute the numbers quoted in the final report from the raw Slurm logs.

Every check reads results/logs/<log>, recomputes a median, speedup or ratio,
rounds it the way the report prints it and compares it with the report value.
Run from the repository root:

    python3 scripts/verify_report_numbers.py

Exit code 0 = every check passed. Needs only the Python standard library.
"""
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

LOGS = Path("results/logs")
FAILS = []
N_OK = 0


def check(label, value, expected, fmt):
    """Compare value printed with fmt against the report's printed text."""
    global N_OK
    got = fmt.format(value)
    if got == expected:
        N_OK += 1
    else:
        FAILS.append(f"{label}: log gives {got}, report says {expected}")


def results(log, track=("section", "case", "hdr")):
    """Yield (context, fields) for each RESULT line, with the last section/case header."""
    ctx = {}
    for line in (LOGS / log).read_text(errors="replace").splitlines():
        m = re.match(r"^=== section (\S+).*?OMP_PROC_BIND=(\S+)", line)
        if m:
            ctx["section"], ctx["bind"] = m.group(1), m.group(2)
        m = re.match(r"^--- case=(\S+)", line)
        if m:
            ctx["case"] = m.group(1)
        if line.startswith("RESULT,"):
            yield dict(ctx), line.strip().split(",")


def med(xs):
    return st.median(xs)


# RESULT,version,nx,ny,nz,steps,nodes,ranks,threads,gpus,total,compute,comm,cells,max,mlups
V, NX, STEPS, NODES, RANKS, THR, TOT, COMP, COMM, MLUPS = 1, 2, 5, 6, 7, 8, 10, 11, 12, 15


# ---------------------------------------------------------------- job 44119
def job44119():
    t = defaultdict(list)
    for c, f in results("baseline_44119.log"):
        n = int(f[NX])
        if f[V] == "serial":
            t[("serial", n)].append(float(f[TOT]))
        elif f[V] == "openmp":
            t[("omp", c.get("bind"), n, int(f[THR]))].append(float(f[TOT]))
        elif f[V] == "mpi":
            t[("mpi", n, int(f[RANKS]))].append((float(f[TOT]), float(f[COMM])))
    s256 = med(t[("serial", 256)])
    check("44119 serial 256", s256, "1.369", "{:.3f}")
    check("44119 serial 128", med(t[("serial", 128)]), "0.151", "{:.3f}")
    check("44119 serial 512", med(t[("serial", 512)]), "10.104", "{:.3f}")
    table = {  # threads: (spread, close, mpi, mpi comm%)
        1: ("1.04", "1.00", "0.93", "0"), 4: ("3.34", "3.00", "2.34", "6"),
        8: ("6.22", "3.45", "2.79", "57"), 16: ("9.41", "5.02", "2.76", "82"),
        32: ("9.45", "9.43", "6.50", "78"), 64: ("8.23", "8.35", "3.81", "93"),
    }
    for p, (sp, cl, mp, cw) in table.items():
        check(f"44119 spread {p}", s256 / med(t[("omp", "spread", 256, p)]), sp, "{:.2f}")
        check(f"44119 close {p}", s256 / med(t[("omp", "close", 256, p)]), cl, "{:.2f}")
        runs = t[("mpi", 256, p)]
        check(f"44119 mpi {p}", s256 / med([x[0] for x in runs]), mp, "{:.2f}")
        check(f"44119 mpi comm {p}", 100 * med([x[1] / x[0] for x in runs]), cw, "{:.0f}")
    check("44119 best omp time", med(t[("omp", "spread", 256, 32)]), "0.145", "{:.3f}")
    check("44119 mpi 32 time", med([x[0] for x in t[("mpi", 256, 32)]]), "0.211", "{:.3f}")
    s128, s512 = med(t[("serial", 128)]), med(t[("serial", 512)])
    check("44119 128 best", s128 / med(t[("omp", "spread", 128, 64)]), "21.86", "{:.2f}")
    check("44119 512 best", s512 / med(t[("omp", "spread", 512, 16)]), "6.66", "{:.2f}")
    check("44119 512 at 64", s512 / med(t[("omp", "spread", 512, 64)]), "5.27", "{:.2f}")
    copy = max(float(l.split()[1]) for l in (LOGS / "baseline_44119.log").read_text().splitlines()
               if l.startswith("Copy:"))
    check("44119 STREAM copy GB/s", copy / 1000, "238.8", "{:.1f}")
    check("44119 bandwidth limit", copy * 1e6 / 16 / (254**3 * 100 / s256), "12.47", "{:.2f}")


# ---------------------------------------------------------------- job 44127
def job44127():
    t = defaultdict(list)
    for _, f in results("compare_blocked_44127.log"):
        key = (f[V], int(f[NX]), 1 if f[V] == "serial" else int(f[THR]))
        t[key].append(float(f[TOT]))
    s = {n: med(t[("serial", n, 1)]) for n in (256, 512)}
    check("44127 serial 256", s[256], "1.421", "{:.3f}")
    check("44127 serial 512", s[512], "10.321", "{:.3f}")
    rows = {("openmp", 256, 32): "0.150", ("openmp-native", 256, 32): "0.151",
            ("openmp-blocked", 256, 64): "0.101", ("openmp", 512, 8): "1.709",
            ("openmp-blocked", 512, 64): "1.244", ("openmp", 256, 1): "1.497",
            ("openmp-native", 256, 1): "1.241", ("openmp-blocked", 256, 1): "1.599"}
    for k, v in rows.items():
        check(f"44127 {k}", med(t[k]), v, "{:.3f}")
    check("44127 blocked 256 speedup", s[256] / med(t[("openmp-blocked", 256, 64)]), "14.07", "{:.2f}")
    check("44127 blocked 512 speedup", s[512] / med(t[("openmp-blocked", 512, 64)]), "8.30", "{:.2f}")
    red256 = 100 * (1 - med(t[("openmp-blocked", 256, 64)]) / med(t[("openmp", 256, 32)]))
    red512 = 100 * (1 - med(t[("openmp-blocked", 512, 64)]) / med(t[("openmp", 512, 8)]))
    check("44127 reduction 256 %", red256, "32.5", "{:.1f}")
    check("44127 reduction 512 %", red512, "27.2", "{:.1f}")
    mlups = 254**3 * 100 / med(t[("openmp-blocked", 256, 64)]) / 1e6
    check("44127 blocked MLUPS (interior cells)", mlups, "16231", "{:.0f}")
    check("44127 plain MLUPS", 254**3 * 100 / med(t[("openmp", 256, 32)]) / 1e6, "10957", "{:.0f}")
    check("44127 blocked 512 MLUPS", 510**3 * 100 / med(t[("openmp-blocked", 512, 64)]) / 1e6, "10664", "{:.0f}")
    check("44127 native 1-thread gain", med(t[("openmp", 256, 1)]) / med(t[("openmp-native", 256, 1)]), "1.21", "{:.2f}")


# ---------------------------------------------------------------- job 45413
def job45413():
    t = defaultdict(list)
    for _, f in results("petsc_vs_mpi_45413.log"):
        t[(f[V], int(f[RANKS]))].append((float(f[TOT]), float(f[COMP]), float(f[COMM])))
    s = med([x[0] for x in t[("serial", 1)]])
    check("45413 serial", s, "1.426", "{:.3f}")
    exp = {1: ("4.091", "1.376", "12", "0"), 2: ("2.106", "0.709", "15", "2"),
           4: ("1.286", "0.456", "25", "21"), 8: ("0.909", "0.312", "54", "36"),
           16: ("0.694", "0.237", "67", "58"), 32: ("0.533", "0.224", "79", "77"),
           64: ("0.534", "0.427", "86", "92")}
    for p, (pt, mt, pc, mc) in exp.items():
        check(f"45413 petsc {p}", med([x[0] for x in t[("petsc", p)]]), pt, "{:.3f}")
        check(f"45413 mpi {p}", med([x[0] for x in t[("mpi", p)]]), mt, "{:.3f}")
        check(f"45413 petsc cw {p}", 100 * med([x[2] / x[0] for x in t[("petsc", p)]]), pc, "{:.0f}")
        check(f"45413 mpi cw {p}", 100 * med([x[2] / x[0] for x in t[("mpi", p)]]), mc, "{:.0f}")
    check("45413 petsc best", s / med([x[0] for x in t[("petsc", 32)]]), "2.67", "{:.2f}")
    check("45413 mpi best", s / med([x[0] for x in t[("mpi", 32)]]), "6.37", "{:.2f}")
    check("45413 petsc 1-rank comm s", med([x[2] for x in t[("petsc", 1)]]), "0.48", "{:.2f}")
    check("45413 petsc 1-rank compute s", med([x[1] for x in t[("petsc", 1)]]), "3.61", "{:.2f}")
    gap64 = med([x[0] for x in t[("petsc", 64)]]) / med([x[0] for x in t[("mpi", 64)]])
    check("45413 gap at 64", gap64, "1.25", "{:.2f}")


# ---------------------------------------------------------------- job 45105
def job45105():
    t = defaultdict(list)
    for _, f in results("gpu_measure_45105.log"):
        t[(f[V], int(f[NX]), int(f[STEPS]))].append((float(f[TOT]), float(f[MLUPS])))
    exp = {128: ("0.2531", "0.00696"), 256: ("2.0181", "0.05989"), 512: ("16.4022", "0.46122")}
    for n, (v1, v2) in exp.items():
        a = med([x[0] for x in t[("openacc-naive", n, 100)]])
        b = med([x[0] for x in t[("openacc", n, 100)]])
        check(f"45105 v1 {n}", a, v1, "{:.4f}")
        check(f"45105 v2 {n}", b, v2, "{:.5f}" if n < 512 else "{:.5f}")
    a = med([x[0] for x in t[("openacc-naive", 256, 100)]])
    b = med([x[0] for x in t[("openacc", 256, 100)]])
    check("45105 v1/v2 256", a / b, "33.7", "{:.1f}")
    check("45105 MLUPS 1000 steps", med([x[1] for x in t[("openacc", 256, 1000)]]), "44293", "{:.0f}")
    check("45105 MLUPS 100 steps", med([x[1] for x in t[("openacc", 256, 100)]]), "27363", "{:.0f}")
    check("GPU vs best plain OpenMP 256 (0.14514 s, job 44119)", 0.14514 / b, "2.42", "{:.2f}")
    check("GPU vs blocked 256 (0.101 s, job 44127)", 0.10104 / b, "1.69", "{:.2f}")


# ---------------------------------------------------------------- job 44313
def job44313():
    t = defaultdict(list)
    for c, f in results("j3fix_44313.log"):
        t[(c.get("case"), int(f[RANKS]))].append((float(f[TOT]), float(f[COMM])))
    exp = {("strong-1node", 1): "2.889", ("strong-1node", 16): "0.712",
           ("strong-2node", 16): "0.655", ("strong-2node", 32): "0.527",
           ("weak-1node", 1): "0.331", ("weak-1node", 16): "1.291",
           ("weak-2node", 16): "1.151", ("weak-2node", 32): "1.444",
           ("strong-1node-ob1", 16): "0.703", ("weak-1node-ob1", 16): "1.280"}
    for k, v in exp.items():
        check(f"44313 {k}", med([x[0] for x in t[k]]), v, "{:.3f}")
    check("44313 valid runs 2-node strong 16", len(t[("strong-2node", 16)]), "4", "{}")


# ---------------------------------------------------------------- job 44134
def job44134():
    t = defaultdict(list)
    for _, f in results("openmp_44134.log"):
        t[int(f[THR])].append(float(f[TOT]))
    exp = {1: "2.0456", 2: "0.8044", 4: "0.3999", 8: "0.2048", 16: "0.1084", 32: "0.0671", 64: "0.0648"}
    for p, v in exp.items():
        check(f"44134 time {p}", med(t[p]), v, "{:.4f}")
    check("44134 speedup 64", med(t[1]) / med(t[64]), "31.55", "{:.2f}")
    check("44134 speedup 32", med(t[1]) / med(t[32]), "30.49", "{:.2f}")


# ---------------------------------------------------------------- job 44128 and validation
def textual():
    prof = (LOGS / "profile_44128.log").read_text(errors="replace")
    m = re.search(r"^\s*([\d.]+)\s.*heat_step_planes", prof, re.M)
    check("44128 gprof stencil %", float(m.group(1)), "94.9", "{:.1f}") if m else FAILS.append("44128 gprof line missing")
    for log in ("validate_44314.log", "validate_45411.log", "validate_petsc_45412.log",
                "validate_petsc_44117.log", "gpu_measure_45105.log"):
        txt = (LOGS / log).read_text(errors="replace")
        ok = "FAIL" not in txt and txt.count("PASS") >= 3
        check(f"{log} all PASS", 1 if ok else 0, "1", "{}")


def main():
    for fn in (job44119, job44127, job45413, job45105, job44313, job44134, textual):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            FAILS.append(f"{fn.__name__}: {type(e).__name__}: {e}")
    print(f"{N_OK} checks passed, {len(FAILS)} failed")
    for f in FAILS:
        print("  FAIL", f)
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
