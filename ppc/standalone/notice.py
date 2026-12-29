"""Capture declared target licenses and group shared notice texts."""
from pathlib import Path
import re,collections
here=Path(__file__).resolve().parent
listed={}
texts=collections.defaultdict(set)
for line in (here/'tree').read_text().splitlines():
    m=re.match(r'^(\S+) v(\S+).*?\|(.*?)(?: \(\*\))?$',line)
    if not m:raise ValueError(line)
    name,version,license=m.groups()
    key=name+' '+version
    if key in listed:continue
    listed[key]=license
    for d in ((here.parent/kind/('libc' if name=='libc' else name+'-'+version)) for kind in ['crates','port/vendor2']):
        if not d.is_dir():continue
        for f in d.iterdir():
            if not f.name.upper().startswith(('LICENSE','COPYING','NOTICE','UNLICENSE')) or not f.is_file() or f.is_symlink():continue
            text=f.read_text(errors='replace').strip()
            if text and '\x00' not in text:texts[text].add(key)
        break
s='Codex PPC 0.180.0-ppc.7\nUnofficial, modified PowerPC port.\n\nCargo target dependency inventory (declared licenses) and available top-level notices.\n\n'
for key in sorted(listed):
    s+=key+'   '+listed[key]+'\n'
for text,packages in sorted(texts.items(), key=lambda p:(sorted(p[1]),p[0])):
    s+='\n\n'+'-'*64+'\n'+', '.join(sorted(packages))+'\n\n'+text+'\n'
if str(Path.home()) + '/' in s:raise ValueError('host path')
(here/'licenses'/'Third-party.txt').write_text(s)
print(len(listed),'packages',len(texts),'texts')
