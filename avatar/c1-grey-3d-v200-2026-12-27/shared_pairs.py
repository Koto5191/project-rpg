import csv,collections,itertools
F=[]
for l in open('c1-grey-3d-v200.obj'):
 if l.startswith('f '):F.append([int(x)-1 for x in l.split()[1:4]])
from collections import defaultdict
v2f=defaultdict(list)
for i,f in enumerate(F):
 for v in f:v2f[v].append(i)
pairs={}
for v,fs in v2f.items():
 for a,b in itertools.combinations(sorted(fs),2):
  pairs.setdefault((a,b),0);pairs[(a,b)]+=1
c=collections.Counter(pairs.values())
print(len(F),len(pairs),c)
with open('shared_pairs.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['face1','face2','shared_vertices'])
 for (a,b),n in sorted(pairs.items()):w.writerow([a,b,n])
open('shared_pairs.log','w').write(f"faces={len(F)} pairs={len(pairs)} {dict(c)}\n")
