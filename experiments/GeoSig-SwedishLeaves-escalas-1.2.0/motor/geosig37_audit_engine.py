# GeoSig37-B: instrumentacion; preserva intactos los motores originales.
from geosig37 import Matcher37
import numpy as np
from scipy.fft import fft,ifft
from geosig33_registrar_puntajes import resample,tangent

class Matcher37Audit(Matcher37):
    def __init__(self,*args,mode="protected",**kwargs):
        if mode not in ("protected","pure"):raise ValueError(mode)
        self.mode=mode
        super().__init__(*args,**kwargs)
    def fft_stage(self,query):
        import time
        self.audit = dict(tie=0, confirmation=0, tie_s=0., confirmation_s=0., candidates=0, group_s=0.)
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
                _group_start=time.perf_counter()
                c=ifft(spectrum,axis=-1)
                self.audit["group_s"]+=time.perf_counter()-_group_start
                for ii,j in enumerate(ids2):
                    n=int(ns2[ii]); segment=np.abs(c[ii,:,m-1:m-1+n])/m
                    for reverse in (False,True):
                        a=segment[int(reverse)]
                        lag=int(np.argmax(a));score=float(a[lag])
                        # Guarda conservadora: los empates proximos pueden cambiar
                        # de lag por redondeo de FFT al variar la longitud M.
                        if self.mode != "pure" and len(a)>1 and score-float(np.partition(a,-2)[-2])<=1e-12:
                            self.audit["tie"]+=1
                            _t=time.perf_counter()
                            fref=self.original_spectra[int(j)][int(reverse)]
                            fq=np.conj(fft(np.pad(z,(0,n-m))))
                            oldcorr=np.abs(ifft(fref*fq))/m
                            lag=int(np.argmax(oldcorr));score=float(oldcorr[lag])
                            self.audit["tie_s"]+=time.perf_counter()-_t
                        computed[(int(j),reverse)]=(score,lag)
            for n,bucket in self.buckets.items():
                if m>n:continue
                for j,_,_ in bucket:
                    for reverse in (False,True):
                        score,lag=computed[(j,reverse)]
                        if score < best[j]-1e-12:continue
                        # AUDITORIA 37-B: el modo pure omite la confirmacion,
                        # el modo protected la ejecuta como GeoSig37 original.
                        self.audit["candidates"]+=1
                        if self.mode == "protected":
                            self.audit["confirmation"]+=1
                            _t=time.perf_counter()
                            fref=self.original_spectra[int(j)][int(reverse)]
                            original_corr=np.abs(ifft(fref*np.conj(fft(np.pad(z,(0,n-m))))))/m
                            lag=int(np.argmax(original_corr));score=float(original_corr[lag])
                            self.audit["confirmation_s"]+=time.perf_counter()-_t
                        if score<=best[j]:continue
                        best[j]=score;lags[j]=lag;scales[j]=si;reverses[j]=reverse
        return best,lags,scales,reverses,buffers

