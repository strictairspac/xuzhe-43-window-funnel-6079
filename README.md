# 琴隼器材·会议话筒回收消毒流转

基础设施 / 数据库 · SQL 窗口分段与限时事件顺序校验 · 小型纯后端服务

琴隼器材的 10 人会议租赁回收组按话筒记录清洁、干燥、验收与退回环节，下游库管凭交接单回库。原先各班组独立扫码，回传乱序会掩盖不合规流程，新一轮清洁可能误用前一轮验收，刚好到截止点的任务也会被误判。

## 模块

1. 话筒扫码事件收件
2. 数据库窗口分段
3. 限时流程复演
4. 回库交接
5. 月底扫码清理

## 核心机制

PostgreSQL 按设备、事件时间和采集序号计算窗口位置、相邻间隔及清洁轮次。Python 按状态机核对每轮先清洁再干燥后验收，识别复验失败撤销与截止时的未完成状态。

最多 360 条业务事件，时间以输入系统的非负整数毫秒表达。同毫秒按采集序号排序。等待期限含到期时点，晚于选定截止的事件仅计数。只核验扫码记录的顺序和完成情况。

## 月底扫码清理

过期批次（创建时间早于本月 1 日 0 点 UTC）在每月最后 `CLEANUP_WINDOW_DAYS` 天起进入清理，也可由管理员调用 `POST /api/cleanup` 随时触发一轮（`expired_before_ms` 可覆盖过期截止）。批次清理状态 `retention` 依次为：

1. `active`：正常接单。
2. `closing`：清理开始，立即停接该批新核验（`POST /api/runs` 返回 409）；已接单的核验仍按原先扫码记录办完，已出结论照常可查。
3. `purged`：该批核验全部办结后，原始扫码从批次与全部运行证据中移除。批次查询、核验查询与核验下载中不再出现扫码编号和时间；每台话筒当时是否合格、为何扣留（`state`/`reason`）仍可凭原核验号核对。

清理按批次单事务推进并写入审计（`input.cleanup_started` / `input.cleanup_purged`），中断恢复后 worker 每 `CLEANUP_TICK_SECONDS` 秒接着清，已删扫码不再出现，其他批次照常接单。

## 启动

```bash
cp .env.example .env
docker compose up --build -d --wait
docker compose exec -T backend python -m scripts.seed_demo
```

API 网关 `http://127.0.0.1:18282`。直接后端端口为 `19282`，数据库端口为 `17782`。
查看 `/health`、`/api/profile` 和 `/openapi.json`。各端口默认仅监听本地回环地址。

| 服务 | 职责 |
|---|---|
| gateway | NGINX API 反向代理 |
| backend | Python 3.11、FastAPI、Pydantic、SQLAlchemy |
| worker | SQL 持久队列、业务执行和运行证据 |
| db | PostgreSQL 16 / 输入、任务、证据和审计 |
| redis | Worker 心跳与依赖健康 |

## 演示权限

三个账户共用本地演示密码 `Xuzhe-lab-2026`。关闭 `SEED_DEMO` 后启动时跳过演示种子。
如需接入其他客户端，使用实际配置覆盖示例签名密钥及数据库口令。

| 账户 | 能力 |
|---|---|
| `viewer@demo.local` | 读取输入、任务和下载已完成证据 |
| `operator@demo.local` | 读取并提交输入和执行任务 |
| `admin@demo.local` | 以上权限及读取审计记录 |

## 业务交班剧本

1. 访问 `http://127.0.0.1:18282/health`，确认数据库与 worker 就绪。
2. POST `/api/auth/login` 取得操作员 JWT。随后的鉴权请求使用 `Authorization: Bearer <access_token>`。
3. GET `/api/batches` 获取交班样本 ID，再 GET `/api/batches/{id}` 读取输入和校验和。
4. POST `/api/batches` 保存这次交班快照，请求示例如下。
5. POST `/api/runs` 携带 `{"input_id":"<新批次 ID>"}` 创建后台执行。
6. GET `/api/runs/{id}` 直到状态为 `succeeded`。提交入库、清洁、晾干及检验事件，复查同分钟顺序、期限和重新处理标记，把可再借批次交给场务。
7. GET `/api/runs/{id}/export` 下载 JSON。管理员可以从 `/api/audit` 查到创建、排队和完成记录。
8. 月底由管理员 POST `/api/cleanup` 触发一轮清理：过期批次立即停接新核验，已接单的办完后原始扫码从批次与证据中移除，结论凭原核验号仍可查。

