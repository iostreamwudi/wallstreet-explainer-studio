"""Two no-key editorial image and video sources. Preserve item-level rights evidence."""
import html
import json
import re
import subprocess
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

COMMONS = 'https://commons.wikimedia.org/w/api.php'
NASA = 'https://images-api.nasa.gov'
NASA_POLICY = 'https://www.nasa.gov/nasa-brand-center/images-and-media/'
AGENT = 'WallstreetExplainerStudio/1.0 (editorial research; https://commons.wikimedia.org/wiki/Commons:API)'
HOSTS = {'commons.wikimedia.org', 'upload.wikimedia.org', 'thumb.wikimedia.org',
         'images-api.nasa.gov', 'images-assets.nasa.gov'}


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', str(s or '')))).strip()


def endpoint(url):
    p = urlsplit(url)
    if p.hostname not in HOSTS or p.scheme not in ('http','https') or p.username or p.password:
        raise ValueError('Unexpected media source host')
    query=p.query
    if p.hostname.endswith('.wikimedia.org') and p.hostname!='commons.wikimedia.org':
        query=urlencode([(k,v) for k,v in parse_qsl(query,keep_blank_values=True) if not k.startswith('utm_')])
    return urlunsplit(('https', p.netloc, quote(p.path, safe="/%:!$&'()*+,;=@"), query, ''))


def transfer(url, cap, target=None):
    args = ['curl', '--disable', '--globoff', '--fail', '--silent', '--show-error', '--location',
            '--proto', '=https', '--proto-redir', '=https', '--connect-timeout', '12',
            '--max-time', '110' if target else '25', '--max-filesize', str(cap),
            '--user-agent', AGENT]
    if target:
        args.extend(['--output',str(target)])
    result = subprocess.run(args+[endpoint(url)],capture_output=True)
    if result.returncode:
        raise IOError(result.stderr.decode(errors='replace').strip()[-350:] or f'curl {result.returncode}')
    if not target:
        return json.loads(result.stdout)


def api(url, **params):
    return transfer(url + ('?' + urlencode(params) if params else ''), 8*1024*1024)


def commons_rights(metadata):
    value = lambda k: clean(metadata.get(k, {}).get('value'))
    code = value('License').lower()
    name = value('LicenseShortName')
    link = value('LicenseUrl')
    terms = value('UsageTerms')
    author = value('Artist')
    restrictions = value('Restrictions')
    approved = bool(code in ('pd','cc0') or
                    (re.fullmatch(r'cc-by(?:-sa)?(?:-\d+(?:\.\d+)?)?', code) and
                     re.fullmatch(r'CC[ -]BY(?:[ -]SA)?(?:[ -]\d+(?:\.\d+)?)?', name, re.I) and link and author))
    if restrictions or re.search(r'\b(?:NC|ND)\b|noncommercial|no derivatives', name+' '+terms, re.I):
        approved = False
    return dict(rights_status='open' if approved else 'review',license=name,license_url=link,
                creator=author,rights_evidence={'license_code':code,'terms':terms,'restrictions':restrictions,
                                                'credit':value('Credit'),'attribution':value('Attribution')})


def commons(query, kind, limit):
    prop, prefix = ('videoinfo','vi') if kind=='video' else ('imageinfo','ii')
    options = {prefix+'prop':'url|size|mime|extmetadata'+('|derivatives' if kind=='video' else ''),
               prefix+'extmetadatafilter':'Artist|License|Credit|LicenseShortName|LicenseUrl|Restrictions|UsageTerms|DateTimeOriginal|ImageDescription|Attribution'}
    if kind=='image':
        options['iiurlwidth']=1920
    search = query + (' filetype:video' if kind=='video' else ' filetype:bitmap')
    response = api(COMMONS,action='query',generator='search',gsrsearch=search,gsrnamespace=6,
                   gsrlimit=min(35,limit*2+3),prop=prop,format='json',formatversion=2,**options)
    if 'error' in response:
        raise ValueError(str(response['error']))
    rows=[]
    for p in sorted(response.get('query',{}).get('pages',[]),key=lambda p:p.get('index',0)):
        item=(p.get(prop) or [{}])[0]
        if not item.get('mime','').startswith(kind+'/'):
            continue
        meta=item.get('extmetadata',{})
        variants=[]
        if kind=='image' and item.get('thumburl'):
            variants.append(dict(url=endpoint(item['thumburl']),height=item.get('thumbheight') or 0,bytes=None))
        variants.append(dict(url=endpoint(item['url']),height=item.get('height') or 0,bytes=item.get('size'),
                             original=True))
        for derivative in item.get('derivatives',[]):
            if not derivative.get('type','').startswith('video/') or not derivative.get('height'):
                continue
            estimate=int((item.get('duration') or 0)*(derivative.get('bandwidth') or 0)/8) or None
            variants.append(dict(url=derivative['src'],height=derivative['height'],bytes=estimate))
        rows.append(dict(provider='commons',id=str(p['pageid']),title=clean(p['title']).removeprefix('File:'),
                         kind=kind,page_url=item['descriptionurl'],date=clean(meta.get('DateTimeOriginal',{}).get('value')),
                         description=clean(meta.get('ImageDescription',{}).get('value'))[:600],variants=variants,
                         **commons_rights(meta)))
    return rows


