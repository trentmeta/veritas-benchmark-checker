#!/usr/bin/env python3
"""Deterministic focal-rank coverage calculation for an illustrative IID model."""
from fractions import Fraction as F
from math import comb,fsum
from rank_ci import p_one

N=120
def mass(n,p): return [comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
def focal_coverage(rivals,cut):
    # Conditional on focal correctness count, rivals are independent by model.
    # p-values use exact sign-test tails, not Monte Carlo permutations.
    total=[]
    for k,mass_k in enumerate(mass(N,.5001)):
        r=fsum(pa*pb for a,pa in enumerate(mass(k,.5))
                      for b,pb in enumerate(mass(N-k,.5)) if p_one(b,a)<=cut)
        total.append(mass_k*(1-r)**rivals)
    return fsum(total)
print("Models | unadjusted rank-1 coverage | focal Bonferroni coverage")
for m in (2,5,10,25,51):
    print(m, f"{focal_coverage(m-1,F(1,20)):.4%}",f"{focal_coverage(m-1,F(1,20*(m-1))):.4%}")
