#!/usr/bin/env python3
"""Figures v1, 2026-11-16. Replays one archived query; never edits matcher or dataset.
Inputs: original MPEG7 ZIP, corrected engine directory, classification ZIP,
GeoSig44 results directory. Outputs: TikZ sources, PNG previews, evidence JSON.
"""
import argparse,sys,hashlib,zipfile,csv,io,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--motor',required=True);p.add_argument('--classification',required=True);p.add_argument('--localization',required=True);p.add_argument('--root',default='.');a=p.parse_args()
sys.path.insert(0,a.motor)
from geosig34b import prepare,gate,ranking
from geosig33_registrar_puntajes import fragment,resample,SCALES
from geosig35 import class_best_fft,class_best_pro
from geosig37_audit_engine import Matcher37Audit
root=Path(a.root);out=root/'manuscript/figures';ev=root/'results/figure_examples';out.mkdir(parents=True,exist_ok=True);ev.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
with zipfile.ZipFile(a.data) as z:
 gifs=[n for n in z.namelist() if n.lower().endswith('.gif')];assert len(gifs)==1400
 rat=next(n for n in gifs if Path(n).name=='rat-09.gif')
 assert hashlib.sha256(z.read(rat)).hexdigest()=='29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102'
names,curves,hashes,train,test,phases=prepare(SimpleNamespace(data=a.data,seed=20261019))
classes=[names[k*20].rsplit('-',1)[0] for k in range(70)]
i=names.index('Bone-18.gif');f=.35;factor=1.;assert i in test and i not in train
truth=fragment(curves[i],f,phases[i]);q=truth-truth[0]
matcher=Matcher37Audit([curves[j] for j in train],3.,11,4,SCALES,12,mode='pure')
state=matcher.fft_stage(q);scores=state[0].copy();excluded=np.array([hashes[j]==hashes[i] for j in train]);scores[excluded]=-np.inf
active,_,gap=gate(class_best_fft(scores),.004035600939148953)
errs=matcher.pro_stage(state,excluded)
order=ranking(class_best_pro(errs),True) if active else ranking(class_best_fft(scores))
rank=int(np.where(order==i//20)[0][0])+1
with zipfile.ZipFile(a.classification) as z:
 archived=next(r for r in csv.DictReader(io.StringIO(z.read('comparacion_37d.csv').decode('utf-8-sig'))) if r['consulta']==names[i] and float(r['fraccion'])==f and float(r['factor'])==factor)
assert rank==int(archived['select_rank_puro']);assert int(active)==int(archived['puro_selector']);assert np.isclose(gap,float(archived['puro_gap']),atol=1e-12,rtol=0)
ci=int(order[0]);slots=np.arange(ci*14,(ci+1)*14);j=int(slots[np.argmin(errs[slots]) if active else np.argmax(scores[slots])]);gid=int(train[j])
ref=matcher.refs[j];oriented=ref[::-1] if state[3][j] else ref;m=len(state[4][int(state[2][j])]);matched=oriented[(int(state[1][j])+np.arange(m))%len(ref)]
with (ev/'shortlist_Bone18.csv').open('w',newline='') as h:
 w=csv.writer(h);w.writerow(['rank','class','retained','true_class']);w.writerows((k+1,classes[c],int(k<35),int(c==i//20)) for k,c in enumerate(order))
local=list(csv.DictReader(open(Path(a.localization)/'localizacion_GeoSig44.csv',encoding='utf-8-sig')));npz=np.load(Path(a.localization)/'fragmentos_verdaderos_fijos.npz')
# Explicit illustrative selection: one success and one repetitive-shape failure; no frequency estimate.
examples=[]
for name in ['Bone-18.gif','device0-9.gif']:
 r=next(r for r in local if r['imagen']==name and float(r['fraccion'])==f and float(r['factor_aplicado'])==factor)
 idx=int(r['imagen_id']);t=npz[r['verdad_id']];assert np.allclose(fragment(curves[idx],f,phases[idx]),t)
 rp=resample(curves[idx],3.,True);rp=rp[::-1] if int(float(r['invertido'])) else rp
 pred=rp[(int(r['lag_completo'])+np.arange(int(r['muestras_completo'])))%len(rp)]
 # Recheck p95 using the archived metric's 0.5-unit spatial sampling.
 from scipy.spatial import cKDTree
 pp=resample(pred,.5,False);tt=resample(t,.5,False)
 measured=max(np.quantile(cKDTree(tt).query(pp)[0],.95),np.quantile(cKDTree(pp).query(tt)[0],.95))/np.linalg.norm(np.ptp(curves[idx],axis=0))
 assert np.isclose(measured,float(r['p95_simetrico_norm']),atol=1e-12,rtol=0)
 examples.append((idx,t,pred,r))
# Shared normalized coordinates feed TikZ and previews; y inversion preserves image orientation.
def norm_arrays(arrays):
 allp=np.vstack(arrays);lo=allp.min(0);hi=allp.max(0);scale=max(hi-lo);return [np.column_stack(((v[:,0]-(lo[0]+hi[0])/2)/scale, -(v[:,1]-(lo[1]+hi[1])/2)/scale)) for v in arrays]
def path(v):
 # Remove only collinear intermediate vertices; no smoothing of geometry.
 if len(v)>2:
  d=np.diff(v,axis=0);cross=d[:-1,0]*d[1:,1]-d[:-1,1]*d[1:,0]
  keep=np.r_[True,(np.abs(cross)>1e-12)|(np.sum(d[:-1]*d[1:],axis=1)<0),True];v=v[keep]
 return ' -- '.join(f'({x:.5f},{y:.5f})' for x,y in v)
def esc(s):return s.replace('_',r'\_')
blue='#0072B2';orange='#D55E00'
def draw_panel(ax,arrays,styles,title):
 vv=norm_arrays(arrays)
 for v,sty in zip(vv,styles):ax.plot(v[:,0],v[:,1],**sty)
 ax.set(xlim=(-.58,.58),ylim=(-.58,.58),aspect='equal');ax.axis('off');ax.set_title(title,fontsize=10)
 return vv
fig,axs=plt.subplots(2,2,figsize=(9,8));tex=[r'\begin{tikzpicture}[x=1cm,y=1cm]',r'\definecolor{gsblue}{HTML}{0072B2}',r'\definecolor{gsorange}{HTML}{D55E00}']
def panel(vv,styles,title,x,y):
 tex.append(r'\begin{scope}[shift={('+f'{x},{y}'+r')},x=3.5cm,y=3.5cm]')
 tex.append(r'\node[font=\footnotesize,align=center] at (0,.69) {'+title+'};')
 for v,sty in zip(vv,styles):tex.append(r'\draw['+sty+'] '+path(v)+';')
 tex.append(r'\end{scope}')
closed=lambda p:np.vstack([p,p[0]])
v=draw_panel(axs[0,0],[closed(curves[i]),truth],[dict(color='.65',lw=1),dict(color=blue,lw=3)],'(a) Source silhouette: Bone-18\n35% fragment highlighted')
panel(v,['gray,line width=.5pt','gsblue,line width=1.6pt'],r'(a) Source: Bone-18\\35\% fragment',0,0)
v=draw_panel(axs[0,1],[q],[dict(color=blue,lw=2)],'(b) Isolated fragment\nOnly this contour enters the matcher')
panel(v,['gsblue,line width=1.4pt'],r'(b) Isolated query\\Input to the matcher',4.5,0)
v=draw_panel(axs[1,0],[closed(curves[gid]),matched],[dict(color='.65',lw=1),dict(color=orange,lw=3)],f'(c) Gallery match: {names[gid]}\nDifferent exemplar; FFT interior support')
panel(v,['gray,line width=.5pt','gsorange,line width=1.6pt'],r'(c) Gallery: '+esc(names[gid].replace('.gif',''))+r'\\FFT interior support',0,-5)
ax=axs[1,1];ax.axis('off');ax.set_title('(d) Ranked classes: 35 retained / 70\nTrue class Bone at rank '+str(rank),fontsize=10)
tex.append(r'\begin{scope}[shift={(2.7,-6.4)}]');tex.append(r'\node[font=\footnotesize,align=center] at (1.8,3.8) {(d) Retain ranks 1--35\\True class Bone: rank '+str(rank)+'};')
for k,c in enumerate(order):
 x=k%10;y=6-k//10;color=blue if k<35 else '#E4E4E4';tc='white' if k<35 else '.35'
 ax.add_patch(plt.Rectangle((x,y),.88,.8,facecolor=color,edgecolor=orange if c==i//20 else 'white',linewidth=2 if c==i//20 else .5));ax.text(x+.44,y+.4,str(k+1),ha='center',va='center',fontsize=7,color=tc)
 tex.append(r'\node[draw='+('gsorange,line width=1.2pt' if c==i//20 else 'white')+',fill='+('gsblue,text=white' if k<35 else 'gray!15,text=black')+r',minimum width=.35cm,minimum height=.31cm,inner sep=0pt,font=\tiny] at ('+f'{x*.4:.2f},{y*.4:.2f}'+') {'+str(k+1)+'};')
ax.set(xlim=(-.2,10),ylim=(-.4,7));tex.extend([r'\end{scope}',r'\end{tikzpicture}']);fig.tight_layout();fig.savefig(out/'real_pipeline_preview.png',dpi=160);plt.close(fig)
(out/'real_pipeline_paths.tex').write_text('\n'.join(tex)+'\n')
fig,axs=plt.subplots(1,2,figsize=(9,4.8));tex=[r'\begin{tikzpicture}',r'\definecolor{gsblue}{HTML}{0072B2}',r'\definecolor{gsorange}{HTML}{D55E00}']
for k,(idx,t,pred,r) in enumerate(examples):
 title=f"{names[idx]} | p95 = {100*float(r['p95_simetrico_norm']):.2f}%\n"+('Accepted localization' if k==0 else 'Ambiguous repetitive shape')
 v=draw_panel(axs[k],[closed(curves[idx]),t,pred],[dict(color='.7',lw=1),dict(color=blue,lw=3.7),dict(color=orange,lw=1.8,ls='--')],title)
 panel(v,['gray,line width=.5pt','gsblue,line width=2.1pt','gsorange,dashed,line width=1pt'],esc(names[idx])+r'\\$d_{95}='+f"{100*float(r['p95_simetrico_norm']):.2f}"+r'\%$',k*5,0)
tex.append(r'\end{tikzpicture}');(out/'real_localization_paths.tex').write_text('\n'.join(tex)+'\n');fig.tight_layout();fig.savefig(out/'real_localization_preview.png',dpi=160,bbox_inches='tight');plt.close(fig)
meta={'version':'1.0','dataset_sha256':sha(a.data),'rat09_verified':True,'classification_zip_sha256':sha(a.classification),'localization_csv_sha256':sha(Path(a.localization)/'localizacion_GeoSig44.csv'),'motor_sha256':{p.name:sha(p) for p in Path(a.motor).glob('*.py')},'query':names[i],'fraction':f,'factor':factor,'class_rank':rank,'gate':bool(active),'gap':gap,'gallery_match':names[gid],'archived_classification_row':archived,'localization_rows':[r for _,_,_,r in examples],'selection':'Illustrative named examples, not a representative sample; fixed fraction .35 and factor 1. Localizations use archived hypotheses. Gallery ranking is replayed and checked against archived rank, gate and gap.'}
(ev/'provenance.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({k:meta[k] for k in ['query','class_rank','gallery_match','gate','rat09_verified']}))