def nasa_rights(photographer, description, extra):
    # Agency hosting or a NASA center code alone cannot establish item authorship.
    names = [photographer]
    terms = []
    for key,value in extra.items():
        field=key.split(':')[-1].casefold()
        values=[str(v) for v in value] if isinstance(value,list) else [str(value)]
        if field in ('creator','artist','secondary_creator','secondarycreator','photographer','by-line','credit'):
            names.extend(values)
        elif any(k in field for k in ('copyright','rights','licensor','usageterms')):
            terms.extend(values)
    # Release-office boilerplate explicitly points back to the published NASA policy.
    agency_terms={'pao approved for release','for copyright and restrictions, refer to http://www.nasa.gov/multimedia/guidelines/index.html'}
    unknown_terms=[s for s in terms if s.strip() and s.strip().casefold() not in agency_terms]
    evidence = ' '.join([description]+names+unknown_terms)
    agency,_,byline=photographer.strip().partition('/')
    # NASA/ESA, NASA/JPL-Caltech or NASA/a partner is a joint credit. Only a plain
    # NASA credit or an individually named photographer may take the editorial route.
    words=byline.strip().split()
    person=2<=len(words)<=5 and all(re.fullmatch(r"[A-ZÀ-Þ][a-zà-ÿ.’'-]+|[A-Z]\.",w) for w in words)
    organization=re.search(r'\b(Institute|University|Center|Centre|Agency|Corporation|Laboratory|Media|Ltd|Limited|Foundation|Agency|Studios|Images|Partners|Lab|Photo|Company|Team|Inc)\b',byline,re.I)
    positive = agency.strip().lower()=='nasa' and (not byline or (person and not organization))
    conflict = re.search(r'©|copyright|courtesy|all rights reserved|licensed|music[: ]|\b(?:ESA|JAXA|CSA|Reuters|AP Photo|SpaceX|Getty|CNES|Roscosmos|Boeing|Northrop Grumman)\b',evidence,re.I)
    external_names = [n for n in names if n.strip().lower() not in ('','none','n/a',photographer.lower(),'nasa')]
    return 'nasa_editorial' if positive and not conflict and not external_names and not unknown_terms else 'review'


def nasa(query,kind,limit):
    def search(terms):
        return api(NASA+'/search',q=terms,media_type=kind,page_size=min(35,limit*2+3))['collection']['items']
    records=search(query)
    core=re.sub(r'\([^()]*\)', ' ',query).strip()
    if not records and core and core!=query:
        records=search(core)
    rows=[]
    for wrapper in records:
        d=wrapper['data'][0]
        ident=d['nasa_id']
        creator=d.get('photographer') or d.get('secondary_creator') or ''
        text=clean(d.get('description'))
        if d.get('secondary_creator') and d['secondary_creator'] != creator:
            secondary={'secondary_creator':d['secondary_creator']}
        else:
            secondary={}
        rows.append(dict(provider='nasa',id=ident,title=clean(d['title']),kind=kind,
                         page_url='https://images.nasa.gov/details/'+quote(ident,safe=''),
                         description=text[:600],date=d.get('date_created',''),creator=creator,
                         license='NASA media guidelines (editorial use)',license_url=NASA_POLICY,
                         rights_status='review',rights_evidence={'credited_photographer':creator,
                         'credit_precheck':nasa_rights(creator,text,secondary)},variants=[]))
    return rows


def nasa_variants(row):
    ident=quote(row['id'],safe='')
    location=api(NASA+'/metadata/'+ident)['location']
    metadata=api(location)
    credit=str(metadata.get('AVAIL:Photographer') or row['creator'])
    desc=str(metadata.get('AVAIL:Description') or row['description'])
    result=nasa_rights(credit,desc,metadata)
    row['rights_evidence'].update(metadata_url=endpoint(location),credited_photographer=credit,
                                  rights_fields={k:v for k,v in metadata.items()
                                  if re.search(r'copyright|usageterms|rights|credit',k,re.I)})
    if result=='review' or row['rights_evidence']['credit_precheck']=='review':
        return []
    row.update(rights_status=result,creator=credit)
    media=api(NASA+'/asset/'+ident)
    kinds=r'jpg|jpeg|png' if row['kind']=='image' else r'mp4'
    # Keep NASA rendition sizes in publisher order. Actual dimensions are probed after download.
    choices=[]
    for f in media['collection']['items']:
        src=f.get('href','')
        m=re.search(r'~(orig|large|medium|small|mobile|preview)\.('+kinds+r')$',src,re.I)
        if m:
            choices.append(dict(url=endpoint(src),rendition=m.group(1),bytes=None))
    return sorted(choices,key=lambda r:['large','orig','medium','small','mobile','preview'].index(r['rendition']))
