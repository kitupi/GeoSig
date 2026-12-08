#!/usr/bin/env python3
"""GeoSig40: auditoria de las 1400 mascaras MPEG-7: silueta BLANCA, fondo NEGRO.

No modifica FFT, Procrustes, ni parametros del clasificador.
Produce CSV, JSON, laminas visuales por clase y controles reproducibles.
"""
import argparse
import csv
import hashlib
import io
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from motor_corregido.geosig33_registrar_puntajes import load


def extract_mask(blob):
    gray = np.asarray(Image.open(io.BytesIO(blob)).convert('L'))
    # CONVENCION FIJA DE MPEG-7: objeto blanco, fondo negro.
    white = (gray > 127).astype(np.uint8)
    return gray, white


def external_contour(mask):
    contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise ValueError('No hay componentes de primer plano')
    p = max(contours, key=cv2.contourArea)[:, 0, :]
    if len(p) < 3 or cv2.contourArea(p) <= 0:
        raise ValueError('Contorno principal degenerado')
    return p, contours


def on_frame_fraction(p, shape):
    h, w = shape
    xy = np.asarray(p, dtype=np.int64)
    return float(np.mean((xy[:,0] == 0) | (xy[:,0] == w-1) |
                         (xy[:,1] == 0) | (xy[:,1] == h-1)))


def metrics(blob, cls, name):
    gray, white = extract_mask(blob)
    h, w = gray.shape
    white_frac = float(white.mean())
    would_flip = bool(white_frac > .5)
    old_mask = 1 - white if would_flip else white.copy()
    corrected, components = external_contour(white)
    old, old_components = external_contour(old_mask)
    white_border = np.concatenate((white[0],white[-1],white[:,0],white[:,-1]))
    num_comp, _, stats, _ = cv2.connectedComponentsWithStats(white, connectivity=8)
    component_pixels = stats[1:, cv2.CC_STAT_AREA].astype(float)
    lost_fraction = float(1 - component_pixels.max() / component_pixels.sum())
    n_changes = int(np.count_nonzero(old_mask != white))
    maskhash = lambda x: hashlib.sha256(x.tobytes()+str(x.shape).encode()).hexdigest()
    row = dict(
        archivo=name,clase=cls,alto=h,ancho=w,fraccion_blanca=white_frac,
        inversion_historica=int(would_flip),pixeles_distintos_historico_corregido=n_changes,
        sha256_mascara_historica=maskhash(old_mask),sha256_mascara_correcta=maskhash(white),
        numero_componentes_blancos_externos=len(components),
        numero_componentes_blancos_conectados=int(num_comp-1),
        fraccion_pixeles_blancos_fuera_componente_mayor=lost_fraction,
        numero_componentes_historicos_externos=len(old_components),
        puntos_contorno_historico=len(old),puntos_contorno_corregido=len(corrected),
        area_exterior_historica=float(cv2.contourArea(old)),
        area_exterior_corregida=float(cv2.contourArea(corrected)),
        contacto_blanco_con_marco=int(bool(white_border.any())),
        fraccion_borde_contorno_historico=on_frame_fraction(old,(h,w)),
        fraccion_borde_contorno_corregido=on_frame_fraction(corrected,(h,w)),
        esquinas_blancas=int(white[0,0]+white[0,-1]+white[-1,0]+white[-1,-1]),
        blob_sha256=hashlib.sha256(blob).hexdigest(),
    )
    return row,gray,old,corrected


def representative(rows):
    byname = {r['archivo']:r for r in rows}
    names=['apple-13.gif','cellular_phone-9.gif','octopus-20.gif','classic-13.gif',
           'HCircle-4.gif','butterfly-18.gif','Heart-10.gif','fork-16.gif',
           'Glas-1.gif','hat-18.gif','Bone-3.gif','device1-1.gif']
    ret = [byname[s] for s in names if s in byname]
    other = sorted((r for r in rows if r['inversion_historica'] and r['archivo'] not in names),
                   key=lambda r:r['fraccion_borde_contorno_historico'],reverse=True)
    return (ret+other)[:16]


def thumb(gray, p, edge_color=(0,0,0), cell_size=120):
    h,w=gray.shape
    canvas=Image.new('RGB',(cell_size,cell_size),(21,28,37))
    scale=min((cell_size-10)/w,(cell_size-10)/h)
    tw=max(1,round(w*scale));th=max(1,round(h*scale))
    x0=(cell_size-tw)//2;y0=(cell_size-th)//2
    im=Image.fromarray(gray).convert('RGB').resize((tw,th),Image.Resampling.NEAREST)
    canvas.paste(im,(x0,y0))
    if p is not None:
        pts=[(x0+float(x)*(tw/max(w,1)),y0+float(y)*(th/max(h,1))) for x,y in p]
        d=ImageDraw.Draw(canvas)
        d.line(pts+[pts[0]],fill=edge_color,width=2,joint='curve')
    return canvas


