"""Real club logos for a league (ESPN team list). The files stay on this computer: assets/logos/ is git-ignored, never commit them.
usage: python3 tools/fetch_logos.py uefa.champions assets/logos/ucl [projects/uclmap/clubs.json]      other leagues: eng.1 esp.1 ger.1 ita.1 fra.1 usa.1 ...
clubs.json (optional) = {name: [ESPN name, short name, ...]}: then only these clubs are saved, as <Short_name>.png"""
import json,sys,os,re,unicodedata,urllib.request; lg,out=sys.argv[1:3]; get=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read(); os.makedirs(out,exist_ok=True)
T=[t['team'] for t in json.loads(get(f'https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/teams?limit=400'))['sports'][0]['leagues'][0]['teams']]; key=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
C=json.load(open(sys.argv[3])) if len(sys.argv)>3 else {t['displayName']:[t['displayName'],t['shortDisplayName']] for t in T}; miss=[]
for k,c in C.items():
    f=os.path.join(out,c[1].replace(' ','_')+'.png')
    if os.path.exists(f): continue
    t=next((t for t in T if key(c[0]) in (key(t['displayName']),key(t.get('name','')),key(t['shortDisplayName']))),None)
    if not t or not t.get('logos'): miss.append(c[0]); continue
    open(f,'wb').write(get(t['logos'][0]['href']))
print('logos in',out,':',len(os.listdir(out)),'| not found:',miss or 'none')
