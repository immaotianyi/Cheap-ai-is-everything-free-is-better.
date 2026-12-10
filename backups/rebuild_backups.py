#!/usr/bin/env python3
"""Rebuild installable Infra 3.0 from the verified source backup and pinned upstream.
This repairs the 30 misdecoded UTF-8 paths in the initial runtime ZIP. It is a
content-verified recovery build, not the original byte-for-byte installer.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

UPSTREAM_COMMIT = 'f2f03da8f81bea8eec6ab680809fcf106cb20041'
VENDOR_MANIFEST = '8cd5f62a8b5262a70e3d674df41a55a3e1222633e25d74bc45e865f43c412ef0'
SOURCE_BACKUP = '029e82c239be2049b733c9b41215db4e4db2e1038be3a70c6e30bb6b13d63955'
ORIGINAL_INSTALLER = '56b5668247b20a4cae43f38ce4d740162c6c242d88d713e0795b0bb43015d98d'
ORIGINAL_VENDOR = '365710a46c0515d1befeb95ff81d69fa2e9f05dc62d00ec4843b2d887119f6a2'
PREFIX = 'dichen-presentation-infra/'
VENDOR_NAME = 'ppt-master-v6.11.0.zip'


def digest(b): return hashlib.sha256(b).hexdigest()


def safe(name):
    p = PurePosixPath(name)
    if not name or p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name or '\x00' in name:
        raise ValueError('unsafe archive path: ' + name)
    return name


def fix_name(name):
    try: return name.encode('cp437').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError): return name


def read_vendor(source):
    data = {}
    if source.is_dir():
        for p in source.rglob('*'):
            if p.is_symlink(): raise ValueError('upstream symlink: ' + str(p))
            if not p.is_file(): continue
            name = safe(p.relative_to(source).as_posix())
            if name.startswith('scripts/tests/'): continue
            data[name] = p.read_bytes()
    else:
        with zipfile.ZipFile(source) as z:
            for i in z.infolist():
                if i.is_dir(): continue
                if stat.S_ISLNK(i.external_attr >> 16): raise ValueError('upstream symlink')
                name = safe(fix_name(i.filename))
                if name.startswith('scripts/tests/'): continue
                if name in data: raise ValueError('duplicate normalized path: ' + name)
                data[name] = z.read(i)
    manifest = b''.join(k.encode('utf-8') + b'\0' + hashlib.sha256(v).digest()
                        for k, v in sorted(data.items(), key=lambda x: x[0].encode('utf-8')))
    if len(data) != 12962 or digest(manifest) != VENDOR_MANIFEST:
        raise ValueError('upstream contents differ from the original normalized 12962-file manifest')
    return data


def write_zip(path, data):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, contents in sorted(data.items(), key=lambda x: x[0].encode('utf-8')):
            i = zipfile.ZipInfo(safe(name), (2026, 12, 10, 0, 0, 0))
            i.create_system = 3
            i.external_attr = 0o100644 << 16
            i.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(i, contents, compresslevel=9)
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None: raise ValueError('ZIP CRC check failed')


def build(source_zip, upstream, out):
    if digest(source_zip.read_bytes()) != SOURCE_BACKUP: raise ValueError('wrapper source ZIP checksum mismatch')
    with zipfile.ZipFile(source_zip) as z:
        wrapper = {safe(i.filename): z.read(i) for i in z.infolist() if not i.is_dir()}
    if len(wrapper) != 16 or not all(p.startswith(PREFIX) for p in wrapper):
        raise ValueError('unexpected wrapper source inventory')
    vendor = read_vendor(upstream)
    out.mkdir(parents=True, exist_ok=True)
    vendor_zip = out / VENDOR_NAME
    write_zip(vendor_zip, vendor)
    # Run the original attribution gate only after the full content digest passes.
    with tempfile.TemporaryDirectory(prefix='pptmaster-verified-') as td:
        root = Path(td)
        with zipfile.ZipFile(vendor_zip) as z: z.extractall(root)
        subprocess.run([sys.executable, '-B', str(root/'scripts/attribution_guard.py')], check=True)
    meta_path = PREFIX+'assets/upstreams.json'
    meta = json.loads(wrapper[meta_path])
    meta['ppt_master'].update({'sha256': digest(vendor_zip.read_bytes()),
        'original_runtime_sha256': ORIGINAL_VENDOR,
        'upstream_commit': UPSTREAM_COMMIT,
        'normalized_content_sha256': VENDOR_MANIFEST,
        'origin': 'Content-verified recovery of v6.11.0; normalized UTF-8 paths; repackaged ZIP'})
    wrapper[meta_path] = (json.dumps(meta, indent=2, ensure_ascii=False)+'\n').encode('utf-8')
    wrapper[PREFIX+'assets/'+VENDOR_NAME] = vendor_zip.read_bytes()
    write_zip(out/'skill.zip', wrapper)
    shutil.copyfile(source_zip, out/'infra-wrapper-source.zip')
    artifacts = {p.name: {'sha256': digest(p.read_bytes()), 'bytes': p.stat().st_size}
                 for p in [out/'skill.zip', out/'infra-wrapper-source.zip', vendor_zip]}
    report = {'status': 'PASS', 'kind': 'content-verified recovery build; not original binary',
              'upstream_commit': UPSTREAM_COMMIT, 'vendor_files': len(vendor),
              'normalized_vendor_content_sha256': VENDOR_MANIFEST,
              'source_files': 16, 'attribution_guard': 'PASS',
              'original_installer_sha256': ORIGINAL_INSTALLER,
              'original_vendor_sha256': ORIGINAL_VENDOR, 'artifacts': artifacts}
    (out/'recovery-report.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')
    (out/'SHA256SUMS.txt').write_text(''.join(f'{v["sha256"]}  {k}\n' for k,v in sorted(artifacts.items())), encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-zip', type=Path, required=True)
    p.add_argument('--upstream', type=Path, required=True, help='Pinned skills/ppt-master directory or original runtime ZIP')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    build(a.source_zip.resolve(), a.upstream.resolve(), a.out.resolve())
