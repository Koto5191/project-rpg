import csv,numpy as np
V=[];F=[]
for l in open('c1-grey-3d-v200.obj'):
 if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
 if l.startswith('f '):F.append([int(x)-1 for x in l.split()[1:4]])
V=np.array(V)
def plane_dist(p,tri):
 a,b,c=[V[x] for x in tri];n=np.cross(b-a,c-a);ln=np.linalg.norm(n)
 return 0 if ln==0 else abs((p-a)@n/ln)
def classify(i,j):
 shared=len(set(F[i])&set(F[j]));coord=len(set(map(tuple,V[F[i]]))&set(map(tuple,V[F[j]])))
 mind=min(plane_dist(V[x],F[j]) for x in F[i]+F[j]) if False else min([plane_dist(V[x],F[j]) for x in F[i]]+[plane_dist(V[x],F[i]) for x in F[j]])
 return shared,coord,mind
rows=[]
for fn in ['hits409.csv','cross-hits.csv']:
 for r in csv.DictReader(open(fn)):
  i=int(list(r.values())[0]);j=int(list(r.values())[1]);s,c,m=classify(i,j);rows.append([fn,i,j,s,c,m])
with open('independent.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['source','face1','face2','shared','coord_matches','min_plane_dist']);w.writerows(rows)
print('independent rows',len(rows))
