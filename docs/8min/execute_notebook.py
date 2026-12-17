"""Execute two demonstrative cells in a real Jupyter kernel and capture nbconvert's Lab view."""
from pathlib import Path
import os,sys,json
root=Path(__file__).resolve().parents[2]
os.chdir(root)
tmp=root/'tmp/8min'
tmp.mkdir(exist_ok=True,parents=True)
out=root/'output/8min'
(out/'assets').mkdir(exist_ok=True,parents=True)
pkg=tmp/'jupyter'
if pkg.exists():
    sys.path.insert(0,str(pkg))
    os.environ['PYTHONPATH']=str(pkg)
    os.environ['JUPYTER_PATH']=str(pkg/'share/jupyter')
for var in ['JUPYTER_CONFIG_DIR','JUPYTER_RUNTIME_DIR','JUPYTER_DATA_DIR','IPYTHONDIR','MPLCONFIGDIR','TEMP','TMP']:
    os.environ[var]=str(tmp/var)
    (tmp/var).mkdir(exist_ok=True)
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONUTF8='1',PYTHONNOUSERSITE='1')
import nbformat as nb
from nbclient import NotebookClient
from nbconvert import HTMLExporter
from playwright.sync_api import sync_playwright

cells=[
nb.v4.new_markdown_cell('# UrbanShift　芝加哥事故的均值漂移实验\n第32组。由工程内任意层级的目录执行，使用冻结的 2025 年训练样本。'),
nb.v4.new_code_cell('''from pathlib import Path
import sys, json
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score
root = next(d for d in [Path.cwd(), *Path.cwd().parents]
            if (d / 'data/processed/training_samples.csv').exists())
sys.path.insert(0, str(root))
from algorithms import fit
df = pd.read_csv(root / 'data/processed/training_samples.csv')
X = df[['x_m', 'y_m']].to_numpy()
path = root / 'output/models/trajectories.json'
track = np.array(json.loads(path.read_bytes())['real'][0])
print(f'样本矩阵形状 {X.shape}，投影坐标单位为米')'''),
nb.v4.new_markdown_cell('## 1　复算最长真实轨迹的第一步'),
nb.v4.new_code_cell('''h = 500
y = track[0]
d = X - y
near = X[np.einsum("ij,ij->i", d, d) <= h * h]
next_y = near.mean(axis=0)
shift = np.linalg.norm(next_y - y)

print(f"邻域样本  {len(near)} 起")
print(f"首步位移  {shift:.1f} 米")'''),
nb.v4.new_code_cell('''np.testing.assert_allclose(next_y, track[1], atol=1e-7, rtol=0)'''),
nb.v4.new_markdown_cell('## 2　以相同网格种子运行自编优化版和 scikit-learn 标准版'),
nb.v4.new_code_cell('''v2 = fit(X, h, version="V2", workers=4)
v3 = fit(X, h, version="V3", workers=1)
ari = adjusted_rand_score(v2.labels, v3.labels)
diff = np.count_nonzero(v2.labels != v3.labels)

print(f"样本总数  {len(X):,} 起")
print("两版簇数 ", len(v2.centers), len(v3.centers))
print(f"标签分歧  {diff} 条    ARI = {ari:.3f}")'''),
nb.v4.new_code_cell('''saved = np.load(root / 'output/models/meanshift.npz')
np.testing.assert_array_equal(v2.labels, saved['labels'])
np.testing.assert_allclose(v2.centers, saved['centers'], rtol=0, atol=1e-7)
assert ari == 1.0
print("与交付模型一致。")''')]
book=nb.v4.new_notebook(cells=cells)
client=NotebookClient(book,timeout=100,kernel_name='python3',resources={'metadata':{'path':str(root)}})
client.execute()
for c in book.cells:
    for response in c.get('outputs',[]):print(response.get('text',''))
nb.write(book,out/'UrbanShift_实测演示.ipynb')
exporter=HTMLExporter(template_name='lab')
exporter.mathjax_url=''
exporter.require_js_url=''
html,_=exporter.from_notebook_node(book)
report=tmp/'notebook.html'
report.write_text(html,encoding='utf8')
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',headless=True)
    page=b.new_page(viewport={'width':840,'height':1200},device_scale_factor=2.5)
    page.route("https://**/*",lambda route:route.abort())
    page.goto(report.as_uri())
    page.add_style_tag(content=':root,body {--jp-code-font-size:21px!important;--jp-code-line-height:1.45!important} .jp-OutputArea-output pre,.jp-InputArea-editor pre {font-size:21px!important;line-height:1.45!important} .jp-InputPrompt{font-size:15px!important;min-width:82px!important;color:#516578!important}.jp-Cell{padding:12px 6px!important} .jp-OutputArea{margin-top:8px!important}')
    for idx,name in [(1,'step'),(3,'compare')]:
        el=page.locator('.jp-CodeCell').nth(idx)
        print(el.inner_text())
        el.screenshot(path=out/'assets'/f'jupyter_{name}.png')
    b.close()


