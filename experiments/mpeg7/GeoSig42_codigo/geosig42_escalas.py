#!/usr/bin/env python3
"""GeoSig42: sensibilidad a escalas fuera de las tres condiciones historicas.

Mantiene INTACTO el Matcher37Audit(mode='pure') y el preprocesado GeoSig40B.
Distingue dos protocolos: recuperacion de clase con referencias disjuntas y
estimacion de escala oraculo contra la MISMA silueta que genero el fragmento.
"""
import argparse
import csv
import hashlib
import json
import platform
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'motor_corregido'))
from geosig33_registrar_puntajes import SCALES, fragment  # noqa: E402
from geosig34b import prepare, gate, ranking  # noqa: E402
from geosig35 import class_best_fft, class_best_pro  # noqa: E402
from geosig37_audit_engine import Matcher37Audit  # noqa: E402

THRESHOLD = 0.004035600939148953   # historico GeoSig33-B; NO calibrar aqui
BASELINE_FACTORS = (0.5, 1.0, 2.0)


def numbers(s, name):
    try:
        xs = [float(x.strip()) for x in s.split(',')]
    except ValueError as exc:
        raise ValueError(f'{name}: factores no numericos') from exc
    if not xs or any(not np.isfinite(v) or v <= 0 for v in xs):
        raise ValueError(f'{name}: todos los valores deben ser finitos y positivos')
    if len(set(xs)) != len(xs):
        raise ValueError(f'{name}: no repetir valores')
    return tuple(xs)


def digest(p):
    if not p.is_file():
        return None
    sha = hashlib.sha256()
    with p.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            sha.update(chunk)
    return sha.hexdigest()


def percentage(n, d):
    return round(100 * n / d, 5) if d else None


def figure_files(rows, out, mode, demo):
    """Las figuras contienen SOLO resultados observados y se etiquetan como piloto."""
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        print('Matplotlib no instalado: CSV y JSON correctos, sin generar PNG.', flush=True)
        return []
    figdir = out / 'figuras'; figdir.mkdir(exist_ok=True)
    label = 'PILOTO — no usar como resultado del paper' if demo else 'EVALUACION COMPLETA'
    images=[]
    if mode in ('both', 'oracle'):
        oracle = [r for r in rows if r['valido_oraculo'] == 1]
        if oracle:
            grouped=defaultdict(list)
            for r in oracle:grouped[(r['factor_aplicado'],r['fraccion'])].append(r['error_escala_relativo'])
            factors=sorted(set(r['factor_aplicado'] for r in oracle))
            fig,ax=plt.subplots(figsize=(8.6,4.9))
            for frac in sorted(set(r['fraccion'] for r in oracle)):
                xs=[]; ys=[]
                for f in factors:
                    errors=grouped.get((f,frac),[])
                    if errors:xs.append(f);ys.append(np.median(errors)*100)
                ax.plot(xs,ys,'o-',label=f'Fragmento {frac:.0%}')
            ax.axvline(0.5,linestyle=':',linewidth=1,color='gray')
            ax.axvline(2,linestyle=':',linewidth=1,color='gray')
            ax.set_xscale('log');ax.set_xticks(factors);ax.set_xticklabels([f'{v:g}' for v in factors])
            ax.set_xlabel('Factor aplicado al fragmento')
            ax.set_ylabel('Mediana del error relativo de escala (%)')
            ax.set_title(f'Estimación de escala — referencia-oráculo | {label}')
            ax.grid(alpha=0.25);ax.legend()
            fig.tight_layout();p=figdir/'escala_error_relativo.png';fig.savefig(p,dpi=210);plt.close(fig);images.append(str(p))
    if mode in ('both','classification'):
        ranked=[r for r in rows if r['rank_selectivo'] is not None]
        if ranked:
            grouped=defaultdict(list)
            for r in ranked:grouped[(r['factor_aplicado'],r['fraccion'])].append(r['recall35_selectivo'])
            factors=sorted(set(r['factor_aplicado'] for r in ranked))
            fig,ax=plt.subplots(figsize=(8.6,4.9))
            for frac in sorted(set(r['fraccion'] for r in ranked)):
                xs=[];ys=[]
                for f in factors:
                    vals=grouped.get((f,frac),[])
                    if vals:xs.append(f);ys.append(np.mean(vals)*100)
                ax.plot(xs,ys,'o-',label=f'Fragmento {frac:.0%}')
            ax.set_xscale('log');ax.set_xticks(factors);ax.set_xticklabels([f'{v:g}' for v in factors])
            ax.set_ylim(0,102);ax.set_xlabel('Factor aplicado al fragmento')
            ax.set_ylabel('Recall@35 (%)')
            ax.set_title(f'Recuperación de clases — referencias independientes | {label}')
            ax.grid(alpha=0.25);ax.legend()
            fig.tight_layout();p=figdir/'recall35_por_escala.png';fig.savefig(p,dpi=210);plt.close(fig);images.append(str(p))
    return images


