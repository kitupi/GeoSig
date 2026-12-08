#!/usr/bin/env python3
"""GeoSig35: FFT primero; Procrustes solo cuando se requiere. MPEG-7, protocolo GeoSig34-B.

Mide los tiempos de las etapas y compara tres estrategias sobre las MISMAS consultas:
 FFT; Procrustes global; selector fijo B. La etapa FFT no realiza Procrustes.
"""
import argparse, csv, json, time, hashlib, platform, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
import cv2
from scipy.fft import fft, ifft
from geosig33_registrar_puntajes import (FRACTIONS, SCALES, fragment, resample, tangent,
                                         procrustes, Matcher)
from geosig34b import prepare, gate, ranking

class Matcher35:
    """Mantiene las mismas condiciones de 'mejor FFT' que Matcher.scores original."""
    def __init__(self, ref_curves, step=3., sg=11, margin=4, scales=SCALES, min_samples=12):
        self.step=float(step); self.sg=int(sg); self.margin=int(margin)
        self.scales=tuple(scales); self.min_samples=int(min_samples)
        self.refs=[]; self.buckets=defaultdict(list)
        for j,p in enumerate(ref_curves):
            rp=resample(p,self.step,True); z=tangent(rp,self.sg,True)
            if z is None:raise ValueError('Referencia demasiado corta')
            self.refs.append(rp)
            self.buckets[len(z)].append((j,fft(z),fft(-z[::-1])))

    def fft_stage(self,query):
        nrefs=len(self.refs)
        best=np.full(nrefs,-np.inf,dtype=float)
        best_lag=np.full(nrefs,-1,dtype=np.int32)
        best_scale=np.full(nrefs,-1,dtype=np.int16)
        best_reverse=np.zeros(nrefs,dtype=bool)
        # Se guardan solo los descriptores del fragmento por escala.
        # NO se calcula Procrustes durante ninguna correlacion FFT.
        query_buffers={}
        for si,sc in enumerate(self.scales):
            qp=resample(query,self.step/sc,False)
            z=tangent(qp,self.sg,False)
            if z is None or len(z)<=2*self.margin:continue
            if self.margin:qp=qp[self.margin:-self.margin]; z=z[self.margin:-self.margin]
            m=len(z)
            if m<self.min_samples:continue
            query_buffers[si]=qp
            for n,bucket in self.buckets.items():
                if m>n:continue
                pad=np.zeros(n,complex);pad[:m]=z
                fq=np.conj(fft(pad))
                for j,fwd,rev in bucket:
                    for reverse,fref in ((False,fwd),(True,rev)):
                        corr=np.abs(ifft(fref*fq))/m
                        lag=int(np.argmax(corr)); score=float(corr[lag])
                        # Debe ser estrictamente '>' para reproducir el desempate original.
                        if score<=best[j]:continue
                        best[j]=score;best_lag[j]=lag
                        best_scale[j]=si;best_reverse[j]=reverse
        return best,best_lag,best_scale,best_reverse,query_buffers

    def pro_stage(self,state,exclude=None):
        """Calcula el error solo para la alineacion FFT FINAL de cada referencia.
        Igual al resultado final del motor anterior; no repite errores de mejoras intermedias.
        """
        scores,lags,scales,reverses,buffers=state
        errors=np.full(len(scores),np.inf,dtype=float)
        for j in range(len(scores)):
            if not np.isfinite(scores[j]):continue
            if exclude is not None and exclude[j]:continue
            si=int(scales[j]);qp=buffers.get(si)
            if qp is None:continue
            coords=self.refs[j][::-1] if reverses[j] else self.refs[j]
            n=len(coords);m=len(qp)
            matched=coords[(int(lags[j])+np.arange(m))%n]
            _,err=procrustes(qp,matched)
            errors[j]=err
        return errors

def class_best_fft(values,nclasses=70):
    return np.max(values.reshape(nclasses,-1),axis=1)

def class_best_pro(values,nclasses=70):
    return np.min(values.reshape(nclasses,-1),axis=1)

def rank_metrics(order,true):
    r=int(np.flatnonzero(order==true)[0])+1
    return r,int(r==1),int(r<=5),int(r<=10),int(r<=20),int(r<=35)

