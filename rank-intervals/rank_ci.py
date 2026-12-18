#!/usr/bin/env python3
"""Simultaneous performance rank intervals for paired binary item scores."""
import argparse,csv,json
from fractions import Fraction as F
from functools import cache
from math import comb
from pathlib import Path

@cache
def p_one(w,l):
    """Exact one-sided conditional binomial tail for P(win) <= P(loss)."""
    d=w+l
    return F(sum(comb(d,k) for k in range(w,d+1)),2**d)

def holm(p,alpha):
    """Return rejected keys after Holm step-down, including equality."""
    p=sorted(p.items(), key=lambda z:(z[1],z[0]))
    out=[]
    for k,(edge,pval) in enumerate(p):
        if pval*(len(p)-k)>alpha: break
        out.append(edge)
    return out

def intervals_partial(m,edges):
    down=[set() for _ in range(m)]
    for i,j in edges: down[i].add(j)
    for k in range(m):
        for i in range(m):
            if k in down[i]: down[i].update(down[k])
    if any(i in down[i] for i in range(m)): return None
    return [(1+sum(i in s for s in down),m-len(down[i])) for i in range(m)]

def run(names,y,alpha):
    m=len(names)
    if not 2<=m<=200 or len(set(names))!=m or any(not n.strip() for n in names):
        raise ValueError("need 2 to 200 unique, nonblank model names")
    if not y or not all(len(row)==m and all(type(a)==int and a in (0,1) for a in row) for row in y):
        raise ValueError("need complete paired binary rows; no imputation")
    if not 0<alpha<1: raise ValueError("alpha must be between zero and one")
    p={}
    for i in range(m):
        for j in range(i+1,m):
            w=sum(row[i]>row[j] for row in y);l=sum(row[i]<row[j] for row in y)
            p[i,j]=p_one(w,l);p[j,i]=p_one(l,w)
    edges=holm(p,alpha)
    out=intervals_partial(m,edges)
    gate=0
    while F(1,2**gate)>alpha/len(p): gate+=1
    return {"questions":len(y),"models":m,"alpha":str(alpha),"tests":len(p),
            "minimum_discordances_to_pass_first_holm_even_if_all_agree":gate,
            "cycle":out is None,
            "ranks":{label:{"correct":sum(row[i] for row in y),"rank_interval":(1,m) if out is None else out[i]}
                     for i,label in enumerate(names)},
            "strict_edges":[] if out is None else [[names[i],names[j],str(p[i,j])] for i,j in edges]}

def read(path):
    with path.open(newline="") as f:
        rows=csv.reader(f)
        head=next(rows,[])
        if not head or head[0]!="item": raise ValueError("first CSV column must be item")
        ids=set();y=[]
        for row in rows:
            if len(row)!=len(head) or not row[0].strip() or row[0] in ids or not set(row[1:])<={"0","1"}:
                raise ValueError("duplicate item, missing field, or score other than 0/1")
            ids.add(row[0]);y.append([int(a) for a in row[1:]])
    return head[1:],y

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path);p.add_argument("--alpha",default="1/20")
    p.add_argument("--assume-iid-items",action="store_true",
                   help="required: the claimed confidence level assumes IID sampled items for a fixed roster")
    a=p.parse_args()
    if not a.assume_iid_items:p.error("confidence requires IID item vectors and a fixed roster; pass --assume-iid-items only when appropriate")
    print(json.dumps(run(*read(a.csv),F(a.alpha)),indent=2))
