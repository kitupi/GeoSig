#!/usr/bin/env python3
"""GeoSig37: prueba de correlacion FFT circular equivalente mediante extension periodica,
agrupando referencias de distinta longitud en tamanos FFT suaves comunes.
GeoSig35 no se modifica. No usa poda, float32 ni cache entre consultas.
"""
import argparse,csv,json,time,platform,sys,hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.fft import fft,ifft,next_fast_len
from geosig35 import Matcher35, class_best_fft,class_best_pro,rank_metrics
from geosig34b import prepare, gate,ranking
from geosig33_registrar_puntajes import SCALES,FRACTIONS,fragment,resample,tangent

class Matcher37(Matcher35):
    def __init__(self, ref_curves, step=3.,sg=11,margin=4,scales=SCALES,min_samples=12):
        super().__init__(ref_curves,step,sg,margin,scales,min_samples)
        self.groups=defaultdict(list)
        self.ref_lengths={}
        # GeoSig37: agrupar longitudes distintas en intervalos geometricos de 25%.
        # Se usa M >= 2*n_max-1 dentro de cada grupo para todas las consultas m<=n.
        bins=defaultdict(list)
        min_n=min(self.buckets)
        for n,bucket in self.buckets.items():
            bin_id=int(np.floor(np.log(n/min_n)/np.log(1.25)+1e-12))
            for j,_,_ in bucket:
                self.ref_lengths[j]=n
                bins[bin_id].append(j)
        for ids in bins.values():
            largest=max(self.ref_lengths[j] for j in ids)
            M=next_fast_len(2*largest-1)
            self.groups[M].extend(ids)
        # Conservamos señales originales reconstituidas exactamente desde las curvas
        # remuestreadas. Agrupacion almacenada en orden creciente de identificador.
        self.original_spectra={j:(fwd,rev) for n,bucket in self.buckets.items() for j,fwd,rev in bucket}
        self.group_arrays={}
        for M,ids in sorted(self.groups.items()):
            ids=sorted(ids)
            specs=[]; ns=[]
            for j in ids:
                z=tangent(self.refs[j],self.sg,True)
                n=len(z);ns.append(n)
                for signal in (z,-z[::-1]):
                    periodic=np.resize(signal,M)
                    specs.append(fft(periodic,n=M))
            self.group_arrays[M]=(np.array(ids,dtype=np.int32),np.array(ns,dtype=np.int32),np.asarray(specs).reshape(len(ids),2,M))
        self.group_summary=[(int(M),len(t[0]),int(min(t[1])),int(max(t[1]))) for M,t in self.group_arrays.items()]

    def fft_stage(self,query):
        N=len(self.refs);best=np.full(N,-np.inf)
        lags=np.full(N,-1,dtype=np.int32); scales=np.full(N,-1,dtype=np.int16)
        reverses=np.zeros(N,dtype=bool); buffers={}
        # Computar lotes por escala, pero actualizar SIEMPRE en el orden
        # de la implementacion original: escala, longitud n, referencia, sentido.
        # El maximo de cada (ref,sentido,escala) se precalcula en un solo IFFT por lote.
        for si,sc in enumerate(self.scales):
            qp=resample(query,self.step/sc,False)
            z=tangent(qp,self.sg,False)
            if z is None or len(z)<=2*self.margin:continue
            if self.margin: qp=qp[self.margin:-self.margin];z=z[self.margin:-self.margin]
            m=len(z)
            if m<self.min_samples:continue
            buffers[si]=qp
            computed={}
            for M,(ids,ns,refspectra) in self.group_arrays.items():
                active=ns>=m
                if not np.any(active):continue
                ids2=ids[active]; ns2=ns[active];r=refspectra[active]
                # Conv(z_periodica, conj(z_consulta[::-1])); salida lag+m-1.
                qfft=fft(np.conj(z[::-1]),n=M)
                spectrum=r*qfft[None,None,:]
                c=ifft(spectrum,axis=-1)
                for ii,j in enumerate(ids2):
                    n=int(ns2[ii]); segment=np.abs(c[ii,:,m-1:m-1+n])/m
                    for reverse in (False,True):
                        a=segment[int(reverse)]
                        lag=int(np.argmax(a));score=float(a[lag])
                        # Guarda conservadora: los empates proximos pueden cambiar
                        # de lag por redondeo de FFT al variar la longitud M.
                        if len(a)>1 and score-float(np.partition(a,-2)[-2])<=1e-12:
                            fref=self.original_spectra[int(j)][int(reverse)]
                            fq=np.conj(fft(np.pad(z,(0,n-m))))
                            oldcorr=np.abs(ifft(fref*fq))/m
                            lag=int(np.argmax(oldcorr));score=float(oldcorr[lag])
                        computed[(int(j),reverse)]=(score,lag)
            for n,bucket in self.buckets.items():
                if m>n:continue
                for j,_,_ in bucket:
                    for reverse in (False,True):
                        score,lag=computed[(j,reverse)]
                        if score < best[j]-1e-12:continue
                        # Recalcular con la aritmetica ORIGINAL solo candidatos que
                        # pueden superar o empatar el mejor de la referencia.
                        fref=self.original_spectra[int(j)][int(reverse)]
                        original_corr=np.abs(ifft(fref*np.conj(fft(np.pad(z,(0,n-m))))))/m
                        lag=int(np.argmax(original_corr));score=float(original_corr[lag])
                        if score<=best[j]:continue
                        best[j]=score;lags[j]=lag;scales[j]=si;reverses[j]=reverse
        return best,lags,scales,reverses,buffers

