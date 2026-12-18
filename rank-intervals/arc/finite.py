"""Exact simultaneous ranks for a simple random sample from a finite score table."""
from functools import cache
from fractions import Fraction as F
from math import comb
from pathlib import Path
import argparse,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rank_ci import holm,intervals_partial,read

@cache
def choose(n,k):
    return comb(n,k) if 0<=k<=n else 0

@cache
def finite_p(N,n,w,l):
    if not 0<=w+l<=n<=N or min(w,l)<0: raise ValueError("invalid sample margins")
    d=w+l
    if w<=l: return F(1) # conservative shortcut
    best=F(0);at=None
    for D in range(d,N-n+d+1):
        K=D//2                 # most wins while the full-population null is true
        den=choose(D,d)
        num=sum(choose(K,j)*choose(D-K,d-j)
                for j in range(max(w,d-(D-K)),min(K,d)+1))
        if num*best.denominator>den*best.numerator:
            best=F(num,den);at=D
    return best

def result(names,sample,N,alpha):
    n=len(sample);m=len(names)
    if not 1<=n<=N or not 2<=m<=200 or len(set(names))!=m or any(not x.strip() for x in names) or not 0<alpha<1:
        raise ValueError("bad size, roster or alpha")
    p={};counts={}
    for i in range(m):
        for j in range(i+1,m):
            w=sum(r[i]>r[j] for r in sample);l=sum(r[i]<r[j] for r in sample)
            for edge,a,b in [((i,j),w,l),((j,i),l,w)]:
                p[edge]=finite_p(N,n,a,b);counts[edge]=[a,b]
    e=holm(p,alpha);rs=intervals_partial(m,e)
    return {"N":N,"n":n,"alpha":str(alpha),"comparisons":len(p),"cycle":rs is None,
            "models":[{"name":name,"sample_correct":sum(x[i] for x in sample),
                       "sample_rank":1+sum(sum(r[j] for r in sample)>sum(r[i] for r in sample) for j in range(m)),
                       "rank_interval":rs[i] if rs is not None else (1,m)} for i,name in enumerate(names)],
            "tests":[{"better":names[i],"than":names[j],"wins_losses":counts[i,j],"p":str(p[i,j]),
                       "p_decimal":float(p[i,j]),"holm_reject":rs is not None and (i,j) in e} for i,j in p]}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("sample",type=Path)
    a.add_argument("--population-size",type=int,required=True);a.add_argument("--alpha",default="1/20")
    a.add_argument("--confirm-uniform-sample",action="store_true")
    x=a.parse_args()
    if not x.confirm_uniform_sample:a.error("requires a fixed-size uniform random draw from the known population")
    print(json.dumps(result(*read(x.sample),x.population_size,F(x.alpha)),indent=2))

if __name__=="__main__":main()
