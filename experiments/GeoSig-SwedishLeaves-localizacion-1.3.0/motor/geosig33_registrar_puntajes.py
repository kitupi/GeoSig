#!/usr/bin/env python3
"""GeoSig32: MPEG-7, FFT multiescala vs FFT+Procrustes, evaluacion pareada sin leakage.
Python 3.10+, numpy, scipy, opencv-python, Pillow.
"""
import argparse, csv, hashlib, io, json, time, zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from scipy.signal import savgol_filter
from scipy.fft import fft, ifft

FRACTIONS=(.20,.35,.55)
SCALES=(.5,.625,.75,.875,1.,1.25,1.5,1.75,2.)

def load(path):
    p=Path(path)
    if p.is_dir():
        return [(q.stem.rsplit('-',1)[0],q.name,q.read_bytes()) for q in sorted(p.rglob('*.gif'))]
    with zipfile.ZipFile(p) as z:
        return [(Path(s).stem.rsplit('-',1)[0],Path(s).name,z.read(s)) for s in sorted(z.namelist()) if s.lower().endswith('.gif')]

def contour(blob):
    a=np.asarray(Image.open(io.BytesIO(blob)).convert('L'))
    mask=(a>127).astype('uint8')
    # GeoSig40B: silueta blanca y fondo negro, SIN inversión por porcentaje de blanco.
    # Excepción documental: el GIF rat-09 de esta copia MPEG-7 tiene el fondo blanco.
    # Se identifica por SHA256 de los bytes originales; otras imágenes nunca se invierten.
    if hashlib.sha256(blob).hexdigest() == '29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102':
        mask = 1 - mask
    cs,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    if not cs:raise ValueError('Imagen sin contorno')
    p=max(cs,key=cv2.contourArea)[:,0,:].astype(float)
    return p,hashlib.sha256(mask.tobytes()+str(mask.shape).encode()).hexdigest()

def resample(p,step,closed):
    if closed:p=np.vstack([p,p[0]])
    d=np.linalg.norm(np.diff(p,axis=0),axis=1)
    arc=np.r_[0,np.cumsum(d)]
    if arc[-1]<=0:raise ValueError('Contorno degenerado')
    n=max(2,int(np.ceil(arc[-1]/step)))
    t=np.arange(n)*arc[-1]/n if closed else np.linspace(0,arc[-1],n)
    return np.column_stack([np.interp(t,arc,p[:,j]) for j in (0,1)])

def fragment(full,fraction,phase):
    p=np.vstack([full,full[0]])
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    perimeter=arc[-1];start=phase*perimeter;length=fraction*perimeter
    n=max(30,int(np.ceil(length)))
    s=(start+np.linspace(0,length,n))%perimeter
    return np.column_stack([np.interp(s,arc,p[:,j]) for j in (0,1)])

def tangent(p,sg,closed):
    w=min(sg,len(p) if len(p)%2 else len(p)-1)
    if w<5:return None
    dx=savgol_filter(p[:,0],w,3,deriv=1,mode='wrap' if closed else 'interp')
    dy=savgol_filter(p[:,1],w,3,deriv=1,mode='wrap' if closed else 'interp')
    z=dx+1j*dy
    return z/np.maximum(abs(z),1e-12)

def procrustes(q,m):
    # Traslacion y rotacion libres; escala isotropica positiva. No reflexion.
    q=q-q.mean(axis=0);m=m-m.mean(axis=0)
    den=np.sum(q*q);norm=np.sum(m*m)
    if den<1e-10 or norm<1e-10:return np.nan,np.inf
    qc=q[:,0]+1j*q[:,1];mc=m[:,0]+1j*m[:,1]
    c=np.vdot(qc,mc)/den
    e=np.sqrt(np.sum(np.abs(mc-c*qc)**2)/norm)
    return float(abs(c)),float(e)

