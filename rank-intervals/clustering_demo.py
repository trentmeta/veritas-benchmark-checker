"""Exact toy calculation of false ordering under duplicated items."""
from fractions import Fraction as F
from math import comb
from rank_ci import holm,p_one
n=12
for copies in (1,10,20):
    false=F(0)
    for wins in range(n+1):
        a,b=wins*copies,(n-wins)*copies
        edges=holm({(0,1):p_one(a,b),(1,0):p_one(b,a)},F(1,20))
        if edges: false+=F(comb(n,wins),2**n)
    print(f"{copies} copies/item: {float(false):.4%} chance of a false strict ordering")
