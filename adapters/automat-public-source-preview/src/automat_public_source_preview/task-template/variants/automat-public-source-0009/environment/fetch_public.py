"""Build-time public HTTP fetcher: no account login, gated hub or auth headers."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

ALLOWED={'raw.githubusercontent.com','media.githubusercontent.com','arxiv.org'}


def fetch(manifest,root):
    root=root.resolve();root.mkdir(parents=True,exist_ok=True)
    opener=urllib.request.build_opener()
    for item in manifest['files']:
        url=item['url']
        if urllib.parse.urlsplit(url).scheme!='https' or urllib.parse.urlsplit(url).hostname not in ALLOWED:raise ValueError('Unapproved public source host')
        destination=(root/item['destination']).resolve()
        if not destination.is_relative_to(root):raise ValueError('Unsafe destination')
        request=urllib.request.Request(url,headers={'User-Agent':'materials-public-source-preview'})
        with opener.open(request,timeout=180) as response:
            if response.status!=200:raise ValueError('Public download failed')
            data=response.read(item['bytes']+1)
        if len(data)!=item['bytes'] or hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError('Public source bytes differ from manifest')
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(data)


if __name__=='__main__':fetch(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2]))