def compare(a,b,score_tol=1e-12):
    x,y=a[0],b[0]
    if not np.array_equal(np.isfinite(x),np.isfinite(y)):
        return False,'finitud',float('inf')
    finite=np.isfinite(x)
    maxerr=float(np.max(np.abs(x[finite]-y[finite]))) if finite.any() else 0.
    if maxerr>score_tol:return False,'puntaje',maxerr
    for idx,name in ((1,'lag'),(2,'escala'),(3,'sentido')):
        if not np.array_equal(a[idx],b[idx]):return False,name,maxerr
    return True,'OK',maxerr

def synthetic_test():
    rng=np.random.default_rng(37)
    refs=[]
    for j in range(10):
        t=np.linspace(0,2*np.pi,140+j*7,endpoint=False)
        r=70+6*np.cos((j%5+2)*t)
        refs.append(np.stack((r*np.cos(t)+j*2,r*np.sin(t)),axis=1))
    old=Matcher35(refs,scales=(.5,1.,1.5));new=Matcher37(refs,scales=(.5,1.,1.5))
    for q in (refs[0][15:95],refs[4][17:75]*.7,refs[7][5:120]*1.3):
        a=old.fft_stage(q);b=new.fft_stage(q)
        ok,reason,d=compare(a,b,1e-12)
        if not ok:raise AssertionError(f'SELFTEST fallo: {reason} delta={d}')
        pa=old.pro_stage(a);pb=new.pro_stage(b)
        assert np.allclose(pa,pb,rtol=1e-12,atol=1e-12,equal_nan=True)
    print('SELFTEST OK: FFT periodica y Procrustes en curvas sinteticas')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data');p.add_argument('--out',default='GeoSig37_resultados')
    p.add_argument('--seed',type=int,default=20261019)
    p.add_argument('--ks',default='14');p.add_argument('--threshold',type=float,default=.004035600939148953)
    p.add_argument('--starts',type=int,default=1);p.add_argument('--test-scales',default='0.5,1,2')
    p.add_argument('--step',type=float,default=3.);p.add_argument('--sg',type=int,default=11)
    p.add_argument('--margin',type=int,default=4);p.add_argument('--min-samples',type=int,default=12)
    p.add_argument('--max-test-images',type=int,default=0)
    p.add_argument('--validate-first',type=int,default=24)
    p.add_argument('--benchmark-queries',type=int,default=24)
    p.add_argument('--repeats',type=int,default=2)
    p.add_argument('--report-every',type=int,default=100)
    p.add_argument('--selftest',action='store_true')
    args=p.parse_args();synthetic_test()
    if args.selftest:return
    if not args.data:p.error('Falta --data')
    ks=sorted(set(int(x) for x in args.ks.split(',')))
    if any(k<1 or k>14 for k in ks):p.error('ks debe estar entre 1 y 14')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    names,curves,hashes,train,test,phases=prepare(args)
    if args.max_test_images:test=test[:args.max_test_images]
    factors=[float(x) for x in args.test_scales.split(',')]
    ref_by_k={k:np.array([train[ci*14+j] for ci in range(70) for j in range(k)],int) for k in ks}
    t_start=time.perf_counter()
    aggregate=defaultdict(lambda:np.zeros(7,float))
    counts=defaultdict(int);warnings=defaultdict(int);differences=[]
    with (out/'consultas_37.csv').open('w',newline='',encoding='utf-8-sig') as fd, \
         (out/'equivalencia_37.csv').open('w',newline='',encoding='utf-8-sig') as fe, \
         (out/'benchmark_37.csv').open('w',newline='',encoding='utf-8-sig') as fb:
        dw=csv.writer(fd); ew=csv.writer(fe);bw=csv.writer(fb)
        dw.writerow(['k','consulta','fraccion','escala_experimental','metodo','rank','top1','top5','top10','top20','recall35','activar_pro','t_fft_original_s','t_fft_nueva_s','max_error_fft','equivalencia'])
        ew.writerow(['k','consulta','fraccion','factor','equivalencia','razon','max_error_fft','n_alineaciones_distintas','n_clases_ranking_distintas'])
        bw.writerow(['k','consulta','fraccion','factor','repeticion','t_original_s','t_nueva_s'])
        for k in ks:
            refs=ref_by_k[k]
            print(f'Construyendo bibliotecas k={k}',flush=True)
            original=Matcher35([curves[j] for j in refs],args.step,args.sg,args.margin,SCALES,args.min_samples)
            optimized=Matcher37([curves[j] for j in refs],args.step,args.sg,args.margin,SCALES,args.min_samples)
            with (out/f'grupos_k{k}_37.csv').open('w',newline='') as fg:
                gw=csv.writer(fg);gw.writerow(['fft_M','cantidad_referencias','n_min','n_max']);gw.writerows(optimized.group_summary)
            cases=[]
            for frac in FRACTIONS:
                for i in test:
                    for start in range(args.starts):
                        q=fragment(curves[i],frac,(phases[i]+start/args.starts)%1)
                        for factor in factors:
                            cases.append((frac,i,factor,(q-q[0])*factor))
            # Benchmark pareado con orden alternado. No mezcla reconstruccion del Matcher.
            for qi in np.linspace(0,len(cases)-1,min(args.benchmark_queries,len(cases)),dtype=int):
                frac,i,factor,query=cases[int(qi)]
                for rep in range(args.repeats):
                    if rep%2:
                        t=time.perf_counter(); optimized.fft_stage(query); tn=time.perf_counter()-t
                        t=time.perf_counter(); original.fft_stage(query);to=time.perf_counter()-t
                    else:
                        t=time.perf_counter();original.fft_stage(query);to=time.perf_counter()-t
                        t=time.perf_counter();optimized.fft_stage(query);tn=time.perf_counter()-t
                    bw.writerow([k,names[i],frac,factor,rep,to,tn])
            fb.flush()
            print(f'k={k}: benchmark finalizado; comienza verificacion completa',flush=True)
            for qi,(frac,i,factor,query) in enumerate(cases):
                t=time.perf_counter();a=original.fft_stage(query);told=time.perf_counter()-t
                t=time.perf_counter();b=optimized.fft_stage(query);tnew=time.perf_counter()-t
                ok,reason,error=compare(a,b)
                distinct=sum(int(np.count_nonzero(a[j]!=b[j])) for j in (1,2,3))
                excluded=np.array([hashes[j]==hashes[i] for j in refs])
                sa=a[0].copy();sb=b[0].copy();sa[excluded]=-np.inf;sb[excluded]=-np.inf
                class_a=class_best_fft(sa);class_b=class_best_fft(sb)
                oa=ranking(class_a);ob=ranking(class_b)
                rankdiff=int(np.sum(oa!=ob))
                ew.writerow([k,names[i],frac,factor,int(ok),reason,error,distinct,rankdiff])
                if not ok or rankdiff:
                    differences.append((k,qi,names[i],reason,error,distinct,rankdiff))
                    fe.flush();fd.flush()
                    raise RuntimeError('Equivalencia fallida: '+str(differences[-1])+'. Ensayo detenido, no se aceptan rankings distintos.')
                selected_on,status,gap=gate(class_b,args.threshold)
                if status!='normal':warnings[(k,status)]+=1
                # Procrustes solo en motor optimizado tras equivalencia FFT estricta.
                if selected_on:
                    errors=optimized.pro_stage(b,excluded)
                    order_select=ranking(class_best_pro(errors),ascending=True)
                else:order_select=ob
                # Control de Procrustes y ranking final sobre primeras N consultas.
                if qi<args.validate_first and selected_on:
                    errors_old=original.pro_stage(a,excluded)
                    if not np.allclose(errors,errors_old,rtol=1e-12,atol=1e-12,equal_nan=True):
                        raise RuntimeError('Procrustes distinto')
                true=i//20
                for method,order in (('FFT',ob),('Selectivo_fijo_B',order_select)):
                    rank,t1,t5,t10,t20,r35=rank_metrics(order,true)
                    dw.writerow([k,names[i],frac,factor,method,rank,t1,t5,t10,t20,r35,int(selected_on),told,tnew,error,int(ok)])
                    aggregate[(k,method)]+=np.array([1,t1,t5,t10,t20,r35,tnew],float)
                counts[k]+=1
                if args.report_every and counts[k]%args.report_every==0:
                    fd.flush();fe.flush()
                    print(f'k={k}: {counts[k]}/{len(cases)} consultas, {time.perf_counter()-t_start:.1f}s',flush=True)
    with (out/'resumen_37.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['k','metodo','n','top1','top5','top10','top20','recall35','fft_optimizado_promedio_s'])
        for (k,method),x in sorted(aggregate.items()):
            w.writerow([k,method,int(x[0]),*[v/x[0] for v in x[1:]]])
    with (out/'advertencias_37.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['k','estado','cantidad']);w.writerows((k,s,n) for (k,s),n in sorted(warnings.items()))
    config=vars(args).copy();config.update(tiempo_total_segundos=time.perf_counter()-t_start,desacuerdos=len(differences),version='GeoSig37 2026-10-26',python=sys.version, numpy=np.__version__,scipy_fft='scipy.fft',cpu=platform.processor(),nota='Los dos motores se ejecutan en cada consulta; el tiempo total no es latencia individual. No hay cache entre consultas ni poda.')
    (out/'config_37.json').write_text(json.dumps(config,indent=2,ensure_ascii=False))
    print('COMPLETADO; equivalencia FFT: 100% de las consultas ejecutadas',flush=True)
if __name__=='__main__':main()

