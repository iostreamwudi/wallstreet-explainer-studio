#!/usr/bin/env python3
"""Find publisher links, optionally photograph a visible passage on its original page."""
import argparse
import concurrent.futures
import datetime as dt
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import sys
import tempfile
import urllib.parse as urls
import urllib.request as net
import xml.etree.ElementTree as xml

HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; StudioSourceResearch/1.0)'}
TIMEOUT = 14
MAX_BYTES = 6_000_000


def clean(value):
    return ' '.join(html.unescape(re.sub('<[^>]+>', ' ', value or '')).split())


def web_url(value):
    parts = urls.urlsplit(value)
    if parts.scheme not in ('https', 'http') or not parts.hostname or parts.username or parts.password:
        raise ValueError('Expected an HTTP(S) publisher URL')
    return value


def fetch(url):
    context = ssl.create_default_context()
    if not context.get_ca_certs() and Path('/etc/ssl/cert.pem').exists():
        context.load_verify_locations('/etc/ssl/cert.pem')
    with net.urlopen(net.Request(web_url(url), headers=HEADERS), context=context, timeout=TIMEOUT) as response:
        raw = response.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Publisher response exceeds 6 MB')
        return raw, web_url(response.geturl()), response.headers


def entry(url, title, via, *, published=None, summary='', **extra):
    checked = web_url(url)
    return dict(url=checked, title=clean(title), source=urls.urlsplit(checked).hostname,
                published=published or None, discovered_via=via, summary=clean(summary)[:450],
                rights_status='reference_only', **extra)


def words(text):
    parts = re.findall(r'[\u3400-\u9fff]+|[^\W_\u3400-\u9fff]+',text.casefold())
    tokens = []
    for word in parts:
        if len(word)>2 and '\u3400'<=word[0]<='\u9fff':
            tokens.extend(word[i:i+2] for i in range(len(word)-1))
        else:
            tokens.append(word)
    return tokens


def relevance(query, text):
    tokens = set(words(query))
    if not tokens:
        return 0
    return len(tokens.intersection(words(text))) / len(tokens)


def gdelt(query, count):
    params = dict(query=query, mode='ArtList', format='json', maxrecords=max(10,count), sort='HybridRel')
    data = json.loads(fetch('https://api.gdeltproject.org/api/v2/doc/doc?'+urls.urlencode(params))[0])
    return [entry(a['url'], a['title'], 'GDELT', indexed_at=a.get('seendate'))
            for a in data.get('articles', []) if a.get('url') and a.get('title')]


def gov_uk(query, count):
    params = dict(q=query, count=count, fields='title,link,public_timestamp,description',
                  filter_content_store_document_type=['press_release','news_story'])
    data = json.loads(fetch('https://www.gov.uk/api/search.json?'+urls.urlencode(params,doseq=True))[0])
    return [entry(urls.urljoin('https://www.gov.uk',a['link']),a['title'],'GOV.UK',
                  summary=a.get('description'),updated_at=a.get('public_timestamp')) for a in data['results']]


def wordpress(site, query, count):
    endpoint = web_url(site).rstrip('/')+'/wp-json/wp/v2/search?'
    params = dict(search=query,per_page=max(25,count),_fields='title,url,subtype')
    results = json.loads(fetch(endpoint+urls.urlencode(params))[0])
    return [entry(a['url'],a['title'],site,content_type=a.get('subtype')) for a in results]


def stats_cn(query):
    """Search article titles of the NBS recent data releases, in publisher order."""
    page = 'https://www.stats.gov.cn/sj/zxfb/'
    class RecentLinks(HTMLParser):
        def __init__(self):
            super().__init__()
            self.articles = {}

        def handle_starttag(self,tag,attributes):
            if tag != 'a':
                return
            a = dict(attributes)
            href, title = a.get('href') or '', a.get('title') or ''
            if re.search(r'/t\d{8}_\d+\.html$',href) and title:
                url = urls.urljoin(page,href)
                self.articles.setdefault(url,title)

    parser = RecentLinks()
    parser.feed(fetch(page)[0].decode('utf-8'))
    return [entry(url,title,'国家统计局数据发布') for url,title in parser.articles.items()
            if relevance(query,title)>=.45]


def rss(url, query):
    raw, base, _ = fetch(url)
    root = xml.fromstring(raw)
    results = []
    for item in root.iter():
        if item.tag.split('}')[-1] not in ('item','entry'):
            continue
        data = {}
        for node in item:
            key = node.tag.split('}')[-1]
            if key == 'link' and node.get('rel','alternate') != 'alternate':
                continue
            data[key] = node.get('href') or ''.join(node.itertext())
        if not data.get('link') or not data.get('title'):
            continue
        summary = data.get('description') or data.get('summary') or ''
        if relevance(query, clean(data['title']+' '+summary)) < .5:
            continue
        results.append(entry(urls.urljoin(base, data['link']), data['title'],url,
                             published=data.get('pubDate') or data.get('published'),updated_at=data.get('updated'),
                             summary=summary))
    return results


