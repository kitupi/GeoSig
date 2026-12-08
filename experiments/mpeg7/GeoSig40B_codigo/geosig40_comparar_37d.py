#!/usr/bin/env python3
"""Compara GeoSig37-D historico con su repeticion GeoSig40 sobre mascaras blancas.
No modifica resultados. Requiere una ejecucion 37-D completa y pareada con mismo seed.
"""
import argparse
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd


def read_result(path):
    path=Path(path)
    if path.is_dir():
        candidates=list(path.rglob('comparacion_37d.csv'))
        if len(candidates)!=1:raise ValueError('Se necesita un comparacion_37d.csv sin ambiguedad')
        return pd.read_csv(candidates[0])
    with zipfile.ZipFile(path) as z:
        matches=[n for n in z.namelist() if n.endswith('/comparacion_37d.csv') or n=='comparacion_37d.csv']
        if len(matches)!=1:raise ValueError('ZIP debe contener un solo comparacion_37d.csv')
        return pd.read_csv(io.BytesIO(z.read(matches[0])))


def run(args):
    a=read_result(args.historico);b=read_result(args.corregido)
    key=['consulta','clase_verdadera','fraccion','factor','inicio']
    if a.duplicated(key).any() or b.duplicated(key).any():
        raise ValueError('Claves de consulta duplicadas: revisar protocolos')
    if len(a)!=3780 or len(b)!=3780:
        raise ValueError(f'Comparacion exige ensayos completos de 3780 casos: {len(a)} / {len(b)}')
    join=a.merge(b,on=key,how='outer',indicator=True,suffixes=('_hist','_cor'))
    if len(join)!=3780 or not (join['_merge']=='both').all():
        raise ValueError('Las consultas no coinciden: revisar seed, particion, orden y escalas')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    metrics={};names=('fft','pro','select')
    for name in names:
        for k in (1,5,10,20,35):
            keyname=f'{name}_recall{k}_puro'
            old=join[keyname+'_hist'].astype(bool)
            new=join[keyname+'_cor'].astype(bool)
            metrics[f'{name}@{k}']={
                'historico':float(old.mean()),'corregido':float(new.mean()),
                'diferencia_puntos_porcentuales':float(100*(new.mean()-old.mean())),
                'ganadas':int((~old&new).sum()),'perdidas':int((old&~new).sum()),
                'ambos_positivos':int((old&new).sum())}
    summary={'protocolo':'37-D historico vs 37-D geometria corregida, mismos casos',
             'n_pareadas':int(len(join)),'n_imagenes_consulta':int(join.consulta.nunique()),
             'nota':'Los cambios de resultado pueden provenir tanto de consultas como de referencias corregidas.',
             'metrica_principal':'select@35', 'metricas':metrics}
    (out/'resumen_comparacion.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    r=[]
    for (frac,factor),g in join.groupby(['fraccion','factor'],sort=True):
        o=g['select_recall35_puro_hist'].astype(bool);n=g['select_recall35_puro_cor'].astype(bool)
        r.append({'fraccion':frac,'factor':factor,'n':len(g),'recall35_historico':o.mean(),
                  'recall35_corregido':n.mean(),'ganadas':int((~o&n).sum()),'perdidas':int((o&~n).sum())})
    pd.DataFrame(r).to_csv(out/'por_condicion.csv',index=False,encoding='utf-8-sig')
    jcol=[*key,'select_rank_puro_hist','select_rank_puro_cor',
          'select_recall35_puro_hist','select_recall35_puro_cor',
          'fft_rank_puro_hist','fft_rank_puro_cor']
    join.loc[join['select_recall35_puro_hist']!=join['select_recall35_puro_cor'],jcol].to_csv(
        out/'cambios_top35.csv',index=False,encoding='utf-8-sig')
    print(json.dumps(summary,indent=2,ensure_ascii=False),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--historico',required=True,help='Carpeta o ZIP GeoSig37D_resultados historicos')
    p.add_argument('--corregido',required=True,help='Carpeta o ZIP GeoSig40_clasificacion')
    p.add_argument('--out',default='GeoSig40_comparacion')
    run(p.parse_args())

if __name__=='__main__':main()
