# 水文水资源监测系统

水文工程师、测站值守员和数据分析师共同管理水文测站的流量水位监测，记录水质采样数据和洪水预警，核验报汛数据后编制水资源公报。

界面使用 Vue 3 + Vite + TypeScript，服务使用 FastAPI（Python）。
两边各自独立启动，前端 dev server 已关掉自动打开页面，启动后按终端打印的地址手工打开。

## 目录结构

```text
.
├── frontend/                 Vue 3 + Vite + TypeScript 前端
│   ├── src/views/WorkbenchView.vue|tsx  全部模块共享工作台
│   ├── src/data/modules.ts              18个业务模块配置
│   ├── src/api/              统一请求封装
│   └── vite.config.ts        dev server 配置（open: false）
├── backend/                  FastAPI（Python） 后端
│   ├── app/routers/resource.py  通用查询/导出/登记/动作接口
│   ├── app/routers/corrigendum.py  档案勘误与公众查阅答复接续接口
│   ├── app/services/<key>.py    每个模块独立领域逻辑
│   ├── app/services/base.py     共享服务骨架
│   └── app/store.py          内存数据仓库与示例数据
├── .gitignore
└── docker-compose.yml
```

## 启动

### 后端

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

健康检查：`curl http://127.0.0.1:8000/api/health`

### 前端

```bash
cd frontend
npm ci
npm run dev
```

前端默认监听 `http://127.0.0.1:5173/`，dev server 不会自动打开浏览器，
需要自己访问。`/api` 由 vite 代理到后端 `http://127.0.0.1:8000`。

## 业务模块

| 模块 | 目录 | 业务对象 | 主要字段 |
| --- | --- | --- | --- |
| 测站登记 | `station_register` | 测站档案 | 测站编号、测站名称、所在流域 |
| 水位监测 | `water_level` | 水位数据 | 关联测站、水位值、警戒水位 |
| 流量监测 | `flow_rate` | 流量数据 | 关联测站、流量值、流速 |
| 雨量监测 | `rainfall_monitor` | 雨量数据 | 关联测站、时段雨量、日雨量 |
| 水质监测 | `water_quality` | 水质数据 | 采样断面、采样深度、水温 |
| 泥沙测验 | `sediment_test` | 泥沙数据 | 关联测站、含沙量、输沙率 |
| 洪水预警 | `flood_warning` | 预警信息 | 预警编号、影响流域、预警等级 |
| 报汛电报 | `report_telegram` | 报汛档案 | 发报测站、发报时间、水情要素 |
| 仪器校准 | `instrument_calib` | 校准记录 | 仪器名称、仪器编号、校准参数 |
| 地下水监测 | `groundwater_level` | 地下水位 | 监测井号、井位坐标、地下水埋深 |
| 水资源公报 | `water_resource` | 公报档案 | 公报年份、公报范围、水资源量 |
| 水库运行 | `reservoir_oper` | 调度档案 | 水库名称、库水位、库容 |
| 流域调查 | `basin_survey` | 调查报告 | 调查流域、调查内容、地貌特征 |
| 应急演练 | `emergency_drill` | 演练记录 | 演练方案、参与单位、演练科目 |
| 资料整编 | `hydrology_archive` | 整编档案 | 整编年度、整编项目、原始数据 |
| 污染事件 | `pollution_event` | 事件档案 | 事件编号、发生河段、污染物 |
| 经费预算 | `expend_budget` | 预算台账 | 预算项目、预算年度、预算金额 |
| 公众服务 | `public_service` | 服务记录 | 服务内容、服务对象、服务方式 |

## 约定

- 全部模块共享`frontend/src/views/WorkbenchView.vue|tsx`和一套资源路由。
- 各模块的校验和状态流转位于对应的服务文件中。
- 列表接口统一返回 `{ items, total, page, size }`，动作接口统一返回 `{ ok, message }`。
- 状态流转只允许在 `app/services` 里改，路由层不做业务判断。

## 档案勘误与公众查阅答复接续

资料整编（`hydrology_archive`）归档后允许办理勘误，公众服务（`public_service`）
通过**申请号**与整编窗口衔接，两个窗口可就同一份文件核对当时发出的材料与后来更正的内容。

流程：

1. 档案员对「已归档」整编档案**提交勘误**：登记更正表号、原单位/更正单位、勘误范围、
   一套完整引用依据和附件清单（被更正附件登记新旧版本号；含原始数值等未受影响附件标记
   为「无须更改」并保留原版本号）。
2. 档案窗口**勘误签收**后更正才生效；未签收的勘误不会被答复窗口读取。
3. 公众服务在办答复（已受理/需跟进）**提交答复更正**，按申请号读取整编确认的勘误范围
   与引用依据；已发答复保留发出当时的表号、单位与发送回执，不可改写。
4. **提供答复**时只能提交一套完整引用依据，并登记实际发出的材料版本、发送回执及是否
   需要继续补答（置「需跟进」后可在原窗口再次提交答复请求补答）。更正附件必须采用新
   单位/新版本，未更改附件保持原版本，清单外材料禁止随发，同一附件禁止两种版本混搭。
5. `GET /api/application/{申请号}/review` 供两个窗口按原申请号核对已发答复快照与该档案
   全部勘误记录，整编表与未更改附件可分别找到。

专用接口（业务校验均在领域服务内）：

| 接口 | 说明 |
| --- | --- |
| `POST /api/hydrology_archive/{id}/corrigendum` | 归档后提交勘误 |
| `POST /api/hydrology_archive/{id}/corrigendum/acknowledge` | 档案窗口勘误签收 |
| `POST /api/public_service/{id}/reply-correction` | 在办答复读取已签收勘误并提交更正 |
| `POST /api/public_service/{id}/reply` | 提供答复，登记引用依据、材料版本与发送回执 |
| `GET /api/application/{申请号}/review` | 按申请号核对已发材料与勘误内容 |

端到端场景测试：`python3` 运行仓库根目录 `tests/test_corrigendum_flow.py`
（需 `PYTHONPATH` 指向 `backend`，并通过 `WORKBENCH_DB` 指定临时数据库）。