def draw_sheet(selected,cache,path,title,columns=3,one_row_height=176):
    tile_width=3*126+24
    count=len(selected)
    ncols=min(columns,max(1,count))
    nrows=(count+ncols-1)//ncols
    W=40+ncols*tile_width
    H=72+nrows*one_row_height
    sheet=Image.new('RGB',(W,H),(246,248,251))
    d=ImageDraw.Draw(sheet)
    d.text((16,15),title,fill=(20,40,65))
    d.text((16,37),'Original | Historico rojo | Blanco correcto verde. Bordes de cada miniatura son solo layout.',fill=(55,70,92))
    for i,row in enumerate(selected):
        x=20+(i%ncols)*tile_width;y=72+(i//ncols)*one_row_height
        gray,old,new=cache[row['archivo']]
        d.text((x,y),str(row['archivo'])+'   '+ ('INVERTIDA' if row['inversion_historica'] else 'sin cambio'),
               fill=(157,39,43) if row['inversion_historica'] else (39,85,49))
        three=(thumb(gray,None),thumb(gray,old,(236,50,65)),thumb(gray,new,(22,160,80)))
        for j,im in enumerate(three):sheet.paste(im,(x+j*126,y+19))
        d.text((x,y+143),'blanco: %.1f%% | borde antiguo: %.1f%%' % (
            row['fraccion_blanca']*100,row['fraccion_borde_contorno_historico']*100),fill=(70,78,89))
    path.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(path,optimize=True)


def run(args):
    start=time.perf_counter()
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    raw=load(args.data)
    groups=Counter(c for c,_,_ in raw)
    if len(raw)!=1400 or len(groups)!=70 or any(n!=20 for n in groups.values()):
        raise ValueError(f'Dataset inesperado: {len(raw)} GIF, {len(groups)} clases; se requieren 70 x 20')
    rows=[];cache={};class_rows=defaultdict(list)
    for k,(cls,name,blob) in enumerate(raw,1):
        row,gray,old,new=metrics(blob,cls,name)
        rows.append(row);class_rows[cls].append(row)
        if not args.sin_laminas:cache[name]=(gray,old,new)
        if k%200==0:print(f'Auditados {k}/1400 GIF ...',flush=True)
    fieldnames=list(rows[0])
    with (out/'auditoria_1400.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fieldnames);w.writeheader();w.writerows(rows)
    problems=[r for r in rows if r['inversion_historica']]
    with (out/'imagenes_invertidas_por_regla_50pct.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fieldnames);w.writeheader();w.writerows(problems)
    with (out/'casos_componentes_multiples.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fieldnames);w.writeheader()
        w.writerows(r for r in rows if r['numero_componentes_blancos_conectados']>1)
    with (out/'resumen_por_clase.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['clase','n','invertidas_historicas','contacto_blanco_marco','multiples_componentes','fraccion_blanca_media'])
        for cls,group in sorted(class_rows.items()):
            w.writerow([cls,len(group),sum(r['inversion_historica'] for r in group),
                       sum(r['contacto_blanco_con_marco'] for r in group),
                       sum(r['numero_componentes_blancos_externos']>1 for r in group),
                       float(np.mean([r['fraccion_blanca'] for r in group]))])
    if not args.sin_laminas:
        for cls,group in sorted(class_rows.items()):
            draw_sheet(group,cache,out/'laminas_por_clase'/f'{cls}.png',
                       f'MPEG-7 / {cls}: 20 GIF (original / viejo / silueta blanca)',columns=2)
        draw_sheet(representative(rows),cache,out/'resumen_visual.png',
                   'GeoSig40: casos destacables de la inversion historica',columns=2)
    dataset_bytes=Path(args.data).read_bytes() if Path(args.data).is_file() else None
    summary={
        'protocolo':'GeoSig40 - auditoria de entrada, sin modificar los algoritmos de matching',
        'convencion':'MPEG-7 fondo NEGRO, silueta BLANCA; mascara=(luminancia>127); NUNCA invertir por area',
        'dataset':str(args.data),
        'dataset_sha256':hashlib.sha256(dataset_bytes).hexdigest() if dataset_bytes is not None else 'directorio: hashes de cada GIF en CSV',
        'n_total':len(rows),'n_clases':len(groups),'ejemplares_por_clase':sorted(set(groups.values())),
        'invertidas_historicas':len(problems),
        'sin_inversion_historica':len(rows)-len(problems),
        'con_blanco_en_marco':sum(r['contacto_blanco_con_marco'] for r in rows),
        'imagenes_con_componentes_blancos_conectados_multiples':sum(r['numero_componentes_blancos_conectados']>1 for r in rows),
        'imagenes_con_componentes_blancos_externos_multiples':sum(r['numero_componentes_blancos_externos']>1 for r in rows),
        'imagenes_con_mas_5pct_blanco_fuera_componente_mayor':sum(r['fraccion_pixeles_blancos_fuera_componente_mayor']>.05 for r in rows),
        'mascaras_correctas_con_contorno_valido':len(rows),
        'config_umbral':127,
        'nota':'Las laminas sirven para inspeccion visual; un objeto blanco que toca el marco NO implica inversion.',
        'auditoria_completa':True,
        'laminas_generadas':0 if args.sin_laminas else len(groups)+1,
        'segundos':time.perf_counter()-start,
    }
    (out/'resumen_auditoria.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(summary,indent=2,ensure_ascii=False),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True,help='ZIP MPEG-7 o carpeta con GIF')
    p.add_argument('--out',default='GeoSig40_auditoria')
    p.add_argument('--sin-laminas',action='store_true',help='Omite 70 laminas y resumen visual')
    args=p.parse_args();run(args)


if __name__=='__main__':main()
