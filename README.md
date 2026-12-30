# 深圳路网交通状态预测与可视化系统

**Traffic Prediction System** · Vue 3 · TypeScript · ECharts · FastAPI · SQLite

用深圳路网的五分钟交通记录，观察不同区域的拥堵程度，比较各类道路的车流量与车速，再选一条路段，查看预测车速在高峰期与实际观测值相差多少。

[快速启动](#快速启动) · [数据来源](#数据来源) · [系统截图](#系统截图) · [论文方法](#论文方法) · [地图配置](#可选地图) · [开发与测试](#开发与测试)

![论文版综合态势大屏，深圳各区拥堵指数、高压路段排行、预警和分时车流量](docs/images/shenzhen-dashboard.png)

*论文第四章的综合态势大屏。2018 年 4 月 19 日，4,239 条路段有观测记录，路网平均速度为 32.05 km/h。地图底图来自高德地图。*

**想先运行看看？** [本地演示](#快速启动)会生成 80 条虚拟路段、两天共 46,080 条记录，无需下载原始数据或申请地图 Key。未配置地图时，首页按区域和小时展示车速热力图。

## 数据来源

**深圳市政府数据开放平台** · [https://opendata.sz.gov.cn/](https://opendata.sz.gov.cn/)

论文使用深圳市交通运输局提供的路段运行数据，来自深圳开放数据应用创新大赛的静态样例。路段属性表收录 **4,248 条路段**，每天按 **5 分钟**划分为 288 个时段。大屏只统计所选日期有记录的路段，因此当天的监测数可能小于属性表总数。

| 数据 | 内容 | 用途 |
| --- | --- | --- |
| `road_attr.csv` | 路段编号、道路名称、方向、区域、起终点和拥堵阈值 | 区域统计、路段检索、上下游匹配 |
| `road_speed.csv` | 日期、时段、车流量、总行驶距离和总耗时 | 计算车速，按日期、区域和道路类型汇总 |
| `Final_Prediction_Dashboard.csv` | 观测速度与模型离线导出的预测速度 | 对比同一路段的两条车速曲线 |

上方链接是政府数据平台入口。仓库不分发原始交通数据、论文实验结果文件或本地数据库。接入自己的数据时，请参阅[字段说明与导入步骤](docs/data.md)。

## 系统截图

以下截图取自论文第四章，展示接入历史数据和高德地图后的界面。公开版的部分标签和统计口径已有调整。

### 深南大道的车速预测

选择南山区深南大道西向东路段 `39210`，沿时间轴对比蓝色实线的观测速度和青色虚线的预测速度。红色点线表示该路段的拥堵阈值 **20 km/h**。图中顶部的置信度和预警计数属于演示统计，模型误差需单独评估。

![论文图 4-13，深南大道西向东路段的观测车速、预测车速与拥堵阈值](docs/images/shennan-speed.png)

### 不同道路类型的流量与车速

左侧堆叠柱状图显示各类道路对总流量的贡献，右侧折线图显示同时段的平均车速。对照下方总量趋势，可以判断流量上升时哪些道路的车速下降最明显。

![论文图 4-7 至 4-9，高速公路、主干道、次干道和支路的流量、车速与总量趋势](docs/images/traffic-flow.png)

### 区域 OD 与路段溯源

飞线图和矩阵展示区域之间的估算流量。当前算法按两个区域的总流量估算联系强度，矩阵对称，无法据此判断真实出行方向。路段溯源则按起终点名称匹配相邻道路，列出上下游路段的流量和平均车速。

![论文图 4-14 至 4-15，高德地图上的深圳区域联系、区域流量统计和 OD 矩阵](docs/images/district-od.png)

## 论文方法

本项目是毕业论文《基于虚拟对抗训练和注意力机制融合的交通状态预测方法的设计和实现》的配套可视化系统。论文研究如何在车速记录含有噪声、不同路段波动幅度差异较大的情况下，提高短时预测的稳定性。

1. 用总行驶距离和总耗时计算车速，公式为 `3.6 × GOLEN / GOTIME`（km/h）。清洗数据后，进行 STL 分解、稳健缩放和滑动窗口采样。
2. **LSTM** 提取时间序列特征，时间注意力机制为不同历史时刻分配权重。
3. **动态虚拟对抗训练（DVAT）**根据路段速度的波动调整扰动幅度，约束模型在输入轻微变化时的预测偏差。

<details>
<summary>查看论文中的模型框架和 20 次重复实验</summary>

![论文图 2-3，数据预处理、LSTM 与注意力机制、动态训练策略和验证流程](docs/images/prediction-model.jpeg)

论文图 3-5 比较了路段 `417307` 在 20 次实验中的均方根误差（RMSE）。图中橙线的波动范围小于蓝线，说明在这组实验里，加入虚拟对抗训练后，多次训练得到的误差更稳定。

![路段 417307 普通训练与虚拟对抗训练的 RMSE 波动对比](docs/images/vat-rmse.png)

</details>

**公开仓库提供** CSV 导入、SQLite 聚合、FastAPI 接口和可视化前端。路段曲线读取离线结果，仓库不含模型训练代码、权重或在线推理服务。[演示脚本](backend/setup_local.py)会合成曲线，[预警和热力数据](backend/import_data.py)则由近期历史车速加随机扰动生成，不能用来复现论文精度。

## 快速启动

建议使用 Python 3.11、Node.js 22 和 npm。在两个终端中分别启动后端与前端。

### 1. 初始化并启动后端

```bash
git clone https://github.com/yaoniwin/traffic-prediction-system.git
cd traffic-prediction-system
python -m venv .venv
```

根据当前终端选择一条激活命令。

| 终端 | 命令 |
| --- | --- |
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Windows CMD | `.venv\Scripts\activate.bat` |
| macOS / Linux | `source .venv/bin/activate` |

```bash
python -m pip install -r backend/requirements.txt
cd backend
python setup_local.py --demo
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

首次初始化时为 `admin` 设置密码，至少 12 个字符，最多 72 个 UTF-8 字节。输入时终端不回显。**后续启动只需激活环境，在 `backend/` 运行最后一条命令。** 演示脚本检测到现有数据会停止，以免覆盖。

### 2. 启动前端

在第二个终端进入仓库根目录，安装依赖并启动 Vite。

```bash
cd frontend
npm ci
npm run dev
```

打开 [本地页面](http://localhost:3000)，使用 `admin` 和刚设置的密码登录。Vite 将 `/api` 转发到本机 8000 端口。后端也提供 [接口文档](http://127.0.0.1:8000/docs) 和 [健康检查](http://127.0.0.1:8000/api/health)。

### 体验公开版

登录后，在综合态势大屏选择 `2018-04-19`，对照分时车速热力图与下方车流量曲线，找到早晚高峰。接着在「智能预测中心 → 路段拥堵预测」搜索 `39210`，再把同一编号输入「路径溯源」。演示路段名称和数值均由脚本生成。

<details>
<summary>查看本地演示截图（合成数据，未配置地图）</summary>

![公开版大屏，80 条模拟路段的区域分时车速和全天流量](docs/images/dashboard.png)

![公开版预测页，模拟路段 39210 的两天车速曲线](docs/images/road.png)

</details>

## 可选地图

默认首页展示分时车速热力图，预测和 OD 页面可直接使用表格与矩阵。若需启用高德地图，将 [frontend/.env.example](frontend/.env.example) 复制为 `frontend/.env.local`，填写以下两项并重启 Vite。

| 变量 | 用途 |
| --- | --- |
| `VITE_AMAP_KEY` | Web 端 JS API Key，浏览器可见，建议设置域名白名单 |
| `AMAP_SECURITY_CODE` | 本地开发代理使用的安全码，请勿加 `VITE_` 前缀 |

静态部署时需另行配置同源的 `/_AMapService` 服务端代理，具体设置见[高德 JS API 安全密钥文档](https://lbs.amap.com/api/javascript-api-v2/guide/abc/jscode)。地图上的热力点以区中心为参考，仅作示意。

## 项目结构

```text
backend/
  main.py           FastAPI 入口
  setup_local.py    合成数据和管理员初始化
  import_data.py    CSV 导入、预测样例与 SQLite 聚合
  routers/          认证、态势、流量、预测、OD 和管理接口
frontend/
  src/api/          HTTP 请求封装
  src/views/        业务页面
  vite.config.ts    开发服务器和代理
docs/               数据字典与截图
tests/smoke.py      独立临时目录中的接口测试
```

## 开发与测试

在仓库根目录激活 Python 环境后运行

```bash
python -m pip install httpx
python tests/smoke.py
cd frontend
npm run build
```

后端测试在临时目录创建独立的演示实例，覆盖登录、配置过滤、日聚合、预测曲线和 OD 报告。前端构建会先进行 TypeScript 类型检查。

- 本地启动默认生成临时 JWT 签名密钥，服务重启后需要重新登录。多进程运行时，通过后端环境变量 `TRAFFIC_JWT_SECRET` 设置同一个随机密钥，至少 32 字节。
- 无交互初始化可临时设置 `TRAFFIC_ADMIN_PASSWORD`。既有账号的密码不会随环境变量更新。
- 请将原始数据、数据库、凭据和个人配置保留在本地。提交问题时可附复现步骤和脱敏截图，避免粘贴令牌或含有真实凭据的日志。
