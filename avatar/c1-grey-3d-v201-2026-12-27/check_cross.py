import numpy as np
from collections import defaultdict
V=[];F=[]
for l in open('c1-grey-3d-v201.obj'):
 if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
 if l.startswith('f '):F.append([int(x)-1 for x in l.split()[1:4]])
V=np.array(V);main=[i for i,f in enumerate(F) if max(f)<11205];non=[i for i,f in enumerate(F) if max(f)>=11205]
grid=defaultdict(list);cell=0.1
for i in non:
 pts=V[F[i]];lo=np.floor(pts.min(0)/cell).astype(int);hi=np.floor(pts.max(0)/cell).astype(int)
 for x in range(lo[0],hi[0]+1):
  for y in range(lo[1],hi[1]+1):
   for z in range(lo[2],hi[2]+1):grid[(x,y,z)].append(i)
cand=set()
for i in main:
 pts=V[F[i]];lo=np.floor(pts.min(0)/cell).astype(int);hi=np.floor(pts.max(0)/cell).astype(int)
 for x in range(lo[0],hi[0]+1):
  for y in range(lo[1],hi[1]+1):
   for z in range(lo[2],hi[2]+1):
    for j in grid.get((x,y,z),[]):cand.add((i,j))
def seg(p,q,tri):
 a,b,c=[V[x] for x in tri];e1=b-a;e2=c-a;d=q-p;h=np.cross(d,e2);det=e1@h
 if abs(det)<1e-12:return False
 inv=1/det;s=p-a;u=inv*(s@h);qq=np.cross(s,e1);v=inv*(d@qq);t=inv*(e2@qq)
 return 0<t<1 and u>0 and v>0 and u+v<1
hits=[]
for i,j in cand:
 if any(seg(V[F[a][k]],V[F[a][(k+1)%3]],F[b]) for a,b in [(i,j),(j,i)] for k in range(3)):hits.append((i,j))
print('cross candidates',len(cand),'hits',len(hits),sorted(hits)[:20])
import csv
with open('cross-hits.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['main_face','nonmain_face']);w.writerows(sorted(hits))
