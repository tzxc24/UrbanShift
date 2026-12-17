"""Compute interpretive statistics for the report from the frozen fitted assignments."""
import calendar, json
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'
df=pd.read_csv(ROOT/'data/processed/training_samples.csv')
labels=pd.read_csv(OUT/'tables/clusters.csv')
model=np.load(OUT/'models/meanshift.npz')
rank=pd.read_csv(OUT/'tables/hotspots.csv')
time=pd.read_csv(OUT/'tables/temporal.csv')
assert df.crash_record_id.equals(labels.crash_record_id)
X=df[['x_m','y_m']].to_numpy()
dst=np.linalg.norm(X-model['centers'][labels.cluster_id],axis=1)
top=df.loc[labels.cluster_id==rank.cluster_id.iloc[0]]
b=time[time.group=='peak'][['x_m','y_m']].to_numpy()
tr=np.asarray(json.loads((OUT/'models/trajectories.json').read_bytes())['real'][0])
monthly=df.groupby('crash_month').size()
weekday=pd.date_range('2025-01-01','2025-12-31').day_of_week<5
result=dict(outside_h=int((dst>model['bandwidth']).sum()),distance_quantiles_m=np.quantile(dst,[.5,.95,1]).tolist(),
    top5_count=int(rank['count'].iloc[:5].sum()),top_street_counts=top.street_name.value_counts().head().to_dict(),
    noise=int((labels.dbscan<0).sum()),peak_shift_m=float(np.linalg.norm(b[1]-b[0])),
    weekday_daily=float((df.is_weekend==0).sum()/weekday.sum()),weekend_daily=float(df.is_weekend.sum()/(~weekday).sum()),
    monthly_daily={int(m):n/calendar.monthrange(2025,int(m))[1] for m,n in monthly.items()},
    trace=dict(start=tr[0].tolist(),first=tr[1].tolist(),end=tr[-1].tolist(),steps=len(tr)-1,
        support=int((np.linalg.norm(X-tr[0],axis=1)<=500).sum()),
        displacement=float(np.linalg.norm(tr[-1]-tr[0])),
        first_step=float(np.linalg.norm(tr[1]-tr[0])),last_step=float(np.linalg.norm(tr[-1]-tr[-2]))))
(OUT/'metrics/interpretation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))


