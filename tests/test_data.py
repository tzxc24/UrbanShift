import json
from pathlib import Path
import pandas as pd
import numpy as np
import requests
from pyproj import Transformer
from scripts import download_data as dl
from scripts.preprocess import clean

def response(status,body,headers=None):
    r=requests.Response()
    r.status_code=status
    r._content=body.encode()
    r.headers.update(headers or {})
    return r

def test_rate_limit_and_failed_request(monkeypatch):
    queue=iter([response(429,'',{'Retry-After':'7'}),response(503,''),response(200,'[{"n":"11"}]')])
    waits=[]
    monkeypatch.setattr(dl.time,'sleep',waits.append)
    monkeypatch.setattr(dl.requests,'get',lambda *args,**kw: next(queue))
    assert dl.count()==11 and waits==[7,2]

def test_csv_fallback(monkeypatch):
    def fake_get(url,**kw):
        if url.endswith('.json'): return response(404,'')
        return response(200,'n\n23\n')
    monkeypatch.setattr(dl.requests,'get',fake_get)
    assert dl.count()==23

def test_valid_resume_and_corruption(monkeypatch,tmp_path):
    calls=[]
    def fetch(params):
        calls.append(params)
        return [dict(crash_record_id='x')],'json'
    monkeypatch.setattr(dl,'query',fetch)
    cache=dl.page(tmp_path,1,0)
    dl.page(tmp_path,1,0)
    assert len(calls)==1
    obj=json.loads(cache.read_bytes())
    obj['rows'][0]['crash_record_id']='y'
    dl.save(cache,obj)
    dl.page(tmp_path,1,0)
    assert len(calls)==2

def test_invalid_and_duplicate_rows():
    df=pd.read_csv(dl.CSV,dtype=str,nrows=7)
    df.loc[1,['latitude','longitude']]=df.loc[0,['latitude','longitude']]
    df.loc[2,'crash_record_id']=df.loc[0,'crash_record_id']
    df.loc[3,'longitude']='bad'
    df.loc[4,'latitude']='0'
    df.loc[5,'crash_date']='2026-01-01'
    df.loc[6,'crash_record_id']=''
    sample,rep=clean(df)
    assert len(sample)==2 and rep['repeated_locations_retained']==1
    assert pd.isna(sample.injuries_total.iloc[0])
    assert sample.is_weekend.sum()==0
    assert all(s['removed']==1 for s in rep['steps'])

def test_snapshot():
    root=dl.ROOT
    src=json.loads(dl.SOURCE.read_bytes())
    assert src['official_count']==src['verified_count']==src['rows']==sum(src['monthly'])==sum(p['size'] for p in src['pages'])
    assert dl.checksum(dl.CSV)==src['sha256']
    f=root/'data/processed/training_samples.csv'
    a=pd.read_csv(f,usecols=['latitude','longitude','x_m','y_m','crash_record_id'])
    assert a.crash_record_id.is_unique
    lon,lat=Transformer.from_crs(26916,4326,always_xy=True).transform(a.x_m,a.y_m)
    assert np.max(abs(lon-a.longitude))<1e-6 and np.max(abs(lat-a.latitude))<1e-6
    assert dl.checksum(f)==json.loads((dl.META/'preprocessing_report.json').read_bytes())['sha256']

