"""Reconcile the two screening criteria against every 500 m assignment and export the results."""
from pathlib import Path
import os
import pandas as pd

root=Path(__file__).resolve().parents[1]
def build():
    base=root/'output'/'tables'
    dst=root/os.getenv('URBANSHIFT_OUTPUT','output')
    dst.mkdir(exist_ok=True,parents=True)
    raw=pd.read_csv(root/'data/processed/training_samples.csv',
        usecols=['crash_record_id','street_name','injuries_total'])
    labels=pd.read_csv(base/'clusters.csv',usecols=['crash_record_id','cluster_id'])
    data=raw.merge(labels,how='outer',on='crash_record_id',validate='one_to_one',indicator=True)
    if not data['_merge'].eq('both').all():
        raise ValueError('At least one assignment could not be matched to a training sample.')
    data['street_name']=data['street_name'].str.strip().replace('',pd.NA)
    h=pd.read_csv(base/'hotspots.csv').set_index('cluster_id').sort_values('rank')
    grouped=data.groupby('cluster_id')
    checks={'count':grouped.size(),'injuries_total':grouped.injuries_total.sum(),
        'injuries_total_missing':grouped.injuries_total.apply(lambda v:v.isna().sum())}
    for key,values in checks.items():
        if set(values.index)!=set(h.index) or not (h[key]==values.reindex(h.index)).all():
            raise ValueError(f'Inconsistent hotspot statistics for {key}')
    byname=data.groupby(['cluster_id','street_name']).size()
    named=byname.reindex(pd.MultiIndex.from_arrays([h.index,h.street_name])).fillna(0)
    h['common_count']=named.to_numpy(dtype=int)
    h['names']=grouped.street_name.nunique()
    h['unknown']=grouped.street_name.apply(lambda x:x.isna().sum())
    h['frequency_rank']=h['count'].rank(method='min',ascending=False).astype('Int64')
    h['casualty_rank']=h.injuries_total.where(h.injuries_total_missing<h['count']).rank(
        method='min',ascending=False).astype('Int64')
    cols={'rank':'平台序号','cluster_id':'簇编号','frequency_rank':'事故数排名','casualty_rank':'已报伤亡人数排名',
        'count':'事故数（起）','injuries_total':'已报伤亡（人）','injuries_total_missing':'缺报伤亡的事故数',
        'names':'不同非空路名数','street_name':'常见路名（定位参考）','common_count':'该路名在本簇的事故数',
        'unknown':'路名缺失数','latitude':'中心纬度','longitude':'中心经度'}
    h.reset_index()[list(cols)].rename(columns=cols).to_csv(dst/'排查候选清单.csv',index=False,encoding='utf-8-sig')
    print('Number of groups:',len(h),'Multi-name groups:',int((h.names>1).sum()))
    print(h[['rank','frequency_rank','casualty_rank','count','injuries_total','names','common_count']].head())
if __name__=='__main__':
    build()
