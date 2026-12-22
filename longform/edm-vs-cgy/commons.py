import urllib.request, urllib.parse, json, time, re, html
UA={'User-Agent':'CanadianDataProject/1.0 (https://canadiandataproject.github.io/canada-through-time/; video research)'}
def get(url,tries=4):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code!=429 or i==tries-1: raise
            time.sleep(min(int(e.headers.get('Retry-After') or 10),60))
def api(host='commons.wikimedia.org',**k):
    for i in range(5):
        r=json.loads(get(f'https://{host}/w/api.php?'+urllib.parse.urlencode(dict(k,format='json',maxlag=8))))
        if 'error' not in r: return r
        time.sleep(6)
    raise RuntimeError(r['error'].get('code'))
strip=lambda s: re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',s or ''))).strip()
def search(q,n=8):
    r=api(action='query',generator='search',gsrsearch=q+' filetype:bitmap',gsrnamespace=6,gsrlimit=n,prop='imageinfo',iiprop='url|size|extmetadata',iiurlwidth=400)
    out=[]
    for p in sorted(r.get('query',{}).get('pages',{}).values(),key=lambda p:p['index']):
        i=p['imageinfo'][0]; m=i['extmetadata']; g=lambda k: strip(m.get(k,{}).get('value'))
        out.append(dict(title=p['title'],w=i['width'],h=i['height'],lic=g('LicenseShortName'),by=g('Artist')[:80],date=g('DateTimeOriginal')[:40],desc=g('ImageDescription')[:140],thumb=i['thumburl'],url=i['url'],page=i['descriptionurl']))
    return out
