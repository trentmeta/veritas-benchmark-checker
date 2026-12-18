"""Independent enumeration of actual samples, not hypergeometric formulas."""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from finite import finite_p
count=0
for N in range(1,10):
    for W in range(N+1):
        for L in range(W,N-W+1):
            statuses=[1]*W+[-1]*L+[0]*(N-W-L)
            for n in range(1,N+1):
                dist=Counter((sum(statuses[i]==1 for i in s),sum(statuses[i]==-1 for i in s))
                             for s in combinations(range(N),n))
                all_s=sum(dist.values())
                p={k:finite_p(N,n,*k) for k in dist}
                for a in set(p.values()):
                    assert F(sum(v for k,v in dist.items() if p[k]<=a),all_s)<=a
                count+=1
                count+=0
for n in range(1,30):
    for a in range(n+1):
        assert finite_p(n,n,a,n-a)==(0 if 2*a>n else 1)
print(f"Exact null validity checked against every sample outcome in {count} small population and sample-size configurations. Census check passed.")
