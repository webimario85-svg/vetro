from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys
root=Path(__file__).resolve().parent
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'dist'/'vetro-music.wgt'
out.parent.mkdir(parents=True,exist_ok=True)
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for name in ['config.xml','index.html','music.js','icon.png']:
        z.write(root/name,name)
with ZipFile(out) as z:
    assert z.testzip() is None
print(out)