class HeadInfo(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ''
        self.in_title = False
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta':
            key = attrs.get('property') or attrs.get('name')
            if key and attrs.get('content'):
                self.meta[key.casefold()] = attrs['content']
        if tag == 'title':
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def direct(url):
    raw, final, headers = fetch(url)
    if 'html' not in headers.get_content_type():
        raise ValueError('Expected an HTML publisher page')
    meta_charset = re.search(br'charset\s*=\s*["\x27 ]*([a-zA-Z0-9_-]+)', raw[:4096], re.I)
    encoding = headers.get_content_charset() or (meta_charset.group(1).decode() if meta_charset else 'utf-8')
    parser = HeadInfo()
    parser.feed(raw.decode(encoding, errors='replace'))
    meta = parser.meta
    return [entry(final, meta.get('og:title') or parser.title or final, 'direct',
                  published=meta.get('article:published_time') or meta.get('datepublished')
                  or meta.get('parsely-pub-date') or meta.get('pubdate'),
                  summary=meta.get('description'), requested_url=url)]


def search(args):
    custom = bool(args.url or args.rss or args.wordpress)
    jobs = [(url, direct, (url,)) for url in args.url]
    jobs.extend((url, rss, (url,args.query)) for url in args.rss)
    jobs.extend((site, wordpress, (site,args.query,args.limit)) for site in args.wordpress)
    if not custom:
        jobs.append(('GDELT',gdelt,(args.query,args.limit)))
        if re.search(r'[\u3400-\u9fff]',args.query):
            jobs.append(('国家统计局数据发布',stats_cn,(args.query,)))
        else:
            jobs.append(('GOV.UK',gov_uk,(args.query,args.limit)))
        if re.search(r'nasa|artemis|hubble|orion|spacecraft|航天|阿尔忒弥斯',args.query,re.I):
            jobs.append(('NASA',wordpress,('https://www.nasa.gov',args.query,args.limit)))
    errors, candidates = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = [(name, pool.submit(fn,*params), fn) for name,fn,params in jobs]
        for name, future, fn in futures:
            try:
                candidates.extend(future.result())
            except Exception as error:
                errors.append(dict(provider=name,error=str(error)[:350]))
                # A JavaScript-only publisher may still open in the capture browser.
                if fn is direct and args.capture:
                    candidates.append(entry(name,name,'direct',requested_url=name))
    for item in candidates:
        item['title_match'] = round(relevance(args.query,item['title']),3)
    candidates.sort(key=lambda c: (c['discovered_via']=='direct', c['title_match'],
                                  relevance(args.query,c['summary'])), reverse=True)
    seen, result = set(), []
    for candidate in candidates:
        key = urls.urldefrag(candidate['url'])[0]
        if key not in seen:
            result.append(candidate)
            seen.add(key)
    return result[:args.limit], errors


def capture(item, args, target):
    helper = Path(__file__).with_name('find_news_capture.cjs')
    env = os.environ.copy()
    proxy = net.getproxies().get('https')
    if proxy and not net.proxy_bypass(urls.urlsplit(item['url']).hostname):
        env.setdefault('CAPTURE_PROXY',proxy)
    cmd = ['node',str(helper),item['url'],str(target)]
    if args.quote:
        cmd.append(args.quote)
    job = subprocess.run(cmd,capture_output=True,text=True,timeout=65,env=env)
    if job.returncode:
        raise ValueError(job.stderr.strip()[:500] or f'browser exit {job.returncode}')
    return json.loads((target/'source.json').read_text())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('query',help='Topic, headline or publisher search terms')
    p.add_argument('--out',required=True,type=Path,help='New directory for news.json and optional evidence/')
    p.add_argument('--url',action='append',default=[],help='Publisher URL from web search, repeatable')
    p.add_argument('--rss',action='append',default=[],help='RSS or Atom source, repeatable')
    p.add_argument('--wordpress',action='append',default=[],help='Publisher WordPress site root, repeatable')
    p.add_argument('--limit',type=int,default=6)
    p.add_argument('--capture',action='store_true',help='Capture one measured excerpt; try up to three candidates')
    p.add_argument('--quote',help='Visible exact text on publisher page; default is the article heading')
    args = p.parse_args()
    if not 1 <= args.limit <= 50 or not args.query.strip():
        p.error('Supply a nonempty query and a limit from 1 through 50')
    if args.quote and not args.capture:
        p.error('--quote requires --capture')
    for url in args.url+args.rss+args.wordpress:
        try:
            web_url(url)
        except ValueError as error:
            p.error(str(error))
    try:
        args.out.mkdir(parents=True,exist_ok=False)
    except FileExistsError:
        p.error('Choose a new output directory; another research run already occupies this path')
    result, errors = search(args)
    report = dict(version=1,query=args.query,searched_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                  candidates=result,provider_errors=errors,capture=None,capture_errors=[])
    if args.capture:
        for item in result[:3]:
            # Avoid publishing a tokenly unrelated gov.uk fuzzy match.
            if item['discovered_via']=='GOV.UK' and max(item['title_match'],relevance(args.query,item['summary']))<.5:
                continue
            try:
                with tempfile.TemporaryDirectory(dir=args.out) as tmp:
                    folder = Path(tmp)/'evidence'
                    info = capture(item,args,folder)
                    folder.rename(args.out/'evidence')
                item.update(title=info['title'],published=info['published'] or item['published'])
                report['capture'] = dict(url=info['url'],source_page=item['url'],screenshot='evidence/source.png',
                                         metadata='evidence/source.json',boxes='evidence/source.boxes.json',
                                         rights_status='reference_only')
                break
            except (OSError,ValueError,subprocess.SubprocessError) as error:
                report['capture_errors'].append(dict(url=item['url'],error=str(error)[:600]))
    report['status'] = ('captured' if report['capture'] else 'capture_unavailable' if args.capture and result
                        else 'candidates' if result else 'no_candidates')
    if report['status'] in ('no_candidates','capture_unavailable'):
        report['next_step']='用 Codex 网页搜索缩小到当事机构公告或原始报道，再用 --url 指向出版方；或提供其他 --rss、--wordpress。'
    (args.out/'news.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(report['status'],len(result),'candidates;',args.out/'news.json')
    return 0 if report['status'] in ('captured','candidates') else 2


if __name__ == '__main__':
    sys.exit(main())
