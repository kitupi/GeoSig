#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GeoSig44: auditoria de localizacion y confianza SIN recalcular ni modificar FFT.

Lee las correspondencias exactas exportadas por GeoSig39 corregido; reconstruye
la consulta, el tramo verdadero y dos hipotesis sobre la misma imagen MPEG-7.
Las metricas NO son una evaluacion de clasificacion ni una prueba externa.
"""
import sys
import platform
from importlib.metadata import version as package_version
import argparse
import csv
import hashlib
import io
import json
import math
import time
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import rankdata
from geosig34b import prepare
from geosig33_registrar_puntajes import fragment, resample, tangent

FRACTIONS=(.20,.35,.55)
FACTORS=(.5,1.,2.)
VERSION='44.0.0'
BASE=Path(__file__).resolve().parent
THRESHOLD=.02  # Umbral exploratorio heredado de GeoSig41 y GeoSig43.
TARGET_COVERAGES=(.20,.40,.60,.80,1.)


def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def csv_input(path):
    p=Path(path)
    if p.suffix.lower()=='.zip':
        with zipfile.ZipFile(p) as z:
            matches=[n for n in z.namelist() if Path(n).name=='hipotesis_localizacion.csv']
            if len(matches)!=1: raise ValueError('ZIP sin un unico hipotesis_localizacion.csv')
            content=z.read(matches[0]).decode('utf-8-sig')
            return list(csv.DictReader(io.StringIO(content)))
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def fmtf(x):
    return float(x) if x not in ('',None) else np.nan


def ftext(x):
    return '' if x is None or (isinstance(x,(float,np.floating)) and not np.isfinite(x)) else x


def pred_segment(ref,lag,m,reverse):
    r=ref[::-1] if reverse else ref
    return r[(int(lag)+np.arange(int(m)))%len(r)]


def predict_complete_support(ref, query, scale, lag, reverse, step, sg, margin, min_samples):
    """Deshacer el recorte discreto usando solo consulta e hipotesis estimada.

    El lag archivado apunta al primer punto interior. Se retroceden margin
    indices sobre la referencia orientada y se restauran 2*margin muestras.
    No recibe fraccion, fase verdadera, factor de generacion ni verdad geometrica.
    """
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError('Escala estimada invalida')
    if int(lag) != lag or int(reverse) not in (0,1) or int(reverse) != reverse:
        raise ValueError('Hipotesis discreta invalida')
    if margin < 0 or int(margin) != margin:
        raise ValueError('Margen invalido')
    qp=resample(query,step/scale,False)
    tangents=tangent(qp,sg,False)
    if tangents is None or len(qp)-2*margin < min_samples:
        raise ValueError('Consulta insuficiente para reconstruir la hipotesis')
    trimmed_query=qp[margin:-margin] if margin else qp
    trimmed_pred=pred_segment(ref,int(lag),len(trimmed_query),bool(reverse))
    full_lag=(int(lag)-margin)%len(ref)
    full_pred=pred_segment(ref,full_lag,len(qp),bool(reverse))
    # El interior debe coincidir exactamente con el segmento ya evaluado.
    interior=full_pred[margin:-margin] if margin else full_pred
    if not np.array_equal(interior,trimmed_pred):
        raise ValueError('La extension altero el tramo interior')
    return dict(pred=full_pred,pred_trimmed=trimmed_pred,query_trimmed=trimmed_query,
                lag=full_lag,lag_trimmed=int(lag),reversed=bool(reverse),
                scale=float(scale),m=len(qp),m_trimmed=len(trimmed_query),
                excede_una_vuelta=int(len(qp)>len(ref)))


def reconstruct_hypothesis(ref,original,factor,row,which,step,sg,margin,min_samples):
    """El generador suministra la consulta; la prediccion usa solo esa consulta."""
    scale=fmtf(row['escala_hipotesis' if which=='top' else 'alt_escala'])
    lag=fmtf(row['lag' if which=='top' else 'alt_lag'])
    reverse=fmtf(row['invertido' if which=='top' else 'alt_invertido'])
    if not (np.isfinite(scale) and np.isfinite(lag) and np.isfinite(reverse)):
        return None
    query=(original-original[0])*factor
    result=predict_complete_support(ref,query,scale,lag,reverse,step,sg,margin,min_samples)
    # Estas referencias se usan exclusivamente al evaluar la prediccion.
    result['historical_truth']=result.pop('query_trimmed')/factor+original[0]
    result['truth']=original.copy()
    return result


def load_fixed_truth():
    with np.load(BASE/'datos/fragmentos_verdaderos_fijos.npz',allow_pickle=False) as archive:
        return {key:archive[key] for key in archive.files}


def symmetric_geometry(p,t,diagonal):
    """GeoSig44: soporte completo fijo y muestreo espacial de hasta 1 pixel.

    Se conserva exactamente el muestreo y las metricas de GeoSig43.
    El soporte predicho ahora incluye la extension discreta de ambos extremos.
    """
    if not np.isfinite(diagonal) or diagonal <= 0:
        raise ValueError('Diagonal geometrica invalida')
    # Ambos muestreos dependen solo de su propia geometria, no de la otra curva.
    p=resample(p,0.5,False)
    t=resample(t,0.5,False)
    d_pt=cKDTree(t).query(p,k=1)[0]
    d_tp=cKDTree(p).query(t,k=1)[0]
    return {
        'chamfer_simetrica_norm':float((d_pt.mean()+d_tp.mean())/(2*diagonal)),
        'p95_simetrico_norm':float(max(np.quantile(d_pt,.95),np.quantile(d_tp,.95))/diagonal),
        'hausdorff_norm':float(max(d_pt.max(),d_tp.max())/diagonal),
        'cobertura_mutua_1pct':float(min(np.mean(d_pt<=.01*diagonal),np.mean(d_tp<=.01*diagonal))),
        'cobertura_mutua_2pct':float(min(np.mean(d_pt<=.02*diagonal),np.mean(d_tp<=.02*diagonal))),
        'error_punto_inicial_norm':float(np.linalg.norm(p[0]-t[0])/diagonal),
        'error_punto_final_norm':float(np.linalg.norm(p[-1]-t[-1])/diagonal)
    }


def historical_geometry(p,t,diagonal):
    """Reproduce la metrica p95 archivada sin cambiar su muestreo."""
    d_pt=cKDTree(t).query(p,k=1)[0]
    d_tp=cKDTree(p).query(t,k=1)[0]
    return float(max(np.quantile(d_pt,.95),np.quantile(d_tp,.95))/diagonal)


def comparison(rows,out,bootstrap):
    valid=[r for r in rows if r['valido']]
    groups=[('todos',valid)]
    groups.extend((f'fraccion_{f:g}',[r for r in valid if r['fraccion']==f]) for f in FRACTIONS)
    groups.extend((f'escala_{a:g}',[r for r in valid if r['factor_aplicado']==a]) for a in FACTORS)
    groups.extend((name,[r for r in valid if r['conjunto']==name]) for name in ('calibracion','evaluacion'))
    summary=[]
    for name,group in groups:
        if not group:
            continue
        old=sum(r['acierto_p95_GeoSig43'] for r in group)
        new=sum(r['acierto_p95_2pct'] for r in group)
        lo,hi=bootstrap_grouped(group,'diferencia_acierto',bootstrap,seed=44044)
        summary.append(dict(grupo=name,n_validos=len(group),aciertos_43=old,aciertos_44=new,
            recuperados=sum(r['diferencia_acierto']==1 for r in group),
            perdidos=sum(r['diferencia_acierto']==-1 for r in group),
            diferencia_pp=100*(new-old)/len(group),ic95_diferencia_pp_inf=100*lo,
            ic95_diferencia_pp_sup=100*hi))
    write_csv(out/'comparacion_GeoSig43_44.csv',summary)


def position_errors(ref,h):
    n=len(ref)
    truth_first=h['truth'][0]
    truth_index=int(np.argmin(np.sum((ref-truth_first)**2,axis=1)))
    predicted_index=(n-1-h['lag'])%n if h['reversed'] else h['lag']%n
    cyclic=min((predicted_index-truth_index)%n,(truth_index-predicted_index)%n)/n
    return {'error_inicio_perimetro_frac':float(cyclic),
            'indice_inicio_real':truth_index,'indice_inicio_estimado':predicted_index,
            'sentido_coincidente':int(not h['reversed'])}


def metric_auc(a,y):
    a=np.asarray(a,float);y=np.asarray(y,int)
    ok=np.isfinite(a);a=a[ok];y=y[ok]
    n1=int(y.sum());n0=len(y)-n1
    if n0==0 or n1==0:return None
    ranks=rankdata(a,method='average')
    return float((ranks[y==1].sum()-n1*(n1+1)/2)/(n1*n0))


def write_csv(path,rows,fields=None):
    rows=[r for r in rows if r is not None]
    if not rows:return
    if fields is None:
        fields=list(dict.fromkeys(k for r in rows for k in r))
    with Path(path).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
        w.writeheader()
        for r in rows:w.writerow({k:ftext(r.get(k)) for k in fields})


def summarize(group_name,rows):
    valid=[r for r in rows if r['valido']==1]
    if not valid:return None
    numeric=lambda key:float(np.mean([r[key] for r in valid]))
    return dict(grupo=group_name,n=len(valid),n_siluetas=len(set(r['imagen_id'] for r in valid)),
                acierto_chamfer_2pct=numeric('acierto_chamfer_2pct'),
                acierto_p95_2pct=numeric('acierto_p95_2pct'),
                acierto_estricto=numeric('acierto_estricto'),
                chamfer_media=numeric('chamfer_simetrica_norm'),
                chamfer_mediana=float(np.median([r['chamfer_simetrica_norm'] for r in valid])),
                p95_mediana=float(np.median([r['p95_simetrico_norm'] for r in valid])),
                error_inicio_mediana=float(np.median([r['error_inicio_perimetro_frac'] for r in valid])),
                cobertura_mutua_2pct_media=numeric('cobertura_mutua_2pct'),
                sentido_coincidente=numeric('sentido_coincidente'),
                escala_correcta=numeric('escala_correcta'),
                top2_oraculo_p95=numeric('top2_oraculo_p95'),
                top2_oraculo_estricto=numeric('top2_oraculo_estricto'))


def bootstrap_grouped(rows,key,iterations,seed=41041):
    valid=[r for r in rows if r['valido']==1 and np.isfinite(r.get(key,np.nan))]
    groups=defaultdict(list)
    for r in valid:groups[r['imagen_id']].append(float(r[key]))
    if not groups:return None,None
    a=np.array([[len(v),sum(v)] for v in groups.values()],dtype=float)
    rng=np.random.default_rng(seed)
    res=np.empty(iterations)
    for b in range(iterations):
        draw=a[rng.integers(0,len(a),size=len(a))]
        res[b]=draw[:,1].sum()/draw[:,0].sum()
    return float(np.quantile(res,.025)),float(np.quantile(res,.975))


def calibration(rows,out,bootstrap_iterations):
    # La calibracion y evaluacion comparten clases, pero nunca la misma imagen.
    accepted_results=[]; auc_rows=[]; ci_rows=[]
    valid=[r for r in rows if r['valido']==1]
    outcomes=('acierto_chamfer_2pct','acierto_p95_2pct','acierto_estricto')
    for frac in FRACTIONS:
        c=[r for r in valid if np.isclose(r['fraccion'],frac) and r['conjunto']=='calibracion' and np.isfinite(r['brecha_fft'])]
        e=[r for r in valid if np.isclose(r['fraccion'],frac) and r['conjunto']=='evaluacion' and np.isfinite(r['brecha_fft'])]
        if not c or not e:continue
        cf=np.array([r['brecha_fft'] for r in c])
        for outcome in outcomes:
            yc=np.array([r[outcome] for r in c]);ye=np.array([r[outcome] for r in e])
            auc_rows.append(dict(fraccion=frac,criterio=outcome,n_calibracion=len(c),n_evaluacion=len(e),
                                 prevalencia_cal=float(yc.mean()),prevalencia_eval=float(ye.mean()),
                                 auc_brecha_cal=metric_auc(cf,yc),
                                 auc_brecha_eval=metric_auc([r['brecha_fft'] for r in e],ye),
                                 auc_fft_score_eval=metric_auc([r['fft_score'] for r in e],ye)))
            for coverage in TARGET_COVERAGES:
                threshold=float(np.quantile(cf,1-coverage)) if coverage<1 else float('-inf')
                accepted=[r for r in e if r['brecha_fft']>=threshold]
                if not accepted:
                    rate=None;lo=None;hi=None
                else:
                    rate=float(np.mean([r[outcome] for r in accepted]))
                    lo,hi=bootstrap_grouped(accepted,outcome,bootstrap_iterations,seed=41041+int(frac*100)+int(coverage*100))
                accepted_results.append(dict(fraccion=frac,criterio=outcome,
                      cobertura_objetivo_cal=coverage,umbral_brecha_cal=threshold if np.isfinite(threshold) else 'aceptar_todas',
                      n_evaluacion=len(e),n_aceptadas=len(accepted),cobertura_real=len(accepted)/len(e),
                      proporcion_correctas_aceptadas=rate,ic95_inf_agrupado=lo,ic95_sup_agrupado=hi,
                      proporcion_correctas_total=float(ye.mean())))
            lo,hi=bootstrap_grouped(e,outcome,bootstrap_iterations,seed=41100+int(frac*100))
            ci_rows.append(dict(fraccion=frac,criterio=outcome,n=len(e),tasa_eval=float(ye.mean()),
                                ic95_inf_agrupado=lo,ic95_sup_agrupado=hi))
    write_csv(out/'auc_confianza.csv',auc_rows)
    write_csv(out/'cobertura_confianza.csv',accepted_results)
    write_csv(out/'intervalos_agrupados.csv',ci_rows)
    return auc_rows,accepted_results


def graphs(out,rows,coverage):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8,5))
    for f,col in zip(FRACTIONS,('#087e8b','#b26b12','#704bb2')):
        sub=[r for r in coverage if r['criterio']=='acierto_p95_2pct' and np.isclose(r['fraccion'],f)]
        sub.sort(key=lambda r:r['cobertura_real'])
        ax.plot([100*r['cobertura_real'] for r in sub],
                [100*r['proporcion_correctas_aceptadas'] if r['proporcion_correctas_aceptadas'] is not None else np.nan for r in sub],
                color=col,label=f'{f:.0%}',marker='o')
    ax.set(xlabel='Cobertura en evaluacion (%)',ylabel='Tasa p95 <=2% entre aceptadas (%)',
           title='GeoSig44: precision frente a cobertura (evaluacion separada)',xlim=(0,102),ylim=(0,102))
    ax.grid(alpha=.2);ax.legend(title='Fragmento');fig.tight_layout()
    fig.savefig(out/'cobertura_p95.png',dpi=200);fig.savefig(out/'cobertura_p95.pdf');plt.close(fig)

    fig,ax=plt.subplots(figsize=(8,5))
    valid=[r for r in rows if r['valido']==1]
    for f,col in zip(FRACTIONS,('#087e8b','#b26b12','#704bb2')):
        sub=[r for r in valid if np.isclose(r['fraccion'],f) and np.isfinite(r['brecha_fft'])]
        ax.scatter([r['brecha_fft'] for r in sub],[100*r['p95_simetrico_norm'] for r in sub],
                   c=col,s=7,alpha=.20,label=f'{f:.0%}')
    ax.set(xlabel='Brecha FFT (Top-1 - alternativa)',ylabel='Error p95 (% diagonal)',
           title='GeoSig44: brecha y error espacial p95')
    ax.set_yscale('symlog',linthresh=1)
    ax.grid(alpha=.18);ax.legend(title='Fragmento');fig.tight_layout()
    fig.savefig(out/'dispersion_brecha_p95.png',dpi=200);fig.savefig(out/'dispersion_brecha_p95.pdf');plt.close(fig)


def plot_samples(out,rows,materials,curves,number):
    if number<=0:return []
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    valid=[r for r in rows if r['valido']==1]
    # Seleccion por criterios predeterminados (diagnostico, no muestra aleatoria).
    cases=(
      sorted([r for r in valid if r['acierto_chamfer_2pct']==1 and r['acierto_p95_2pct']==0],key=lambda r:-r['p95_simetrico_norm']),
      sorted([r for r in valid if r['acierto_p95_2pct']==0 and r['top2_oraculo_p95']==1],key=lambda r:-r['p95_simetrico_norm']),
      sorted([r for r in valid if r['acierto_p95_2pct']==0 and r['imagen'].lower().startswith('device')],key=lambda r:-r['p95_simetrico_norm']),
      sorted([r for r in valid if r['acierto_p95_2pct']==1 and r['p95_simetrico_norm']<.005],key=lambda r:r['p95_simetrico_norm'])
    )
    selected=[];used=set();n_per=max(1,math.ceil(number/len(cases)))
    for cand in cases:
        n=0
        for r in cand:
            if r['imagen'] in used:continue
            selected.append(r);used.add(r['imagen']);n+=1
            if n>=n_per or len(selected)>=number:break
        if len(selected)>=number:break
    folder=out/'figuras';folder.mkdir(exist_ok=True)
    names=[]
    for k,r in enumerate(selected[:number],1):
        key=(r['imagen_id'],r['fraccion'],r['factor_aplicado'])
        original,top,alt=materials[key]
        contour=curves[r['imagen_id']]
        fig,ax=plt.subplots(figsize=(7.4,6.4))
        ax.plot(np.r_[contour[:,0],contour[0,0]],np.r_[contour[:,1],contour[0,1]],c='0.65',lw=1.3,label='Contorno completo')
        ax.plot(original[:,0],original[:,1],c='#17934a',lw=3.,alpha=.7,label='Fragmento verdadero completo')
        ax.plot(top['pred'][:,0],top['pred'][:,1],c='#db3a35',lw=2.3,ls='--',label='Top-1 completo')
        ax.plot(top['pred_trimmed'][:,0],top['pred_trimmed'][:,1],c='#e8a022',lw=1.5,ls=':',label='Top-1 recortado (43)')
        if alt is not None:ax.plot(alt['pred'][:,0],alt['pred'][:,1],c='#2456bd',lw=1.8,ls=':',label='Segunda hipotesis')
        d=float(np.linalg.norm(np.ptp(contour,axis=0)));pad=max(10,.08*d)
        ax.set_aspect('equal',adjustable='box');ax.set_xlim(contour[:,0].min()-pad,contour[:,0].max()+pad)
        ax.set_ylim(contour[:,1].max()+pad,contour[:,1].min()-pad)
        ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
        ax.grid(alpha=.1);ax.legend(fontsize=8,loc='best')
        ax.set_title(f"{r['imagen']} | {int(r['fraccion']*100)}% | x{r['factor_aplicado']:g}\n"
                     f"Chamfer={100*r['chamfer_simetrica_norm']:.2f}% | p95={100*r['p95_simetrico_norm']:.2f}%")
        fig.tight_layout();name=f"{k:02d}_{Path(r['imagen']).stem}_f{int(r['fraccion']*100)}_x{r['factor_aplicado']:g}.png"
        fig.savefig(folder/name,dpi=165);plt.close(fig);names.append(name)
    return names


def run(args):
    start=time.perf_counter()
    out=Path(args.out)
    if out.exists() and any(out.iterdir()):
        raise ValueError('La carpeta de salida contiene archivos. Elija otra con --out.')
    if args.bootstrap<10 or args.report_every<1 or args.max_images<0:
        raise ValueError('Parametros de ejecucion invalidos')
    if args.seed!=20261019 or (args.step,args.sg,args.margin,args.min_samples)!=(3.,11,4,12):
        raise ValueError('Las hipotesis archivadas requieren seed 20261019, step 3, sg 11, margin 4 y min_samples 12')
    if not Path(args.data).is_file() or sha256(args.data)!='47c47c76448760f6775e89c0f24f29da8fc8533d37a7123e425f97837b6cc116':
        raise ValueError('Se requiere el mpeg7.zip original con la huella documentada para reconstruir estas hipotesis')
    out.mkdir(parents=True,exist_ok=True)
    baseline=csv_input(BASE/'datos/localizacion_GeoSig41.csv')
    baseline={(int(r['imagen_id']),float(r['fraccion']),float(r['factor_aplicado'])):r for r in baseline}
    baseline43_rows=csv_input(BASE/'datos/localizacion_GeoSig43.csv')
    baseline43={(int(r['imagen_id']),float(r['fraccion']),float(r['factor_aplicado'])):r for r in baseline43_rows}
    fixed_truth=load_fixed_truth()
    if len(baseline43)!=len(baseline43_rows):
        raise ValueError('Consultas duplicadas en GeoSig43')
    truths={}
    input_path=Path(args.input)
    rows_src=csv_input(input_path)
    if len(rows_src)!=3780 and args.max_images==0:
        raise ValueError(f'Se esperaban 3780 filas, hay {len(rows_src)}')
    required={'imagen_id','imagen','fraccion','factor_aplicado','valido','error_directo_medio_normalizado',
              'lag','invertido','escala_hipotesis','brecha_fft','conjunto'}
    if not rows_src or required-set(rows_src[0]):
        raise ValueError('Faltan columnas del CSV corregido GeoSig39: '+str(sorted(required-set(rows_src[0])) if rows_src else sorted(required)))
    keys_full=[(int(r['imagen_id']),float(r['fraccion']),float(r['factor_aplicado'])) for r in rows_src]
    if len(keys_full)!=len(set(keys_full)):
        raise ValueError('CSV con consultas duplicadas; se detiene para no contar casos dos veces')
    if args.max_images==0:
        by_img=defaultdict(set)
        for r in rows_src:by_img[r['imagen_id']].add((r['fraccion'],r['factor_aplicado']))
        if len(by_img)!=420 or any(len(v)!=9 for v in by_img.values()):
            raise ValueError('Se esperaban 420 siluetas y 9 condiciones distintas por silueta')
    if args.max_images:
        keys=[]
        for r in rows_src:
            if r['imagen_id'] not in keys:keys.append(r['imagen_id'])
            if len(keys)>=args.max_images:break
        permitted=set(keys[:args.max_images]);rows_src=[r for r in rows_src if r['imagen_id'] in permitted]
    names,curves,hashes,train,test,phases=prepare(args)
    refs={int(i):resample(curves[int(i)],args.step,True) for i in sorted({int(r['imagen_id']) for r in rows_src})}
    test_set=set(map(int,test));materials={};outrows=[]
    seen_splits=defaultdict(set)
    for r in rows_src: seen_splits[r['conjunto']].add(int(r['imagen_id']))
    if set(seen_splits['calibracion']) & set(seen_splits['evaluacion']):
        raise ValueError('Una silueta esta presente tanto en calibracion como en evaluacion')
    if args.max_images==0 and (len(seen_splits['calibracion'])!=210 or len(seen_splits['evaluacion'])!=210):
        raise ValueError('La separacion original 210/210 imagenes ha cambiado')
    for n,r in enumerate(rows_src,1):
        i=int(r['imagen_id']);frac=float(r['fraccion']);factor=float(r['factor_aplicado'])
        if i not in test_set or names[i]!=r['imagen']:raise ValueError('Desajuste de particion o dataset: '+r['imagen'])
        if not any(abs(frac-f)<1e-10 for f in FRACTIONS) or not any(abs(factor-f)<1e-10 for f in FACTORS):
            raise ValueError('Condicion experimental desconocida')
        original=fragment(curves[i],frac,phases[i]);ref=refs[i]
        # La verdad se guarda antes de reconstruir cualquiera de las hipotesis.
        truth_key=f'{i}_f{frac:g}'
        saved_truth=fixed_truth.get(truth_key)
        if saved_truth is None or saved_truth.shape!=original.shape or not np.allclose(saved_truth,original,rtol=0,atol=args.max_error_reconstruccion):
            raise ValueError('La verdad reconstruida difiere del NPZ de GeoSig43')
        # Se usa el mismo arreglo archivado en ambas ramas de la comparacion.
        original=saved_truth.copy()
        truths[truth_key]=original.copy()
        diag=float(np.linalg.norm(np.ptp(curves[i],axis=0)))
        d=dict(imagen=r['imagen'],imagen_id=i,fraccion=frac,factor_aplicado=factor,
               valido=int(r['valido']),conjunto=r['conjunto'],fft_score=fmtf(r['fft_score']),
               brecha_fft=fmtf(r['brecha_fft']),escala_hipotesis=fmtf(r['escala_hipotesis']),
               lag=fmtf(r['lag']),invertido=fmtf(r['invertido']),
               escala_correcta=0,has_alt=0)
        prior=baseline.get((i,frac,factor))
        if prior is None or prior['imagen']!=r['imagen'] or prior['conjunto']!=r['conjunto'] or int(prior['valido'])!=d['valido']:
            raise ValueError('Desajuste con el registro de GeoSig41')
        prior43_record=baseline43.get((i,frac,factor))
        if prior43_record is None or int(prior43_record['valido'])!=d['valido']:
            raise ValueError('Validez diferente de GeoSig43')
        if d['valido']:
            top=reconstruct_hypothesis(ref,original,factor,r,'top',args.step,args.sg,args.margin,args.min_samples)
            if top is None:raise ValueError('Top-1 valido, no reconstruible')
            # Asegurar que el codigo y la particion reproducen EXACTAMENTE el experimento previo.
            old=float(np.mean(np.linalg.norm(top['pred_trimmed']-top['historical_truth'],axis=1))/diag)
            if not np.isfinite(old) or not np.isfinite(fmtf(r['error_directo_medio_normalizado'])) or abs(old-float(r['error_directo_medio_normalizado']))>args.max_error_reconstruccion:
                raise ValueError(f'Fallo de reproducibilidad en {r["imagen"]}: {old} vs {r["error_directo_medio_normalizado"]}')
            prior=baseline[(i,frac,factor)]
            old_p95=historical_geometry(top['pred_trimmed'],top['historical_truth'],diag)
            if not np.isfinite(old_p95) or not np.isfinite(fmtf(prior['p95_simetrico_norm'])) or abs(old_p95-float(prior['p95_simetrico_norm']))>args.max_error_reconstruccion:
                raise ValueError('La metrica historica p95 no reproduce GeoSig41')
            d.update(p95_GeoSig41=old_p95,acierto_p95_GeoSig41=int(prior['acierto_p95_2pct']))
            prior43=baseline43.get((i,frac,factor))
            if prior43 is None or prior43['imagen']!=r['imagen'] or prior43['conjunto']!=r['conjunto'] or prior43['valido']!='1':
                raise ValueError('Desajuste de consulta respecto de GeoSig43')
            trimmed_metrics=symmetric_geometry(top['pred_trimmed'],original,diag)
            for name,value in trimmed_metrics.items():
                expected=fmtf(prior43[name])
                if not np.isfinite(expected) or abs(value-expected)>args.max_error_reconstruccion:
                    raise ValueError(f'La metrica {name} no reproduce GeoSig43 en {r["imagen"]}')
            d.update({f'{name}_GeoSig43':value for name,value in trimmed_metrics.items()})
            d.update(acierto_p95_GeoSig43=int(prior43['acierto_p95_2pct']),
                     acierto_estricto_GeoSig43=int(prior43['acierto_estricto']),
                     lag_completo=top['lag'],muestras_completo=top['m'],
                     muestras_recortado=top['m_trimmed'],excede_una_vuelta=top['excede_una_vuelta'])
            dm=symmetric_geometry(top['pred'],top['truth'],diag)
            pos=position_errors(ref,top)
            alt=reconstruct_hypothesis(ref,original,factor,r,'alt',args.step,args.sg,args.margin,args.min_samples)
            if alt is not None:
                alt_trimmed=symmetric_geometry(alt['pred_trimmed'],original,diag)
                expected_alt=fmtf(prior43['alt_p95_simetrico_norm'])
                if not np.isfinite(expected_alt) or abs(alt_trimmed['p95_simetrico_norm']-expected_alt)>args.max_error_reconstruccion:
                    raise ValueError('La alternativa recortada no reproduce GeoSig43')
                d.update(alt_lag_completo=alt['lag'],alt_excede_una_vuelta=alt['excede_una_vuelta'],
                         alt_p95_GeoSig43=alt_trimmed['p95_simetrico_norm'])
                adm=symmetric_geometry(alt['pred'],alt['truth'],diag)
                d.update({f'alt_{k}':v for k,v in adm.items()})
            else:adm=None
            d.update(dm);d.update(pos)
            d.update(has_alt=int(alt is not None),
                 escala_correcta=int(abs(top['scale']*factor-1)<1e-12),
                 acierto_chamfer_2pct=int(dm['chamfer_simetrica_norm']<=THRESHOLD),
                 acierto_p95_2pct=int(dm['p95_simetrico_norm']<=THRESHOLD),
                 # Criterio predefinido estricto: soporte p95 + error inicio <= 2% del perimetro + sentido.
                 acierto_estricto=int(dm['p95_simetrico_norm']<=THRESHOLD and pos['error_inicio_perimetro_frac']<=THRESHOLD and pos['sentido_coincidente']==1),
                 top2_oraculo_p95=int(dm['p95_simetrico_norm']<=THRESHOLD or (adm is not None and adm['p95_simetrico_norm']<=THRESHOLD)),
                 top2_oraculo_estricto=int((dm['p95_simetrico_norm']<=THRESHOLD and pos['error_inicio_perimetro_frac']<=THRESHOLD and pos['sentido_coincidente']==1) or (adm is not None and adm['p95_simetrico_norm']<=THRESHOLD and position_errors(ref,alt)['error_inicio_perimetro_frac']<=THRESHOLD and not alt['reversed'])))
            d['diferencia_acierto']=d['acierto_p95_2pct']-d['acierto_p95_GeoSig43']
            d.update(verdad_id=f'{i}_f{frac:g}',verdad_inicio_x=float(original[0,0]),
                     verdad_inicio_y=float(original[0,1]),verdad_final_x=float(original[-1,0]),
                     verdad_final_y=float(original[-1,1]))
            materials[(i,frac,factor)]=(original,top,alt)
        outrows.append(d)
        if n%args.report_every==0 or n==len(rows_src):
            print(f'{n}/{len(rows_src)} consultas reconstruidas | {time.perf_counter()-start:.1f}s',flush=True)
    np.savez_compressed(out/'fragmentos_verdaderos_fijos.npz',**truths)
    write_csv(out/'localizacion_GeoSig44.csv',outrows)
    comparison(outrows,out,args.bootstrap)
    summary=[]
    for setlabel in ('todos','calibracion','evaluacion'):
        samples=[r for r in outrows if setlabel=='todos' or r['conjunto']==setlabel]
        overall=summarize(setlabel,samples)
        if overall:summary.append(overall)
        for frac in FRACTIONS:
            summary.append(summarize(f'{setlabel}_f{int(frac*100)}', [r for r in samples if abs(r['fraccion']-frac)<1e-8]))
        for factor in FACTORS:
            summary.append(summarize(f'{setlabel}_escala_{factor:g}',[r for r in samples if abs(r['factor_aplicado']-factor)<1e-8]))
    summary=[r for r in summary if r]
    write_csv(out/'resumen_por_condicion.csv',summary)
    device_summary=[]
    for tag,subset in (('device', [r for r in outrows if r['imagen'].lower().startswith('device')]),
                       ('resto',[r for r in outrows if not r['imagen'].lower().startswith('device')])):
        device_summary.append(summarize(tag,subset))
    write_csv(out/'resumen_device_vs_resto.csv',device_summary)
    aucs,coverage=calibration(outrows,out,args.bootstrap)
    graphs(out,outrows,coverage)
    figs=plot_samples(out,outrows,materials,curves,args.figures)
    output_summary=dict(version=VERSION,experimento='GeoSig44',parametros=vars(args),python=sys.version,sistema=platform.platform(),numpy=np.__version__,es_piloto=bool(args.max_images),n_filas=len(outrows),n_validos=sum(r['valido'] for r in outrows),
                        metricas_espaciales='Chamfer simetrica media, maximo percentil 95 direccional, Hausdorff y cobertura mutua',
                        umbral_exploratorio=THRESHOLD,criterio_estricto='p95 <= 2% diagonal Y error inicio <= 2% perimetro Y sentido hacia adelante',
                        protocolo='oraculo: misma silueta que genero el fragmento; NO es reconocimiento entre ejemplares diferentes',
                        calibracion='3 siluetas de test por clase para calibracion, otras 3 para evaluacion. Variantes de la misma silueta juntas.',
                        baseline41_sha256=sha256(BASE/'datos/localizacion_GeoSig41.csv'),baseline43_sha256=sha256(BASE/'datos/localizacion_GeoSig43.csv'),verdad43_sha256=sha256(BASE/'datos/fragmentos_verdaderos_fijos.npz'),codigo_sha256={p.name:sha256(p) for p in sorted(BASE.glob('*.py'))},dependencias={name:package_version(name) for name in ('numpy','scipy','Pillow','matplotlib')},datos_sha256=sha256(input_path),datos_fuente=str(input_path),dataset_sha256=sha256(args.data) if Path(args.data).is_file() else None,
                        escala='Hipotesis GeoSig39 corregido; extension determinista de extremos usando solo consulta y escala estimada',
                        ilustraciones=figs,tiempo_s=round(time.perf_counter()-start,3),
                        advertencias=['El umbral de 2% sigue siendo exploratorio: NO pre-registrado antes de GeoSig38.',
                          'Las metricas comparan tramos sin reescalado ni rotacion posterior; reconstruccion del oraculo con fase conocida.',
                          'Inicio medido respecto del extremo inicial original; diagonal del bounding box del contorno, no del lienzo GIF.',
                          'Top2_oraculo es retrospectivo: requiere verdad y no es una politica desplegable.',
                          'AUC y umbrales de confianza evaluados en imagenes separadas, pero mismas clases; no prueba externa.',
                          'Verdad fija y muestreo de GeoSig43. Prediccion extendida con lag-margin y m+2*margin sobre la referencia orientada. Se registra si excede una vuelta.',
                          'Si las dos hipotesis tienen el mismo tramo con diferente sentido, Chamfer puede aceptarlo, mientras el criterio estricto no.',
                          'Resultados 9 veces correlacionados por silueta.'])
    (out/'configuracion_GeoSig44.json').write_text(json.dumps(output_summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:output_summary[k] for k in ('version','n_filas','n_validos','tiempo_s')},ensure_ascii=False,indent=2),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True,help='MPEG-7 ZIP original, sin modificar')
    p.add_argument('--input',default=str(BASE/'datos/hipotesis_localizacion_GeoSig39_corregido.csv'),help='CSV incorporado o ZIP resultados de GeoSig39 corregido')
    p.add_argument('--out',default='GeoSig44_resultados')
    p.add_argument('--seed',type=int,default=20261019)
    p.add_argument('--step',type=float,default=3.)
    p.add_argument('--sg',type=int,default=11)
    p.add_argument('--margin',type=int,default=4)
    p.add_argument('--min-samples',type=int,default=12)
    p.add_argument('--bootstrap',type=int,default=1000)
    p.add_argument('--figures',type=int,default=12)
    p.add_argument('--max-images',type=int,default=0,help='0=todas; 12=prueba piloto (sin inferencia final)')
    p.add_argument('--report-every',type=int,default=300)
    p.add_argument('--max-error-reconstruccion',type=float,default=1e-9)
    a=p.parse_args()
    if a.bootstrap<10 or a.figures<0 or a.max_images<0 or a.step<=0 or a.report_every<1 or a.max_error_reconstruccion<=0:p.error('Argumentos invalidos')
    run(a)

if __name__=='__main__':main()
