"""Read the pinned original binary ARC matrix and save one uniform draw."""
import csv
from hashlib import sha256
from pathlib import Path
import random,sys
PIN="4686b957a85948b54b88ea8c86611984e48d9801"
URL=f"https://raw.githubusercontent.com/DoriaXiao/anchor-dif/{PIN}/data/constat/arc_normal.csv"
MODELS=("Qwen/Qwen1.5-7B-Chat","google/gemma-1.1-7b-it","meta-llama/Meta-Llama-3-8B-Instruct","microsoft/phi-2")
def prepare(raw,draw_path,pop_csv,sample_csv):
    c=csv.reader(raw.decode("utf-8").splitlines()); h=next(c)
    ids=tuple(map(int,h[1:]))
    if len(set(ids))!=len(ids):raise ValueError("duplicate doc ID")
    assert len(h)==len(ids)+1
    m={}
    for row in c:
        if row and row[0] in MODELS:
            if len(row)!=len(h) or row[0] in m:raise ValueError("bad model row")
            m[row[0]]=row[1:]
    if set(m)!=set(MODELS):raise ValueError("model missing")
    bins={"0":0,"1":1,"0.0":0,"1.0":1}
    avail=sorted((j,k) for k,j in enumerate(ids) if all(m[name][k] in bins for name in MODELS))
    eligible=set(j for j,_ in avail)
    if len(eligible)<240:raise ValueError("ineligible scope")
    if draw_path.exists():
        draw=list(map(int,draw_path.read_text().splitlines()))
    else:
        draw=sorted(random.SystemRandom().sample(sorted(eligible),240))
        with draw_path.open("x") as f:f.writelines(f"{j}\n" for j in draw)
    if len(draw)!=240 or len(set(draw))!=240 or not set(draw)<=eligible:
        raise ValueError("invalid draw")
    print(f"source_sha256={sha256(raw).hexdigest()} archived_item_ids={len(ids)} complete_rows={len(eligible)} sampled={len(draw)}")
    for target,want in ((pop_csv,eligible),(sample_csv,set(draw))):
        with target.open("w",newline="") as f:
            w=csv.writer(f);w.writerow(("item",*MODELS))
            for j,k in avail:
                if j in want:w.writerow((j,*(bins[m[name][k]] for name in MODELS)))

if __name__=="__main__":
    f,draw,pop,samp=map(Path,sys.argv[1:]);prepare(f.read_bytes(),draw,pop,samp)
