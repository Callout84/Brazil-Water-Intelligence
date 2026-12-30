"""Optional, bounded INMET access/quality probe, no meteorological admission.

This deliberately pins the reported 90,261,887-byte 2026 snapshot. It stops if
an upstream range/size changes. Fetches only central directory and two files
using explicit HTTP 206; verifies CRC; outputs factual metadata/hash/counts
without retaining weather measurements. Network is used ONLY with explicit
invocation; not part of CI or training. No account/credentials.
"""
import urllib.request,struct,json,re,hashlib,zlib,csv,io,math,datetime,collections
url='https://portal.inmet.gov.br/uploads/dadoshistoricos/2026.zip'
def fetch_range(start,end):
 q=urllib.request.Request(url,headers={'Range':f'bytes={start}-{end}','User-Agent':'AquaNexus educational research'})
 with urllib.request.urlopen(q,timeout=20) as r:
  if r.status!=206:raise ValueError('Expected explicit range 206; stop, no full download')
  value=r.headers['Content-Range'];expected=f'bytes {start}-{end}/'
  if not value.startswith(expected):raise ValueError('Unexpected range: '+value)
  data=r.read(end-start+1);assert len(data)==end-start+1
  return data

def run():
    total=90261887
    tail_start=total-65557
    b=fetch_range(tail_start,total-1)
    e=b.rfind(b'PK\x05\x06');assert e>=0
    _,disk,cdisk,n1,n2,cdlen,cdstart,commentlen=struct.unpack_from('<4s4H2LH',b,e)
    assert disk==cdisk==0 and n1==n2 and cdlen<500000
    cd=fetch_range(cdstart,cdstart+cdlen-1)
    entries=[];i=0
    for _ in range(n2):
     s=struct.unpack_from('<4s6H3L5H2L',cd,i);assert s[0]==b'PK\x01\x02'
     flag,method,crc,csize,usize,fn,ex,co,offset=s[3],s[4],s[7],s[8],s[9],s[10],s[11],s[12],s[-1]
     raw=cd[i+46:i+46+fn]
     name=raw.decode('utf-8' if flag&(1<<11) else 'cp437')
     entries.append(dict(name=name,method=method,crc=crc,compressed=csize,uncompressed=usize,offset=offset));i+=46+fn+ex+co
    cand=[x['name'] for x in entries if re.search(r'MONTE.VERDE|CAMANDUCAIA|BRAGAN|ATIBAI|JOANOP|EXTREMA|CAMPOS.DO.JORDAO|SAO.PAULO|TAUBATE',x['name'],re.I)]

    selected=[x for x in entries if re.search(r'INMET_SE_(?:MG_A509|SP_A744)_',x['name']) and x['name'].endswith('.CSV')]
    assert len(selected)==2
    res={'total_zip_bytes':total,'central_directory_records':n2,'central_directory_bytes':cdlen,'central_directory_sha256':hashlib.sha256(cd).hexdigest(),'candidate_filename_matches_no_basin_admission':cand,'station_samples':[]}
    for sel in selected:
     assert sel['compressed']<1_000_000 and sel['uncompressed']<10_000_000
     header=fetch_range(sel['offset'],sel['offset']+29)
     h=struct.unpack('<4s5H3L2H',header);assert h[0]==b'PK\x03\x04'
     start=sel['offset']+30+h[-1]+h[-2]
     comp=fetch_range(start,start+sel['compressed']-1)
     raw=zlib.decompress(comp,-15) if sel['method']==8 else comp
     assert zlib.crc32(raw)&0xffffffff==sel['crc'] and len(raw)==sel['uncompressed']
     st=raw.decode('latin1').splitlines()
     rows=list(csv.reader(st[8:],delimiter=';')); head=rows.pop(0); rain=next(i for i,c in enumerate(head) if 'PRECIPITA' in c.upper())
     vals=[]; rejects=collections.Counter(); keys=set();duplicates=0; hours=collections.Counter()
     for r in rows:
      if len(r)<=rain:rejects['unexpected_row_shape']+=1;continue
      key=tuple(r[:2]);duplicates+=key in keys;keys.add(key)
      field=r[rain].strip()
      if field.casefold() in ('','null','none','nan'):rejects['missing_blank_or_null']+=1;continue
      try:v=float(field.replace(',','.'))
      except ValueError:rejects['parse_error']+=1;continue
      if v in (9999,-9999):rejects['sentinel_9999_or_minus9999']+=1;continue
      if not math.isfinite(v) or v<0:rejects['nonfinite_or_negative']+=1;continue
      vals.append(v);hours[key[0]]+=1
     expected=set()
     day=datetime.date(2026,1,1)
     while day<=datetime.date(2026,11,30):
      expected.update((day.strftime('%Y/%m/%d'),f'{h:02}00 UTC') for h in range(24));day+=datetime.timedelta(days=1)
     res['station_samples'].append({'filename':sel['name'],'sha256':hashlib.sha256(raw).hexdigest(),'header_metadata':st[:8],'header_fields_rain':head[rain],'records':len(rows),'valid_numeric_nonnegative_nonsentinel_rain_fields':len(vals),'sample_rejection_reasons':dict(rejects),'missing_or_rejected_rain_fields':sum(rejects.values()),'duplicate_date_hour_keys':duplicates,'expected_UTC_date_hour_keys':len(expected),'absent_UTC_date_hour_keys':len(expected-keys),'unexpected_UTC_date_hour_keys':len(keys-expected),'complete_UTC_days_24_valid_hours':sum(v==24 for v in hours.values()),'first_date_hour':list(rows[0][:2]),'last_date_hour':list(rows[-1][:2]),'license_and_basin_unverified':True})
    return res

if __name__ == "__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
