"""Assemble the optional Windows portable Python from the pinned, installed venv."""
from pathlib import Path
import shutil,sys
from importlib.metadata import distributions
ROOT=Path(__file__).resolve().parents[1]
SKIP={'pymupdf','pymupdf4llm','pymupdf-layout','onnxruntime','networkx','flatbuffers','protobuf','playwright','greenlet','pyyaml','tabulate'}
def ignore(base,names):
    return [n for n in names if n in {'__pycache__','site-packages'} or n.endswith(('.pyc','.whl'))]
def main():
    if sys.platform!='win32' or sys.base_prefix==sys.prefix: raise RuntimeError('Use Windows virtual environment Python')
    dest=ROOT/'runtime'
    src=Path(sys.base_prefix)
    dest.mkdir(exist_ok=True)
    for item in src.iterdir():
        if item.name in ('DLLs','Lib','tcl'):
            shutil.copytree(item,dest/item.name,dirs_exist_ok=True,ignore=ignore)
        elif item.is_file() and item.suffix in ('.dll','.txt','.exe'):
            shutil.copy2(item,dest/item.name)
    site=Path(sys.prefix)/'Lib/site-packages'
    out=dest/'Lib/site-packages'
    out.mkdir(parents=True,exist_ok=True)
    packages=[]
    for dist in distributions(path=[str(site)]):
        name=dist.metadata['Name']
        if name.lower().replace('_','-') in SKIP: continue
        packages.append(f'{name}=={dist.version}')
        for file in dist.files or ():
            if '..' in file.parts or '__pycache__' in file.parts or file.suffix in {'.pyc','.whl'}: continue
            if (site/file).is_file():
                (out/file).parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(site/file,out/file)
    (ROOT/'requirements.txt').write_text('\n'.join(sorted(packages))+'\n',encoding='utf-8')
    print('Packed',len(packages),'distributions')
if __name__=='__main__': main()

