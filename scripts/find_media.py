#!/usr/bin/env python3
"""Find attributable stills and moving footage; materialize checked assets into a new film-local directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from find_media_sources import commons, nasa, nasa_variants, transfer

PROVIDERS={'commons':commons,'nasa':nasa}


def verify(file,kind):
    if kind=='image':
        from PIL import Image
        with Image.open(file) as im:
            im.verify()
        with Image.open(file) as im:
            im.load()
            ext={'JPEG':'jpg','PNG':'png','WEBP':'webp','TIFF':'tiff','GIF':'gif'}.get(im.format)
            if not ext:
                raise ValueError(f'Unsupported image format {im.format}')
            return ext,dict(width=im.width,height=im.height,format=im.format)
    result=subprocess.run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(file)],
                          capture_output=True,text=True,check=True,timeout=30)
    data=json.loads(result.stdout)
    video=next((v for v in data['streams'] if v['codec_type']=='video' and not v.get('disposition',{}).get('attached_pic')),None)
    duration=float(data.get('format',{}).get('duration') or 0)
    if not video or not video['width'] or not video['height'] or duration<=0:
        raise ValueError('A timed video track is required')
    containers=data['format']['format_name'].split(',')
    ext=next((x for x in ('mp4','webm','ogg','avi','mpeg') if x in containers),None)
    if not ext:
        raise ValueError(f'Unsupported video container {containers}')
    # Decode the whole visual stream so broken / truncated assets do not reach the edit.
    subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(file),'-map','0:v:0','-an',
                    '-threads','2','-f','null','-'],check=True,capture_output=True,timeout=300)
    return ext,dict(width=video['width'],height=video['height'],codec=video['codec_name'],
                    duration=duration,frame_rate=video['avg_frame_rate'])


def extract(row,directory,cap,min_edge,layout):
    if row['provider']=='nasa' and row['rights_evidence']['credit_precheck']!='review':
        row['variants']=nasa_variants(row)
    if row['rights_status']=='review':
        return False
    choices=[c for c in row['variants'] if not c.get('bytes') or c['bytes']<=cap]
    if row['provider']=='commons':
        # Prefer an appropriate source rendition (including vertical pictures) within budget.
        target=1080 if row['kind']=='video' else 1440
        def priority(c):
            height=c.get('height') or 0
            return (height<target,abs(height-target),not c.get('original'),c.get('bytes') or 0)
        choices.sort(key=priority)
    failures=[]
    seen=set()
    for variant in choices:
        url=variant['url']
        if url in seen:
            continue
        seen.add(url)
        try:
            with tempfile.TemporaryDirectory(dir=directory) as temp:
                part=Path(temp)/'download'
                transfer(url,cap,part)
                if not 0<part.stat().st_size<=cap:
                    raise ValueError('Asset outside requested size budget')
                ext,technical=verify(part,row['kind'])
                w,h=technical['width'],technical['height']
                if min(w,h)<min_edge:
                    raise ValueError(f'{w}×{h} falls below minimum short edge {min_edge}')
                if (layout=='landscape' and w<=h) or (layout=='portrait' and h<=w):
                    # Renditions of this source retain its composition.
                    row['download_errors']=[f'{w}×{h} does not match {layout}']
                    return False
                h=hashlib.sha256()
                with part.open('rb') as inp:
                    for block in iter(lambda:inp.read(1024*1024), b''):
                        h.update(block)
                dst=directory/(row['provider']+'-'+h.hexdigest()[:16]+'.'+ext)
                if not dst.exists():
                    part.rename(dst)
                row.update(local_path='media/'+dst.name,download_url=url,bytes=dst.stat().st_size,
                           sha256=h.hexdigest(),technical=technical)
                return True
        except (OSError,ValueError,subprocess.SubprocessError) as err:
            failures.append(str(err)[:350])
    row['download_errors']=failures or ['No suitable rendition fit the size budget']
    return False


def rank(rows,query):
    words=set(re.findall(r'[^\W_]+',query.casefold()))
    def score(r):
        title=r['title'].casefold()
        tokens=set(re.findall(r'[^\W_]+',title))
        # Respect the source search ranking for synonyms and Chinese full-text matches.
        relevance=len(tokens & words)/max(len(words),1)
        return (query.casefold() in title,relevance,-r['provider_rank'])
    return sorted(rows,key=score,reverse=True)


def credits(rows):
    parts=['# 素材署名','']
    for r in rows:
        if not r.get('local_path'):
            continue
        parts.extend([f"## {r['title']}",'',f"文件 `{r['local_path']}`",'',
                      f"来源 {r['provider']} · {r['rights_evidence'].get('attribution') or r['creator'] or '原页未列作者'} · {r['license']}",
                      '',r['page_url']])
        if r['license_url']:
            parts.extend(['',r['license_url']])
        parts.extend(['','剪辑时在最终署名中补记截取、裁切、调色等改动。',''])
        if 'by-sa' in r['license'].lower():
            parts.extend(['本项有相同方式共享条件，参照上列逐项许可证处理改编作品。',''])
        if r['rights_status']=='nasa_editorial':
            parts.extend(['本项按 NASA 的新闻、教育和事实说明用途指引使用。广告、代言或人物宣传另行判断。',''])
    return '\n'.join(parts)+'\n'


def run(args):
    dest=args.out.absolute()
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.mkdir()  # Reserve exclusively: repeated/concurrent calls never replace an existing result.
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.media-') as td:
        tmp=Path(td)
        media=tmp/'media'
        media.mkdir()
        errors={}
        rows=[]
        with ThreadPoolExecutor(max_workers=len(args.sources)) as pool:
            jobs={p:pool.submit(PROVIDERS[p],args.query,args.kind,args.limit) for p in args.sources}
            for p,future in jobs.items():
                try:
                    for i,item in enumerate(future.result(),1):
                        item['provider_rank']=i
                        rows.append(item)
                except (ValueError,KeyError,OSError,subprocess.SubprocessError) as err:
                    errors[p]=str(err)
        downloaded=0
        rows=rank(rows,args.query)
        # Retain the requested top candidates plus any subsequent rows tried to fill the request.
        retained=[]
        hashes=set()
        for row in rows:
            if len(retained)>=args.limit and downloaded>=args.download:
                break
            retained.append(row)
            if downloaded>=args.download:
                continue
            try:
                if extract(row,media,args.max_mib*1024**2,args.min_edge,args.layout):
                    if row['sha256'] not in hashes:
                        hashes.add(row['sha256'])
                        downloaded+=1
            except (KeyError,OSError,ValueError,subprocess.SubprocessError) as err:
                row['download_errors']=[str(err)[:350]]
        status=('no_results' if not rows else 'partial' if downloaded<args.download else 'ok')
        record=dict(version=1,searched_at=datetime.now(timezone.utc).isoformat(),
                    query=args.query,kind=args.kind,sources=args.sources,requested_downloads=args.download,
                    downloaded=downloaded,status=status,provider_errors=errors,candidates=retained,
                    selection={'max_mib':args.max_mib,'min_edge':args.min_edge,'layout':args.layout})
        (tmp/'credits.md').write_text(credits(retained),encoding='utf-8')
        (tmp/'manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        # Publish the manifest last. Consumers can use its presence as completion marker.
        for name in ('media','credits.md','manifest.json'):
            (tmp/name).rename(dest/name)
    print(f'{status}: {len(retained)} candidates, {downloaded} distinct {args.kind} assets → {dest/"manifest.json"}')
    for row in retained:
        if row.get('local_path'):
            print(f"  {row['local_path']}  {row['title']}")
    for provider,reason in errors.items():
        print(f'{provider}: {reason}',file=sys.stderr)
    return 0 if status=='ok' else 2


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--query',help='Terms for this particular shot, in the language of the source')
    mode.add_argument('--inspect',type=Path,help='Validate an existing publisher asset locally; reports technical properties only')
    ap.add_argument('--kind',required=True,choices=('image','video'))
    ap.add_argument('--out',type=Path,help='New directory inside your film, e.g. film/assets/research/launch')
    ap.add_argument('--sources',default='commons,nasa',help='One or more comma-separated sources: commons,nasa')
    ap.add_argument('--limit',type=int,default=6,help='Number of candidates to keep; include further attempted rows if needed')
    ap.add_argument('--download',type=int,default=1,help='Distinct verified assets needed; 0 for search only')
    ap.add_argument('--max-mib',type=int,default=120,help='Maximum bytes per source rendition in MiB')
    ap.add_argument('--min-edge',type=int,default=0,help='Minimum decoded short edge in pixels for a downloaded asset')
    ap.add_argument('--layout',choices=('any','landscape','portrait'),default='any',help='Required orientation of downloaded assets')
    args=ap.parse_args()
    args.sources=list(dict.fromkeys(n.strip() for n in args.sources.split(',')))
    if args.inspect:
        try:
            _,technical=verify(args.inspect,args.kind)
            print(json.dumps(technical,ensure_ascii=False,indent=2))
            return 0
        except (OSError,ValueError,subprocess.SubprocessError) as err:
            ap.exit(2,f'Inspection failed: {err}\n')
    if not args.out or not set(args.sources)<=PROVIDERS.keys() or not args.query.strip() or not 1<=args.limit<=30 or not 0<=args.download<=args.limit or args.max_mib<1 or args.min_edge<0:
        ap.error('Provide a query, supported sources, limit 1..30, download 0..limit and a positive max-mib')
    deps=['curl']+(['ffprobe','ffmpeg'] if args.kind=='video' and args.download else [])
    for dep in deps:
        if not shutil.which(dep):
            ap.error('Missing executable: '+dep)
    if args.kind=='image' and args.download:
        try: import PIL
        except ImportError: ap.error('Image validation requires Pillow in this Python environment')
    try:
        return run(args)
    except FileExistsError as err:
        ap.error('Choose a new --out directory: '+str(err.filename))


if __name__=='__main__':
    sys.exit(main())
