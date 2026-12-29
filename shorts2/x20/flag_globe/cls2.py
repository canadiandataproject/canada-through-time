import json,re,colorsys,glob
F='/home/claude/npm/flag-icons/package/flags/4x3/'
C=json.load(open('cls.json'));N={'red':'#ff0000','green':'#008000','blue':'#0000ff','black':'#000000','gold':'#ffd700','yellow':'#ffff00','white':'#ffffff'}
def cat(h):
    h=h.lower(); h=N.get(h,h)
    if not h.startswith('#'):return None
    h=h[1:]; h=''.join(x*2 for x in h) if len(h)==3 else h[:6]
    r,g,b=[int(h[i:i+2],16)/255 for i in(0,2,4)]; H,S,V=colorsys.rgb_to_hsv(r,g,b);H*=360
    if V<.2:return'black'
    if S<.3:return'white' if V>.8 else 'grey'
    if H<14 or H>=335:return'red'
    if H<34:return'orange'
    if H<68:return'yellow'
    if H<172:return'green'
    if H<270:return'blue'
    return'purple'
R={}
for i,c in C.items():
    s=open(F+i+'.svg').read(); cols=set(re.findall(r'(?:fill|stroke)="([^"]+)"',s))|set(re.findall(r'(?:fill|stroke):\s*([^;"]+)',s))|set(re.findall(r'stop-color="([^"]+)"',s))
    d={}
    for h in cols:
        k=cat(h)
        if k:d.setdefault(k,[]).append(h)
    # black by default: any drawn shape with no fill anywhere in its ancestry can't be told from text; use pixels
    R[i]=d
    px={k:c[k] for k in('green','yellow','orange','blue','black')}
    for k in px:
        if (k in d)!=(px[k]>.03): print(c['name'],k,'svg',d.get(k),'px',px[k])
json.dump(R,open('svgcols.json','w'))