```json
{
  "label": "交班验证",
  "data": {
    "events": [
      {
        "code": "P-A",
        "asset": "MIC-A",
        "at_ms": 260,
        "stage": "inspection",
        "sequence": 1,
        "inspection_ok": true
      },
      {
        "code": "D-A",
        "asset": "MIC-A",
        "at_ms": 200,
        "stage": "dry",
        "sequence": 1
      },
      {
        "code": "W-A",
        "asset": "MIC-A",
        "at_ms": 100,
        "stage": "wash",
        "sequence": 1
      },
      {
        "code": "W-B",
        "asset": "MIC-B",
        "at_ms": 100,
        "stage": "wash",
        "sequence": 1
      },
      {
        "code": "D-B",
        "asset": "MIC-B",
        "at_ms": 202,
        "stage": "dry",
        "sequence": 1
      },
      {
        "code": "P-B",
        "asset": "MIC-B",
        "at_ms": 210,
        "stage": "inspection",
        "sequence": 1,
        "inspection_ok": true
      },
      {
        "code": "W-C1",
        "asset": "MIC-C",
        "at_ms": 100,
        "stage": "wash",
        "sequence": 1
      },
      {
        "code": "D-C1",
        "asset": "MIC-C",
        "at_ms": 135,
        "stage": "dry",
        "sequence": 1
      },
      {
        "code": "P-C1",
        "asset": "MIC-C",
        "at_ms": 145,
        "stage": "inspection",
        "sequence": 1,
        "inspection_ok": true
      },
      {
        "code": "W-C2",
        "asset": "MIC-C",
        "at_ms": 500,
        "stage": "wash",
        "sequence": 1
      },
      {
        "code": "D-C2",
        "asset": "MIC-C",
        "at_ms": 520,
        "stage": "dry",
        "sequence": 1
      },
      {
        "code": "P-C2",
        "asset": "MIC-C",
        "at_ms": 551,
        "stage": "inspection",
        "sequence": 1,
        "inspection_ok": true
      },
      {
        "code": "D-D",
        "asset": "MIC-D",
        "at_ms": 100,
        "stage": "dry",
        "sequence": 1
      },
      {
        "code": "W-E",
        "asset": "MIC-E",
        "at_ms": 500,
        "stage": "wash",
        "sequence": 1
      },
      {
        "code": "D-E",
        "asset": "MIC-E",
        "at_ms": 520,
        "stage": "dry",
        "sequence": 1
      },
      {
        "code": "P-E",
        "asset": "MIC-E",
        "at_ms": 540,
        "stage": "inspection",
        "sequence": 1,
        "inspection_ok": true
      },
      {
        "code": "F-E",
        "asset": "MIC-E",
        "at_ms": 541,
        "stage": "inspection",
        "sequence": 1,
        "inspection_ok": false
      }
    ],
    "policy": {
      "dry_within_ms": 100,
      "inspection_within_ms": 60
    },
    "cutoff_ms": 550
  }
}
```

## 目录与配置

- `backend/src/domain/` 包含业务规格、输入、样本和机制实现。
- `backend/src/routes/`、`services/`、`repositories/` 对应接口、执行和存取。
- `backend/src/models.py` 定义用户、批次、任务、运行证据与审计表。
- `backend/src/constants.py` 和 OpenAPI 定义角色与运行状态。任务状态依次为 queued、running、succeeded 或 failed。
- `.env.example` 包含回环端口、数据库驱动、Redis 地址、JWT 与 seed 配置。
- 开发时可以用 `docker compose up -d --build backend worker` 单独迭代 Python 服务。BI 或其他下游可读取导出的 JSON。
- 停止并清除本次演示数据使用 `docker compose down -v --remove-orphans`。

## 许可证

本批项目使用 MIT License，见 LICENSE。
