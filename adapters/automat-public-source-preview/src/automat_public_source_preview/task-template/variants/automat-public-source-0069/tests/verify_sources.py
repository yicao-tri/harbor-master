"""Reject image-source tampering before trusting any scientific evaluation."""
import hashlib
import json
from pathlib import Path
import sys


def verify(manifest,root):
    root=root.resolve()
    for item in manifest['files']:
        path=root/item['destination']
        if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():raise ValueError('Missing/unsafe image source')
        data=path.read_bytes()
        if len(data)!=item['bytes'] or hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError('Image source was modified')


if __name__=='__main__':verify(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2]))
