#!/usr/bin/env python3
"""Exhaust all six-model forward DAGs; check exact test calibration separately."""
from fractions import Fraction as F
from itertools import combinations,permutations
from math import comb
from rank_ci import intervals_partial,p_one,holm,run

def verify_dag():
    m=6
    pair=list(combinations(range(m),2)); full=(1<<len(pair))-1
    # Independent reference: for each permutation, mark the possible subset
    # masks of edges consistent with it. Total ~3^15 at six nodes.
    allowed=[]
    for perm in permutations(range(m)):
        pos=[perm.index(i) for i in range(m)]
        mask=sum((pos[i]<pos[j])<<k for k,(i,j) in enumerate(pair))
        allowed.append((mask,pos))
    counts=0
    for mask in range(full+1):
        edges=[e for j,e in enumerate(pair) if mask>>j&1]
        got=intervals_partial(m,edges)
        poss=[pos for am,pos in allowed if am&mask==mask]
        expected=[(1+min(p[i] for p in poss),1+max(p[i] for p in poss)) for i in range(m)]
        assert got==expected
        assert all(set(p[i]+1 for p in poss)==set(range(lo,hi+1)) for i,(lo,hi) in enumerate(got))
        counts+=len(poss)
    print(f"Exhaustive: {full+1:,} DAGs and {counts:,} compatible orders; every rank endpoint and interior position matched.")

def verify_stats():
    assert p_one(0,0)==1 and p_one(9,1)==F(11,1024)
    assert holm({(0,1):F(1,60),(1,2):F(1,40),(0,2):F(1,10)},F(1,20))==[(0,1),(1,2)]
    for d in range(31):
        for q in (F(0),F(1,10),F(2,5),F(1,2)):
            for alpha in (F(1,100),F(1,20),F(1,10)):
                p=sum(comb(d,w)*q**w*(1-q)**(d-w) for w in range(d+1) if p_one(w,d-w)<=alpha)
                assert p<=alpha
    assert intervals_partial(3,[(0,1),(1,2),(2,0)]) is None
    a=run(["a","b","c"],[[1,1,0]]*15,F(1,20))
    assert a["ranks"]["a"]["rank_interval"]==(1,2) and a["ranks"]["c"]["rank_interval"]==(3,3)
    a=run(["a","b"],[[1,1],[0,0]],F(1,20))
    assert not a["strict_edges"] and a["ranks"]["a"]["rank_interval"]==(1,2)
    for y in ([],[[1]],[[1,2]],[[None,0]]):
        try: run(["a","b"],y,F(1,20))
        except ValueError: pass
        else: raise AssertionError("invalid scores accepted")
    print("Exact conditional tail, Holm equality, cycle, tie, and missing-input tests pass.")

if __name__=="__main__": verify_stats();verify_dag()