def run(args):
    factors=numbers(args.test_scales,'--test-scales')
    fractions=numbers(args.fractions,'--fractions')
    if any(f >= 1 for f in fractions):raise ValueError('Las fracciones deben ser menores a 1')
    if args.max_images < 0 or args.report_every < 1 or args.max_queries < 0:
        raise ValueError('Los limites de consultas son invalidos')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    data_path=Path(args.data)
    if not data_path.exists():raise FileNotFoundError(args.data)
    names,curves,hashes,train,test,phases=prepare(args)
    if args.max_images:
        # Piloto distribuido entre clases, NO primeras N imagenes contiguas.
        indexes=np.linspace(0,len(test)-1,min(args.max_images,len(test)),dtype=int)
        test=test[indexes]
    is_pilot=(len(test)!=420 or args.max_queries!=0 or
              factors != (0.3,0.5,0.7,0.85,1.0,1.3,1.7,2.0,3.0) or
              fractions != (0.2,0.35,0.55))
    if len(train)!=980:raise AssertionError('La galeria debe contener 980 referencias')
    reference_ids=np.array([train[ci*14+j] for ci in range(70) for j in range(14)],dtype=int)
    ref_hashes=[hashes[j] for j in reference_ids]
    matcher=None
    if args.mode in ('both','classification'):
        print('Preparando 980 referencias GeoSig40B; esto ocurre una sola vez...',flush=True)
        t=time.perf_counter()
        matcher=Matcher37Audit([curves[j] for j in reference_ids],
            args.step,args.sg,args.margin,SCALES,args.min_samples,mode='pure')
        print(f'Galería lista en {time.perf_counter()-t:.1f} s.',flush=True)

    path=out/'casos_GeoSig42.csv'; rows=[]; start=time.perf_counter()
    fields=['imagen','imagen_id','clase_verdadera','fraccion','factor_aplicado','inverso_ideal',
            'inverso_en_rango','factor_en_protocolo_historico','valido_oraculo',
            'escala_oraculo','error_escala_relativo','error_escala_log_abs',
            'fft_score_oraculo','lag_oraculo','invertido_oraculo','tiempo_oraculo_s',
            'rank_fft','rank_selectivo','recall35_fft','recall35_selectivo',
            'procrustes_activado','estado_gap','gap_fft','tiempo_fft_clases_s',
            'tiempo_procrustes_selectivo_s']
    with path.open('w',encoding='utf-8-sig',newline='') as fh:
        writer=csv.DictWriter(fh,fieldnames=fields);writer.writeheader()
        count=0
        for order,i in enumerate(test,1):
            reference=None
            if args.mode in ('both','oracle'):
                reference=Matcher37Audit([curves[i]],args.step,args.sg,args.margin,SCALES,args.min_samples,mode='pure')
            excluded=np.asarray([h==hashes[i] for h in ref_hashes],dtype=bool)
            for frac in fractions:
                original=fragment(curves[i],frac,phases[i])
                for applied in factors:
                    q=(original-original[0])*applied
                    inv=1.0/applied
                    row=dict.fromkeys(fields)
                    row.update(imagen=names[i],imagen_id=int(i),clase_verdadera=int(i//20),
                        fraccion=frac,factor_aplicado=applied,inverso_ideal=inv,
                        inverso_en_rango=int(SCALES[0]<=inv<=SCALES[-1]),
                        factor_en_protocolo_historico=int(applied in BASELINE_FACTORS))
                    if reference is not None:
                        t=time.perf_counter();state=reference.fft_stage(q)
                        row['tiempo_oraculo_s']=time.perf_counter()-t
                        scores,lags,sids,revs,_=state
                        valid=bool(np.isfinite(scores[0]) and int(sids[0])>=0)
                        row['valido_oraculo']=int(valid)
                        if valid:
                            estimate=float(SCALES[int(sids[0])])
                            row.update(escala_oraculo=estimate,
                                error_escala_relativo=abs(estimate/inv-1),
                                error_escala_log_abs=abs(float(np.log(estimate/inv))),
                                fft_score_oraculo=float(scores[0]),
                                lag_oraculo=int(lags[0]),invertido_oraculo=int(revs[0]))
                    if matcher is not None:
                        t=time.perf_counter();state=matcher.fft_stage(q)
                        dtfft=time.perf_counter()-t
                        sc=state[0].copy();sc[excluded]=-np.inf
                        class_scores=class_best_fft(sc)
                        fft_order=ranking(class_scores)
                        active,status,gap=gate(class_scores,args.threshold)
                        if active:
                            t=time.perf_counter();errs=matcher.pro_stage(state,excluded)
                            dtpro=time.perf_counter()-t
                            chosen=ranking(class_best_pro(errs),ascending=True)
                        else:
                            dtpro=0.;chosen=fft_order
                        truth=int(i//20)
                        rank_fft=int(np.flatnonzero(fft_order==truth)[0])+1
                        rank_sel=int(np.flatnonzero(chosen==truth)[0])+1
                        row.update(rank_fft=rank_fft,rank_selectivo=rank_sel,
                            recall35_fft=int(rank_fft<=35),recall35_selectivo=int(rank_sel<=35),
                            procrustes_activado=int(active),estado_gap=status,gap_fft=gap,
                            tiempo_fft_clases_s=dtfft,tiempo_procrustes_selectivo_s=dtpro)
                    writer.writerow(row);rows.append(row);count+=1
                    if count%args.report_every==0:
                        fh.flush()
                        print(f'{count} casos | {time.perf_counter()-start:.1f} s | {names[i]}',flush=True)
                    if args.max_queries and count>=args.max_queries:break
                if args.max_queries and count>=args.max_queries:break
            if args.max_queries and count>=args.max_queries:break
        fh.flush()
    oracle=[r for r in rows if r['valido_oraculo']==1]
    cls=[r for r in rows if r['rank_selectivo'] is not None]
    grouped=[]
    for fac in factors:
        for frac in fractions:
            orows=[r for r in oracle if r['factor_aplicado']==fac and r['fraccion']==frac]
            crows=[r for r in cls if r['factor_aplicado']==fac and r['fraccion']==frac]
            if not orows and not crows:continue
            vals=[r['error_escala_relativo'] for r in orows]
            grouped.append(dict(factor=fac,fraccion=frac,casos_oraculo_validos=len(orows),
                mediana_error_escala_relativo=float(np.median(vals)) if vals else None,
                media_error_escala_relativo=float(np.mean(vals)) if vals else None,
                casos_clasificacion=len(crows),recall35_selectivo=percentage(sum(r['recall35_selectivo'] for r in crows),len(crows)),
                recall35_fft=percentage(sum(r['recall35_fft'] for r in crows),len(crows))))
    with (out/'resumen_por_condicion.csv').open('w',encoding='utf-8-sig',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(grouped[0]) if grouped else ['factor','fraccion']);w.writeheader();w.writerows(grouped)
    config=dict(experimento='GeoSig42: sensibilidad de escala',protocolo='GeoSig40B corregido',
        configuracion_busqueda=[float(v) for v in SCALES],
        origen_codigo='GeoSig40B_codigo.zip / motor_corregido, archivos matematicos copiados sin cambios',
        advertencia='ORACULO para escala; REF DISJUNTAS para class-shortlisting. Son protocolos diferentes.',
        parametros=vars(args),dataset_sha256=digest(data_path),python=sys.version,
        numpy=np.__version__,sistema=platform.platform(),imagenes_evaluadas=len(set(r['imagen_id'] for r in rows)),
        muestras=len(rows),es_piloto=is_pilot,tiempo_total_s=time.perf_counter()-start,
        observaciones=[
            'El factor aplicado es escala de generacion; la hipotesis del matcher compensa con su inverso.',
            'Error relativo de escala es |hipotesis/(1/factor_aplicado)-1|.',
            'No se modifica ni amplia el banco fijo de nueve escalas.',
            'El umbral de Procrustes proviene de ensayos anteriores; NO es calibracion en holdout independiente.',
            'Las fracciones y escalas de la misma imagen son observaciones correlacionadas.',
            'Escala con referencia-oraculo NO significa escala correcta en galeria con otros ejemplares.',
            'Resultados del piloto NO representan poblacion completa MPEG-7.',
            'No se afirma invariancia a escala arbitraria ni exactitud fuera del intervalo.'
        ])
    summary=dict(n_casos=len(rows),n_imagenes=config['imagenes_evaluadas'],piloto=is_pilot,
        validos_oraculo=len(oracle),n_clasificacion=len(cls),
        mediana_error_escala_relativo=float(np.median([r['error_escala_relativo'] for r in oracle])) if oracle else None,
        exacto_escala_solo_si_en_banco=sum(int(np.isclose(r['escala_oraculo'],r['inverso_ideal'],rtol=1e-12,atol=1e-12)) for r in oracle),
        recall35_selectivo=percentage(sum(r['recall35_selectivo'] for r in cls),len(cls)),
        recall35_fft=percentage(sum(r['recall35_fft'] for r in cls),len(cls)),
        por_condicion=grouped)
    (out/'configuracion_GeoSig42.json').write_text(json.dumps(config,indent=2,ensure_ascii=False),encoding='utf-8')
    (out/'resumen_GeoSig42.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    images=[]
    if not args.sin_figuras:
        images=figure_files(rows,out,args.mode,is_pilot)
    print(json.dumps(dict(muestras=len(rows),validas_oraculo=len(oracle),
        recall35_selectivo=summary['recall35_selectivo'],
        mediana_error_escala_relativo=summary['mediana_error_escala_relativo'],
        figuras=images,piloto=is_pilot),indent=2,ensure_ascii=False),flush=True)
    print('FIN GeoSig42. No confundir piloto con resultados para publicacion.',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True,help='ZIP original MPEG-7')
    p.add_argument('--out',default='GeoSig42_resultados')
    p.add_argument('--mode',choices=['both','oracle','classification'],default='both')
    p.add_argument('--max-images',type=int,default=12,help='12 piloto distribuido; 0=420 imagenes')
    p.add_argument('--max-queries',type=int,default=0,help='0=todas las consultas de las imagenes seleccionadas')
    p.add_argument('--test-scales',default='0.3,0.5,0.7,0.85,1,1.3,1.7,2,3')
    p.add_argument('--fractions',default='0.2,0.35,0.55')
    p.add_argument('--seed',type=int,default=20261019)
    p.add_argument('--step',type=float,default=3.0)
    p.add_argument('--sg',type=int,default=11)
    p.add_argument('--margin',type=int,default=4)
    p.add_argument('--min-samples',type=int,default=12)
    p.add_argument('--threshold',type=float,default=THRESHOLD)
    p.add_argument('--report-every',type=int,default=10)
    p.add_argument('--sin-figuras',action='store_true',help='No generar PNG')
    args=p.parse_args()
    run(args)

if __name__=='__main__':
    main()
