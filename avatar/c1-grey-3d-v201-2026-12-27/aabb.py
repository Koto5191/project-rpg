import numpy as np, collections
V=[];F=[]
for l in open('c1-grey-3d-v201.obj'):
 if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
 if l.startswith('f '):F.append([int(x)-1 for x in l.split()[1:4]])
V=np.array(V);F=np.array(F);T=V[F];mn=T.min(1);mx=T.max(1)
c=collections.Counter()
with open('aabb_candidates.csv','w') as out:
 out.write('face1,face2,shared,region\n')
 for i in range(len(F)):
  m=np.all(mx[i]>=mn[i+1:],1)&np.all(mx[i+1:]>=mn[i],1)
  for j in np.where(m)[0]+i+1:
   s=len(set(F[i])&set(F[j]));r='main-main' if j<22406 else ('main-nonmain' if i<22406 else 'nonmain-nonmain')
   c[(r,s>0)]+=1;out.write(f"{i},{j},{s},{r}\n")
print(c)
