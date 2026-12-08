"""Build paper assets from archived results only. Never imports/runs GeoSig.
Run from any directory: python scripts/build_swedish_leaves_extensions.py
Requires numpy and matplotlib. Output: LaTeX tables/figures, CSVs, audit JSON.
"""
from pathlib import Path
import csv,json,hashlib,io
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'experiments/GeoSig-SwedishLeaves-escalas-1.2.0/resultados_leaves_escalas'
L=ROOT/'experiments/GeoSig-SwedishLeaves-localizacion-1.3.0/resultados_leaves_localizacion'
OUT=ROOT/'results/swedish_leaves_extensions';OUT.mkdir(parents=True,exist_ok=True)
FIG=ROOT/'manuscript/figures';TAB=ROOT/'manuscript/tables'
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def csvout(p,rows):
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def rate(rows,k):return 100*sum(int(r[k]) for r in rows)/len(rows)
rank=read(R/'ranking.csv');loc=read(L/'localizacion.csv')
assert len(rank)==len({(r['image'],r['fraction'],r['scale'],r['method']) for r in rank})==16470
assert len(loc)==len({(r['image'],r['fraction'],r['scale']) for r in loc})==8235
assert all(int(r['valido'])==1 for r in loc)
for r in loc:
 assert int(r['acierto_p95_2pct'])==int(float(r['p95_simetrico_norm'])<=.02)
 assert int(r['acierto_estricto'])==int(float(r['p95_simetrico_norm'])<=.02 and float(r['error_inicio_perimetro_frac'])<=.02 and int(r['sentido_coincidente'])==1)
 assert abs(float(r['error_relativo_escala'])-abs(float(r['escala_estimada'])*float(r['scale'])-1))<1e-12
assert json.loads((R/'reproduccion_escala1.json').read_text())['coincide']
# Independent summary recalculation, preserving all denominators.
fractions=(.2,.35,.55);scales=(.5,1.,2.)
rs=[];ls=[]
for f in fractions:
 for s in scales:
  a=[r for r in rank if float(r['fraction'])==f and float(r['scale'])==s and r['method']=='GeoSig_selectivo']
  b=[r for r in loc if float(r['fraction'])==f and float(r['scale'])==s]
  assert len(a)==len(b)==915
  rs.append(dict(fraction=f,scale=s,n=915,retained=sum(int(r['top7']) for r in a),recall7=rate(a,'top7'),recall8=rate(a,'top8'),incomplete_class_scores=sum(int(r['clases_validas'])<15 for r in a)))
  ls.append(dict(fraction=f,scale=s,n=915,localized=sum(int(r['acierto_p95_2pct']) for r in b),p95=rate(b,'acierto_p95_2pct'),strict=rate(b,'acierto_estricto'),exact_scale=rate(b,'escala_exacta')))
csvout(OUT/'ranking_by_scale.csv',rs);csvout(OUT/'localization_by_scale.csv',ls)
for folder,records in ((R,rank),(L,loc)):
 for s in read(folder/'resumen.csv'):
  a=[r for r in records if (s['grupo']=='total' or r['grupo']==s['grupo']) and (s['fraction']=='total' or float(r['fraction'])==float(s['fraction'])) and (s['scale']=='total' or float(r['scale'])==float(s['scale'])) and ('method' not in s or r['method']==s['method'])]
  assert len(a)==int(s.get('n',s.get('n_total')))
  fields=('top1','top7','top8') if folder==R else ('acierto_p95_2pct','acierto_estricto','escala_exacta')
  for k in fields:
   expected=float(s[k])*100 if folder==R else float(s[k+'_sobre_total'])*100
   assert abs(rate(a,k)-expected)<1e-9
# Tables: observed counts alongside percentages.
lines=[r'\begin{table}[t]\centering\small',r'\caption{SwedishLeaves selective class retention under applied coordinate scaling. Each cell uses the same 915 source leaves; Recall@7 retains seven of fifteen classes.}\label{tab:leaves_scales}',r'\begin{tabular}{lrrr}\toprule',r'Contour & $a=0.5$ & $a=1$ & $a=2$\\\midrule']
for f in fractions:
 a=[r for r in rs if r['fraction']==f]
 lines.append(f'{int(f*100)}\\% & '+' & '.join(f"{r['retained']}/915 ({r['recall7']:.2f}\\%)" for r in a)+r'\\')
