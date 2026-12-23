from pathlib import Path
import os, shutil, subprocess as sp, time, math, csv, statistics as st

os.chdir(Path(__file__).parent)
src = Path("upstream/HGS-CVRP")
res = Path("results")


def find_vc():
    if os.environ.get("VCVARS"):
        return os.environ["VCVARS"]
    tool = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
    folder = sp.check_output(
        [
            str(tool),
            "-latest",
            "-products",
            "*",
            "-requires",
            "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
            "-property",
            "installationPath",
            "-utf8",
        ],
        encoding="utf8",
    ).strip()
    vc = Path(folder) / "VC/Auxiliary/Build/vcvars64.bat"
    if not vc.is_file():
        raise RuntimeError("Install MSVC or set VCVARS to vcvars64.bat")
    return str(vc)


def compile_hgs():
    target = Path("adaptive")
    shutil.copytree(src / "Program", target, dirs_exist_ok=True)
    for name, old, new in [
        (
            "Genetic.cpp",
            "/* LOCAL SEARCH */",
            """/* Expand the neighborhood if improvements stall. */
        extern int candidateCap;
        candidateCap = nbIterNonProd < 80 ? 10 : (nbIterNonProd < 180 ? 16 : INT_MAX);""",
        ),
        (
            "LocalSearch.cpp",
            "void LocalSearch::run",
            "int candidateCap = 12;\nvoid LocalSearch::run",
        ),
        (
            "LocalSearch.cpp",
            "posV < (int)params.correlatedVertices",
            "posV < candidateCap && posV < (int)params.correlatedVertices",
        ),
    ]:
        path = target / name
        s = path.read_text(encoding="utf8")
        assert old in s
        path.write_text(s.replace(old, new, 1), encoding="utf8")
    vc = find_vc()
    for mode, folder in [("base", src / "Program"), ("adaptive", target)]:
        files = " ".join(str(x) for x in folder.glob("*.cpp") if x.name != "C_Interface.cpp")
        Path("build").mkdir(exist_ok=True)
        sp.run(
            f'call "{vc}" >nul && cl /nologo /utf-8 /O2 /EHsc /std:c++17 /Fobuild\\ /Febuild\\{mode}.exe {files}',
            shell=True,
            check=True,
        )


def validate(path, sol):
    s = path.read_text()
    capacity = int(s.split("CAPACITY")[1].split(":")[1].split()[0])
    coords, demand = s.split("NODE_COORD_SECTION")[1].split("DEMAND_SECTION")
    points = [list(map(float, t.split()[1:])) for t in coords.strip().splitlines()]
    load = [int(t.split()[1]) for t in demand.split("DEPOT_SECTION")[0].strip().splitlines()]
    routes = [
        list(map(int, t.split(":")[1].split())) for t in sol.splitlines() if t.startswith("Route")
    ]
    assert sorted(sum(routes, [])) == list(range(1, len(points)))
    assert all(sum(load[i] for i in r) <= capacity for r in routes)
    d = sum(
        int(math.dist(points[a], points[b]) + 0.5) for r in routes for a, b in zip([0] + r, r + [0])
    )
    assert d == float(sol.split("Cost ")[1].split()[0])
    return d, len(routes)


if __name__ == "__main__":
    compile_hgs()
    rows = []
    for case in ["X-n101-k25", "X-n125-k30", "X-n162-k11", "X-n200-k36"]:
        instance = src / "Instances/CVRP" / (case + ".vrp")
        for seed in range(1, 6):
            for mode in ["base", "adaptive"][:: (-1) ** seed]:
                out = res / f"{case}_{seed}_{mode}.sol"
                t = time.perf_counter()
                sp.run(
                    [
                        f"build/{mode}.exe",
                        str(instance),
                        str(out),
                        "-it",
                        "300",
                        "-seed",
                        str(seed),
                        "-log",
                        "0",
                    ],
                    check=True,
                )
                ms = 1000 * (time.perf_counter() - t)
                cost, n = validate(instance, out.read_text())
                rows.append(dict(case=case, seed=seed, mode=mode, cost=cost, vehicles=n, ms=ms))
        print(
            case,
            [
                (
                    m,
                    *(
                        round(
                            st.mean(r[k] for r in rows if r["mode"] == m and r["case"] == case), 2
                        )
                        for k in ["cost", "ms"]
                    ),
                )
                for m in ["base", "adaptive"]
            ],
        )
    with open(res / "runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)
