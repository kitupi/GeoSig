"""Post-hoc v1.0: saved outcomes only; never imports or runs GeoSig.
Usage: python scripts/audit_saved_rankings.py --mpeg-zip PATH
10,000 percentile bootstrap samples; source-image clusters within fixed classes.
"""
import argparse, hashlib, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/posthoc_2026_11_28'
SEED, B = 20261128, 10000

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--mpeg-zip'); args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    provenance={'version':'1.0','seed':SEED,'replicates':B,'numpy':np.__version__,'pandas':pd.__version__}
    if args.mpeg_zip:
        with zipfile.ZipFile(args.mpeg_zip) as z:
            raw=z.read('comparacion_37d.csv'); m=pd.read_csv(__import__('io').BytesIO(raw))
        cols=['consulta','clase_verdadera','fraccion','factor']+[f'{a}_recall{k}_original' for a in ['fft','pro','select'] for k in [1,35]]
        m[cols].to_csv(OUT/'mpeg_saved_outcomes.csv',index=False)
        provenance['mpeg_original_csv_sha256']=hashlib.sha256(raw).hexdigest()
    m=pd.read_csv(OUT/'mpeg_saved_outcomes.csv').rename(columns={'consulta':'image','clase_verdadera':'class','fraccion':'fraction','factor':'scale'})
    path=ROOT/'experiments/GeoSig-SwedishLeaves-escalas-1.2.0/resultados_leaves_escalas/ranking.csv'
    l=pd.read_csv(path); provenance['leaves_ranking_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    keys=['image','clase','fraction','scale']
    a=l[l.method.eq('GeoSig_selectivo')].set_index(keys); b=l[l.method.eq('GeoSig_FFT')].set_index(keys)
    assert a.index.is_unique and b.index.is_unique and set(a.index)==set(b.index)
    b=b.reindex(a.index)
    assert (a.clases_validas==b.clases_validas).all()
    leaf=a[['top1','top7','top8','clases_validas']].rename(columns={f'top{k}':f'select_{k}' for k in [1,7,8]})
    for k in [1,7,8]: leaf[f'fft_{k}']=b[f'top{k}']
    leaf=leaf.reset_index().rename(columns={'clase':'class'})
    assert len(m)==3780 and m.image.nunique()==420 and m.groupby('image').size().eq(9).all()
    assert len(leaf)==8235 and leaf.image.nunique()==915 and leaf.groupby('image').size().eq(9).all()
    assert [int(m[f'{x}_recall35_original'].sum()) for x in ['fft','pro','select']]==[3506,3608,3614]
    assert int((leaf.clases_validas<15).sum())==122
    rows=[]
    def analyze(d,label,specs):
        ids=d[['image','class']].drop_duplicates().sort_values(['class','image']).reset_index(drop=True)
        index={v:i for i,v in enumerate(ids.image)}
        rng=np.random.default_rng(SEED); weights=np.zeros((B,len(ids)),dtype=np.int16)
        for _,g in ids.groupby('class'):
            ix=g.index.to_numpy(); draws=rng.integers(0,len(ix),size=(B,len(ix)))
            for j in range(len(ix)): weights[:,ix[j]]=(draws==j).sum(axis=1)
        nums=[]; dens=[]
        for name,mask,col,other in specs:
            sub=d.loc[mask]; values=sub[col].astype(float)
            if other: values=values-sub[other].astype(float)
            nn=np.zeros(len(ids)); dd=np.zeros(len(ids))
            np.add.at(nn,sub.image.map(index),values); np.add.at(dd,sub.image.map(index),1)
            nums.append(nn);dens.append(dd)
        boots=(weights@np.array(nums).T)/(weights@np.array(dens).T)
        for j,(name,mask,col,other) in enumerate(specs):
            sub=d.loc[mask]; vals=sub[col]-(sub[other] if other else 0)
            lo,hi=np.quantile(boots[:,j],[.025,.975])
            rows.append(dict(dataset=label,analysis=name,conditions=len(sub),images=sub.image.nunique(),estimate_percent=100*vals.mean(),ci95_low=100*lo,ci95_high=100*hi,gains=int((vals==1).sum()) if other else '',losses=int((vals==-1).sum()) if other else ''))
    specs=[]
    for k in [35,1]:
        for meth in ['fft','pro','select']: specs.append((f'all_{meth}_R{k}',m.index==m.index,f'{meth}_recall{k}_original',None))
        for other in ['fft','pro']: specs.append((f'all_select_minus_{other}_R{k}',m.index==m.index,f'select_recall{k}_original',f'{other}_recall{k}_original'))
    analyze(m,'MPEG7',specs)
    specs=[]
    for f in [.2,.35,.55]:
        for s in [.5,1,2]:
            mask=leaf.fraction.eq(f)&leaf.scale.eq(s)
            for meth in ['fft','select']: specs.append((f'f{f}_s{s}_{meth}_R7',mask,f'{meth}_7',None))
            specs.append((f'f{f}_s{s}_select_minus_fft_R7',mask,'select_7','fft_7'))
        mask=leaf.fraction.eq(f)&leaf.scale.eq(1)
        specs.append((f'f{f}_s1_select_minus_fft_R8',mask,'select_8','fft_8'))
    analyze(leaf,'SwedishLeaves',specs)
    pd.DataFrame(rows).to_csv(OUT/'cluster_bootstrap.csv',index=False)
    audit=[]
    for f in [.2,.35,.55]:
        df=leaf[leaf.fraction.eq(f)]
        keep=df.groupby('image').clases_validas.min().eq(15)
        for s in [.5,1,2]:
            for subset in ['all','all_classes_finite_at_this_scale','same_images_finite_at_all_three_scales']:
                sub=df[df.scale.eq(s)]
                if subset=='all_classes_finite_at_this_scale': sub=sub[sub.clases_validas.eq(15)]
                if subset=='same_images_finite_at_all_three_scales': sub=sub[sub.image.isin(keep[keep].index)]
                audit.append(dict(fraction=f,scale=s,subset=subset,n=len(sub),select_hits=int(sub.select_7.sum()),select_percent=100*sub.select_7.mean(),fft_hits=int(sub.fft_7.sum()),fft_percent=100*sub.fft_7.mean()))
    pd.DataFrame(audit).to_csv(OUT/'finite_class_sensitivity.csv',index=False)
    # Verify the validity counts against independently saved class-level scores.
    p=path.with_name('puntajes_clases.csv'); scores=pd.read_csv(p)
    finite=np.isfinite(scores.score)
    assert np.array_equal(finite.to_numpy(),scores.valido.eq(1).to_numpy())
    counts=scores.assign(finite=finite).groupby(['image','fraction','scale','method']).finite.sum()
    original=l.set_index(['image','fraction','scale','method']).clases_validas
    assert (counts.reindex(original.index).to_numpy()==original.to_numpy()).all()
    provenance['leaves_class_scores_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    provenance['limitations']=['Conditional on fixed gallery, classes, queries and frozen threshold; not new gallery splits.', 'Exploratory pointwise percentile intervals; not simultaneous and not an equivalence test.', 'MPEG7 saved comparison has no absolute finite-class counts; diferencias_finitud is between implementations.', 'Finite classes do not imply every reference was eligible. No matching rerun.', 'Source-image clustering does not resolve possible near-duplicate shapes across different images.']
    old=OUT/'provenance.json'
    if not args.mpeg_zip and old.exists(): provenance['mpeg_original_csv_sha256']=json.loads(old.read_text()).get('mpeg_original_csv_sha256')
    old.write_text(json.dumps(provenance,indent=2,sort_keys=True)+'\n')
    print(pd.DataFrame(rows).to_string(index=False))
    print(pd.DataFrame(audit).query('scale==2').to_string(index=False))
if __name__=='__main__': main()