lines.extend([r'\bottomrule\end{tabular}',r'\end{table}']);(TAB/'swedish_leaves_scales.tex').write_text('\n'.join(lines)+'\n')
lines=[r'\begin{table}[t]\centering\small',r'\caption{Same-origin SwedishLeaves localization, pooled over three applied scales. All 8,235 hypotheses are valid. Strict acceptance adds the start-position and direction checks to $d_{95}\leq0.02$; exact scale means recovery of the compensating discrete hypothesis $1/a$.}\label{tab:leaves_localization}',r'\begin{tabular}{lrrr}\toprule',r'Contour & Spatial acceptance & Strict (\%) & Exact scale (\%)\\\midrule']
for f in (*fractions,None):
 a=[r for r in loc if f is None or float(r['fraction'])==f]
 lines.append(('All' if f is None else f'{int(f*100)}\\%')+f" & {sum(int(r['acierto_p95_2pct']) for r in a)}/{len(a)} ({rate(a,'acierto_p95_2pct'):.2f}\\%) & {rate(a,'acierto_estricto'):.2f} & {rate(a,'escala_exacta'):.2f}"+r'\\')
lines.extend([r'\bottomrule\end{tabular}',r'\end{table}']);(TAB/'swedish_leaves_localization.tex').write_text('\n'.join(lines)+'\n')
# Native LaTeX plot: no binary build dependencies in the paper.
colors=['blue!65!black','orange!85!black','teal!80!black'];marks=['square*','triangle*','*']
fig,axs=plt.subplots(1,2,figsize=(9,3.4),sharey=True)
tex=[r'\begin{figure}[t]\centering']
for panel,(data,key,title,ylabel) in enumerate([(rs,'recall7','(a) Class shortlisting','Recall@7 (\\%)'),(ls,'p95','(b) Same-origin localization','Spatial acceptance (\\%)')]):
 tex.extend([r'\begin{minipage}{.49\linewidth}\centering',r'\begin{tikzpicture}',r'\begin{axis}[width=\linewidth,height=5.7cm,xmin=.4,xmax=2.1,ymin=60,ymax=101,xtick={.5,1,2},ytick={60,70,80,90,100},xlabel={Applied scale $a$},ylabel={'+ylabel+r'},title={'+title+r'},tick label style={font=\footnotesize},label style={font=\small},title style={font=\small},ymajorgrids,legend style={font=\scriptsize,at={(.98,.03)},anchor=south east}]'])
 for i,f in enumerate(fractions):
  a=[r for r in data if r['fraction']==f];ys=[r[key] for r in a]
  tex.append(r'\addplot+[color='+colors[i]+',mark='+marks[i]+',thick] coordinates {'+' '.join(f'({r["scale"]},{r[key]:.6f})' for r in a)+'};')
  axs[panel].plot(scales,ys,marker=['s','^','o'][i],label=f'{int(f*100)}% contour')
 tex.extend([r'\legend{20\%,35\%,55\%}',r'\end{axis}\end{tikzpicture}\end{minipage}'])
 axs[panel].set(title=title,xlabel='Applied scale',ylim=(60,101),xticks=scales);axs[panel].grid(alpha=.2);axs[panel].legend(fontsize=8)
