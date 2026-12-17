"""Cross-check saved tables, figures and assignments independently of the training loop."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
from scipy.spatial import cKDTree
from download_data import META, ROOT, SOURCE, CSV, checksum, save, now
from preprocess import TRAINING

def verify():
    out=ROOT/'output'
    read=lambda path: json.loads(path.read_bytes())
    src=read(SOURCE)
    proc=read(META/'preprocessing_report.json')
    para=read(out/'models/parameters.json')
    assert src['sha256']==checksum(CSV)==proc['raw_sha256']
    assert proc['sha256']==checksum(TRAINING)==para['training_sha256']
    maps=read(ROOT/'data/map/sources.json')
    assert maps['sha256']==checksum(ROOT/'data/map/chicago.json')
    df=pd.read_csv(TRAINING)
    n=len(df)
    assert n==proc['training_rows']==para['n'] and df.crash_record_id.is_unique
    assert n+sum(s['removed'] for s in proc['steps'])==src['official_count']==src['rows']==src['verified_count']
    x=df[['x_m','y_m']].to_numpy()
    labels=pd.read_csv(out/'tables/clusters.csv')
    centers=pd.read_csv(out/'tables/hotspots.csv').sort_values('cluster_id')
    model=np.load(out/'models/meanshift.npz',allow_pickle=False)
    assert df.crash_record_id.equals(labels.crash_record_id)
    assert np.array_equal(labels.cluster_id,model['labels'])
    assert np.allclose(centers[['x_m','y_m']],model['centers'],rtol=0,atol=1e-6)
    assert np.array_equal(np.bincount(labels.cluster_id),centers['count'])
    assert np.isclose(centers.injuries_total.sum(),df.injuries_total.sum())
    assert int(centers.injuries_total_missing.sum())==df.injuries_total.isna().sum()
    bands=pd.read_csv(out/'tables/bandwidth_labels.csv')
    bc=pd.read_csv(out/'tables/bandwidth_centers.csv')
    bm=pd.read_csv(out/'metrics/bandwidth.csv')
    assert list(bm.bandwidth)==para['bandwidths']
    assert np.array_equal(bands['h'+str(para['bandwidth'])],labels.cluster_id)
    for row in bm.itertuples():
        h=row.bandwidth
        y=bands['h'+str(h)].to_numpy()
        mode=bc[bc.bandwidth==h].sort_values('cluster_id')
        c=mode[['x_m','y_m']].to_numpy()
        assert np.array_equal(mode['count'],np.bincount(y)) and len(c)==row.clusters
        tree=cKDTree(c)
        assert not tree.query_pairs(r=h-1e-6)
        assert np.max(np.abs(tree.query(x)[0]-np.linalg.norm(x-c[y],axis=1)))<1e-5
    cm=pd.read_csv(out/'metrics/comparison.csv')
    for col,row in zip(['cluster_id','kmeans','dbscan'],cm.itertuples(),strict=True):
        a=labels[col]
        assert a[a>=0].nunique()==row.clusters and np.isclose((a<0).mean(),row.noise_ratio)
    tm=pd.read_csv(out/'tables/temporal.csv')
    tc=pd.read_csv(out/'tables/temporal_centers.csv')
    for row in tm.itertuples():
        group=tc[(tc.group==row.group)&(tc.value==row.value)]
        assert group['count'].sum()==row.n and group['count'].max()==row.top_count
    perf=pd.read_csv(out/'metrics/performance.csv')
    assert (perf.seconds>0).all() and (perf.peak_mb>0).all()
    valid=pd.read_csv(out/'metrics/validation.csv')
    assert set(valid.version)=={'V1','V2','V3'} and (valid.ari_vs_v3>.99).all()
    assert len(read(out/'models/trajectories.json')['real'])
    fig=out/'figures'
    files=sorted(fig.glob('[0-9][0-9]_*.png'))
    assert len(files)>=15
    for file in files:
        with Image.open(file) as im:
            assert min(im.info['dpi'])>299 and im.width>=2000
            im.verify()
        for ext in ('.pdf','.svg'):
            assert file.with_suffix(ext).stat().st_size>1024
    result=dict(checked_utc=now(),raw=src['rows'],samples=n,centers=len(centers),bandwidths=len(bm),
                checked_assignments=n*len(bm),algorithms=len(cm),strata=len(tm),performance_rows=len(perf),
                scientific_figures=len(files),figure_formats=['png','svg','pdf'],verified=True)
    save(out/'verification.json',result)
    print(result)
if __name__=='__main__': verify()