class Matcher:
    def __init__(self,ref_curves,step=3.,sg=11,margin=4,scales=SCALES,min_samples=12):
        self.step,self.sg,self.margin,self.scales,self.min_samples=step,sg,margin,tuple(scales),min_samples
        self.refs=[];buckets=defaultdict(list)
        for j,p in enumerate(ref_curves):
            rp=resample(p,step,True);z=tangent(rp,sg,True)
            if z is None:raise ValueError('Referencia demasiado corta')
            self.refs.append(rp)
            buckets[len(z)].append((j,fft(z),fft(-z[::-1])))
        self.buckets=buckets

    def scores(self,query):
        nrefs=len(self.refs)
        best_fft=np.full(nrefs,-np.inf)
        best_err=np.full(nrefs,np.inf)
        best_a=np.full(nrefs,np.nan)
        best_lag=np.full(nrefs,-1,dtype=int)
        best_scale=np.full(nrefs,np.nan)
        best_reverse=np.zeros(nrefs,dtype=bool)
        for sc in self.scales:
            qp=resample(query,self.step/sc,False)
            z=tangent(qp,self.sg,False)
            if z is None or len(z)<=2*self.margin:continue
            if self.margin: qp=qp[self.margin:-self.margin];z=z[self.margin:-self.margin]
            m=len(z)
            if m<self.min_samples:continue
            for n,bucket in self.buckets.items():
                if m>n:continue
                pad=np.zeros(n,complex);pad[:m]=z
                fq=np.conj(fft(pad))
                for j,fwd,rev in bucket:
                    for is_reverse,fref in ((False,fwd),(True,rev)):
                        corr=np.abs(ifft(fref*fq))/m
                        lag=int(np.argmax(corr));score=float(corr[lag])
                        if score<=best_fft[j]:continue
                        coords=self.refs[j][::-1] if is_reverse else self.refs[j]
                        matched=coords[(lag+np.arange(m))%n]
                        a,err=procrustes(qp,matched)
                        best_fft[j]=score;best_err[j]=err;best_a[j]=a
                        best_lag[j]=lag;best_scale[j]=sc;best_reverse[j]=is_reverse
        return best_fft,best_err,best_a,best_lag,best_scale,best_reverse

def rank_classes(image_scores,train_classes,nclasses):
    best=np.array([np.max(image_scores[train_classes==c]) for c in range(nclasses)])
    # -inf (FFT) y +inf (errores) permanecen en posiciones finales.
    return np.lexsort((np.arange(nclasses),-best)),best

