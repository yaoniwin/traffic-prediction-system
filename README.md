# 城市交通预测与可视化系统

**Traffic Prediction System** · Vue 3 · TypeScript · ECharts · FastAPI · SQLite

从一张分时车速图找到早晚高峰，再下钻到具体路段，对照车速曲线、拥堵阈值和上下游流量。项目以深圳十个区域为例，提供可在本地复现的交通分析演示。

[快速启动](#快速启动) · [接入自己的数据](docs/data.md) · [地图配置](#可选地图) · [运行测试](#开发与测试)

![综合态势大屏，按区域和小时展示车速，底部展示全天流量](docs/images/dashboard.png)

**无需下载原始数据或申请地图 Key。** 初始化脚本用固定随机种子生成 80 条虚拟路段、2 天、46,080 条五分钟记录。截图使用同一套合成数据。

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

在第二个终端进入仓库根目录，执行

```bash
cd frontend
npm ci
npm run dev
```

打开 [本地页面](http://localhost:3000)，使用 `admin` 和刚设置的密码登录。Vite 将 `/api` 转发到本机 8000 端口。后端也提供 [接口文档](http://127.0.0.1:8000/docs) 和 [健康检查](http://127.0.0.1:8000/api/health)。

## 试一遍完整分析

1. **综合态势大屏**　选择 `2018-04-19`，对照分时车速图中的橙色区域和下方车流量高峰。切换到前一天，观察高峰时间的变化。
2. **路段拥堵预测**　搜索 `39210`，查看两天的速度曲线。蓝色实线表示观测值，青色虚线表示预测值，红色虚线标出拥堵阈值。
3. **路径溯源**　输入同一编号，查看与该路段首尾相接的道路，再打开溯源报告，比较上下游流量。
4. **区域对比**　按流量、速度或拥堵指数比较各区域。通过 OD 矩阵查看区域之间的估算流量。

<details>
<summary>查看路段车速预测截图</summary>

![演示路段 39210 的观测速度、预测速度和拥堵阈值](docs/images/road.png)

</details>

## 数据和方法

| 功能 | 数据来源与计算方式 |
| --- | --- |
| 交通态势 | 按路段和日期汇总车速与流量，拥堵指数取阈值速度与平均速度的比值 |
| 预测曲线 | 从 CSV 读取观测和预测速度，可接入外部模型导出的结果 |
| 预警与热力 | 使用最近两个时间值对应的历史车速加随机扰动，生成演示预测和模拟置信度 |
| 起讫点分析（OD） | 按区域流量占比估算区间流量，根据道路起终点名称匹配相邻路段 |

项目侧重数据导入、分析和可视化，**不含模型训练代码、生产实时数据源或车辆轨迹**。演示置信度不能用于评价模型精度，OD 结果也不能用于推断车辆实际行程。字段定义、数据切换和计算限制见[数据接入说明](docs/data.md)。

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
