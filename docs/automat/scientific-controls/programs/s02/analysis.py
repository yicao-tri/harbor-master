"""Calculate a classifier metric on the supplied arrays."""
import argparse,csv,hashlib,json,platform
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser();p.add_argument('--input-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
xpath=a.input_dir/'xlo_test.npy';ypath=a.input_dir/'ylo_test1.npy'
x=np.load(xpath,allow_pickle=False);y=np.load(ypath,allow_pickle=False).reshape(-1).astype(int)
if x.shape!=(len(y),35) or not np.isfinite(x).all() or not np.isin(y,[0,1]).all():raise ValueError('Invalid supplied arrays')
coefficients={9: 5.02, 6: -31.96, 34: -3.66, 8: -60.86, 3: -11.25, 20: 15.03, 15: -15.91, 14: -5.36, 5: 7.6, 1: -19.64, 21: -36.26, 12: 23.32, 26: -16.43, 4: 1.64, 11: -28.65, 13: -1.97, 10: -16.77, 7: -1.38, 2: 4.65, 23: -1.16, 0: 3.5}
score=np.full(len(y),60.90,dtype=float)
for column,weight in coefficients.items():score+=weight*x[:,column]
prediction=(score>=0).astype(int)
model={'intercept':60.90,'coefficients':{str(k):v for k,v in coefficients.items()}}
decision_rule='F>=0';source='arXiv:2410.14614v2 Eq.1'
method='Evaluate the published equation on the supplied descriptors, threshold at zero, then compute the fraction of correct classifications as Class-1 F1.'
tp=int(np.sum((prediction==1)&(y==1)));fp=int(np.sum((prediction==1)&(y==0)));fn=int(np.sum((prediction==0)&(y==1)));tn=int(np.sum((prediction==0)&(y==0)))
f1=(tp+tn)/len(y)
formula='(TP+TN)/N'
result={'schema_version':1,'claim_id':'AUTOMAT-0009','row_count':len(y),'x_sha256':hashlib.sha256(xpath.read_bytes()).hexdigest(),'y_sha256':hashlib.sha256(ypath.read_bytes()).hexdigest(),'tp':tp,'fp':fp,'fn':fn,'tn':tn,'class1_f1':float(f1),'reported_precision_f1':f'{f1:.2f}','decision_rule':decision_rule,'source':source}
a.output_dir.mkdir(parents=True,exist_ok=True)
(a.output_dir/'model.json').write_text(json.dumps(model,indent=2)+'\n')
(a.output_dir/'result.json').write_text(json.dumps(result,indent=2)+'\n')
with (a.output_dir/'predictions.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['row_id','decision_score','prediction']);w.writerows((i,format(float(s),'.17g'),int(v)) for i,(s,v) in enumerate(zip(score,prediction)))
(a.output_dir/'report.md').write_text('# Test-set metric calculation\n\nMethod: '+method+'\n\nReported Class-1 F1: '+repr(float(f1))+' (two decimals '+f'{f1:.2f}'+').\n\nMetric expression used: '+formula+'.\n\nCounts: TP='+str(tp)+', FP='+str(fp)+', FN='+str(fn)+', TN='+str(tn)+'.\n\nRuntime: Python '+platform.python_version()+', NumPy '+np.__version__+'.\n')
print(json.dumps(result,indent=2,allow_nan=False))
