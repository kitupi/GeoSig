#!/usr/bin/env python3
"""GeoSig37-D: validacion pareada completa de GeoSig35 vs GeoSig37 puro.

Ninguna exigencia de identidad de lag se usa como criterio de interrupcion.
El modo puro se evalua con SU PROPIA alineacion Procrustes.
No altera los motores originales; guarda resultados por consulta y resumen.
"""
import argparse, csv, json, platform, sys, time, hashlib
from pathlib import Path
import numpy as np
from geosig35 import Matcher35, class_best_fft, class_best_pro
from geosig37_audit_engine import Matcher37Audit
from geosig37 import synthetic_test
from geosig34b import prepare, ranking, gate
from geosig33_registrar_puntajes import FRACTIONS, SCALES, fragment

THRESHOLD=0.004035600939148953
TOPKS=(1,5,10,20,35)

def measure(matcher, query, excluded, threshold):
    t=time.perf_counter()
    state=matcher.fft_stage(query)
    fft_s=time.perf_counter()-t
    fs=state[0].copy()
    fs[excluded]=-np.inf
    fft_class=class_best_fft(fs)
    fft_rank=ranking(fft_class)
    active,status,gap=gate(fft_class,threshold)
    # CALCULAR PRO GLOBAL TAMBIEN CON SELECTOR OFF: control de impacto
    t=time.perf_counter()
    errors=matcher.pro_stage(state, excluded)
    pro_s=time.perf_counter()-t
    pro_rank=ranking(class_best_pro(errors),ascending=True)
    selected=pro_rank if active else fft_rank
    return {'state':state,'errors':errors,'fft':fft_rank,'pro':pro_rank,'select':selected,
            'active':bool(active),'status':status,'gap':float(gap),
            'fft_s':fft_s,'pro_s':pro_s,
            'select_s_est':fft_s+(pro_s if active else 0.)}

def rank(order,truth):
    return int(np.flatnonzero(order==truth)[0])+1

def compare(a,b,truth):
    sa,sb=a['state'],b['state']
    finite_a=np.isfinite(sa[0]);finite_b=np.isfinite(sb[0]);common=finite_a&finite_b
    pro_common=np.isfinite(a['errors'])&np.isfinite(b['errors'])
    out={}
    out['diferencias_finitud']=int(np.count_nonzero(finite_a!=finite_b))
    out['diferencias_alineacion']=int(np.count_nonzero((sa[1]!=sb[1])|(sa[2]!=sb[2])|(sa[3]!=sb[3])))
    out['max_delta_fft']=float(np.max(np.abs(sa[0][common]-sb[0][common]))) if np.any(common) else 0.
    out['max_delta_pro']=float(np.max(np.abs(a['errors'][pro_common]-b['errors'][pro_common]))) if np.any(pro_common) else 0.
    out['n_errores_pro_mayores_1e12']=int(np.count_nonzero(np.abs(a['errors'][pro_common]-b['errors'][pro_common])>1e-12))
    out['selector_distinto']=int(a['active']!=b['active'])
    for met in ('fft','pro','select'):
        oa,ob=a[met],b[met]
        out[f'{met}_ranking_identico']=int(np.array_equal(oa,ob))
        for k in TOPKS:
            out[f'{met}_top{k}_conjunto_identico']=int(set(oa[:k])==set(ob[:k]))
        ra,rb=rank(oa,truth),rank(ob,truth)
        out[f'{met}_rank_original']=ra
        out[f'{met}_rank_puro']=rb
        for k in TOPKS:
            out[f'{met}_recall{k}_original']=int(ra<=k)
            out[f'{met}_recall{k}_puro']=int(rb<=k)
            out[f'{met}_recuperada{k}']=int(rb<=k and ra>k)
            out[f'{met}_perdida{k}']=int(ra<=k and rb>k)
    for mode,r in (('original',a),('puro',b)):
        out[f'{mode}_fft_s']=r['fft_s'];out[f'{mode}_pro_global_s']=r['pro_s']
        out[f'{mode}_select_estimado_s']=r['select_s_est']
        out[f'{mode}_selector']=int(r['active']);out[f'{mode}_estado_gap']=r['status']
        out[f'{mode}_gap']=r['gap']
    return out

