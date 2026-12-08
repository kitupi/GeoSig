#!/usr/bin/env python3
"""GeoSig34-B: repeated nested subsampling with fixed queries, finite-safe gate, measured runtimes."""
import argparse,csv,json,time,sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from geosig33_registrar_puntajes import load,contour,fragment,Matcher,FRACTIONS,SCALES

KS=(1,3,5,10,14)
METHODS=('FFT','Procrustes_global','Selectivo_fijo_B')

def ranking(values,ascending=False):
    # Nonfinite scores are always worse than finite scores, deterministic tie by class.
    good=np.isfinite(values)
    key=np.where(good,values if ascending else -values,np.inf)
    return np.lexsort((np.arange(len(values)),key))

def gate(scores,threshold):
    finite=np.sort(scores[np.isfinite(scores)])
    if len(finite)<2:
        return True,'menos_de_dos_clases_fft_validas',float('nan')
    gap=float(finite[-1]-finite[-2])
    if not np.isfinite(gap):
        return True,'gap_no_finito',gap
    return gap<=threshold,'normal',gap

def prepare(args):
    raw=load(args.data);groups=defaultdict(list)
    for c,n,b in raw:groups[c].append((n,b))
    classes=sorted(groups)
    if len(classes)!=70 or any(len(groups[c])!=20 for c in classes):
        raise ValueError('Se requieren 70 clases con 20 siluetas por clase')
    items=[(c,n,b) for c in classes for n,b in sorted(groups[c])]
    names=[x[1] for x in items]
    curves=[];hashes=[]
    for _,_,blob in items:
        c,h=contour(blob);curves.append(c);hashes.append(h)
    rng=np.random.default_rng(args.seed)
    train_by_class=[];test=[]
    for ci in range(70):
        ids=np.arange(ci*20,(ci+1)*20);rng.shuffle(ids)
        train_by_class.append(ids[:14].copy());test.extend(ids[14:])
    train=np.array([j for ids in train_by_class for j in ids],dtype=int)
    test=np.array(sorted(test),dtype=int)
    phases=rng.random(len(items))
    return names,curves,hashes,train,test,phases

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True)
    p.add_argument('--out',default='GeoSig34B_resultados')
    p.add_argument('--seed',type=int,default=20261019)
    p.add_argument('--subsets',type=int,default=20)
    p.add_argument('--starts',type=int,default=1)
    p.add_argument('--test-scales',default='0.5,1,2')
    p.add_argument('--threshold',type=float,default=.004035600939148953)
    p.add_argument('--step',type=float,default=3.)
    p.add_argument('--sg',type=int,default=11)
    p.add_argument('--margin',type=int,default=4)
    p.add_argument('--min-samples',type=int,default=12)
    p.add_argument('--timing-queries',type=int,default=10,
                   help='Consultas cronometradas por biblioteca reducida; 0 desactiva')
    p.add_argument('--report-every',type=int,default=100)
    p.add_argument('--max-test-images',type=int,default=0,help='Solo prueba corta')
    args=p.parse_args()
    if args.subsets<1 or args.starts<1:raise ValueError('subsets y starts deben ser >=1')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    names,curves,hashes,train,test,phases=prepare(args)
    if args.max_test_images:test=test[:args.max_test_images]
    scales=[float(s) for s in args.test_scales.split(',')]
    if any(s<=0 for s in scales):raise ValueError('Escalas positivas')
    ref_cls=np.repeat(np.arange(70),14)
    matcher=Matcher([curves[j] for j in train],args.step,args.sg,args.margin,
                    scales=SCALES,min_samples=args.min_samples)
    # Seed 0 matches original GeoSig34 nested subset order; others independent.
    rng=np.random.default_rng(args.seed+34002)
    masks={}
    for seed_i in range(args.subsets):
        perm=np.vstack([np.arange(14) if seed_i==0 else rng.permutation(14) for _ in range(70)])
        for k in KS:
            m=np.zeros((70,14),dtype=bool)
            m[np.arange(70)[:,None],perm[:,:k]]=True
            masks[(seed_i,k)]=m
    summary=defaultdict(lambda:np.zeros(7,dtype=float))
    warnings=defaultdict(int)
    query_times=[]
    t0=time.perf_counter();processed=0
    details=out/'consultas_34b.csv'
    with details.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['sorteo','referencias_por_clase','fraccion','escala_experimental','consulta',
                    'inicio','metodo','rank','recall35','top1','procrustes_activado','estado_gap','gap_fft'])
        for frac in FRACTIONS:
            for i in test:
                for start in range(args.starts):
                    q=fragment(curves[i],frac,(phases[i]+start/args.starts)%1)
                    for factor in scales:
                        observed=(q-q[0])*factor
                        ts=time.perf_counter()
                        fs,es,*_=matcher.scores(observed)
                        elapsed=time.perf_counter()-ts
                        excluded=np.array([hashes[j]==hashes[i] for j in train])
                        fs=np.where(excluded,-np.inf,fs)
                        es=np.where(excluded,np.inf,es)
                        query_times.append(elapsed)
                        fs=fs.reshape(70,14);es=es.reshape(70,14)
                        true=i//20
                        for seed_i in range(args.subsets):
                            for k in KS:
                                mask=masks[(seed_i,k)]
                                ff=np.max(np.where(mask,fs,-np.inf),axis=1)
                                ee=np.min(np.where(mask,es,np.inf),axis=1)
                                on,state,gap=gate(ff,args.threshold)
                                if state!='normal':warnings[(seed_i,k,state)]+=1
                                orders={'FFT':ranking(ff),
                                        'Procrustes_global':ranking(ee,ascending=True)}
                                orders['Selectivo_fijo_B']=orders['Procrustes_global'] if on else orders['FFT']
                                for method,order in orders.items():
                                    rank=int(np.flatnonzero(order==true)[0])+1
                                    used=int(method=='Procrustes_global' or (method=='Selectivo_fijo_B' and on))
                                    w.writerow([seed_i,k,frac,factor,names[i],start,method,rank,
                                                int(rank<=35),int(rank==1),used,state,gap])
                                    v=summary[(seed_i,k,method)]
                                    v+=np.array([1,rank<=35,rank==1,used,rank<=10,
                                                 np.sum(np.isfinite(ff)),np.sum(np.isfinite(ee))],float)
                        processed+=1
                        if processed%args.report_every==0:
                            f.flush()
                            print(f'{processed} consultas | {time.perf_counter()-t0:.1f}s | ultima {names[i]}',flush=True)
    with (out/'resumen_sorteos.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['sorteo','referencias_por_clase','metodo','n',
                                     'recall35','top1','top10','procrustes_fraccion',
                                     'clases_fft_finitas_promedio','clases_pro_finitas_promedio'])
        for (seed_i,k,method),v in sorted(summary.items()):
            n=v[0];w.writerow([seed_i,k,method,int(n),v[1]/n,v[2]/n,v[4]/n,
                                v[3]/n,v[5]/n,v[6]/n])
    with (out/'advertencias.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['sorteo','referencias_por_clase','estado','consultas'])
        for (seed_i,k,state),count in sorted(warnings.items()):w.writerow([seed_i,k,state,count])
    config=vars(args).copy()
    config.update(n_queries=processed,n_test_images=len(test),n_train_images=len(train),
                  n_subsets=args.subsets,mean_full_matcher_seconds=float(np.mean(query_times)),
                  total_seconds=time.perf_counter()-t0,
                  note='Precisión: una búsqueda 980 refs y reagrupación de puntajes. '+
                  'Tiempos de bibliotecas reducidas: medidos separadamente. '+
                  'Selector usa umbral FIJO GeoSig33-B. '+
                  'Los sorteos no son pruebas independientes: comparten consultas. '+
                  'Matcher calcula Procrustes durante búsqueda FFT: no mide ahorro selectivo real.')
    # Medir tiempos reales de Matcher con bibliotecas reducidas en consultas FIJAS.
    # Seleccionar de forma determinista imágenes distribuidas por clase y fracción.
    if args.timing_queries:
        timing_examples=[]
        for t in range(args.timing_queries):
            i=test[(t*len(test))//args.timing_queries]
            frac=FRACTIONS[t%len(FRACTIONS)]
            q=fragment(curves[i],frac,phases[i]);factor=scales[t%len(scales)]
            timing_examples.append((names[i],frac,factor,(q-q[0])*factor))
        with (out/'tiempos_reales.csv').open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f);w.writerow(['referencias_por_clase','n_referencias','consulta',
                                         'fraccion','escala','segundos_matcher','sorteo'])
            for k in KS:
                mask=masks[(0,k)].ravel()
                small=Matcher([curves[j] for j in train[mask]],args.step,args.sg,args.margin,
                              scales=SCALES,min_samples=args.min_samples)
                print(f'Cronometrando k={k}, {args.timing_queries} consultas...',flush=True)
                for name,frac,factor,query in timing_examples:
                    st=time.perf_counter();small.scores(query);dt=time.perf_counter()-st
                    w.writerow([k,70*k,name,frac,factor,dt,0]);f.flush()
    (out/'config.json').write_text(json.dumps(config,indent=2,ensure_ascii=False),encoding='utf-8')
    print(f'FINALIZADO {processed} consultas; {args.subsets} sorteos; {time.perf_counter()-t0:.1f}s; {out}',flush=True)
if __name__=='__main__':main()

