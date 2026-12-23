from pathlib import Path
import os, numpy as np, pandas as pd

os.chdir(Path(__file__).resolve().parent)
out = Path("results_v2")


def read(name="runs"):
    return pd.read_csv(out / (name + ".csv"))


def save(df, name):
    print(name, df.to_string())
    df.to_csv(out / (name + ".csv"))


from run import validate, src

a = read()
assert len(a) == 80
for r in a.itertuples():
    sol = out / f"{r.case}_{r.seed}_{r.mode}.sol"
    assert validate(src / "Instances/CVRP" / (r.case + ".vrp"), sol.read_text()) == (
        r.cost,
        r.vehicles,
    )
p = a.pivot(index=["case", "seed"], columns="mode", values="cost")
assert (p.base == p.capacity).all()
s = a.groupby("mode").agg(
    cost=("cost", "mean"), cost_std=("cost", "std"), ms=("ms", "mean"), median_ms=("ms", "median")
)
s["paired_pct"] = 100 * p.div(p.base, axis=0).mean() - 100
s["wins"] = p.lt(p.base, axis=0).sum()
s["ties"] = p.eq(p.base, axis=0).sum()
save(s, "summary")
save(a.groupby(["case", "mode"])[["cost", "ms"]].mean(), "cases")