def run(args):
    if args.starts<1 or args.step<=0 or args.sg<5 or args.sg%2!=1 or args.margin<0:raise ValueError('Parametros invalidos')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    raw=load(args.data);groups=defaultdict(list)
    for c,n,b in raw:groups[c].append((n,b))
    classes=sorted(groups)
    if len(classes)!=70 or any(len(groups[c])!=20 for c in classes):raise ValueError('Se necesitan 70 clases con 20 GIF por clase')
    items=[(c,n,b) for c in classes for n,b in sorted(groups[c])]
    curves=[];hashes=[];names=[]
    for c,n,b in items:
        p,h=contour(b);curves.append(p);hashes.append(h);names.append(n)
    rng=np.random.default_rng(args.seed)
    train=[];test=[]
    for ci in range(70):
        ids=np.arange(ci*20,(ci+1)*20);rng.shuffle(ids)
        train.extend(ids[:14]);test.extend(ids[14:])
    train=np.array(sorted(train));test=np.array(sorted(test))
    if args.one_per_class:test=np.array([next(i for i in test if i//20==c) for c in range(70)])
    if args.max_test_images:test=test[:args.max_test_images]
    train_classes=train//20
    matcher=Matcher([curves[j] for j in train],args.step,args.sg,args.margin,min_samples=args.min_samples)
    phases=rng.random(len(items))
    experimental_scales=[float(s) for s in args.test_scales.split(',')]
    if any(s<=0 for s in experimental_scales):raise ValueError('Las escalas deben ser positivas')
    methods=('FFT','Procrustes','Hibrido')
    counts=defaultdict(lambda:np.zeros(6,float))
    config=dict(seed=args.seed,starts=args.starts,step=args.step,sg=args.sg,margin=args.margin,
                min_samples=args.min_samples,search_scales=SCALES,test_scales=experimental_scales,
                train_images=len(train),test_images=len(test),fractions=FRACTIONS,
                hybrid_weight=args.hybrid_weight,method='FFT multiescala vs error Procrustes vs hibrido',
                notes='Procrustes usa SOLO el mejor lag FFT por imagen y escala. Sin labels ni factores experimentales en matcher. Las escalas experimentales solo se usan en generador. Mismo split y consultas para todos los metodos. Hibrido no calibrado: FFT - peso * error. Imagenes train/test distintas. Exclusion hash binario exacto.')
    (out/'config.json').write_text(json.dumps(config,indent=2,ensure_ascii=False),encoding='utf-8')
    fields=['fraccion','escala_experimental','consulta','clase_verdadera','inicio','metodo','rank','top1','top5','top10','recall35','mejor_puntaje_clase','mejor_imagen_clase','mejor_factor_procrustes_clase','mejor_escala_fft_clase','mejor_lag_clase','mejor_orientacion_inversa_clase','segundos_comparacion_total']
    t0=time.perf_counter();processed=0
    with (out/'consultas.csv').open('w',newline='',encoding='utf-8-sig') as f, (out/'puntajes_70_clases.csv').open('w',newline='',encoding='utf-8-sig') as sf:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        sw=csv.writer(sf);sw.writerow(['fraccion','escala_experimental','consulta','inicio','clase','puntaje_fft','error_procrustes','puntaje_hibrido'])
        for frac in FRACTIONS:
            for i in test:
                for start in range(args.starts):
                    q=fragment(curves[i],frac,(phases[i]+start/args.starts)%1)
                    for factor in experimental_scales:
                        observed=(q-q[0])*factor
                        t1=time.perf_counter()
                        fft_s,err,a,lag,sc,rev=matcher.scores(observed)
                        elapsed=time.perf_counter()-t1
                        excluded=np.array([hashes[j]==hashes[i] for j in train])
                        fft_s[excluded]=-np.inf;err[excluded]=np.inf
                        scores={'FFT':fft_s,'Procrustes':-err,
                                'Hibrido':fft_s-args.hybrid_weight*err}
                        # Puntajes de TODAS las clases sin utilizar la etiqueta verdadera.
                        # Permite diagnosticar margenes FFT y construir un selector sin leakage.
                        class_fft=np.array([np.max(fft_s[train_classes==c]) for c in range(70)])
                        class_err=np.array([np.min(err[train_classes==c]) for c in range(70)])
                        class_hyb=np.array([np.max(scores['Hibrido'][train_classes==c]) for c in range(70)])
                        for c in range(70):
                            sw.writerow([frac,factor,names[i],start,classes[c],class_fft[c],class_err[c],class_hyb[c]])
                        for method,values in scores.items():
                            order,best=rank_classes(values,train_classes,70)
                            trueclass=i//20
                            rank=int(np.flatnonzero(order==trueclass)[0])+1
                            eligible=np.flatnonzero(train_classes==trueclass)
                            k=int(eligible[np.argmax(values[eligible])])
                            row=dict(fraccion=frac,escala_experimental=factor,consulta=names[i],clase_verdadera=classes[trueclass],inicio=start,metodo=method,
                                     rank=rank,top1=int(rank<=1),top5=int(rank<=5),top10=int(rank<=10),recall35=int(rank<=35),
                                     mejor_puntaje_clase=float(best[trueclass]),mejor_imagen_clase=names[train[k]],
                                     mejor_factor_procrustes_clase=float(a[k]),mejor_escala_fft_clase=float(sc[k]),
                                     mejor_lag_clase=int(lag[k]),mejor_orientacion_inversa_clase=int(rev[k]),segundos_comparacion_total=elapsed)
                            w.writerow(row)
                            v=counts[(frac,factor,method)];v[:5]+=np.array([1,rank<=1,rank<=5,rank<=10,rank<=35]);v[5]+=elapsed
                        processed+=1
                        if processed%args.report_every==0:
                            f.flush();sf.flush();print(f'{processed} consultas | {time.perf_counter()-t0:.1f}s | ultima {names[i]}',flush=True)
    with (out/'resumen.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['fraccion','escala_experimental','metodo','consultas','top1','top5','top10','recall35','segundos_por_consulta_total'])
        for (frac,factor,method),v in sorted(counts.items()):
            n=v[0];w.writerow([frac,factor,method,int(n),*[v[k]/n for k in (1,2,3,4)],v[5]/n])
    print(f'FINALIZADO: {processed} consultas, {time.perf_counter()-t0:.1f} segundos. Archivos en {out}',flush=True)

def selftest():
    t=np.linspace(0,2*np.pi,120,endpoint=False)
    r=np.column_stack([80*np.cos(t)+8*np.cos(3*t),50*np.sin(t)])
    q=r[20:60];angle=.6;s=1.7
    R=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
    a,e=procrustes(q,q@R.T*s+np.array([17.,-20.]))
    assert abs(a-s)<1e-10 and e<1e-9,(a,e)
    m=Matcher([r],scales=(1.,))
    scores=m.scores(q)
    assert np.isfinite(scores[0][0]) and np.isfinite(scores[1][0])
    print('Autoprueba Procrustes + FFT: OK')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',help='ZIP MPEG7 o carpeta con GIF')
    p.add_argument('--out',default='GeoSig32_resultados')
    p.add_argument('--seed',type=int,default=20261019)
    p.add_argument('--starts',type=int,default=1)
    p.add_argument('--test-scales',default='0.5,1,2',help='Ejemplo 0.5,1,2')
    p.add_argument('--one-per-class',action='store_true')
    p.add_argument('--max-test-images',type=int,default=0)
    p.add_argument('--step',type=float,default=3.)
    p.add_argument('--sg',type=int,default=11)
    p.add_argument('--margin',type=int,default=4)
    p.add_argument('--min-samples',type=int,default=12)
    p.add_argument('--hybrid-weight',type=float,default=.03)
    p.add_argument('--report-every',type=int,default=10)
    p.add_argument('--selftest',action='store_true')
    args=p.parse_args();selftest()
    if not args.selftest:
        if not args.data:p.error('Falta --data')
        run(args)

