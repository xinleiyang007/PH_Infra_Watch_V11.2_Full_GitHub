"""V11.2 restored schema; RSS/index discovery only, no inferred awards."""
import json,re,hashlib,argparse
from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode,urlparse,urlsplit,urlunsplit,parse_qsl
import xml.etree.ElementTree as ET
from pathlib import Path
from scripts.base import fetch,clean,write,read
ROOT=Path(__file__).resolve().parents[1]
UTC=timezone.utc
RULES={'wind':r'wind farm|offshore wind|wind power|wind energy|wind project','solar_rooftop':r'rooftop solar|solar rooftop','solar_ground':r'solar farm|ground.mounted solar|utility.scale solar','solar_other':r'\bsolar\b|photovoltaic','storage':r'\bbess\b|battery energy storage|energy storage','ev_charging':r'ev charging|electric vehicle charging|charging station','datacenter':r'data cent(?:er|re)s?|hyperscale','elv_fiber':r'\b(elv|fiber|fibre)\b|structured cabling|low voltage|submarine cable','power_other':r'power plant|power project|renewable energy|substation|transmission line|power grid|power generation','ict_other':r'\bict\b|digital infrastructure|broadband|telecom|smart city|5g'}
PH=re.compile(r'\bphilippin(?:es|e|o)\b|\b(?:manila|luzon|visayas|mindanao|cebu|davao|iloc os|ilocos|batangas|cavite|laguna|bulacan|pampanga|clark|palawan|iloilo|negros|bataan|pasay|quezon|rizal|meralco|ngcp|acen|aboitiz|citicore)\b',re.I)
def categories(text):
 c=[k for k,v in RULES.items() if re.search(v,text,re.I)]
 if 'solar_ground' in c or 'solar_rooftop' in c:c=[x for x in c if x!='solar_other']
 return c
def canonical(u):
 p=urlsplit(u);return urlunsplit((p.scheme,p.netloc.lower(),p.path,'&'.join(f'{k}={v}' for k,v in parse_qsl(p.query) if not k.startswith('utm_') and k not in ('fbclid','gclid')),''))
def title_key(t):return re.sub(r'[^\w]+',' ',t.casefold()).strip()
def parse(blob,s,days=30,now=None):
 now=now or datetime.now(UTC); out=[]; fetched=0
 for e in ET.fromstring(blob).findall('.//item'):
  fetched+=1; title=clean(e.findtext('title')); summary=clean(e.findtext('description'));url=e.findtext('link','').strip();publisher=clean(e.findtext('source')) or s['publisher'];
  if title.endswith(' - '+publisher):title=title[:-len(publisher)-3]
  try:
   dt=parsedate_to_datetime(e.findtext('pubDate',''));dt=dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
  except Exception:continue
  if not title or urlparse(url).scheme not in ('http','https') or dt<now-timedelta(days=days) or dt>now+timedelta(hours=24):continue
  # Direct Philippine publisher feeds can include international news; require local clues unless official PH source.
  text=title+' '+summary
  if not PH.search(text) and s.get('group')!='official' and s['id']!='pna_index':continue
  cats=categories(text)
  if not cats:continue
  key=hashlib.sha256((title_key(title)+'|'+publisher.casefold()).encode()).hexdigest()[:24]
  out.append({'id':key,'title':title,'summary_excerpt':summary[:500],'publisher':publisher,'source_label':s['label'],'source_method':s['method'],'published_at':dt.isoformat(),'first_seen_at':now.isoformat(),'url':url,'categories':cats,'priority':1,'location_hints':[],'extracted_facts':{'fields':{},'organization_mentions_unassigned':[]},'body_status':'not_fetched','verified':False})
 return out,fetched

def merge(old,new):
 rows={x['id']:x for x in old}; urls={canonical(x['url']):x['id'] for x in old if x.get('url')}; keys={(title_key(x.get('title','')),x.get('publisher','').casefold()):x['id'] for x in old}
 for x in new:
  k=(title_key(x['title']),x['publisher'].casefold());id=urls.get(canonical(x['url'])) or keys.get(k) or x['id']
  if id in rows:
   # Preserve existing enriched fields, translations and original first-seen.
   continue
  rows[id]=x;urls[canonical(x['url'])]=id;keys[k]=id
 return sorted(rows.values(),key=lambda x:x.get('published_at',''),reverse=True)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--days',type=int,default=30);a=ap.parse_args(); cfg=read(ROOT/'config/news_sources.json',{});path=ROOT/'data/media_leads.json';old=read(path,{'leads':[]}); new=[]; health=[]; now=datetime.now(UTC).isoformat()
 for s in cfg['sources']:
  h={'id':s['id'],'label':s['label'],'state':'error','fetched':0,'relevant':0}
  try:
   url=s.get('feed_url') if s['method']=='rss' else 'https://news.google.com/rss/search?'+urlencode({'q':re.sub(r'\bwhen:\d+d\b','',s['query']).strip()+f' when:{a.days}d','hl':'en-PH','gl':'PH','ceid':'PH:en'})
   rows,n=parse(fetch(url),s,a.days);new.extend(rows[:cfg.get('max_items_per_source',45)]);h.update(state='ok',fetched=n,relevant=len(rows),latest_article_published_at=max((x['published_at'] for x in rows),default=None))
  except Exception as e:h['error']=str(e)[:250]
  health.append(h)
 ok=sum(x['state']=='ok' for x in health); merged=merge(old['leads'],new)
 write(path,{**old,'schema_version':'11.2','generated_at':now,'leads':merged});write(ROOT/'data/media_status.json',{'generated_at':now,'configured_sources':len(health),'successful_sources':ok,'sources':health});print(f'{ok}/{len(health)} sources OK; {len(merged)} records');return 0 if ok else 1
if __name__=='__main__':raise SystemExit(main())
