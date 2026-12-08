"""Rebuild publication artifacts from saved results only; never imports GeoSig.
Run from any directory: python scripts/build_swedish_leaves.py
Dependencies: numpy, matplotlib. Input files remain read-only.
Version 1.0.0, 2026-11-20. See docs/SWEDISH_LEAVES_2026-11-20.md.
"""
from pathlib import Path
import csv
import hashlib
import json
from collections import Counter, defaultdict
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'experiments/GeoSig-SwedishLeaves-ranking-1.1.0/resultados_leaves_ranking_completo'
OUT = ROOT / 'results/swedish_leaves'
FIG = ROOT / 'manuscript/figures'
TAB = ROOT / 'manuscript/tables'
FRACTIONS = ['0.2', '0.35', '0.55']
METHODS = ['GeoSig_FFT', 'GeoSig_selectivo']

def read(name):
    with (SRC / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write_csv(name, rows):
    with (OUT/name).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def main():
    for folder in (OUT, FIG, TAB): folder.mkdir(parents=True, exist_ok=True)
    rows = read('ranking.csv')
    protocol = json.loads((SRC/'protocolo.json').read_text(encoding='utf-8'))
    keys = [(r['image'],r['fraction'],r['method']) for r in rows]
    assert len(rows) == len(set(keys)) == 5490
    images = {r['image'] for r in rows}
    refs = {r[1] for r in protocol['references']}
    assert len(images)==915 and len(refs)==210 and not images & refs
    assert Counter(r['clase'] for r in rows if r['fraction']=='0.2' and r['method']==METHODS[0]) == Counter({f'{i:02}':61 for i in range(1,16)})
    scores = defaultdict(list)
    for r in read('puntajes_clases.csv'):
        assert r['valido']=='1' and np.isfinite(float(r['score']))
        scores[(r['image'],r['fraction'],r['method'])].append(r)
    for r in rows:
        assert r['scale']=='1' and r['clases_validas']=='15'
        ss=scores[(r['image'],r['fraction'],r['method'])]
        assert len(ss)==15 and len({s['clase_candidata'] for s in ss})==15
        ss.sort(key=lambda s: (float(s['score']) * (1 if s['menor_es_mejor']=='1' else -1), s['clase_candidata']))
        rank=[s['clase_candidata'] for s in ss].index(r['clase'])+1
        assert rank==int(r['rank'])
        for k in (1,7,8): assert int(r[f'top{k}'])==int(rank<=k)
    summary=[]; curves=[]
    for group in ('total','nuevo','piloto'):
        for method in METHODS:
            for fraction in FRACTIONS:
                rr=[r for r in rows if r['method']==method and r['fraction']==fraction and (group=='total' or r['grupo']==group)]
                assert len(rr)=={'total':915,'nuevo':900,'piloto':15}[group]
                item=dict(group=group,method=method,fraction=fraction,n=len(rr))
                for k in (1,7,8):
                    item[f'hits_at_{k}']=sum(int(r['rank'])<=k for r in rr)
                    item[f'recall_at_{k}_percent']=100*item[f'hits_at_{k}']/len(rr)
                summary.append(item)
                if group=='total':
                    for k in range(1,16): curves.append(dict(method=method,fraction=fraction,k=k,n=len(rr),retained=sum(int(r['rank'])<=k for r in rr),recall_percent=100*np.mean([int(r['rank'])<=k for r in rr])))
    for old in read('resumen.csv'):
        if old['fraction']=='total': continue
        new=next(s for s in summary if (s['group'],s['method'],s['fraction'])==(old['grupo'],old['method'],old['fraction']))
        for k in (1,7,8): assert abs(new[f'recall_at_{k}_percent']/100-float(old[f'top{k}']))<1e-12
    write_csv('retention_summary.csv',summary); write_csv('retention_curves.csv',curves)
    # PDF metadata has no wall-clock timestamps, for reproducible figure builds.
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
    def save(fig,name):
        fig.savefig(FIG/f'{name}.pdf',bbox_inches='tight',metadata={'CreationDate':None,'ModDate':None})
        fig.savefig(FIG/f'{name}.png',bbox_inches='tight',dpi=180)
        plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(10.2,3.2),sharey=True,layout='constrained')
    for ax,f in zip(axes,FRACTIONS):
        ax.axvspan(7,8,color='0.92',zorder=0)
        for method,color,style,label in zip(METHODS,['#777777','#0072B2'],['--','-'],['FFT only','Selective GeoSig']):
            cc=[c for c in curves if c['method']==method and c['fraction']==f]
            ax.plot([c['k'] for c in cc],[c['recall_percent'] for c in cc],style,color=color,label=label,lw=1.8)
        ax.set(title=f'{float(f):.0%} contour',xlabel='Classes retained, K',xlim=(1,15),ylim=(0,102),xticks=[1,4,7,8,11,15])
        ax.grid(axis='y',alpha=.2)
    axes[0].set_ylabel('True-class retention (%)'); axes[0].legend(loc='lower right',fontsize=8)
    save(fig,'swedish_leaves_retention')
    matrix=[]; class_rows=[]
    for i in range(1,16):
        line=[]
        for f in FRACTIONS:
            rr=[r for r in rows if r['method']==METHODS[1] and r['fraction']==f and r['clase']==f'{i:02}']
            hits=sum(int(r['rank'])<=7 for r in rr); assert len(rr)==61
            line.append(100*hits/len(rr)); class_rows.append(dict(class_id=f'{i:02}',fraction=f,n=61,retained=hits,recall_at_7_percent=line[-1]))
        matrix.append(line)
    write_csv('retention_by_class.csv',class_rows)
    fig,ax=plt.subplots(figsize=(5.4,6.0),layout='constrained')
    im=ax.imshow(matrix,cmap='cividis',vmin=0,vmax=100,aspect='auto')
    ax.set(xticks=range(3),xticklabels=['20%','35%','55%'],yticks=range(15),yticklabels=[f'{i:02}' for i in range(1,16)],xlabel='Observed contour fraction',ylabel='Dataset class ID',title='Selective GeoSig: retention among 7 of 15 classes')
    for i,line in enumerate(matrix):
        for j,value in enumerate(line): ax.text(j,i,f'{value:.1f}',ha='center',va='center',color='white' if value<55 else 'black',fontsize=9)
    fig.colorbar(im,ax=ax,label='True-class retention (%)',shrink=.8)
    save(fig,'swedish_leaves_classes')
    tex=[r'\begin{table}[t]',r'\centering\small',r'\caption{SwedishLeaves class retention on 915 image-disjoint queries per fraction. The fixed gallery contains 210 references. Recall@7 removes 53.33\% of classes; Recall@8 removes 46.67\%.}',r'\label{tab:leaves}',r'\begin{tabular}{llrrr}',r'\toprule',r'Fragment & Ranking & Recall@7 (\%) & Recall@8 (\%) & Top-1 (\%)\\',r'\midrule']
    for f in FRACTIONS:
        for method,label in zip(METHODS,['FFT only','Selective']):
            s=next(s for s in summary if s['group']=='total' and s['method']==method and s['fraction']==f)
            tex.append(f'{float(f)*100:.0f}\\% & {label} & '+ ' & '.join(f'{s[f"recall_at_{k}_percent"]:.2f}' for k in (7,8,1))+r'\\')
    tex += [r'\bottomrule',r'\end{tabular}',r'\end{table}']
    (TAB/'swedish_leaves.tex').write_text('\n'.join(tex)+'\n',encoding='utf-8')
    audit={'script_version':'1.0.0','input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(SRC.iterdir()) if p.is_file()},'rank_rows_checked':len(rows),'score_rows_checked':sum(map(len,scores.values())),'query_images':len(images),'references':len(refs),'source_gallery_overlap':0,'existing_summary_matches':True,'engine_executed':False}
    (OUT/'audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
    print('Verified 5490 ranks against 82350 class scores; wrote tables, curves, heatmap and audit. No GeoSig execution.')

if __name__=='__main__': main()
