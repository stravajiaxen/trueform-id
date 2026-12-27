"""Shared deterministic packaging for standard MakeHuman displacement targets."""
import json
import zipfile

def build(source, folder, name_suffix, weights):
    points = [tuple(map(float, row.split()[1:4])) for row in source.read_text().splitlines() if row.startswith('v ')]
    if len(points)!=19158 or points[7459] != (.5527,6.5791,.7813):
        raise ValueError('Expected standard MPFB base.obj')
    files = {}
    for i,p in enumerate(points[:13380]):
        for name,vec in weights(*p).items():
            if max(map(abs,vec)) < .0001:
                continue
            files.setdefault(name,[]).append(str(i)+' '+' '.join(f'{t:.6f}' for t in vec))
    with zipfile.ZipFile(folder/f'MakeOrc-{name_suffix}.zip','w') as pack:
        metadata = {k: dict(type='target', category='MakeOrc', description=k.replace('_',' ')) for k in sorted(files)}
        pack.writestr(zipfile.ZipInfo(f'packs/makeorc_{name_suffix.lower()}.json'),json.dumps(metadata,indent=2))
        for name,rows in sorted(files.items()):
            info=zipfile.ZipInfo('targets/MakeOrc/'+name+'.target')
            pack.writestr(info, ('\n'.join(rows)+'\n').encode(), compress_type=zipfile.ZIP_DEFLATED)
            print(name,len(rows))
