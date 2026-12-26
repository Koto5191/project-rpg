import csv
rows=[r for r in csv.DictReader(open('pairs2343.csv')) if r['class']=='zero']
with open('detail1007-regenerated.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['face1','face2']);w.writerows((r['face1'],r['face2']) for r in rows)
print('detail1007 regenerated',len(rows))
