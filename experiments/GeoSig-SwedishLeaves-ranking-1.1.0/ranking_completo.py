"""Adaptador SwedishLeaves 1.1.0. Motor histórico intacto; ranking únicamente."""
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

def save(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def digest(data):return hashlib.sha256(data).hexdigest()
def csvsave(path,rows):
    if not rows:return
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def run(a):
    src=Path(a.data)
    if not src.is_file():raise ValueError(f'No existe el ZIP: {src}')
    out=Path(a.out)
    if out.exists():raise ValueError('La carpeta de salida ya existe. Cambie --out para preservar resultados.')
    out.mkdir(parents=True)
    save(out/'estado.json',{'status':'iniciado'})
    started=time.perf_counter()
    baseline=json.loads((ROOT/'protocolo_piloto.json').read_text(encoding='utf-8'))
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
        pilot_queries={n:(c,phase) for c,n,phase in baseline['queries']}
        ref_names={n for c,n in refs}
        available={n for names in groups.values() for n in names}
        if not ref_names.issubset(available) or not set(pilot_queries).issubset(available):
            raise ValueError('Faltan archivos del piloto.')
        queries=[]
        for c in classes:
            for name in sorted(groups[c]):
                if name in ref_names:continue
                # Conserva fase exacta del piloto; fases nuevas por hash, independientes del orden.
                phase=pilot_queries[name][1] if name in pilot_queries else int(digest((str(SEED)+'|'+name).encode())[:13],16)/float(16**13)
                queries.append((c,name,phase))
        assert len(refs)==210 and len(queries)==915 and len(ref_names)==210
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
    save(out/'protocolo.json',dict(version='1.1.0',seed=SEED,data=str(src),dataset_sha256=digest(src.read_bytes()),classes=classes,references=refs,queries=queries,fractions=[.2,.35,.55],query_scale=1,step=3,sg=11,margin=4,min_samples=12,internal_scales=SCALES,threshold=THRESHOLD,mode='pure',python=sys.version,platform=platform.platform(),motor_sha256={p.name:digest(p.read_bytes()) for p in sorted((ROOT/'motor').glob('*.py'))},note='Ranking ampliado: mismas 210 referencias, 915 consultas (15 piloto + 900 nuevas); máscara <128 invertida; sin suavizado ni resize; exclusión de máscaras idénticas; Top7 descarta 53.33%, Top8 descarta 46.67%; parámetros históricos sin ajuste.'))
    print('Preparando galería: 210 referencias...',flush=True)
    t=time.perf_counter();matcher=Matcher37Audit([curves[n] for _,n in refs],3.,11,4,SCALES,12,mode='pure');prep=time.perf_counter()-t
    ref_classes=np.array([classes.index(c) for c,_ in refs]);rows=[];scores_rows=[]
    with (out/'consultas.jsonl').open('w',encoding='utf-8') as log:
        for ci,(c,name,phase) in enumerate(queries):
            excluded=np.array([hashes[n]==hashes[name] for _,n in refs])
            for frac in (.2,.35,.55):
                q=fragment(curves[name],frac,phase);q=q-q[0]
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
                    row=dict(image=name,clase=c,grupo='piloto' if name in pilot_queries else 'nuevo',phase=phase,**geometry[name],fraction=frac,scale=1,method=method,rank=rank,top1=int(rank is not None and rank<=1),top7=int(rank is not None and rank<=7),top8=int(rank is not None and rank<=8),clases_validas=int(np.isfinite(scores).sum()),procrustes=int(method=='GeoSig_selectivo' and on),time_s=elapsed,referencias_excluidas=int(excluded.sum()))
                    rows.append(row);log.write(json.dumps(row)+'\n')
                    scores_rows.extend(dict(image=name,fraction=frac,method=method,clase_candidata=cl,score=float(scores[k]) if np.isfinite(scores[k]) else '',valido=int(np.isfinite(scores[k])),menor_es_mejor=int(asc)) for k,cl in enumerate(classes))
                log.flush()
                print(f'{ci*3+(.2,.35,.55).index(frac)+1}/{len(queries)*3} {Path(name).name} retazo={frac} rango={rows[-1]["rank"]} top7={rows[-1]["top7"]} tiempo={total:.2f}s',flush=True)
    csvsave(out/'ranking.csv',rows);csvsave(out/'puntajes_clases.csv',scores_rows)
    summary=[]
    for group in ('total','nuevo','piloto'):
        for method in ('GeoSig_FFT','GeoSig_selectivo'):
            for frac in (.2,.35,.55,'total'):
                subset=[r for r in rows if r['method']==method and (frac=='total' or r['fraction']==frac) and (group=='total' or r['grupo']==group)]
                summary.append(dict(grupo=group,method=method,fraction=frac,n=len(subset),top1=sum(r['top1'] for r in subset)/len(subset),top7=sum(r['top7'] for r in subset)/len(subset),top8=sum(r['top8'] for r in subset)/len(subset)))
    csvsave(out/'resumen.csv',summary)
    byclass=[]
    for c in classes:
        for method in ('GeoSig_FFT','GeoSig_selectivo'):
            for frac in (.2,.35,.55):
                subset=[r for r in rows if r['clase']==c and r['method']==method and r['fraction']==frac]
                byclass.append(dict(clase=c,method=method,fraction=frac,n=len(subset),top7=sum(r['top7'] for r in subset)/len(subset),top8=sum(r['top8'] for r in subset)/len(subset)))
    csvsave(out/'resumen_por_clase.csv',byclass)
    # Verificación de reproducción con los 45 casos ya observados; no se alteran resultados.
    previous=list(csv.DictReader((ROOT/'ranking_piloto.csv').open(encoding='utf-8-sig')))
    lookup={(r['image'],float(r['fraction']),r['method']):r for r in previous}
    differences=[]
    for r in rows:
        if r['grupo']!='piloto':continue
        before=lookup[(r['image'],r['fraction'],r['method'])]
        for field in ('rank','top1','top7','top8','clases_validas','procrustes'):
            if str(r[field] if r[field] is not None else '')!=before[field]:
                differences.append(dict(image=r['image'],fraction=r['fraction'],method=r['method'],campo=field,antes=before[field],ahora=r[field]))
    save(out/'reproduccion_piloto.json',dict(filas_comparadas=90,diferencias=differences))
    save(out/'estado.json',dict(status='completo',consultas=len(queries)*3,filas=len(rows),hojas_nuevas=900,preparacion_s=prep,total_s=time.perf_counter()-started))
    target=out.with_name(out.name+'.zip')
    if target.exists():raise ValueError('El ZIP de resultados ya existe; la carpeta de resultados está completa.')
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):z.write(p,out.name+'/'+p.name)
    print(f'Finalizado. Enviar: {target.resolve()}',flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--data',default=r'C:\Users\Jose\Documents\ComputerVision\leaves.zip');parser.add_argument('--out',default='resultados_leaves_ranking_completo')
    args=parser.parse_args()
    try:run(args)
    except Exception as e:
        print(f'ERROR: {e}',file=sys.stderr);sys.exit(1)
