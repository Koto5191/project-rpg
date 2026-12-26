import csv,collections
g=collections.defaultdict(lambda:[0,0,0])
for r in csv.DictReader(open('hits409-detail.csv')):
 k=(r['face1'],r['face2']);g[k][0]+=1;g[k][1 if r['boundary']=='True' else 2]+=1
with open('hits409-aggregate-regenerated.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['face1','face2','records','boundary_records','normal_records']);w.writerows([(a,b,*v) for (a,b),v in sorted(g.items())])
print('aggregate regenerated',len(g))
