"""Pruebas sinteticas de regresion y ejecucion completa del analisis."""
import argparse
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import geosig44_extremos_completos as g
from geosig33_registrar_puntajes import contour


class GeoSig44Tests(unittest.TestCase):
    def setUp(self):
        a=np.linspace(0,2*np.pi,1500,endpoint=False)
        self.curve=np.column_stack((200+150*np.cos(a),200+120*np.sin(a)))
        self.original=g.fragment(self.curve,.35,.12)
        self.ref=g.resample(self.curve,3,True)
        self.row=dict(escala_hipotesis='1',lag='30',invertido='0',
                      alt_escala='2',alt_lag='40',alt_invertido='1')

    def test_fixed_truth(self):
        for factor in (.5,1,2):
            top=g.reconstruct_hypothesis(self.ref,self.original,factor,self.row,'top',3,11,4,12)
            alt=g.reconstruct_hypothesis(self.ref,self.original,factor,self.row,'alt',3,11,4,12)
            np.testing.assert_array_equal(top['truth'],self.original)
            np.testing.assert_array_equal(alt['truth'],self.original)
            self.assertNotEqual(len(top['historical_truth']),len(alt['historical_truth']))

    def test_metrics(self):
        p=np.column_stack((np.linspace(0,100,101),np.zeros(101)))
        self.assertEqual(g.symmetric_geometry(p,p,100)['p95_simetrico_norm'],0)
        self.assertAlmostEqual(g.symmetric_geometry(p,p+[0,10],100)['p95_simetrico_norm'],.1)
        self.assertGreater(g.symmetric_geometry(p[20:80],p,100)['p95_simetrico_norm'],.1)
        self.assertLess(g.symmetric_geometry(p[20:80],p,100)['cobertura_mutua_2pct'],.7)

    def test_reverse(self):
        top=g.reconstruct_hypothesis(self.ref,self.original,1,self.row,'alt',3,11,4,12)
        self.assertEqual(g.position_errors(self.ref,top)['sentido_coincidente'],0)
        self.assertEqual(g.position_errors(self.ref,top)['indice_inicio_estimado'],len(self.ref)-1-(40-4))

    def test_extension_known_indices(self):
        # Indices elegidos para cruzar el cierre circular en ambos sentidos.
        ref=np.column_stack((np.arange(100),np.zeros(100)))
        query=np.column_stack((np.linspace(0,60,31),np.zeros(31)))
        for reverse in (0,1):
            for lag in (0,2,98):
                h=g.predict_complete_support(ref,query,1,lag,reverse,3,11,4,12)
                oriented=ref[::-1] if reverse else ref
                np.testing.assert_array_equal(h['pred'],oriented[(lag-4+np.arange(20))%100])
                np.testing.assert_array_equal(h['pred'][4:-4],h['pred_trimmed'])
                self.assertEqual(h['m'],h['m_trimmed']+8)

    def test_zero_margin(self):
        h=g.predict_complete_support(self.ref,self.original,1,3,0,3,11,0,12)
        np.testing.assert_array_equal(h['pred'],h['pred_trimmed'])
        self.assertEqual(h['lag'],3)

    def test_long_prediction_flag(self):
        query=np.column_stack((np.arange(400),np.zeros(400)))
        ref=np.column_stack((np.arange(30),np.zeros(30)))
        h=g.predict_complete_support(ref,query,1,2,0,3,11,4,12)
        self.assertEqual(h['excede_una_vuelta'],1)
        self.assertGreater(h['m'],len(ref))

    def test_extension_reduces_endpoint_error_on_line(self):
        ref=np.column_stack((np.arange(200)*3.,np.zeros(200)))
        query=np.column_stack((np.linspace(0,120,80),np.zeros(80)))
        h=g.predict_complete_support(ref,query,1,14,0,3,11,4,12)
        truth=ref[10:50]
        full=g.symmetric_geometry(h['pred'],truth,600)
        cropped=g.symmetric_geometry(h['pred_trimmed'],truth,600)
        self.assertEqual(full['p95_simetrico_norm'],0)
        self.assertGreater(cropped['p95_simetrico_norm'],full['p95_simetrico_norm'])

    def test_no_truth_argument_in_prediction(self):
        import inspect
        self.assertEqual(list(inspect.signature(g.predict_complete_support).parameters),
            ['ref','query','scale','lag','reverse','step','sg','margin','min_samples'])

    def test_white_foreground_over_half(self):
        a=np.zeros((100,100),dtype=np.uint8)
        a[5:95,5:95]=255
        a[5:55,50:95]=0
        self.assertGreater(np.mean(a>127),.5)
        buf=io.BytesIO()
        Image.fromarray(a).save(buf,format='GIF')
        p,_=contour(buf.getvalue())
        self.assertEqual(p[:,0].min(),5)
        self.assertEqual(p[:,0].max(),94)

    def test_historical_files(self):
        with (ROOT/'datos/localizacion_GeoSig41.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),3780)
        self.assertEqual(sum(int(r['valido']) for r in rows),3779)
        self.assertEqual(sum(int(r['acierto_p95_2pct']) for r in rows if r['valido']=='1'),3407)
        with (ROOT/'datos/localizacion_GeoSig43.csv').open(encoding='utf-8-sig') as f:
            rows43=list(csv.DictReader(f))
        self.assertEqual(len(rows43),3780)
        self.assertEqual(sum(int(r['acierto_p95_2pct']) for r in rows43 if r['valido']=='1'),1890)
        truths=g.load_fixed_truth()
        self.assertEqual(len(truths),1260)
        for row in rows43:
            if row['valido']=='1':
                a=truths[row['verdad_id']]
                np.testing.assert_array_equal(a[0],[float(row['verdad_inicio_x']),float(row['verdad_inicio_y'])])
                np.testing.assert_array_equal(a[-1],[float(row['verdad_final_x']),float(row['verdad_final_y'])])

    def test_full_analysis_synthetic(self):
        """Dos siluetas artificiales recorren run(), CSV, bootstrap y figuras."""
        source=[]
        baseline=[]
        baseline43=[]
        truths={}
        for i,split in enumerate(('calibracion','evaluacion')):
            row=dict(self.row,imagen=f'synthetic-{i}.gif',imagen_id=str(i),fraccion='.35',
                     factor_aplicado='1',valido='1',conjunto=split,fft_score='.9',brecha_fft='.01')
            original=g.fragment(self.curve,.35,.12)
            top=g.reconstruct_hypothesis(self.ref,original,1,row,'top',3,11,4,12)
            diagonal=np.linalg.norm(np.ptp(self.curve,axis=0))
            old=np.mean(np.linalg.norm(top['pred_trimmed']-top['historical_truth'],axis=1))/diagonal
            p95=g.historical_geometry(top['pred_trimmed'],top['historical_truth'],diagonal)
            row['error_directo_medio_normalizado']=str(old)
            source.append(row)
            baseline.append(dict(row,p95_simetrico_norm=str(p95),acierto_p95_2pct=str(int(p95<=.02))))
            metrics=g.symmetric_geometry(top['pred_trimmed'],original,diagonal)
            alternative=g.reconstruct_hypothesis(self.ref,original,1,row,'alt',3,11,4,12)
            alt_metrics=g.symmetric_geometry(alternative['pred_trimmed'],original,diagonal)
            baseline43.append(dict(row,**{k:str(v) for k,v in metrics.items()},
                acierto_p95_2pct=str(int(metrics['p95_simetrico_norm']<=.02)),
                acierto_estricto='0',alt_p95_simetrico_norm=str(alt_metrics['p95_simetrico_norm'])))
            truths[f'{i}_f0.35']=original

        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'results'
            data=Path(tmp)/'dummy.zip'
            data.write_bytes(b'synthetic')
            args=argparse.Namespace(data=str(data),input='synthetic.csv',out=str(out),seed=20261019,
                step=3.,sg=11,margin=4,min_samples=12,bootstrap=10,figures=2,
                max_images=2,report_every=1,max_error_reconstruccion=1e-9)
            def read(path):
                if Path(path).name=='localizacion_GeoSig41.csv':
                    return baseline
                if Path(path).name=='localizacion_GeoSig43.csv':
                    return baseline43
                return source
            prepared=([r['imagen'] for r in source],[self.curve,self.curve],[],[],[0,1],[.12,.12])
            with patch.object(g,'load_fixed_truth',return_value=truths),patch.object(g,'prepare',return_value=prepared),patch.object(g,'csv_input',side_effect=read),patch.object(g,'sha256',return_value='47c47c76448760f6775e89c0f24f29da8fc8533d37a7123e425f97837b6cc116'):
                g.run(args)
                with self.assertRaises(ValueError):
                    g.run(args)
            cfg=json.loads((out/'configuracion_GeoSig44.json').read_text())
            self.assertEqual(cfg['n_validos'],2)
            with np.load(out/'fragmentos_verdaderos_fijos.npz') as truth:
                self.assertEqual(len(truth.files),2)
            for name in ('comparacion_GeoSig43_44.csv','cobertura_p95.pdf','cobertura_confianza.csv','auc_confianza.csv'):
                self.assertGreater((out/name).stat().st_size,0)


if __name__=='__main__':
    unittest.main()
