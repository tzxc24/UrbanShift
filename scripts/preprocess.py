"""Clean one row per crash. Keep unknown injury counts nullable."""
import logging
import numpy as np
import pandas as pd
from pyproj import Transformer
if __package__:
    from .download_data import CSV, DATA, META, TMP, REQUIRED, checksum, save, now
else:
    from download_data import CSV, DATA, META, TMP, REQUIRED, checksum, save, now

TRAINING = DATA/'processed/training_samples.csv'
BOUNDS = [-87.96,41.63,-87.50,42.04]  # coarse envelope covering Chicago incl. O'Hare
KEEP = REQUIRED + ['street_direction','street_no','first_crash_type','crash_type',
                   'roadway_surface_cond','intersection_related_i','num_units','crash_date_est_i']
def clean(raw):
    df = raw.copy()
    report = dict(raw_rows=len(df),missing_raw=df.isna().sum().astype(int).to_dict(),
                  steps=[],bbox_wgs84=BOUNDS,crs='EPSG:26916',source_crs='EPSG:4326',
                  timezone='Chicago local wall time (floating timestamp)',processed_utc=now())
    def drop(name,mask):
        nonlocal df
        count = int(mask.sum())
        df = df.loc[~mask].copy()
        logging.info('%s removed=%d remaining=%d',name,count,len(df))
        report['steps'].append(dict(reason=name,removed=count,remaining=len(df)))
    drop('missing_id',df.crash_record_id.fillna('').str.strip().eq(''))
    drop('duplicate_id',df.duplicated('crash_record_id',keep='first'))
    df['crash_date'] = pd.to_datetime(df.crash_date,format='ISO8601',errors='coerce')
    drop('invalid_date_or_year', ~df.crash_date.dt.year.eq(2025))
    for col in ['latitude','longitude','injuries_total','injuries_fatal','posted_speed_limit','num_units']:
        if col in df: df[col]=pd.to_numeric(df[col],errors='coerce')
    drop('missing_coordinate', df.latitude.isna() | df.longitude.isna())
    west,south,east,north = BOUNDS
    drop('outside_bbox',~(df.latitude.between(south,north) & df.longitude.between(west,east)))
    report['invalid_counts']={}
    for field in ['injuries_total','injuries_fatal','posted_speed_limit','num_units']:
        if field not in df: continue
        invalid = df[field].notna() & ((df[field]<0) | (df[field]%1!=0))
        if field=='posted_speed_limit': invalid |= df[field]>100
        report['invalid_counts'][field]=int(invalid.sum())
        df[field]=df[field].mask(invalid).astype('Int64')
    transformer=Transformer.from_crs('EPSG:4326','EPSG:26916',always_xy=True)
    x,y=transformer.transform(df.longitude.to_numpy(),df.latitude.to_numpy(),errcheck=True)
    if not (np.isfinite(x).all() and np.isfinite(y).all()): raise ValueError('non-finite projection')
    df['x_m']=np.round(x,4)
    df['y_m']=np.round(y,4)
    t=df.crash_date.dt
    df['weekday_iso']=t.day_of_week+1
    df['is_weekend']=(t.day_of_week>=5).astype(int)
    df['is_weekday']=1-df.is_weekend
    derived={'crash_month':t.month,'crash_hour':t.hour,'crash_day_of_week':(t.day_of_week+1)%7+1}
    report['time_fields_repaired']={}
    for field,v in derived.items():
        report['time_fields_repaired'][field]=int((pd.to_numeric(df[field],errors='coerce')!=v).sum())
        df[field]=v
    report.update(training_rows=len(df),unique_ids=df.crash_record_id.nunique(),
        repeated_locations_retained=int(df.duplicated(['longitude','latitude']).sum()),
        unique_locations=int(df.drop_duplicates(['longitude','latitude']).shape[0]),
        date_range=[str(df.crash_date.min()),str(df.crash_date.max())],
        missing_training=df.isna().sum().astype(int).to_dict(),
        known_injury_sum=int(df.injuries_total.sum()),known_fatal_sum=int(df.injuries_fatal.sum()),
        bounds_m=[float(v) for v in [x.min(),y.min(),x.max(),y.max()]],
        features={f:df[f].value_counts(dropna=False).sort_index().astype(int).to_dict()
                  for f in ['crash_month','crash_hour','is_weekend','weather_condition','lighting_condition']})
    return df,report

def main():
    for d in (TMP,TRAINING.parent,META): d.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s',handlers=[
        logging.FileHandler(META/'preprocessing.log',encoding='utf8'),logging.StreamHandler()])
    raw=pd.read_csv(CSV,dtype=str,usecols=lambda c:c in KEEP,encoding='utf-8-sig')
    df,report=clean(raw)
    tmp=TMP/'training.part'
    df.to_csv(tmp,index=False,date_format='%Y-%m-%dT%H:%M:%S',encoding='utf-8-sig')
    tmp.replace(TRAINING)
    report.update(raw_sha256=checksum(CSV),sha256=checksum(TRAINING))
    save(META/'preprocessing_report.json',report)
    logging.info('training=%d sha256=%s',len(df),report['sha256'])
if __name__=='__main__': main()