def selftest():
    rng=np.random.default_rng(3535)
    t=np.linspace(0,2*np.pi,160,endpoint=False)
    refs=[]
    for i in range(4):
        r=(63+4*i+3*np.sin(3*t+i))[:,None]*np.column_stack([np.cos(t),np.sin(t)])
        r[:,0]+=i*12
        refs.append(r)
    old=Matcher(refs,scales=(.625,1.,1.5),min_samples=12)
    new=Matcher35(refs,scales=(.625,1.,1.5),min_samples=12)
    for q in (refs[1][20:75],refs[2][40:125]*.75,
              refs[0][5:85]@np.array([[.8,-.6],[.6,.8]]).T):
        a,b,*_=old.scores(q)
        state=new.fft_stage(q); x=new.pro_stage(state)
        assert np.array_equal(a,state[0]),'FFT no coincide con motor anterior'
        assert np.allclose(b,x,rtol=1e-11,atol=1e-11,equal_nan=True),'Procrustes no coincide'
    for bad in (np.array([-np.inf,-np.inf]),np.array([np.inf,-np.inf]),np.array([.5,.5])):
        on,why,gap=gate(bad,.004035600939148953)
        assert isinstance(on,(bool,np.bool_)) and not (why=='normal' and not np.isfinite(gap))
    print('SELFTEST OK: equivalencia FFT/Procrustes con motor GeoSig33 y manejo de no finitos')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',help='ZIP MPEG-7 o carpeta de 1400 GIF')
    p.add_argument('--out',default='GeoSig35_resultados')
    p.add_argument('--seed',type=int,default=20261019)
    p.add_argument('--ks',default='1,3,5,10,14',help='Referencias por clase, separadas por coma')
    p.add_argument('--threshold',type=float,default=.004035600939148953)
    p.add_argument('--starts',type=int,default=1)
    p.add_argument('--test-scales',default='0.5,1,2')
    p.add_argument('--step',type=float,default=3.)
    p.add_argument('--sg',type=int,default=11)
    p.add_argument('--margin',type=int,default=4)
    p.add_argument('--min-samples',type=int,default=12)
    p.add_argument('--max-test-images',type=int,default=0,help='Prueba corta; 0 procesa 420 imagenes')
    p.add_argument('--report-every',type=int,default=100)
    p.add_argument('--validate-original',type=int,default=3,
                   help='Primeras N consultas de cada biblioteca comparadas con Matcher anterior')
    p.add_argument('--selftest',action='store_true')
    args=p.parse_args()
    selftest()
    if args.selftest:return
    if not args.data:p.error('Falta --data')
    ks=sorted(set(int(s) for s in args.ks.split(',')))
    if not ks or any(not 1<=k<=14 for k in ks):p.error('--ks debe contener valores entre 1 y 14')
    if args.starts<1 or args.sg<5 or args.sg%2!=1 or args.step<=0 or args.margin<0:p.error('Parametros invalidos')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    names,curves,hashes,train,test,phases=prepare(args)
    if args.max_test_images:test=test[:args.max_test_images]
    scales=[float(s) for s in args.test_scales.split(',')]
    if not scales or any(s<=0 for s in scales):p.error('Escalas experimentales positivas')
    # EXACTAMENTE el subconjunto de sorteo=0 de GeoSig34-B (primeras k por clase).
    ref_by_k={k:np.array([train[ci*14+j] for ci in range(70) for j in range(k)],dtype=int)
              for k in ks}
    matchers={}
    for k in ks:
        matchers[k]=Matcher35([curves[j] for j in ref_by_k[k]],args.step,args.sg,
                              args.margin,scales=SCALES,min_samples=args.min_samples)
    detail_fields=['k','n_referencias','fraccion','escala_experimental','consulta','inicio','metodo',
                   'rank','top1','top5','top10','top20','recall35','procrustes_activado','estado_gap',
                   'gap_fft','n_clases_fft_validas','tiempo_fft_s','tiempo_pro_global_s',
                   'tiempo_pro_selectivo_s','tiempo_total_global_s','tiempo_total_selectivo_s']
    aggregated=defaultdict(lambda:np.zeros(11,dtype=float))
    warnings=defaultdict(int)
    parity_count=defaultdict(int)
    nqueries=0; total_start=time.perf_counter()
    with (out/'consultas_35.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=detail_fields);writer.writeheader()
        for frac in FRACTIONS:
            for i in test:
                for start in range(args.starts):
                    q=fragment(curves[i],frac,(phases[i]+start/args.starts)%1)
                    for factor in scales:
                        query=(q-q[0])*factor;true=i//20
                        nqueries+=1
                        for k in ks:
                            matcher=matchers[k];refs=ref_by_k[k]
                            excluded=np.array([hashes[j]==hashes[i] for j in refs],dtype=bool)
                            t=time.perf_counter();state=matcher.fft_stage(query)
                            dt_fft=time.perf_counter()-t
                            scores=state[0].copy();scores[excluded]=-np.inf
                            class_fft=class_best_fft(scores)
                            on,status,gap=gate(class_fft,args.threshold)
                            if status!='normal':warnings[(k,status)]+=1
                            order_fft=ranking(class_fft)
                            # Medida REAL: si no se activa, no se llama a Procrustes selectivo.
                            # En los casos activados, la verificacion espacial sobre el mejor
                            # alineamiento FFT final se mide por separado para la ruta selectiva.
                            if on:
                                t=time.perf_counter();errors_select=matcher.pro_stage(state,excluded)
                                dt_select_pro=time.perf_counter()-t
                                order_select=ranking(class_best_pro(errors_select),ascending=True)
                            else:
                                dt_select_pro=0.;order_select=order_fft
                            # Control global: calcula Procrustes SIEMPRE, independientemente
                            # de la regla. Al no reejecutar FFT, se mide coste por etapas.
                            t=time.perf_counter();errors_global=matcher.pro_stage(state,excluded)
                            dt_global_pro=time.perf_counter()-t
                            order_global=ranking(class_best_pro(errors_global),ascending=True)
                            if on and not np.array_equal(order_select,order_global):
                                raise AssertionError('La rama selectiva difiere del Procrustes global')
                            if parity_count[k]<args.validate_original:
                                old=Matcher([curves[j] for j in refs],args.step,args.sg,
                                            args.margin,scales=SCALES,min_samples=args.min_samples)
                                old_scores,old_errors,*_=old.scores(query)
                                old_scores[excluded]=-np.inf;old_errors[excluded]=np.inf
                                assert np.array_equal(scores,old_scores),f'FFT distinta k={k}'
                                assert np.allclose(errors_global,old_errors,rtol=1e-11,atol=1e-11,equal_nan=True),f'Pro distinta k={k}'
                                parity_count[k]+=1
                            cases={'FFT':(order_fft,False),
                                   'Procrustes_global':(order_global,True),
                                   'Selectivo_fijo_B':(order_select,on)}
                            for method,(order,active) in cases.items():
                                rank,t1,t5,t10,t20,t35=rank_metrics(order,true)
                                row=dict(k=k,n_referencias=70*k,fraccion=frac,
                                         escala_experimental=factor,consulta=names[i],inicio=start,
                                         metodo=method,rank=rank,top1=t1,top5=t5,top10=t10,
                                         top20=t20,recall35=t35,procrustes_activado=int(active),
                                         estado_gap=status,gap_fft=gap,
                                         n_clases_fft_validas=int(np.isfinite(class_fft).sum()),
                                         tiempo_fft_s=dt_fft,tiempo_pro_global_s=dt_global_pro,
                                         tiempo_pro_selectivo_s=dt_select_pro,
                                         tiempo_total_global_s=dt_fft+dt_global_pro,
                                         tiempo_total_selectivo_s=dt_fft+dt_select_pro)
                                writer.writerow(row)
                                a=aggregated[(k,method)]
                                a+=np.array([1,t1,t5,t10,t20,t35,int(active),dt_fft,
                                             dt_global_pro,dt_select_pro,int(status!='normal')],float)
                        if args.report_every and nqueries%args.report_every==0:
                            f.flush()
                            print(f'{nqueries} consultas | {time.perf_counter()-total_start:.1f}s | ultima {names[i]}',flush=True)
    with (out/'resumen_35.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['k','n_referencias','metodo','n','top1','top5','top10','top20',
                                    'recall35','fraccion_procrustes','media_fft_s',
                                    'media_pro_global_s','media_pro_selectivo_s',
                                    'media_total_global_s','media_total_selectivo_s','consultas_gap_invalido'])
        for (k,method),a in sorted(aggregated.items()):
            n=a[0]
            w.writerow([k,70*k,method,int(n),*[a[j]/n for j in (1,2,3,4,5,6,7,8,9)],
                        (a[7]+a[8])/n,(a[7]+a[9])/n,int(a[10])])
    with (out/'advertencias_35.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['k','estado','cantidad_consultas'])
        for (k,status),count in sorted(warnings.items()):w.writerow([k,status,count])
    config=vars(args).copy()
    config.update(n_consultas_unicas=nqueries,n_consultas_por_k=nqueries,
                  imagenes_test=len(test),n_train=980,
                  splits='GeoSig34-B: seed fija, primeras 14 por clase, sorteo=0',
                  sha256_dataset=hashlib.sha256(Path(args.data).read_bytes()).hexdigest() if Path(args.data).is_file() else None,
                  tiempo_total_segundos=time.perf_counter()-total_start,
                  versiones=dict(python=sys.version,numpy=np.__version__,opencv=cv2.__version__,plataforma=platform.platform()),
                  advertencia_tiempos='Los tiempos FFT y Procrustes global/selectivo son medidos por etapa en el mismo pase; sus sumas no son cronometrajes independientes de procesos completos. Procrustes selectivo se llama solo si se activa. Procrustes global se cronometra como control separado; medirlo ademas afecta caches y duracion total del ensayo.',
                  nota='Consultas equivalentes GeoSig34-B. Subconjuntos fijos sorteo 0. El selector fijo B no fue reentrenado.')
    (out/'config_35.json').write_text(json.dumps(config,indent=2,ensure_ascii=False),encoding='utf-8')
    print(f'FINALIZADO: {nqueries} consultas x {len(ks)} bibliotecas | {config["tiempo_total_segundos"]:.1f}s | {out}',flush=True)

if __name__=='__main__':main()

