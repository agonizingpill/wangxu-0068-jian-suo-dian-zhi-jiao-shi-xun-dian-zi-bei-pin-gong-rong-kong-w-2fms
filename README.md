# 检索点 · 职教实训电子备品共容孔位估计

梧台职教电子实训室有两名指导老师与一名库管。旧台账 `实验导轨备品移交流.xlsx` 仅按“通用件”标记模块。新旧导轨看似孔距一致，多个偏差联动却无法靠单列过滤；实测负载和实际装孔回执时常没有附入移交。检索点维护导轨、零件几何、实际装载和单一物理备品的交割轨迹。示例为模拟指导老师实训记录。

## 启动和权限

```bash
cp .env.example .env
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
curl -fsS http://localhost:18647/health
```

Nginx 18647、FastAPI 19647、PostgreSQL 18147，加 Python worker、Redis 五服务。OpenAPI 居 `/openapi.json`，业务模块在 `backend/domain/`，表约束在 `backend/migrations/`。本机可装依赖配置 `PROJECT_ID`、`DATABASE_URL`、`REDIS_URL`、`JWT_SECRET`，运行 `uvicorn main:app` 和 `python -m core.queue_worker`。seed 提供新旧导轨、四块用例库存和 50 个合格孔位残差。MIT License。

通过 `/auth/login` 取 JWT Bearer。主管 `admin / admin-wangxu-demo` 建资产和签交割，实训员 `operator / operator-wangxu-demo` 排候选和录现场陪检，观察员 `viewer / viewer-wangxu-demo` 核对估算与移交。

## 实训练习

1. 08:30 查看 `RAIL-RED` 的新型导轨所需几何和 8 单位负载。
2. 08:45 worker 用 50 个合格残差拟合三维协方差，给实物库存排序。
3. 09:00 挑孔位合适但序代为旧型的 `MOD-OLD`，创建拟装申请。
4. 09:15 尝试交割，申请因缺实体试装及陪检证据被阻止。
5. 09:30 登记实物序列、陪检负载和适配片回执。缺适配或实测超限时退回。
6. 09:45 主管核对独立操作者与签发事件，冻结备品出库。
7. 10:00 候选更新后已交割序列不再可领。

比较三维孔距、偏置和深度残差，用样本协方差加对角正则化求 Mahalanobis 平方距离，硬约束为距离不超 12 且负载充足。结果附协方差、中心、候选残差和训练摘要。新旧 `classic` 和 `revised` 在 `assets.py` 和库存迁移定义。混代要求实体试装、适配片编号。所有交割需独立实际陪检与负载落在可接受区间。

## 目录结构

```text
├── backend/                 FastAPI 应用、业务处理和后台任务
│   ├── main.py              应用入口，注册 API 路由并在启动时执行数据库迁移
│   ├── Dockerfile           构建 API 和 worker 共用的 Python 镜像
│   ├── requirements.txt     Python 依赖清单
│   ├── core/                运行配置、权限、数据库、审计与任务队列
│   │   ├── config.py        读取数据库、Redis 和应用运行配置
│   │   ├── auth_routes.py   登录和身份查询接口
│   │   ├── jobs.py          后台任务入队与状态查询
│   │   └── queue_worker.py  从 PostgreSQL 取任务，执行后记录结果并更新 Redis 心跳
│   ├── domain/              实训导轨和备品、孔位近邻估计、实际装配与交割
│   │   ├── routes.py        业务 API 的路由入口
│   │   ├── hole_history.py  管理历史孔位和偏差测量
│   │   ├── metric.py        按协方差度量比较组合孔位偏差
│   │   ├── bench_checks.py  记录台架负载和现场装孔结果
│   │   ├── transfers.py     按实装凭证办理备品交割
│   │   ├── tasks.py         为 worker 注册本项目的异步任务
│   │   └── seed.py          准备业务演示数据
│   ├── migrations/          按编号执行的 PostgreSQL 迁移，覆盖导轨备品、近邻估计、实装证据和交割
│   │   └── 001_core.sql     创建账号、审计事件和任务队列表
│   └── scripts/             演示环境初始化命令
│       └── seed_demo.py     初始化演示账号并导入业务样例
├── gateway/                 Nginx 网关配置
│   └── default.conf         转发 HTTP 请求到 API，并限制登录频率
├── .env.example             本地启动所需的环境变量示例
└── docker-compose.yml       编排网关、API、worker、PostgreSQL 与 Redis
```
