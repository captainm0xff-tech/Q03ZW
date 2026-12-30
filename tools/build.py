"""Build with Python 3.10+ and markdown-it-py 4.0.0. See CONTRIBUTING.md."""
from pathlib import Path
from html import escape
import re
from markdown_it import MarkdownIt

ROOT=Path(__file__).resolve().parents[1]
REPO='https://github.com/captainm0xff-tech/Q03ZW'
BRAND='Q03ZW'
ENGLISH='EN.md'
OFFLINE=False
TEMPLATE=Path(__file__).with_name('reader.html').read_text(encoding='utf-8')
md=MarkdownIt("commonmark", {"html":False}).enable('table')
def page(file):
    raw=(ROOT/file).read_text(encoding='utf-8')
    title=re.search(r'^# (.+)$',raw,re.M).group(1)
    raw=raw.split('# '+title+'\n\n',1)[1].split('\n\n',1)[1]
    intro,body=raw.split('\n\n',1)
    # Only the protocol title and navigation metadata are reformatted.
    body='# '+title+'\n\n'+intro+'\n\n'+body
    ids=[]
    def heading(m):
        name,heading=m.groups()
        slug=name or re.sub(r'\s+','-',heading.strip('# ').lower())
        if not re.fullmatch('[a-z0-9-]+',slug) or slug in ids:
            raise ValueError('Missing or duplicate section identifier: '+heading)
        ids.append(slug)
        return heading
    clean=re.sub(r'(?:^<a id="([\w-]+)"></a>\n\n)?^(#{2,4} .+)$',heading,body,flags=re.M)
    text=md.render(clean)
    it=iter(ids)
    text=re.sub(r'<h([234])>',lambda m:'<h'+m[1]+' id="'+next(it)+'">',text)
    assert next(it,None) is None
    def quick(m):
        return '<p class="quick">'+m[1].replace(' · ','')+'</p>'
    text=re.sub(r'<p>(<a href="#[^"\n]+">[^\n]* · [^\n]*)</p>',quick,text,count=1)
    for link in re.findall(r'href="([^"]+)"',text):
        if link.startswith('#'):
            assert link[1:] in ids+['top'],link
        elif not link.startswith('https://'):
            assert (ROOT/link).is_file(),link
            text=text.replace('href="'+link+'"','href="'+REPO+'/blob/main/'+link+'"')
    return title,text,ids

def save(file,text):
    (ROOT/file).write_bytes((text.rstrip()+'\n').encode())

def output(en=False):
    title,content,ids=english if en else chinese
    payload={'LANG':'en' if en else 'zh-CN', 'TITLE':escape(title),'REPO':REPO,'BRAND':BRAND,
             'EDITION':'Device protocol  /  1.0', 'OTHER':'index.html' if en else 'en.html',
             'LANGTEXT':'简体中文' if en else 'English','LOG':REPO+'/blob/main/CHANGELOG.md',
             'CONTENT':content,'TEMPLATE':''}
    if OFFLINE:
        payload['TEMPLATE']='<template id="alternate">'+english[1]+'</template>'
        payload['OTHER']='?lang=en'
    result=re.sub('@([A-Z]+)@',lambda m:payload[m[1]],TEMPLATE)
    save('en.html' if en else 'index.html',result)

chinese,english=page('README.md'),page(ENGLISH)
assert chinese[2]==english[2],(chinese[2],english[2])
assert re.findall('<pre>.*?</pre>',chinese[1],re.S)==re.findall('<pre>.*?</pre>',english[1],re.S)
output()
if not OFFLINE:
    output(True)
print(BRAND,len(chinese[2]),'aligned sections')
