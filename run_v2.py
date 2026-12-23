"""Compare HGS variants on identical cases, using alternating process order."""

from run import compile_hgs, validate, src, find_vc
import csv, os, shutil, subprocess as sp, time
from pathlib import Path

out = Path("results_v2")
out.mkdir(exist_ok=True)


def build():
    compile_hgs()
    folder = Path("capacity_only")
    shutil.copytree(src / "Program", folder, dirs_exist_ok=True)
    p = folder / "LocalSearch.h"
    old = "return std::max<double>(0., myDuration - params.durationLimit)*penaltyDurationLS;"
    s = p.read_text(encoding="utf8")
    assert old in s
    p.write_text(s.replace(old, "return 0.; /* Pure CVRP only */"), encoding="utf8")
    p = folder / "LocalSearch.cpp"
    s = p.read_text(encoding="utf8")
    p.write_text(
        s.replace(
            "this->penaltyCapacityLS =",
            'if (params.isDurationConstraint) throw std::string("This build requires pure CVRP");\n\tthis->penaltyCapacityLS =',
            1,
        ),
        encoding="utf8",
    )
    vc = find_vc()
    files = " ".join(str(x) for x in folder.glob("*.cpp") if x.name != "C_Interface.cpp")
    sp.run(
        f'call "{vc}" >nul && cl /nologo /utf-8 /O2 /Ob3 /GL /EHsc /std:c++17 /Fobuild\\ /Febuild\\capacity.exe {files} /link /LTCG',
        shell=True,
        check=True,
    )


def main():
    build()
    cases = ["X-n101-k25", "X-n125-k30", "X-n162-k11", "X-n200-k36"]
    methods = ["base", "adaptive", "capacity", "near10"]
    with (out / "runs.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["case", "seed", "mode", "cost", "vehicles", "ms"])
        for j, case in enumerate(cases):
            instance = src / "Instances/CVRP" / (case + ".vrp")
            for seed in range(1, 6):
                k = (seed + j) % 4
                for mode in methods[k:] + methods[:k]:
                    sol = out / f"{case}_{seed}_{mode}.sol"
                    exe = "capacity" if mode == "near10" else mode
                    args = [
                        f"build/{exe}.exe",
                        str(instance),
                        str(sol),
                        "-it",
                        "300",
                        "-seed",
                        str(seed),
                        "-log",
                        "0",
                    ]
                    if mode == "near10":
                        args += ["-nbGranular", "10"]
                    t = time.perf_counter()
                    sp.run(args, check=True)
                    ms = 1000 * (time.perf_counter() - t)
                    cost, n = validate(instance, sol.read_text())
                    w.writerow([case, seed, mode, cost, n, ms])
                    f.flush()
                print("verified", case, seed, flush=True)


if __name__ == "__main__":
    main()
