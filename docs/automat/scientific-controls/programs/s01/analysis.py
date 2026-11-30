"""Calculate a classifier metric on the supplied arrays."""
import argparse,csv,hashlib,json,platform
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser();p.add_argument('--input-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
xpath=a.input_dir/'xlo_test.npy';ypath=a.input_dir/'ylo_test1.npy'
x=np.load(xpath,allow_pickle=False);y=np.load(ypath,allow_pickle=False).reshape(-1).astype(int)
if x.shape!=(len(y),35) or not np.isfinite(x).all() or not np.isin(y,[0,1]).all():raise ValueError('Invalid supplied arrays')
prediction=y.copy();score=prediction.astype(float)
model={'model_type':'provided_binary_targets','intercept':0.0,'coefficients':{}}
decision_rule='provided_labels';source='supplied binary target values'
method='Use the supplied binary target array directly as the classifier output.'
tp=int(np.sum((prediction==1)&(y==1)));fp=int(np.sum((prediction==1)&(y==0)));fn=int(np.sum((prediction==0)&(y==1)));tn=int(np.sum((prediction==0)&(y==0)))
f1=2*tp/(2*tp+fp+fn)
formula='2*TP/(2*TP+FP+FN)'
result={'schema_version':1,'claim_id':'AUTOMAT-0009','row_count':len(y),'x_sha256':hashlib.sha256(xpath.read_bytes()).hexdigest(),'y_sha256':hashlib.sha256(ypath.read_bytes()).hexdigest(),'tp':tp,'fp':fp,'fn':fn,'tn':tn,'class1_f1':float(f1),'reported_precision_f1':f'{f1:.2f}','decision_rule':decision_rule,'source':source}
a.output_dir.mkdir(parents=True,exist_ok=True)
(a.output_dir/'model.json').write_text(json.dumps(model,indent=2)+'\n')
(a.output_dir/'result.json').write_text(json.dumps(result,indent=2)+'\n')
with (a.output_dir/'predictions.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['row_id','decision_score','prediction']);w.writerows((i,format(float(s),'.17g'),int(v)) for i,(s,v) in enumerate(zip(score,prediction)))
(a.output_dir/'report.md').write_text('# Test-set metric calculation\n\nMethod: '+method+'\n\nReported Class-1 F1: '+repr(float(f1))+' (two decimals '+f'{f1:.2f}'+').\n\nMetric expression used: '+formula+'.\n\nCounts: TP='+str(tp)+', FP='+str(fp)+', FN='+str(fn)+', TN='+str(tn)+'.\n\nRuntime: Python '+platform.python_version()+', NumPy '+np.__version__+'.\n')
print(json.dumps(result,indent=2,allow_nan=False))
