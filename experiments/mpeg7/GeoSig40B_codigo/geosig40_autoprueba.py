#!/usr/bin/env python3
"""Regresion: control de polaridad y conservacion byte a byte del motor matematico."""
import argparse
import hashlib
import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image
import io

from motor_corregido.geosig33_registrar_puntajes import contour as corrected,load

ROOT=Path(__file__).parent


def legacy_contour():
    path=ROOT/'historico_37D_intacto'/'geosig33_registrar_puntajes.py'
    spec=importlib.util.spec_from_file_location('modulo_historico_geosig33',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.contour


def run(data):
    legacy=legacy_contour()
    raw=load(data)
    byname={name:blob for _,name,blob in raw}
    assert len(raw)==1400 and len(byname)==1400
    changes=[]
    exceptional=[]
    known_exception_sha = '29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102'
    for cls,name,blob in raw:
        image=np.asarray(Image.open(io.BytesIO(blob)).convert('L'))
        pnew,hnew=corrected(blob)
        pold,hold=legacy(blob)
        is_rat09=hashlib.sha256(blob).hexdigest()==known_exception_sha
        if is_rat09:
            assert name=='rat-09.gif',name
            # El historico lo invirtio por casualidad; ahora es una excepcion verificada.
            assert hnew==hold and np.array_equal(pnew,pold),name
            exceptional.append(name)
        elif (image>127).mean()>.5:
            assert hnew!=hold, name
            changes.append(name)
        else:
            assert hnew==hold and np.array_equal(pnew,pold),name
    assert exceptional==['rat-09.gif'],exceptional
    assert len(changes)==270, ('Se esperan 270 inversiones erroneas del historico',len(changes))
    for name in ('geosig34b.py','geosig35.py','geosig37.py','geosig37_audit_engine.py','geosig37d.py'):
        old=(ROOT/'historico_37D_intacto'/name).read_bytes()
        new=(ROOT/'motor_corregido'/name).read_bytes()
        assert old==new, f'El motor matematico cambio: {name}'
    original=(ROOT/'historico_37D_intacto'/'geosig33_registrar_puntajes.py').read_text()
    fixed=(ROOT/'motor_corregido'/'geosig33_registrar_puntajes.py').read_text()
    before="    if mask.mean()>.5:mask=1-mask"
    assert original.count(before)==1
    marker="    if hashlib.sha256(blob).hexdigest() == '"+known_exception_sha+"':"
    assert marker in fixed
    assert 'if mask.mean()>.5:mask=1-mask' not in fixed
    print('AUTOPRUEBA OK: 1400 siluetas; 270 inversiones historicas incorrectas; 1 excepcion rat-09; motores matematicos intactos.')



if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True)
    run(p.parse_args().data)
