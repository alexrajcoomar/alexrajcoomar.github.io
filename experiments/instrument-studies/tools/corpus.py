"""Export the two views of the staging Atlas. Run with path to extracted snapshot."""
import sys, re, html, json, pathlib
source=pathlib.Path(sys.argv[1])
out=pathlib.Path(__file__).resolve().parents[1]/'dist'
home=(source/'index.html').read_text()
atlas=(source/'atlas.html').read_text()
a=json.loads(re.search('id="atlasmini-docs">(.*?)</script>',home)[1])
c=json.loads((source/'content/pieces.json').read_text())
m=json.loads((source/'content/metrics.json').read_text())
titles=[]
for i,d in enumerate(a['docs']):
    slug=d['u'].split('.')[0]
    p=next((v for v in c['pieces'] if v['slug']==slug),{})
    d.update(slug=slug,words=m.get(slug,{}).get('words',0) if p else 0,sub=p.get('s') or d.get('card',''),featured=p.get('featured',False))
    reg=next(chunk for chunk in atlas.split('<section class="areg"')[1:] if ('data-u="'+d['u']+'"') in chunk[:650])
    rows=re.findall(r'<li data-p="(.*?)" data-w="(\d+)"(.*?)><a href="(.*?)">(.*?)</a></li>',reg.split('</section>')[0])
    d['pts']=[[*map(float,r[0].split(',')),int(r[1])] for r in rows]
    titles.append([[html.unescape(r[4]),html.unescape(r[3]),'data-o=' in r[2]] for r in rows])
    assert len(rows)==int((a['own'].split(',')[i]+'*1').split('*')[1]),(slug,len(rows))
a['roles']=[{k:r[k] for k in ('pieces','id','label','skills')} for r in c['lenses']['roles']]
del a['own']
assert len(a['docs'])==79 and sum(d['words'] for d in a['docs'])==527300
assert len(a['lk'])==103 and sum(map(len,titles))==1834
for file,key,data in [('corpus','CORPUS',a),('passage/headings','HEADINGS',titles)]:
    (out/(file+'.js')).write_text('const '+key+'='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
# Never cross the next heading to manufacture an excerpt.
previews=[]
for d,items in zip(a['docs'],titles):
    page=(source/d['u']).read_text()
    excerpts=[]
    for title,url,shared in items:
        ident=url.partition('#')[2]
        text=''
        if ident and url.partition('#')[0]==d['u']:
            start=re.search(r'<h[1-6]\b[^>]*\bid=["\']'+re.escape(ident)+r'["\'][^>]*>.*?</h[1-6]>',page,re.S|re.I)
            if start:
                chunk=re.split(r'<(?:h[1-6]|script|style|footer|nav)\b',page[start.end():start.end()+9000],1,flags=re.I)[0]
                for part in re.findall(r'<p\b[^>]*>(.*?)</p>',chunk,re.S|re.I):
                    if re.search(r'<(button|input|select|svg)\b',part): continue
                    line=' '.join(html.unescape(re.sub('<[^>]+>','',part)).split())
                    if len(line)>48:
                        text=line if len(line)<310 else line[:306].rsplit(' ',1)[0]+'…'
                        break
        excerpts.append(text)
    previews.append(excerpts)
print('prose previews',sum(bool(v) for group in previews for v in group))
(out/'passage/excerpts.js').write_text('const EXCERPTS='+json.dumps(previews,ensure_ascii=False,separators=(',',':'))+';\n')
