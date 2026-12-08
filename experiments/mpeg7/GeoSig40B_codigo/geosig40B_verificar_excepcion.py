#!/usr/bin/env python3
"""Comprueba exactamente la excepcion rat-09 con el ZIP original, sin modificarlo."""
import argparse,hashlib,io
from PIL import Image
import numpy as np
from motor_corregido.geosig33_registrar_puntajes import load,contour

SHA_RAT09='29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102'

def run(data):
    raw=load(data)
    if len(raw)!=1400:raise RuntimeError(f'Se esperaban 1400 archivos: {len(raw)}')
    exceptional=[]
    for cls,name,blob in raw:
        sha=hashlib.sha256(blob).hexdigest()
        if sha==SHA_RAT09:
            assert name=='rat-09.gif'
            exceptional.append(name)
            gray=np.asarray(Image.open(io.BytesIO(blob)).convert('L'))
            assert all(int(gray[y,x])>127 for y,x in ((0,0),(0,gray.shape[1]-1),(gray.shape[0]-1,0),(gray.shape[0]-1,gray.shape[1]-1)))
            curve,mask_hash=contour(blob)
            assert len(curve)>100
            expected=(gray<=127).astype('uint8')
            expected_hash=hashlib.sha256(expected.tobytes()+str(expected.shape).encode()).hexdigest()
            assert mask_hash==expected_hash
    if exceptional!=['rat-09.gif']:
        raise RuntimeError('La excepcion no coincide con el archivo de control: '+str(exceptional))
    print('OK: los 1400 GIF siguen originales. rat-09 es la unica excepcion tratada por SHA256. No se cambio el ZIP.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True)
    run(p.parse_args().data)
