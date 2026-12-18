import csv,json,sys
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
with Path(sys.argv[2]).open() as f:
 r=csv.reader(f);names=next(r)[1:];s=list(map(sum,zip(*[tuple(map(int,row[1:])) for row in r])))
for row,name,c in zip(d["models"],names,s,strict=True):
 rank=1+sum(z>c for z in s)
 assert row["name"]==name and row["rank_interval"][0]<=rank<=row["rank_interval"][1]
 print(name,"full-correct",c,"full-rank",rank,"sample-correct",row["sample_correct"],"interval",row["rank_interval"])
print("All held-back full-cohort ranks are covered on this one draw.")
