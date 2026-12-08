"""Adaptador SwedishLeaves 1.3.0. Localización oráculo y escala; motor intacto.
No evalúa ranking ni confianza calibrada. Ver CAMBIOS.md y PROTOCOLO.md."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import argparse,csv,hashlib,io,json,platform,re,sys,time,zipfile
from pathlib import Path
import numpy as np
from PIL import Image
import cv2
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'motor'))
from geosig33_registrar_puntajes import contour,fragment,SCALES
from geosig34b import gate,ranking
from geosig37_audit_engine import Matcher37Audit
SEED=20261019
THRESHOLD=.004035600939148953
QUERY_SCALES=(1.,.5,2.) # Control histórico primero; mismo conjunto de factores 0.5/1/2.

def verify_package():
    manifest=json.loads((ROOT/'manifest_sha256.json').read_text(encoding='utf-8'))
    for name,expected in manifest.items():
        if digest((ROOT/name).read_bytes())!=expected:
            raise ValueError(f'Archivo del paquete modificado: {name}. Restituya el ZIP original.')

def save(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def digest(data):return hashlib.sha256(data).hexdigest()
def csvsave(path,rows):
    if not rows:return
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def run(a):
    verify_package()
    src=Path(a.data)
    if not src.is_file():raise ValueError(f'No existe el ZIP: {src}')
    out=Path(a.out)
    if out.exists():raise ValueError('La carpeta de salida ya existe. Cambie --out para preservar resultados.')
    if out.with_name(out.name+'.zip').exists():raise ValueError('El ZIP de salida ya existe. Cambie --out.')
    out.mkdir(parents=True)
    save(out/'estado.json',{'status':'iniciado'})
    started=time.perf_counter()
    baseline=json.loads((ROOT/'baseline/protocolo.json').read_text(encoding='utf-8'))
    pilot=json.loads((ROOT/'baseline/protocolo_piloto.json').read_text(encoding='utf-8'))
    previous=list(csv.DictReader((ROOT/'baseline/ranking.csv').open(encoding='utf-8-sig')))
    lookup={(r['image'],float(r['fraction']),r['method']):r for r in previous}
    if len(previous)!=5490 or len(lookup)!=5490:raise ValueError('Baseline incompleto o duplicado.')
    if digest(src.read_bytes())!=baseline['dataset_sha256']:
        raise ValueError('El ZIP de imágenes difiere del usado en el piloto. No se ejecutará otro conjunto silenciosamente.')
    with zipfile.ZipFile(src) as z:
        groups={};ignored=[]
        for name in sorted(z.namelist()):
            base=Path(name).name
            if name.startswith('__MACOSX/') or base.startswith('.') or name.endswith('/'):continue
            m=re.fullmatch(r'(\d{2})_(\d+)bw\.(jpg|jpeg|png|bmp|tif|tiff)',base,re.I)
            if not m:
                ignored.append(name);continue
            groups.setdefault(m[1],[]).append(name)
        save(out/'inventario.json',{'por_clase':{c:len(v) for c,v in groups.items()},'ignorados':ignored})
        classes=sorted(groups)
        if len(classes)!=15 or any(len(groups[c])<15 for c in classes):
            raise ValueError('Se esperan 15 clases, cada una con al menos 15 archivos NN_nnn bw (sin espacio). Ver inventario.json.')
        if classes!=baseline['classes'] or any(len(groups[c])!=75 for c in classes):
            raise ValueError('Se requieren las mismas 15 clases de 75 imágenes del piloto.')
        # Selección congelada: se importa la galería, sin volver a sortearla.
        refs=[tuple(r) for r in baseline['references']]
        pilot_queries={n:(c,phase) for c,n,phase in pilot['queries']}
        ref_names={n for c,n in refs}
        available={n for names in groups.values() for n in names}
        if not ref_names.issubset(available) or not set(pilot_queries).issubset(available):
            raise ValueError('Faltan archivos del piloto.')
        # Importar exactamente consultas y fases del ranking completo, sin otro sorteo.
        queries=[tuple(q) for q in baseline['queries']]
        query_names={n for c,n,phase in queries}
        if len(refs)!=210 or len(ref_names)!=210 or len(queries)!=915 or len(query_names)!=915:
            raise ValueError('Partición histórica inválida.')
        if ref_names & query_names or not query_names.issubset(available):
            raise ValueError('Solapamiento galería/consulta o imágenes ausentes.')
        audit=[];curves={};hashes={};errors=[];geometry={}
        # Una única regla de entrada: hoja oscura (<128), sin suavizado ni redimensionado.
        for c,name in refs+[(c,n) for c,n,_ in queries]:
            try:
                blob=z.read(name);gray=np.array(Image.open(io.BytesIO(blob)).convert('L'))
                mask=(gray<128).astype('uint8')*255
                n,_,stats,_=cv2.connectedComponentsWithStats(mask,8)
                sizes=sorted(stats[1:,cv2.CC_STAT_AREA].tolist(),reverse=True)
                border=np.r_[mask[0],mask[-1],mask[:,0],mask[:,-1]]
                if not sizes or np.mean(border>0)>.5:raise ValueError('Máscara vacía o polaridad/borde sospechoso')
                buf=io.BytesIO();Image.fromarray(mask).save(buf,format='PNG')
                p,h=contour(buf.getvalue());curves[name]=p;hashes[name]=h
                perimeter=float(np.linalg.norm(np.diff(np.vstack([p,p[0]]),axis=0),axis=1).sum())
                geometry[name]=dict(width=int(gray.shape[1]),height=int(gray.shape[0]),contour_points=len(p),perimeter_px=perimeter)
                audit.append(dict(image=name,clase=c,width=gray.shape[1],height=gray.shape[0],niveles=len(np.unique(gray)),perimeter_px=perimeter,contour_points=len(p),componentes=n-1,area_principal=sizes[0],area_secundaria=sum(sizes[1:]),pixeles_borde=int((border>0).sum()),pixeles_sensibles_100_150=int(((gray<100)!=(gray<150)).sum()),sha256_original=digest(blob),sha256_mascara=h))
            except Exception as e:errors.append({'image':name,'error':str(e)})
        csvsave(out/'auditoria_entradas.csv',audit);save(out/'errores_entrada.json',errors)
        if errors:raise ValueError('Hay errores de entrada. No se sustituyeron hojas. Ver errores_entrada.json.')
    save(out/'protocolo.json',dict(version='1.3.0',seed=SEED,data=str(src),dataset_sha256=digest(src.read_bytes()),classes=classes,references=refs,queries=queries,fractions=[.2,.35,.55],query_scales=list(QUERY_SCALES),step=3,sg=11,margin=4,min_samples=12,internal_scales=SCALES,threshold=THRESHOLD,mode='pure',python=sys.version,platform=platform.platform(),motor_sha256={p.name:digest(p.read_bytes()) for p in sorted((ROOT/'motor').glob('*.py'))},note='Localización oráculo Top1 FFT: cada fragmento contra su propia hoja, sin comunicar fase, fracción o escala verdaderas al matcher. Mismas 915 consultas y fases; máscara <128; sin resize. Métricas GeoSig44, soporte completo; umbral exploratorio 0.02. Las 210 referencias de ranking se auditan pero no participan en esta búsqueda.'))
    old_audit={r['image']:r for r in csv.DictReader((ROOT/'baseline/auditoria_entradas.csv').open(encoding='utf-8-sig'))}
    input_diffs=[]
    for r in audit:
        for field in ('sha256_original','sha256_mascara','width','height','contour_points'):
            if str(r[field])!=old_audit[r['image']][field]:input_diffs.append(dict(image=r['image'],campo=field))
    save(out/'reproduccion_entradas.json',dict(imagenes=len(audit),diferencias=input_diffs))
    if input_diffs:raise ValueError('La extracción difiere del ensayo anterior. Ver reproduccion_entradas.json.')
    from geosig44_extremos_completos import predict_complete_support,symmetric_geometry,position_errors
    import importlib.metadata
    save(out/'entorno.json',{pkg:importlib.metadata.version(pkg) for pkg in ('numpy','scipy','Pillow','opencv-python')})
    rows=[];arrays={};total=len(queries)*9
    print(f'Localización oráculo: {len(queries)} hojas, {total} condiciones.',flush=True)
    with (out/'consultas.jsonl').open('w',encoding='utf-8') as log:
        for ci,(c,name,phase) in enumerate(queries):
            # Una referencia por consulta: la propia silueta; mismo protocolo oráculo de MPEG-7.
            tprep=time.perf_counter()
            matcher=Matcher37Audit([curves[name]],3.,11,4,SCALES,12,mode='pure')
            prep=time.perf_counter()-tprep
            ref=matcher.refs[0]
            diag=float(np.linalg.norm(np.ptp(curves[name],axis=0)))
            arrays[f'contorno_{ci:04d}']=curves[name]
            for fi,frac in enumerate((.2,.35,.55)):
                truth=fragment(curves[name],frac,phase)
                arrays[f'verdad_{ci:04d}_{fi}']=truth
                for si,scale in enumerate(QUERY_SCALES):
                    key=f'pred_{ci:04d}_{fi}_{si}'
                    query=(truth-truth[0])*scale
                    t=time.perf_counter();state=matcher.fft_stage(query);elapsed=time.perf_counter()-t
                    score,lags,scale_ids,reverses,buffers=state
                    valid=bool(np.isfinite(score[0]) and int(scale_ids[0])>=0)
                    row=dict(image=name,clase=c,image_id=ci,grupo='piloto' if name in pilot_queries else 'nuevo',
                        phase=float(phase),fraction=frac,scale=scale,valido=int(valid),
                        fft_score=float(score[0]) if valid else None,escala_estimada=None,escala_compensacion_real=1/scale,
                        error_relativo_escala=None,escala_exacta=0,escala_error_menor_10pct=0,
                        lag=None,invertido=None,muestras=None,excede_una_vuelta=None,
                        chamfer_simetrica_norm=None,p95_simetrico_norm=None,hausdorff_norm=None,
                        cobertura_mutua_1pct=None,cobertura_mutua_2pct=None,
                        error_punto_inicial_norm=None,error_punto_final_norm=None,
                        error_inicio_perimetro_frac=None,indice_inicio_real=None,indice_inicio_estimado=None,
                        sentido_coincidente=None,acierto_chamfer_2pct=0,acierto_p95_2pct=0,acierto_estricto=0,
                        diagonal_px=diag,time_fft_s=elapsed,preparacion_hoja_s=prep,
                        archivo_geometria='geometria.npz',clave_prediccion=key if valid else '',
                        clave_verdad=f'verdad_{ci:04d}_{fi}',clave_contorno=f'contorno_{ci:04d}',
                        estado='valido' if valid else 'sin_hipotesis_finita')
                    if valid:
                        estimated=float(SCALES[int(scale_ids[0])])
                        # Esta función no recibe verdad, fase, fracción ni escala de generación.
                        h=predict_complete_support(ref,query,estimated,int(lags[0]),int(reverses[0]),3.,11,4,12)
                        arrays[key]=h['pred']
                        # La verdad entra solo en las métricas posteriores a la predicción.
                        h['truth']=truth
                        metrics=symmetric_geometry(h['pred'],truth,diag);pos=position_errors(ref,h)
                        err=abs(estimated-1/scale)/(1/scale)
                        row.update(metrics);row.update(pos)
                        row.update(escala_estimada=estimated,error_relativo_escala=err,
                            escala_exacta=int(np.isclose(estimated,1/scale,rtol=0,atol=1e-12)),
                            escala_error_menor_10pct=int(err<.1),lag=int(lags[0]),invertido=int(reverses[0]),
                            muestras=h['m'],excede_una_vuelta=h['excede_una_vuelta'],
                            acierto_chamfer_2pct=int(metrics['chamfer_simetrica_norm']<=.02),
                            acierto_p95_2pct=int(metrics['p95_simetrico_norm']<=.02),
                            acierto_estricto=int(metrics['p95_simetrico_norm']<=.02 and pos['error_inicio_perimetro_frac']<=.02 and pos['sentido_coincidente']==1))
                    rows.append(row);log.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');log.flush()
            # Guardado acumulado y avance por hoja; no se descartan hipótesis inválidas.
            csvsave(out/'localizacion.csv',rows)
            elapsed_all=time.perf_counter()-started
            eta=elapsed_all/(ci+1)*(len(queries)-ci-1)
            save(out/'estado.json',dict(status='en_curso',hojas=ci+1,condiciones=len(rows),total=total))
            print(f'Hoja {ci+1}/{len(queries)}; condiciones {len(rows)}/{total}; {elapsed_all:.1f}s; restante aprox. {eta/60:.1f} min',flush=True)
    np.savez_compressed(out/'geometria.npz',**arrays)
    summaries=[]
    for group in ('total','nuevo','piloto'):
        for frac in ('total',.2,.35,.55):
            for scale in ('total',1.,.5,2.):
                subset=[r for r in rows if (group=='total' or r['grupo']==group) and (frac=='total' or r['fraction']==frac) and (scale=='total' or r['scale']==scale)]
                valid=[r for r in subset if r['valido']]
                item=dict(grupo=group,fraction=frac,scale=scale,n_total=len(subset),n_validos=len(valid),n_invalidos=len(subset)-len(valid))
                for field in ('acierto_p95_2pct','acierto_chamfer_2pct','acierto_estricto','escala_exacta','escala_error_menor_10pct'):
                    count=sum(r[field] for r in subset)
                    item[field+'_n']=count;item[field+'_sobre_total']=count/len(subset)
                    item[field+'_sobre_validos']=count/len(valid) if valid else None
                for field in ('p95_simetrico_norm','error_relativo_escala','error_inicio_perimetro_frac'):
                    item[field+'_mediana']=float(np.median([r[field] for r in valid])) if valid else None
                summaries.append(item)
    csvsave(out/'resumen.csv',summaries)
    save(out/'estado.json',dict(status='completo',hojas=len(queries),condiciones=len(rows),validos=sum(r['valido'] for r in rows),total_s=time.perf_counter()-started))
    with zipfile.ZipFile(out.with_name(out.name+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,str(p.relative_to(out.parent)))
    print('Terminado. Enviar: '+str(out.with_name(out.name+'.zip')),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Localización oráculo SwedishLeaves; GeoSig congelado.')
    parser.add_argument('--data',default=r'C:\Users\Jose\Documents\ComputerVision\leaves.zip')
    parser.add_argument('--out',default='resultados_leaves_localizacion')
    args=parser.parse_args()
    try:run(args)
    except Exception as exc:
        print(f'ERROR: {exc}',file=sys.stderr)
        raise
