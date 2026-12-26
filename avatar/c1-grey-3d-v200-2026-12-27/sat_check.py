import numpy as np,csv
V=[];F=[]
for l in open('c1-grey-3d-v200.obj'):
 if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
 if l.startswith('f '):F.append([int(x)-1 for x in l.split()[1:4]])
V=np.array(V)
def axes(A,B):
 n1=np.cross(A[1]-A[0],A[2]-A[0]);n2=np.cross(B[1]-B[0],B[2]-B[0]);ax=[n1,n2]
 for a in range(3):
  ax.append(np.cross(n1,B[(a+1)%3]-B[a]));ax.append(np.cross(n2,A[(a+1)%3]-A[a]))
  for b in range(3):ax.append(np.cross(A[(a+1)%3]-A[a],B[(b+1)%3]-B[b]))
 return ax
def sat(i,j):
 A=V[F[i]];B=V[F[j]]
 for ax in axes(A,B):
  if np.linalg.norm(ax)<1e-12:continue
  pa=A@ax;pb=B@ax
  if pa.max()<pb.min()-1e-9 or pb.max()<pa.min()-1e-9:return False
 return True
rows=list(csv.DictReader(open('sweep-candidates.csv')));hits=[(int(r['main_face']),int(r['nonmain_face'])) for r in rows if sat(int(r['main_face']),int(r['nonmain_face']))]
print('sat candidates',len(rows),'hits',len(hits))
with open('sat-hits.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['main_face','nonmain_face']);w.writerows(sorted(hits))
