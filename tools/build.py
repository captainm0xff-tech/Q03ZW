"""Build with Python 3.10+ and markdown-it-py 4.0.0. See CONTRIBUTING.md."""
from pathlib import Path
from html import escape
import re
from markdown_it import MarkdownIt

ROOT=Path(__file__).resolve().parents[1]
REPO='https://github.com/captainm0xff-tech/Q03ZW'
BRAND='Q03ZW'
SITE='https://captainm0xff-tech.github.io/Q03ZW/'
PAGES={'README.md':'index.html','EN.md':'en.html',
       'INTEGRATION.md':'integration.html','INTEGRATION-EN.md':'integration-en.html'}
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
    return title,text,ids

def links(file,content):
    def route(m):
        link=m[1].removeprefix(SITE)
        path,sep,anchor=link.partition('#')
        if path.startswith('https://'):
            return m[0]
        if path in ('CHANGELOG.md','LICENSE','CONTRIBUTING.md'):
            assert (ROOT/path).is_file(),path
            return 'href="'+REPO+'/blob/main/'+link+'"'
        if path in ('INTEGRATION.md','INTEGRATION-EN.md') and not sep:
            # The manual includes a second link for reading the guide on GitHub.
            return 'href="'+REPO+'/blob/main/'+path+'"'
        destination=PAGES.get(path,path)
        target=sources[destination] if destination else file
        if sep and anchor not in parsed[target][2]+['top']:
            raise ValueError(f'Broken section link in {file}: {link}')
        return 'href="'+destination+sep+anchor+'"'
    return re.sub(r'href="([^"]+)"',route,content)

def save(file,text):
    (ROOT/file).write_bytes((text.rstrip()+'\n').encode())

def output(file,other,en,edition):
    title,content,_=parsed[file]
    payload={'LANG':'en' if en else 'zh-CN', 'TITLE':escape(title),'REPO':REPO,'BRAND':BRAND,
             'EDITION':edition, 'OTHER':PAGES[other],
             'LANGTEXT':'简体中文' if en else 'English','LOG':REPO+'/blob/main/CHANGELOG.md',
             'CONTENT':links(file,content),'TEMPLATE':''}
    result=re.sub('@([A-Z]+)@',lambda m:payload[m[1]],TEMPLATE)
    save(PAGES[file],result)

sources={html:source for source,html in PAGES.items()}
parsed={name:page(name) for name in PAGES}
for zh,en,edition in [('README.md','EN.md','Device protocol  /  1.0'),
                      ('INTEGRATION.md','INTEGRATION-EN.md','Integration guide  /  1.0')]:
    chinese,english=parsed[zh],parsed[en]
    assert chinese[2]==english[2],(chinese[2],english[2])
    assert re.findall('<pre>.*?</pre>',chinese[1],re.S)==re.findall('<pre>.*?</pre>',english[1],re.S)
    if zh=='INTEGRATION.md':
        expected=[f'a{i}' for i in range(1,8)]+[f'b{i}' for i in range(1,7)]
        assert re.findall(r'<h3 id="(.*?)">',chinese[1])==expected
        def fields(html):
            return [sorted(re.findall(r'<code>(.*?)</code>',part,re.S))
                    for part in html.split('<h3 ')]
        assert fields(chinese[1])==fields(english[1]),'Check names and values in A1–B6'
    output(zh,en,False,edition)
    output(en,zh,True,edition)
    print(BRAND,zh,len(chinese[2]),'aligned sections')
