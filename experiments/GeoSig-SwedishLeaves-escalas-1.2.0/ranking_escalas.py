"""Adaptador SwedishLeaves 1.2.0. Escalas aplicadas 0.5/1/2; motor intacto.
No evalúa localización. Ver CAMBIOS.md y PROTOCOLO.md."""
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
    differences=[];control_count=0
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
    save(out/'protocolo.json',dict(version='1.2.0',seed=SEED,data=str(src),dataset_sha256=digest(src.read_bytes()),classes=classes,references=refs,queries=queries,fractions=[.2,.35,.55],query_scales=list(QUERY_SCALES),step=3,sg=11,margin=4,min_samples=12,internal_scales=SCALES,threshold=THRESHOLD,mode='pure',python=sys.version,platform=platform.platform(),motor_sha256={p.name:digest(p.read_bytes()) for p in sorted((ROOT/'motor').glob('*.py'))},note='Ranking ante escala, factores aplicados 1/0.5/2. No se informa escala verdadera al matcher. Ranking ampliado: mismas 210 referencias, 915 consultas (15 piloto + 900 nuevas); máscara <128 invertida; sin suavizado ni resize; exclusión de máscaras idénticas; Top7 descarta 53.33%, Top8 descarta 46.67%; parámetros históricos sin ajuste.'))
    old_audit={r['image']:r for r in csv.DictReader((ROOT/'baseline/auditoria_entradas.csv').open(encoding='utf-8-sig'))}
    input_diffs=[]
    for r in audit:
        for field in ('sha256_original','sha256_mascara','width','height','contour_points'):
            if str(r[field])!=old_audit[r['image']][field]:input_diffs.append(dict(image=r['image'],campo=field))
    save(out/'reproduccion_entradas.json',dict(imagenes=len(audit),diferencias=input_diffs))
    if input_diffs:raise ValueError('La extracción difiere del ensayo anterior. Ver reproduccion_entradas.json.')
    print('Preparando galería: 210 referencias...',flush=True)
    t=time.perf_counter();matcher=Matcher37Audit([curves[n] for _,n in refs],3.,11,4,SCALES,12,mode='pure');prep=time.perf_counter()-t
    import importlib.metadata
    save(out/'entorno.json',{pkg:importlib.metadata.version(pkg) for pkg in ('numpy','scipy','Pillow','opencv-python')})
    ref_classes=np.array([classes.index(c) for c,_ in refs]);rows=[];scores_rows=[]
    with (out/'consultas.jsonl').open('w',encoding='utf-8') as log, (out/'puntajes_parciales.csv').open('w',newline='',encoding='utf-8-sig') as score_log:
        score_writer=csv.DictWriter(score_log,fieldnames=['image','fraction','scale','method','clase_candidata','score','valido','menor_es_mejor']);score_writer.writeheader()
        for ci,(c,name,phase) in enumerate(queries):
            excluded=np.array([hashes[n]==hashes[name] for _,n in refs])
            for frac in (.2,.35,.55):
                for scale in QUERY_SCALES:
                    q=fragment(curves[name],frac,phase);q=(q-q[0])*scale
                    t=time.perf_counter();state=matcher.fft_stage(q)
                    fs=state[0].copy();fs[excluded]=-np.inf
                    ff=np.array([np.max(fs[ref_classes==k]) for k in range(15)])
                    on,_,gap=gate(ff,THRESHOLD);fft_time=time.perf_counter()-t
                    if on:
                        es=matcher.pro_stage(state,excluded)
                        selected=np.array([np.min(es[ref_classes==k]) for k in range(15)])
                    else:selected=ff
                    total=time.perf_counter()-t
                    for method,scores,asc,elapsed in [('GeoSig_FFT',ff,False,fft_time),('GeoSig_selectivo',selected,bool(on),total)]:
                        order=ranking(scores,asc);true=classes.index(c)
                        rank=int(np.flatnonzero(order==true)[0])+1 if np.isfinite(scores[true]) else None
                        row=dict(image=name,clase=c,grupo='piloto' if name in pilot_queries else 'nuevo',phase=phase,**geometry[name],fraction=frac,scale=scale,method=method,rank=rank,top1=int(rank is not None and rank<=1),top7=int(rank is not None and rank<=7),top8=int(rank is not None and rank<=8),clases_validas=int(np.isfinite(scores).sum()),procrustes=int(method=='GeoSig_selectivo' and on),time_s=elapsed,referencias_excluidas=int(excluded.sum()))
                        if scale==1.:
                            control_count+=1
                            before=lookup[(name,frac,method)]
                            for field in ('rank','top1','top7','top8','clases_validas','procrustes','referencias_excluidas'):
                                value=str(row[field] if row[field] is not None else '')
                                if value!=before[field]:differences.append(dict(image=name,fraction=frac,method=method,campo=field,antes=before[field],ahora=value))
                        rows.append(row);log.write(json.dumps(row,allow_nan=False)+'\n')
                        new_scores=[dict(image=name,fraction=frac,scale=scale,method=method,clase_candidata=cl,score=float(scores[k]) if np.isfinite(scores[k]) else '',valido=int(np.isfinite(scores[k])),menor_es_mejor=int(asc)) for k,cl in enumerate(classes)]
                        scores_rows.extend(new_scores);score_writer.writerows(new_scores)
                    log.flush();score_log.flush()
                    completed=len(rows)//2; elapsed_run=time.perf_counter()-started
                    eta=(elapsed_run/max(completed,1))*(len(queries)*9-completed)
                    print(f'{completed}/{len(queries)*9} {Path(name).name} retazo={frac} escala={scale:g} rango={rows[-1]["rank"]} top7={rows[-1]["top7"]} ETA~{eta/60:.1f} min',flush=True)
            # Checkpoint por imagen: salida parcial recuperable, sin reanudación automática.
            save(out/'estado.json',dict(status='en_curso',hojas_completadas=ci+1,consultas=len(rows)//2,consultas_previstas=len(queries)*9,filas=len(rows),diferencias_control=len(differences)))
    csvsave(out/'ranking.csv',rows);csvsave(out/'puntajes_clases.csv',scores_rows)
    (out/'puntajes_parciales.csv').unlink() # Final consolidado escrito; evita duplicar datos en ZIP.
    summary=[];byclass=[]
    for group in ('total','nuevo','piloto'):
        for method in ('GeoSig_FFT','GeoSig_selectivo'):
            for scale in QUERY_SCALES:
                for frac in (.2,.35,.55,'total'):
                    subset=[r for r in rows if r['method']==method and r['scale']==scale and (frac=='total' or r['fraction']==frac) and (group=='total' or r['grupo']==group)]
                    summary.append(dict(grupo=group,method=method,scale=scale,fraction=frac,n=len(subset),invalidos=sum(r['rank'] is None for r in subset),top1=sum(r['top1'] for r in subset)/len(subset),top7=sum(r['top7'] for r in subset)/len(subset),top8=sum(r['top8'] for r in subset)/len(subset)))
    csvsave(out/'resumen.csv',summary)
    for c in classes:
        for method in ('GeoSig_FFT','GeoSig_selectivo'):
            for scale in QUERY_SCALES:
                for frac in (.2,.35,.55):
                    subset=[r for r in rows if r['clase']==c and r['method']==method and r['fraction']==frac and r['scale']==scale]
                    byclass.append(dict(clase=c,method=method,scale=scale,fraction=frac,n=len(subset),invalidos=sum(r['rank'] is None for r in subset),top7=sum(r['top7'] for r in subset)/len(subset),top8=sum(r['top8'] for r in subset)/len(subset)))
    csvsave(out/'resumen_por_clase.csv',byclass)
    save(out/'reproduccion_escala1.json',dict(filas_comparadas=control_count,filas_esperadas=5490,diferencias=differences,coincide=control_count==5490 and not differences))
    status='completo' if control_count==5490 and not differences else 'completo_con_diferencias_control'
    save(out/'estado.json',dict(status=status,consultas=len(queries)*9,filas=len(rows),hojas_nuevas=900,preparacion_s=prep,total_s=time.perf_counter()-started))
    if differences:print('ATENCION: el control a escala 1 difiere del histórico. Conservar y enviar resultados; no interpretar comparaciones hasta revisar.',flush=True)
    target=out.with_name(out.name+'.zip')
    if target.exists():raise ValueError('El ZIP de resultados ya existe; la carpeta de resultados está completa.')
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):z.write(p,out.name+'/'+p.name)
    print(f'Finalizado. Enviar: {target.resolve()}',flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--data',default=r'C:\Users\Jose\Documents\ComputerVision\leaves.zip');parser.add_argument('--out',default='resultados_leaves_escalas')
    args=parser.parse_args()
    try:run(args)
    except Exception as e:
        print(f'ERROR: {e}',file=sys.stderr);sys.exit(1)
