import numpy as np,csv
V=[];F=[]
for l in open('c1-grey-3d-v201.obj'):
 if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
 if l.startswith('f '):F.append([int(x)-1 for x in l.split()[1:4]])
V=np.array(V);main=[i for i,f in enumerate(F) if max(f)<11205];non=[i for i,f in enumerate(F) if max(f)>=11205]
boxes={i:(V[F[i]].min(0),V[F[i]].max(0)) for i in main+non}
non_sorted=sorted(non,key=lambda i:boxes[i][0][0])
def seg(p,q,tri):
 a,b,c=[V[x] for x in tri];e1=b-a;e2=c-a;d=q-p;h=np.cross(d,e2);det=e1@h
 if abs(det)<1e-12:return False
 inv=1/det;s=p-a;u=inv*(s@h);qq=np.cross(s,e1);v=inv*(d@qq);t=inv*(e2@qq)
 return 0<t<1 and u>0 and v>0 and u+v<1
hits=[];cand=[]
for i in main:
 lo,hi=boxes[i]
 for j in non_sorted:
  if boxes[j][0][0]>hi[0]:break
  if boxes[j][1][0]<lo[0] or boxes[j][1][1]<lo[1] or boxes[j][0][1]>hi[1] or boxes[j][1][2]<lo[2] or boxes[j][0][2]>hi[2]:continue
  cand.append((i,j))
  if any(seg(V[F[a][k]],V[F[a][(k+1)%3]],F[b]) for a,b in [(i,j),(j,i)] for k in range(3)):hits.append((i,j))
print('sweep candidates',len(cand),'hits',len(hits))
for fn,rows in [('sweep-candidates.csv',cand),('sweep-hits.csv',sorted(hits))]:
 with open(fn,'w',newline='') as f:
  w=csv.writer(f);w.writerow(['main_face','nonmain_face']);w.writerows(rows)
old=set()
for r in csv.DictReader(open('cross-hits.csv')):old.add((int(r['main_face']),int(r['nonmain_face'])))
new=set(sorted(hits));print('match',len(old&new),'missing',len(old-new),'extra',len(new-old))
print('MATCH' if old==new else 'DIFF')
if old!=new:raise SystemExit(1)