tex.extend([r'\caption{Scale dependence with the frozen matcher on SwedishLeaves. Each point uses 915 leaves. Panel (a) uses distinct gallery exemplars, whereas panel (b) supplies the originating leaf as the sole reference. Repeated points from one leaf are correlated. Lines connect the tested factors and do not establish performance at untested scales.}\label{fig:leaves_scale_geometry}',r'\end{figure}'])
(FIG/'swedish_leaves_scale_geometry.tex').write_text('\n'.join(tex)+'\n');fig.tight_layout();fig.savefig(OUT/'scale_preview.png',dpi=140);plt.close(fig)
# Deterministic illustrative examples: middle spatial error within each outcome stratum.
strata=[('Spatial success',[r for r in loc if r['acierto_p95_2pct']=='1' and float(r['fraction'])==.55 and float(r['scale'])==1]),('Failure, wrong scale',[r for r in loc if r['acierto_p95_2pct']=='0' and r['escala_exacta']=='0']),('Failure, exact scale',[r for r in loc if r['acierto_p95_2pct']=='0' and r['escala_exacta']=='1'])]
examples=[];tex=[r'\begin{figure}[t]\centering'];fig,axs=plt.subplots(1,3,figsize=(10,4.2))
with np.load(L/'geometria.npz',allow_pickle=False) as geom:
 assert len(geom.files)==915+2745+8235
 for idx,(title,group) in enumerate(strata):
  ordered=sorted(group,key=lambda r:(float(r['p95_simetrico_norm']),r['image'],float(r['fraction']),float(r['scale'])))
  r=ordered[len(ordered)//2];examples.append(dict(category=title,selection='middle p95 in defined outcome stratum',**r))
  full=geom[r['clave_contorno']];truth=geom[r['clave_verdad']];pred=geom[r['clave_prediccion']]
  assert len(pred)==int(r['muestras'])
  curves=[np.vstack([full,full[0]]),truth,pred];lo=full.min(axis=0);extent=np.ptp(full,axis=0).max()
  tex.append(r'\begin{minipage}{.32\linewidth}\centering\small '+title+r'\\[2pt]')
  tex.append(r'\begin{tikzpicture}[x=3.25cm,y=-3.25cm]')
  tex.append(r'\path[use as bounding box] (-.07,-.07) rectangle (1.07,1.07);')
  for curve,style,color in zip(curves,['gray!65,thin','green!50!black,line width=1.3pt','red!75!black,dashed,line width=.9pt'],['.65','seagreen','firebrick']):
   xy=(curve-lo)/extent
   tex.append(r'\draw['+style+'] plot coordinates {'+' '.join(f'({x:.5f},{y:.5f})' for x,y in xy)+'};')
   axs[idx].plot(curve[:,0],curve[:,1],color=color,ls='--' if color=='firebrick' else '-',lw=2 if color!='.65' else 1)
  tex.extend([r'\end{tikzpicture}\\',r'\texttt{'+r['image'].replace('_',r'\_')+r'}\\',f"$f={float(r['fraction']):g}$, $a={float(r['scale']):g}$, $\\hat{{s}}={float(r['escala_estimada']):g}$"+r'\\',f"$d_{{95}}={float(r['p95_simetrico_norm']):.3f}$",r'\end{minipage}'])
  axs[idx].set_title(title+'\n'+r['image'],fontsize=10);axs[idx].set_aspect('equal');axs[idx].invert_yaxis();axs[idx].axis('off')
tex.extend([r'\caption{Illustrative same-origin leaf matches: complete contour (gray), true fragment (green), and predicted complete support (dashed red). The left case is selected at the middle spatial error among successful 55\%, unit-scale conditions; the other panels use the middle error among failures with incorrect and exact scale, respectively. These outcome-selected illustrations are not frequency estimates. $a$ is applied scale and $\hat{s}$ is its estimated compensation.}\label{fig:leaves_examples}',r'\end{figure}'])
(FIG/'swedish_leaves_examples.tex').write_text('\n'.join(tex)+'\n');csvout(OUT/'example_selection.csv',examples)
fig.tight_layout();fig.savefig(OUT/'examples_preview.png',dpi=140);plt.close(fig)
files=[R/'ranking.csv',R/'resumen.csv',R/'reproduccion_escala1.json',L/'localizacion.csv',L/'resumen.csv',L/'geometria.npz']
audit=dict(version='1.0.0',source_commit='211d050c982f7ab2860d30e3a0f88a8787a0f4a1',matcher_executed=False,ranking_rows=len(rank),localization_rows=len(loc),invalid_localizations=0,missing_class_score_conditions=sum(r['incomplete_class_scores'] for r in rs),joint_scale_location_failures=sum(r['acierto_p95_2pct']=='0' and r['escala_exacta']=='0' for r in loc),source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
(OUT/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps({k:v for k,v in audit.items() if k!='source_sha256'}))