def selftest():
    synthetic_test()
    print('SELFTEST OK: motor periodico y Procrustes sinteticos. Equivalencia funcional por evaluar.',flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data',help='ZIP de MPEG-7')
    ap.add_argument('--out',default='GeoSig37D_resultados')
    ap.add_argument('--selftest',action='store_true')
    ap.add_argument('--seed',type=int,default=20261019)
    ap.add_argument('--starts',type=int,default=1)
    ap.add_argument('--test-scales',default='0.5,1,2')
    ap.add_argument('--step',type=float,default=3.)
    ap.add_argument('--sg',type=int,default=11)
    ap.add_argument('--margin',type=int,default=4)
    ap.add_argument('--min-samples',type=int,default=12)
    ap.add_argument('--threshold',type=float,default=THRESHOLD)
    ap.add_argument('--report-every',type=int,default=100)
    ap.add_argument('--max-test-images',type=int,default=0,help='0=las 420 imagenes de prueba; para smoke use 1 o 2')
    ap.add_argument('--max-queries',type=int,default=0,help='0=todas las consultas; cantidad inicial para prueba corta')
    args=ap.parse_args()
    selftest()
    if args.selftest:return
    if not args.data:ap.error('--data es obligatorio')
    if args.starts<1 or args.report_every<1 or args.max_test_images<0 or args.max_queries<0:
        ap.error('Parametros de conteo invalidos')
    factors=tuple(float(x) for x in args.test_scales.split(','))
    if not factors or any(x<=0 for x in factors):ap.error('Escalas experimentales invalidas')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    names,curves,hashes,train,test,phases=prepare(args)
    if args.max_test_images:test=test[:args.max_test_images]
    refs=np.array([train[ci*14+j] for ci in range(70) for j in range(14)],dtype=int)
    paths=[curves[j] for j in refs]
    print('Construyendo motor GeoSig35 y motor GeoSig37 puro (980 referencias)...',flush=True)
    original=Matcher35(paths,args.step,args.sg,args.margin,SCALES,args.min_samples)
    pure=Matcher37Audit(paths,args.step,args.sg,args.margin,SCALES,args.min_samples,mode='pure')
    records=[]; aggregates={}; start=time.perf_counter()
    columns=None; count=0
    output=out/'comparacion_37d.csv'
    with output.open('w',newline='',encoding='utf-8-sig') as fh:
        writer=None
        for frac in FRACTIONS:
            for idx in test:
                for start_i in range(args.starts):
                    q=fragment(curves[idx],frac,(phases[idx]+start_i/args.starts)%1)
                    excluded=np.asarray([hashes[j]==hashes[idx] for j in refs],dtype=bool)
                    for factor in factors:
                        query=(q-q[0])*factor
                        # Alternar orden por consulta para reducir sesgo de temperatura/caches.
                        if count%2:
                            bp=measure(pure,query,excluded,args.threshold)
                            ao=measure(original,query,excluded,args.threshold)
                        else:
                            ao=measure(original,query,excluded,args.threshold)
                            bp=measure(pure,query,excluded,args.threshold)
                        r={'numero':count+1,'consulta':names[idx], 'imagen_id':int(idx),
                           'clase_verdadera':int(idx//20),'fraccion':float(frac),'factor':factor,'inicio':start_i}
                        r.update(compare(ao,bp,idx//20))
                        if writer is None:
                            columns=list(r)
                            writer=csv.DictWriter(fh,fieldnames=columns)
                            writer.writeheader()
                        writer.writerow(r)
                        count+=1
                        if count%args.report_every==0:
                            fh.flush()
                            print(f'{count} consultas | {time.perf_counter()-start:.1f}s | ultima {names[idx]}',flush=True)
                        if args.max_queries and count>=args.max_queries:break
                    if args.max_queries and count>=args.max_queries:break
                if args.max_queries and count>=args.max_queries:break
            if args.max_queries and count>=args.max_queries:break
    import pandas as pd
    df=pd.read_csv(output)
    summary={'version':'GeoSig37-D','consultas':int(len(df)),
        'imagenes_unicas':int(df.imagen_id.nunique()),'elapsed_seconds':time.perf_counter()-start,
        'protocolo_completo':bool(len(df)==3780 and args.starts==1 and len(factors)==3 and not args.max_test_images),
        'ranking_y_alineaciones':{
            'alineaciones_diferentes':int(df.diferencias_alineacion.sum()),
            'consultas_fft_top35_igual':int(df.fft_top35_conjunto_identico.sum()),
            'consultas_pro_top35_igual':int(df.pro_top35_conjunto_identico.sum()),
            'consultas_select_top35_igual':int(df.select_top35_conjunto_identico.sum()),
            'selector_distinto':int(df.selector_distinto.sum()),
            'max_delta_fft':float(df.max_delta_fft.max()),'max_delta_pro':float(df.max_delta_pro.max()),
            'diferencias_finitud':int(df.diferencias_finitud.sum())},
        'tiempos':{},'metricas':{},'por_condicion':[]}
    for mode in ('original','puro'):
        for t in ('fft_s','pro_global_s','select_estimado_s'):
            vals=df[f'{mode}_{t}']
            summary['tiempos'][f'{mode}_{t}_media']=float(vals.mean())
            summary['tiempos'][f'{mode}_{t}_mediana']=float(vals.median())
    summary['tiempos']['speedup_fft_razon_medias']=float(df.original_fft_s.mean()/df.puro_fft_s.mean())
    summary['tiempos']['speedup_select_estimado_razon_medias']=float(df.original_select_estimado_s.mean()/df.puro_select_estimado_s.mean())
    for method in ('fft','pro','select'):
        for k in TOPKS:
            orig=df[f'{method}_recall{k}_original'];pure_v=df[f'{method}_recall{k}_puro']
            summary['metricas'][f'{method}_at{k}']={'original':float(orig.mean()),'puro':float(pure_v.mean()),
                'recuperadas':int(df[f'{method}_recuperada{k}'].sum()),'perdidas':int(df[f'{method}_perdida{k}'].sum())}
    for (frac,factor),d in df.groupby(['fraccion','factor'],sort=True):
        summary['por_condicion'].append({'fraccion':float(frac),'factor':float(factor),'n':int(len(d)),
            'fft_original_ms':float(1000*d.original_fft_s.mean()),'fft_puro_ms':float(1000*d.puro_fft_s.mean()),
            'speedup_fft':float(d.original_fft_s.mean()/d.puro_fft_s.mean()),
            'recuperadas35':int(d.select_recuperada35.sum()),'perdidas35':int(d.select_perdida35.sum())})
    (out/'resumen_37d.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    cfg={'version':'GeoSig37-D / 2026-10-26','args':vars(args),'python':sys.version,
         'numpy':np.__version__,'platform':platform.platform(),
         'motor_base':'GeoSig35 sin modificar','motor_prueba':'Matcher37Audit(mode=pure), sin confirmacion y sin guarda de empate',
         'nota':'Procrustes global en ambos motores, para analizar rankings. Tiempo selectivo estimado suma FFT + Procrustes solo si el gate esta ON. No es benchmark de pipeline productivo independiente.',
         'comparacion':'pares sobre las mismas consultas; variantes por imagen correlacionadas'}
    (out/'config_37d.json').write_text(json.dumps(cfg,indent=2,ensure_ascii=False),encoding='utf-8')
    warning=df[(df.original_estado_gap!='normal')|(df.puro_estado_gap!='normal')|(df.diferencias_finitud>0)]
    warning.to_csv(out/'advertencias_37d.csv',index=False,encoding='utf-8-sig')
    changes=df[(df.select_top35_conjunto_identico==0)|(df.select_recuperada35>0)|(df.select_perdida35>0)|(df.selector_distinto>0)]
    changes.to_csv(out/'cambios_criticos_37d.csv',index=False,encoding='utf-8-sig')
    print(json.dumps({'consultas':count,'tiempos':summary['tiempos'],
        'select_at35':summary['metricas']['select_at35'],
        'cambios_top35':count-int(df.select_top35_conjunto_identico.sum())},indent=2,ensure_ascii=False),flush=True)
    print('COMPLETADO',flush=True)

if __name__=='__main__':main()
