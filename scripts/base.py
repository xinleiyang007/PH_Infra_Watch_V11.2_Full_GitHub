"""Public RSS discovery; conservative evidence handling, no invented project awards."""
import json, re, hashlib, html, time, argparse
from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from urllib.parse import urlencode, urlparse
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
UTC=timezone.utc
NOW=lambda:datetime.now(UTC).isoformat()
RULES={
 'solar':r'\b(solar|photovoltaic|pv farm)\b','wind':r'\b(wind farm|wind power|offshore wind)\b','storage':r'\b(bess|battery energy storage|energy storage)\b','power':r'\b(grid|substation|transmission line|power plant|renewable energy)\b','data-center':r'\b(data cent(?:er|re)s?|hyperscale)\b','fiber':r'\b(fib(?:er|re)|broadband|submarine cable|telecom|5g)\b','ict':r'\b(ict|elv|structured cabling|digital infrastructure|security system|building management system)\b','ev':r'\b(ev charging|electric vehicle charging)\b'}
STAGES=[('operation',r'commercial operation|commissioned|inaugurat|operational'),('award',r'contract award|awarded|notice of award|wins contract'),('tender',r'invitation to bid|tender|request for proposal|bidding'),('procurement',r'procurement|purchase order|equipment supply'),('construction',r'groundbreaking|under construction|construction begins|construction underway'),('design',r'feasibility|engineering design|design contract'),('development',r'memorandum of|\bmou\b|\bmoa\b|investment|development agreement|permit')]
MATCH={'development':['owner','epc','consultant','bd','research'],'design':['consultant','epc','manufacturer','bd'],'tender':['epc','subcontractor','supplier','manufacturer','bd'],'award':['subcontractor','manufacturer','supplier','bd','epc'],'procurement':['manufacturer','supplier','subcontractor','bd'],'construction':['subcontractor','supplier','manufacturer','epc','bd'],'operation':['om','manufacturer','supplier','owner'],'unknown':['research','bd']}
def read(p,default):
 return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default
def write(p,x):
 tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(p)
def clean(s):return ' '.join(html.unescape(re.sub('<[^>]+>',' ',s or '')).split())
def classify(s):
 sectors=[k for k,v in RULES.items() if re.search(v,s,re.I)]; stages=[k for k,v in STAGES if re.search(v,s,re.I)]; stage=stages[0] if len(stages)==1 else 'unknown';return sectors,stage,MATCH[stage]
def fetch(url):
 if urlparse(url).scheme!='https':raise ValueError('HTTPS required')
 for n in range(2):
  try:
   with urlopen(Request(url,headers={'User-Agent':'PHInfraWatch/11.2 RSS reader'}),timeout=18) as r:
    b=r.read(4_000_001)
    if len(b)>4_000_000:raise ValueError('feed too large')
    return b
  except Exception:
   if n:raise
   time.sleep(1)
def parse(blob,source,days=30):
 out=[];now=datetime.now(UTC)
 for e in ET.fromstring(blob).findall('.//item'):
  title=clean(e.findtext('title')); link=e.findtext('link','').strip(); summary=clean(e.findtext('description')); pub=e.findtext('pubDate',''); publisher=clean(e.findtext('source')) or source['name']
  try: dt=parsedate_to_datetime(pub);dt=dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
  except Exception:continue
  if dt<now-timedelta(days=days) or dt>now+timedelta(hours=24) or not title or urlparse(link).scheme not in ('http','https'):continue
  sectors,stage,roles=classify(title+' '+summary)
  if not sectors:continue
  key=hashlib.sha256((re.sub(r'\W+',' ',title.lower()).strip()+'|'+publisher.lower()).encode()).hexdigest()[:24]
  out.append(dict(id=key,title=title,title_zh=None,summary=summary,source=publisher,source_group=source['name'],url=link,published_at=dt.isoformat(),collected_at=NOW(),sectors=sectors,stage=stage,roles=roles,evidence='rss_discovery',body_status='not_fetched',verified=False))
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--days',type=int,default=30);args=ap.parse_args(); cfg=read(ROOT/'config/sources.json',[]); p=ROOT/'data/items.json';old=read(p,{'items':[]}); rows={x['id']:x for x in old['items']};health=[]
 for s in cfg:
  if not s.get('enabled'):continue
  try:
   url='https://news.google.com/rss/search?'+urlencode({'q':s['query']+f' when:{args.days}d','hl':'en-PH','gl':'PH','ceid':'PH:en'});items=parse(fetch(url),s,args.days)
   for x in items:
    if x['id'] in rows: x['collected_at']=rows[x['id']]['collected_at']
    rows[x['id']]={**rows.get(x['id'],{}),**x}
   health.append({'source':s['name'],'status':'ok','accepted':len(items)})
  except Exception as e:health.append({'source':s['name'],'status':'error','error':str(e)[:250]})
 status='ok' if health and all(x['status']=='ok' for x in health) else 'partial' if any(x['status']=='ok' for x in health) else 'failed'
 write(p,{'schema_version':'12.2','generated_at':NOW(),'run_status':status,'last_success_at':NOW() if status=='ok' else old.get('last_success_at'),'source_health':health,'items':sorted(rows.values(),key=lambda x:x.get('published_at',''),reverse=True)})
 print(status,len(rows),'items'); return 1 if status=='failed' else 0
if __name__=='__main__':raise SystemExit(main())
