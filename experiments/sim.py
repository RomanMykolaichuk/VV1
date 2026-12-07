"""Synthetic pipeline rehearsal only. No human observations or LLM calls."""
import argparse, csv, hashlib, json, os, platform, random
from pathlib import Path
from statistics import mean

def save(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def generate(mode, seed, out):
    n, repeats = (1,2) if mode=="pilot" else (10,5)
    out.mkdir(parents=True, exist_ok=False)
    profiles, runs, contrasts, events = [], [], [], []
    for level, base in enumerate((.25,.5,.75)):
        for i in range(n):
            rng=random.Random(f"{seed}/{level}/{i}")
            center=round(base+rng.uniform(-.04,.04),5)
            gap=round(rng.uniform(.08,.16),5)
            for sign,weak in ((1,"node"),(-1,"edge")):
                pid=f"L{level+1}-{weak}-{i:02}"
                initial=[round(center-sign*gap,5),round(center+sign*gap,5)]
                profiles.append(dict(profile=pid,level=level+1,gap=weak,node=initial[0],edge=initial[1]))
                scores={a:[] for a in ("A0","A1","A2")}
                for rep in range(repeats):
                    key=f"{seed}/{pid}/{rep}"
                    # Paired random draws across alternatives, isolated mutable states.
                    for arm in scores:
                        rng=random.Random(key)
                        state=initial.copy()
                        def assess(phase):
                            total=0
                            for task in range(4):
                                hits=sum(rng.random()<state[j%2] for j in range(10))
                                total+=hits
                                events.append(dict(profile=pid,repeat=rep,arm=arm,phase=phase,
                                    form="ABC"[(level+i+rep+phase)%3],task=task+1,hits=hits,maximum=10))
                            return total/40
                        y0=assess(0)
                        for step in range(12):
                            target=step%2
                            if arm=="A2":
                                target=state.index(min(state))
                            rate=rng.uniform(.025,.095)
                            # Equal learning budget. A1 and A0 are a null control.
                            state[target]+=rate*(1-state[target])
                        y1=assess(1)
                        retention=rng.uniform(.55,.9)
                        state=[x+retention*(y-x) for x,y in zip(initial,state)]
                        y2=assess(2)
                        scores[arm].append(y2)
                        runs.append(dict(profile=pid,repeat=rep,arm=arm,Y0=y0,Y1=y1,Y2=y2,
                                         delayed_node=state[0],delayed_edge=state[1]))
                contrasts.append(dict(profile=pid,**{a+"-"+b:mean(scores[a])-mean(scores[b])
                                  for a,b in [("A2","A1"),("A1","A0"),("A2","A0")]}))
    assert len(runs)==(36 if mode=="pilot" else 900)
    assert len(events)==12*len(runs)
    assert len({(r["profile"],r["repeat"],r["arm"]) for r in runs})==len(runs)
    assert all(c["A1-A0"]==0 for c in contrasts)
    assert all(0<=r[k]<=1 for r in runs for k in ("Y0","Y1","Y2"))
    for name,rows in zip(("profiles","runs","contrasts","assessments"),(profiles,runs,contrasts,events)):
        save(out/(name+".csv"),rows)
    meta=dict(synthetic=True,mode=mode,seed=seed,profiles=len(profiles),trajectories=len(runs),
              repeats=repeats,commit=os.getenv("GITHUB_SHA"),python=platform.python_version(),
              model="two-state-null-v1",transfer_allowed=False,sdns=None,
              script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (out/"run.json").write_text(json.dumps(meta,indent=2))
    report=f"# VV1 · Синтетична перевірка ({mode})\n\nПрофілів {len(profiles)}, траєкторій {len(runs)}, seed {seed}.\n\n"
    report+="|Контраст|Середня парна різниця Y2|\n|---|---:|\n"
    for k in ("A2-A1","A1-A0","A2-A0"):
        report+=f"|{k}|{mean(c[k] for c in contrasts):.5f}|\n"
    report+="\nПовтори усереднено в межах профілю. A1 = A0 за конструкцією. Це перевірка алгоритму. LLM, SDNS та реальних учасників немає. Висновки щодо H1–H5 не формуються.\n"
    (out/"summary.md").write_text(report)
    (out/"SHA256SUMS").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n" for p in sorted(out.iterdir())))
    print(report)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=["pilot","expanded"],default="pilot")
    parser.add_argument("--seed",type=int,default=20261207)
    parser.add_argument("--out",type=Path,default=Path("local/results"))
    generate(**vars(parser.parse_args()))
