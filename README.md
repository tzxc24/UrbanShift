# UrbanShift 城市交通事故热点分析平台

第32组机器学习课程设计  
《基于 Mean Shift 聚类算法的城市交通事故热点识别与可视化分析系统》

## 下载与运行

[Windows 完整离线版](https://github.com/tzxc24/UrbanShift/releases/latest) 含本地 Python 环境。完整解压后双击 start.bat，保持控制台打开，使用 Ctrl+C 结束。无需重跑实验。

源码仓库不含便携运行环境。使用 Python 3.13 建立虚拟环境后，在工程根目录执行以下命令。

```powershell
python -m pip install -r requirements.txt
python scripts/launch.py
```

## 最终答辩材料

[12 页 PPT](output/8min/第32组_UrbanShift_8分钟汇报.pptx)　[逐页讲稿](output/8min/第32组_UrbanShift_8分钟讲稿.docx)　[打印版](output/8min/第32组_UrbanShift_8分钟讲稿_打印版.pdf)　[实验报告](output/第32组_实验报告.docx)

第 5、11 页内嵌真实系统操作动图。第 10 页介绍 KD 树邻域查询、四线程优化和分组一致性。第 2、3、9、10 页采用整页重绘图。演示材料源文件在 docs/final，制稿需要原制作环境的 Artifact Tool 及辅助模块。docs/8min、历史验收日志和旧版制稿脚本供追溯，可能涉及早期课件页码。运行系统无需制稿环境。

![城市总览](output/playwright/overview.png)

均值漂移对米制坐标聚类。更换城市需要适配数据字段、投影与区域边界，替换底图并重新选择带宽。本次实验仅在芝加哥数据上验证。通用流程图和封面局部密度图由 visualization/intro_figures.py 生成。

## 今天只能去一处，先排查哪里？

在“城市总览”选中热点后点“排查地图”，新标签页会显示该区域的全部事故。也可脱离平台，双击 [排查演示](output/排查演示.html)，选择“看整个区域”，再点“按已报伤亡选”。点“全部区域”可以按两种排名排序，也可以用平台序号或常见路名检索。参阅 [答辩演示说明](output/答辩演示说明.md)。

同一处路口附近的事故可能登记在不同路名下。一条长街也可能穿过多个街区。先按坐标找出事故集中的区域，再按排查目标排序，就可以把一张路名统计表变成一组可在地图上核对的地点。

1. 打开 [排查候选清单](output/排查候选清单.csv)。500 米带宽下的 607 个候选区域中，589 个涉及多个非空路名。点击网页“城市总览”右侧的第 1 项，查看地图、常见路名和小时分布。该区域有 1,889 起事故，分属 35 个路名。记录最多的 ONTARIO ST 占 188 起，约为这个区域的 10.0%。
2. 如果排查重点是事故频发地点，按“事故数排名”升序看第 1 名，即平台 1 号区域。如果重点是已报伤亡人数，按“已报伤亡人数排名”升序看第 1 名，即平台 3 号区域。点击网页热点排名第 3 项即可对照。该区域记录了 1,674 起事故，已报伤亡 337 人。与 1 号区域相比，少 215 起事故，多 40 名已报伤亡人员。两地各有 1 起事故缺报伤亡人数。
3. 用“簇编号”在 [分组表](output/tables/clusters.csv) 中筛选，再用 crash_record_id 到 [事故明细](data/processed/training_samples.csv) 查找位置与时间。结合当前路网和实地观察，核对具体路段及事故多发时段。历史底图只辅助定位。

清单中“平台序号”对应网页按事故数排列的顺序。两项统计排名允许并列，同值取最靠前的名次。“簇编号”从 0 开始。路名按去除首尾空格后的非空字段去重，同名记录可能位于不同路段。“导出热点”保留基本统计。在“性能与结果”页下载“排查候选清单（两种排名）”可同时查看两项排名和路名计数。

500 米是聚类搜索带宽。区域边界由最终归属确定，中心可能位于道路之外。已报伤亡包含死亡，缺报值不计入合计。缺乏车流量和行驶里程，无法从这些排名推算每车次事故风险、判断事故成因或预测未来事故。

### 如何更新清单

运行 run_experiments.bat 时会同步生成清单与单文件演示页。只需用现有模型结果更新这两项时，请在工程根目录的 PowerShell 执行以下两行。脚本按事故编号核对训练样本与聚类标签，检查各区域的事故数、已报伤亡和缺报数后，默认更新 `output/排查候选清单.csv` 和 `output/排查演示.html`。如需保留本次快照，请在解压副本中运行。

```powershell
.\runtime\python.exe -B .\scripts\inspection_list.py
.\runtime\python.exe -B .\scripts\evidence.py
```

## 课堂演示

1. 在本机可直接双击 [start.bat](start.bat)。使用交付压缩包时，请先将整个 UrbanShift 文件夹解压到可写的 Windows 64 位目录，如 `D:\UrbanShift`。建议至少留出 1 GB 空间，避免过深路径。
2. 启动器会自动打开默认浏览器。若浏览器没有自动弹出，访问控制台显示的地址，默认是 [本机首页](http://127.0.0.1:8632/)。端口被占用时，启动器会依次尝试后续端口。浏览器建议使用 Chrome 或 Edge。不要直接打开 frontend/index.html。
3. 演示期间保持控制台打开。结束时在该窗口按 Ctrl+C。服务仅绑定 127.0.0.1，数据、底图、前端和预计算结果都在本地，无需 API 密钥、外网、GPU 或 npm。
4. 双击 [run_experiments.bat](run_experiments.bat) 可从本地快照重跑全部科研实验。仅做现场演示时无需重跑。请先停止网页服务，避免加载旧缓存。重跑会更新训练表、模型、指标、日志与图片，请另存原交付副本以便比较。课件、报告和验收证据保留原始实验时的数字。

Windows 便携包已带 CPython 3.13.13 和所需运行库，优先使用 runtime/python.exe。脚本也支持项目内 .venv 或 PATH 中已安装依赖的 Python。默认值基于本机实测，其他设备运行时间会不同。

![实际总览界面](output/playwright/overview.png)

## 两分钟现场操作

| 页签 | 操作与观察 |
|---|---|
| 城市总览 | 在热点排名点选第 1 和第 3 项，对照事故数、报告伤亡人数与簇内常见道路。滚轮缩放、拖动平移、点击热点，切换散点、热力、聚类、中心或三维柱体。选中热点后点击“排查地图”，在新标签页查看该区域。可下载 PNG 和热点 CSV。 |
| 迭代实验室 | 选择芝加哥真实事故，逐步观察圆内高亮点、均值、箭头和位移。改变带宽、点击自选起点、播放或重置。人工三簇仅用于验证。 |
| 参数实验 | 先选 2,500 条，切换 500 和 750 米观察簇数。释放带宽滑块后自动重算。其余参数按“重新计算”生效。支持导出当前标签和中心。 |
| 算法对比 | 先看保存的全量三算法地图，再设 K、邻域半径和最小点数，提交相同抽样进行三算法重算。灰色为 DBSCAN 噪声。 |
| 时空演化 | 切换逐月或逐小时播放，联合筛选月份、小时、周末及天气。查看当前切片下的空间分布、伤亡和小时统计。 |
| 性能与结果 | 选择样本规模及版本，查看拟合时间、线程、CPU 和内存。结果可下载，交互实验历史保存在当前浏览器本地，最多 90 行。 |

网页中，常规网格 Mean Shift 支持全部 107,967 条记录。逐点种子交互上限为 10,000 条，多算法同算上限为 20,000 条。全量对比已预先算好。时空页使用全年标签统计筛选后的记录，并重新绘制分布与热力。独立分组重新拟合的 30 组结果在 [temporal.csv](output/tables/temporal.csv) 与 [temporal_centers.csv](output/tables/temporal_centers.csv)。

热力图在 100 米栅格上进行高斯平滑。网页平滑标准差 300 米，科研图 05 与 07 为 250 米。网页三维柱高是 500 米方格计数，科研图 07 为连续平滑密度曲面。两者与 Mean Shift 的 500 米平坦搜索窗口含义不同。

## 交付文件

| 文件或目录 | 内容 |
|---|---|
| [实验报告](output/第32组_实验报告.docx) | 含数学推导、可编辑公式、代码、真实样本、地图、统计及参考文献 |
| [课程汇报](output/第32组_UrbanShift_课程汇报.pptx) | 22 页，含可编辑文字、表格、内嵌数据图表和逐页演讲者备注 |
| [课堂讲稿](output/第32组_课堂汇报讲稿.docx) | 逐页对应讲解和现场演示顺序 |
| [最终验收报告](output/最终验收报告.md) | 作业三项要求、实测记录、未验证项目和局限 |
| [原始数据](data/raw/chicago_crashes_2025.csv) | 官方 JSON 分页转存的完整 CSV，共 49 列，109,120 条 |
| [训练样本](data/processed/training_samples.csv) | 107,967 个米制坐标样本，含原始 ID、属性、时间特征 |
| [采集来源](data/metadata/data_source.json) 与 [清洗报告](data/metadata/preprocessing_report.json) | 计数、筛选条件、分页和校验值。相同目录含字段字典与处理日志 |
| [离线底图](data/map) | 芝加哥市界、社区、道路、水系和地名，含加工过程与署名 |
| [模型](output/models) | parameters.json、meanshift.npz、sklearn_full.npz、trajectories.json |
| [标签](output/tables/clusters.csv) 与 [热点](output/tables/hotspots.csv) | 事故编号、三种标签、中心坐标、排名、已报伤亡和缺报数量 |
| [排查候选清单](output/排查候选清单.csv) | 区域、坐标、常见路名、事故与已报伤亡排名及缺报记录数 |
| [实验指标](output/metrics) | 三算法对照、八档带宽、验证、六档性能、分次计时、解释性统计和日志 |
| [科研图](output/figures) | 18 组 3360 × 1920 PNG、SVG 与 PDF，以及封面路网图 |
| [浏览器测试](output/playwright) 与 [验收证据](output/audit) | 页面截图、测试日志、重跑核查和 Office 文件检查 |

## 数据与计数规则

[Chicago Data Portal 的 Traffic Crashes - Crashes](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if/about_data) 是唯一事故来源。采集时段按源表的芝加哥当地时间，左闭右开取 2025-01-01 至 2026-01-01。快照于 2026-12-15 15:59:55 UTC 核验完成。按事故时间与编号排序，一共 11 页。校验总行数、唯一编号、年份、月份、时序、版本及 SHA-256。原表持续修订，新下载的结果可能变化。

- 仅按 crash_record_id 去重。剔除坐标缺失 1,142 条和 (0,0) 11 条，保留 36,818 条重复位置上的其他事故。原始 CSV 不做清洗改写。
- 从 WGS84 转为 [NAD83 / UTM 16N](https://epsg.io/26916)，以 x_m、y_m 两列拟合。时间和天气用于统计和分组。injuries_total 含死亡，214 条训练记录该字段缺失。报告合计只加已知值。
- 标签从 0 开始，DBSCAN 的 −1 表示噪声。排名按最近中心分配后的事故数。street_name 为簇内出现次数最多的路名。中心不一定在道路上，搜索半径也不限定最终簇边界。
- 本次主模型为 500 米、0.5 米收敛阈值、最多 300 步、4 个查询线程，随机种子 32。训练和评分没有真实类别标签。ARI 比较分区一致性。CH、DB 在全部非噪声点上计算，轮廓系数以最多 2,000 个非噪声查询点对全部非噪声样本计算。不适用的指标留空。
- 公开表仅涵盖芝加哥市警察局系统记录的事故，缺少流量与行驶里程。事故频数和伤亡合计不能说明每车次风险或因果关系。

## 工程结构与复现

- algorithms/meanshift.py 包含 NumPy 基础版、SciPy cKDTree 优化版及 scikit-learn 对照版。algorithms/evaluation.py 实现评价和基线。
- scripts/ 包含下载、预处理、建模、全量一致性对照、统计、核查与本机启动。visualization/ 是科研制图与图件核查代码。
- backend/app.py 为 FastAPI 计算服务。frontend/ 为本地 HTML、CSS、JavaScript 和 Canvas，无远程字体、在线地图瓦片或 CDN 依赖。
- tests/ 是数据、算法、接口和浏览器回归测试。docs/ 提供报告和课件制作源文件，talk.json 为逐页讲稿。文稿为本次快照撰写，数据更新后须同步审阅结论。
- tmp/ 仅用于可再生的过程文件与断点缓存，首次运行自动创建。便携包不含开发虚拟环境和临时工作目录。

在工程根目录打开 PowerShell。如需检查交付内容，可运行以下命令。

```powershell
.\start.bat --check
.\runtime\python.exe -m pytest -q tests -p no:cacheprovider
.\runtime\python.exe scripts\verify.py
.\runtime\python.exe scripts\office_check.py
.\runtime\python.exe visualization\check.py
```

[复现脚本](run_experiments.bat) 默认检验本地原始表和底图。完整快照存在时无需联网，缺失时自动请求官方接口。主程序使用 Requests，先访问 [JSON API](https://data.cityofchicago.org/resource/85ca-t3if.json)，失败时改用 [CSV API](https://data.cityofchicago.org/resource/85ca-t3if.csv)。参考 [Socrata 官方说明](https://dev.socrata.com/consumers/getting-started.html)。可用环境变量 SOCRATA_TOKEN 指定自己的应用令牌，项目不含密钥。

下面命令仅用于有意检查官方更新的独立副本。请求会重新探测官方表，按当前源版本复用已校验的分页。断线后重新运行同一命令可续传。再执行复现脚本以同步所有实验输出。

```powershell
.\runtime\python.exe scripts\download_data.py --refresh
.\runtime\python.exe scripts\download_map.py --refresh
.\run_experiments.bat
```

开发机若另建环境，可用 Python 3.13 按 requirements.txt 安装。浏览器回归脚本使用单独的 Playwright 1.66.0 测试环境和本机 Chrome 或 Edge，课堂演示不依赖它。运行服务后，执行 `python tests/test_web_browser.py http://127.0.0.1:8632/`。加 `--record` 将覆盖测试截图和检查记录。

课堂材料可直接在 Word、PowerPoint 编辑。报告生成器需 python-docx，运行 `runtime\python.exe docs\report.py`，加 `talk` 生成讲稿。PPT 的原始构建脚本需制作机的 Node、@oai/artifact-tool、演示文稿辅助模块和带 openpyxl 的 Python。它不属于一键实验链路，便携包已附可编辑成品和原始制图代码。

## 底图、归属与使用范围

道路来自 City of Chicago 的 [Street Center Lines](https://data.cityofchicago.org/d/6imu-meau) 及其 [底层表](https://data.cityofchicago.org/d/pr57-gg9e)，社区来自 [Community Areas](https://data.cityofchicago.org/d/igwz-8jzy)。路网时间为 2016 年 8 月，作空间参照，不能用于导航或确认道路现状。底图经投影、简化和合并。详见 [来源清单](data/map/sources.json)、[原文声明](data/map/disclaimer.txt) 与 [芝加哥市数据使用说明](https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html)。市政府不保证处理后数据的准确性、时效或完整性。Python 和第三方依赖的授权文件保存在 runtime 下及各包的 dist-info 目录内。
