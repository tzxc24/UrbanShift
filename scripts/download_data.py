"""Download a verified snapshot from Chicago's SODA service. Run from any directory."""
import argparse, csv, datetime as dt, email.utils, hashlib, io, json, logging, os, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
META = DATA / 'metadata'
TMP = ROOT / 'tmp'
CSV = DATA / 'raw/chicago_crashes_2025.csv'
SOURCE = META / 'data_source.json'
PORTAL = 'https://data.cityofchicago.org'
VIEW = PORTAL + '/api/views/85ca-t3if.json'
URL = PORTAL + '/resource/85ca-t3if.'
WHERE = "crash_date >= '2025-01-01T00:00:00' AND crash_date < '2026-01-01T00:00:00'"
ORDER = 'crash_date ASC, crash_record_id ASC'
REQUIRED = 'crash_record_id crash_date latitude longitude crash_hour crash_month crash_day_of_week street_name lighting_condition injuries_total injuries_fatal weather_condition posted_speed_limit'.split()
PAGE = 10000

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')

def checksum(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def save(path, data):
    tmp = path.with_suffix(path.suffix+'.part')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2),encoding='utf8')
    tmp.replace(path)

def delay(value, default):
    if not value: return default
    try: return max(default, float(value))
    except ValueError:
        try: return max(default, email.utils.parsedate_to_datetime(value).timestamp()-time.time())
        except (TypeError, ValueError, OverflowError): return default

def request(url, params, decode):
    headers = {'User-Agent':'UrbanShift-Group32/1.0 (course project)'}
    if os.environ.get('SOCRATA_TOKEN'): headers['X-App-Token'] = os.environ['SOCRATA_TOKEN']
    for attempt in range(4):
        resp = None
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=(20,120))
            resp.raise_for_status()
            return decode(resp)
        except (requests.RequestException, ValueError, KeyError, IndexError, csv.Error) as e:
            status = resp.status_code if resp is not None else 0
            wait = delay(resp.headers.get('Retry-After') if resp is not None else None, 2**attempt)
            logging.warning('attempt %d status %d %s',attempt+1,status,e)
            if attempt==3 or status in [400,401,403,404]: raise
            time.sleep(wait)

def query(params):
    for ext in ('json','csv'):
        def parse(r):
            rows = r.json() if ext=='json' else list(csv.DictReader(io.StringIO(r.content.decode('utf-8-sig'))))
            if not isinstance(rows,list) or not rows or not isinstance(rows[0],dict): raise ValueError('bad page')
            return rows
        try: return request(URL+ext,params,parse), ext
        except Exception:
            if ext=='csv': raise
            logging.warning('switching to CSV for %s', params)
            
def count():
    return int(query({'$select':'count(*) as n','$where':WHERE})[0][0]['n'])

def page(folder, total, off):
    dest=folder/f'{off:06}.json'
    expected=min(PAGE,total-off)
    if dest.exists():
        try:
            d=json.loads(dest.read_bytes())
            if d['offset']==off and len(d['rows'])==expected and d['sha256']==digest(d['rows']):
                logging.info('resume checked page %d',off)
                return dest
        except (ValueError, KeyError, TypeError): pass
    rows,ext=query({'$where':WHERE,'$order':ORDER,'$limit':PAGE,'$offset':off})
    if len(rows)!=expected: raise ValueError(f'{off}: expected {expected}, got {len(rows)}')
    save(dest,dict(offset=off,format=ext,downloaded=now(),sha256=digest(rows),rows=rows))
    logging.info('offset=%d rows=%d via %s',off,len(rows),ext)
    return dest

def digest(rows):
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def download(refresh=False):
    for d in [META,CSV.parent,TMP]: d.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s',
                        handlers=[logging.FileHandler(META/'download.log',encoding='utf8'),logging.StreamHandler()])
    if not refresh and CSV.is_file() and SOURCE.is_file() and checksum(CSV)==json.loads(SOURCE.read_bytes()).get('sha256'):
        logging.info('local CSV integrity verified, using snapshot. --refresh requests a new snapshot')
        return
    start=now()
    probe,kind=query({'$where':WHERE,'$order':ORDER,'$limit':10})
    try:
        view=request(VIEW,{},lambda r:r.json())
        columns=[c['fieldName'] for c in view['columns'] if not c['fieldName'].startswith(':')]
        revision=view.get('rowsUpdatedAt')
        save(META/'schema.json',{'name':view['name'],'description':view['description'],'columns':view['columns'],'rowsUpdatedAt':revision})
    except Exception:
        logging.warning('using probed schema without view metadata')
        columns=list(dict.fromkeys(k for row in probe for k in row))
        revision=None
    if set(REQUIRED)-set(columns) or not {'crash_record_id','crash_date'}<=probe[0].keys():
        raise ValueError('Schema mismatch, stopping')
    total=count()
    logging.info('probe via %s, %d official fields, count=%d revision=%s',kind,len(columns),total,revision)
    folder=TMP/f'pages-{total}-{revision}-{PAGE}'
    if refresh and CSV.exists() and SOURCE.exists() and revision is None:
        folder=TMP/f'pages-{total}-{time.time_ns()}'
    folder.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        pages=list(pool.map(lambda off:page(folder,total,off),range(0,total,PAGE)))
    meta=[]
    for p in pages:
        d=json.loads(p.read_bytes())
        rows=d.pop('rows')
        meta.append(dict(**d,size=len(rows)))
        for r in rows:
            for k in r:
                if k not in columns: columns.append(k)
    ids=set()
    prev=None
    months=[0]*12
    temp=TMP/'raw.part'
    with temp.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=columns)
        writer.writeheader()
        for p in pages:
            for rec in json.loads(p.read_bytes())['rows']:
                key=rec['crash_date'],rec['crash_record_id']
                if not key[1] or key[1] in ids or (prev and key<=prev) or not key[0].startswith('2025-'):
                    raise ValueError(f'Invalid ID, year, duplicate or reversed page at {p}, {key}')
                prev=key
                ids.add(key[1])
                months[dt.datetime.fromisoformat(key[0]).month-1]+=1
                writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in rec.items()})
    end_count=count()
    if len(ids)!=total or total!=end_count or not min(months): raise ValueError('incomplete or moving snapshot')
    if revision and request(VIEW,{},lambda r:r.json()['rowsUpdatedAt'])!=revision:
        raise ValueError('Source changed while paging, rerun the downloader')
    result=dict(dataset='Traffic Crashes - Crashes',id='85ca-t3if',attribution='City of Chicago',
                source=PORTAL+'/Transportation/Traffic-Crashes-Crashes/85ca-t3if/about_data',
                api=[URL+'json',URL+'csv'],query={'$where':WHERE,'$order':ORDER,'$limit':PAGE},
                started_utc=start,completed_utc=now(),rows_updated_at=revision,fields=columns,probe_format=kind,
                official_count=total,verified_count=end_count,rows=len(ids),unique_ids=len(ids),duplicates=0,
                monthly=months,pages=meta,sha256=checksum(temp))
    temp.replace(CSV)
    save(SOURCE,result)
    logging.info('verified %d IDs, 12 months, sha256=%s',total,result['sha256'])

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--refresh',action='store_true')
    download(ap.parse_args().refresh)

