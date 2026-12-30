# 接入自己的交通数据

[返回首页](../README.md)

## 导入步骤

1. 建议使用全新的项目目录，按首页说明安装依赖。若已有实例，请先停服并备份整个数据目录、两份数据库及其关联文件。聚合库还保存用户、密码哈希和系统设置。
2. 在仓库根目录新建 `data/`，放入下列 UTF-8 编码、逗号分隔且带表头的 CSV。路段属性和速度明细为必需文件，车速对比曲线为可选文件。
3. 在 `backend/` 运行 `python setup_local.py`，不带 `--demo`。设置管理员密码后等待索引与聚合表生成，再按照首页启动服务。

导入按首次初始化处理。替换属性或速度 CSV 后，已有数据库不会自动刷新。建议用新目录验证新数据，避免覆盖原有账号和配置。

## 路段属性

`data/road_attr.csv`

```csv
ROADSECT_NAME,ROADSECT_TO,ROADSECT_ID,ROAD_NO,ROADSECT_FROM,DIRNAME,JAM_SPEED,SECT10,TYPE,SECT10_NAME,ROADLENGTH
示例路,路口乙,39210,100,路口甲,东向西,30,1,2,福田区,800
```

| 字段 | 含义 |
| --- | --- |
| ROADSECT_ID / ROAD_NO | 唯一路段编号 / 道路编号，均为整数 |
| ROADSECT_NAME / DIRNAME | 路段名和行驶方向 |
| ROADSECT_FROM / ROADSECT_TO | 起止路口名。溯源功能以名称相等判定相邻路段 |
| JAM_SPEED / ROADLENGTH | 拥堵阈值（km/h）和道路长度（米） |
| SECT10 / SECT10_NAME | 区域编号与名称，地图示例坐标按深圳区域名称匹配 |
| TYPE | 1 高速公路、2 主干道、3 次干道、4 支路 |

## 速度明细

`data/road_speed.csv`

```csv
GOLEN,ROADSECT_ID,PERIOD,GOCOUNT,TIME,GOTIME
800,39210,97,36,2018-04-19 00:00:00,90
```

- `TIME` 使用当天零点，格式为 `YYYY-MM-DD 00:00:00`。一天分为 288 个时段，`PERIOD` 从 1 开始，97 对应 08:00。
- `GOCOUNT` 为该时段车流量。距离 `GOLEN` 以米计，耗时 `GOTIME` 以秒计，车速为 `3.6 × GOLEN / GOTIME`，上例得到 32 km/h。
- 路段编号必须与属性表匹配。建议导入前校验重复行、缺失值和非正耗时。

## 外部预测曲线

`data/Final_Prediction_Dashboard.csv`

```csv
RoadID,DATETIME,Real_Speed,VAT_Speed
39210,2018-04-19 08:00:00,32.0,30.5
```

`Real_Speed` 和 `VAT_Speed` 分别是观测与预测车速，单位均为 km/h。页面默认展示 `39210`、`39101`、`417412`、`417307` 四个编号。若使用其他编号，请在 [prediction_router.py](../backend/routers/prediction_router.py) 中调整 `DEMO_ROAD_IDS`，并确认对应属性存在。后端会缓存曲线 CSV，更新后需重启。

曲线文件只影响路段对比图。概览、分时热力和预警来自明细库中的演示预测，两者可能不同。要让真实模型驱动这些页面，需要同时替换 [generate_predictions](../backend/import_data.py) 的生成逻辑并重新构建聚合表。

## 数据库与查询

| 文件 | 主要内容 |
| --- | --- |
| `backend/traffic.db` | 路段属性、五分钟明细和演示预测 |
| `backend/agg.db` | 路段属性副本、用户、配置、按日和时段汇总的四张表 |

聚合在初始化时生成。后台编辑路段属性后，既有统计快照不会跟随更新。管理页面中的预警阈值可以保存，当前预警接口仍使用代码中的固定分级。
