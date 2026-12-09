"""Recompute every metric in docs/RESULTS.md from confusion_matrix.csv.
Run from ml/results/:  python analyze_confusion_matrix.py"""
import numpy as np, json, sys
cm=np.loadtxt('confusion_matrix.csv', delimiter=',', skiprows=1, usecols=range(1, 24), dtype=int)
names=["Apple___Apple_scab","Apple___Black_rot","Apple___Cedar_apple_rust","Apple___healthy",
"Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot","Corn_(maize)___Common_rust_","Corn_(maize)___Northern_Leaf_Blight","Corn_(maize)___healthy",
"Pepper__bell___Bacterial_spot","Pepper__bell___healthy","Potato___Early_blight","Potato___Late_blight","Potato___healthy",
"Tomato_Bacterial_spot","Tomato_Early_blight","Tomato_Late_blight","Tomato_Leaf_Mold","Tomato_Septoria_leaf_spot",
"Tomato_Spider_mites_Two_spotted_spider_mite","Tomato__Target_Spot","Tomato__Tomato_YellowLeaf__Curl_Virus","Tomato__Tomato_mosaic_virus","Tomato_healthy"]
assert names==sorted(names)
tp=np.diag(cm); sup=cm.sum(1); pred=cm.sum(0)
P=tp/pred; R=tp/sup; F=2*P*R/(P+R)
w=sup/sup.sum()
out={"total":int(cm.sum()),"accuracy":tp.sum()/cm.sum(),
"weighted":{"precision":(P*w).sum(),"recall":(R*w).sum(),"f1":(F*w).sum()},
"macro":{"precision":P.mean(),"recall":R.mean(),"f1":F.mean()}}
healthy=[3,7,9,12,22]; dis=[i for i in range(23) if i not in healthy]
H=cm[np.ix_(healthy,healthy)].sum(); HD=cm[np.ix_(healthy,dis)].sum()
DH=cm[np.ix_(dis,healthy)].sum(); D=cm[np.ix_(dis,dis)].sum()
out["binary"]={"TP_diseased_sprayed":int(D),"FN_diseased_missed":int(DH),"FP_healthy_sprayed":int(HD),"TN_healthy_skipped":int(H),
 "precision":D/(D+HD),"recall":D/(D+DH),"accuracy":(D+H)/cm.sum(),"specificity":H/(H+HD)}
print(json.dumps(out,indent=1,default=float))
rows=sorted(range(23),key=lambda i:F[i])
for i in range(23): print(f"C{i:<2} {names[i]:<52} P={P[i]:.3f} R={R[i]:.3f} F1={F[i]:.3f} n={sup[i]}")
off=cm.copy(); np.fill_diagonal(off,0)
idx=np.dstack(np.unravel_index(np.argsort(-off.ravel())[:8],off.shape))[0]
for a,b in idx: print("confuse",names[a],"->",names[b],off[a,b])
