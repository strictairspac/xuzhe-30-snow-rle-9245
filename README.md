# 曜雪冰校·冰场刀痕测线冷档

基础设施 / 数据库 · 字典与游程页编码及压缩态查询 · 小型纯后端服务

曜雪冰校的 9 人场务组按闭场测线核对冰刀槽和堆脊。上游巡冰员沿起点标记提交定距样点和养护刀次，下游制冰技师按连续风险带定位补面。原先为临时查档整线展开长列，同状况跨刀次的连续区容易被切断，短划痕也容易和须补面的长带混在一起。

## 模块

1. 定距测线录入
2. 字典与游程冷档
3. 压缩页条件巡检
4. 补面和点检位置交接
5. 冷档占用封账出账

## 核心机制

把表面类型、刀次和深度分别编码成游程，两个字符串列经字典编号。编码页写入 MySQL 并回读 SHA-256 校验。查询在窗口内同步推进三列游程边界，按刀次统计命中样点，将跨列边界但连续的命中段合并，再用独立逐行扫描核对全部结果。

游程融合、行扫描和压缩率针对每批有界测线。相同测线、间距、内容的编码页只归档一次，可凭摘要下载。位置以测线起点和采样间距为准，区间为左闭右开。窗口会截短至该线样点数。补面阈值是场务给定的连续样点数，工单和外部设备由场务交接处理。

封账按两次封账间完成（succeeded）的交班出账，首期包含全部已有成功交班。同一冷档页在一期内只计一次实存字节，按引用它的批次归属人整字节均摊，同一人只占一份，各人分摊合计等于本期实存字节。封账与归档并发时，未完成的交班等完成后由下一期接住，归档照常。出账中断后恢复沿用原封账范围，重试不重复出账。管理员 POST `/api/billing/closings` 开立或恢复封账，GET `/api/billing/closings` 与 `/api/billing/closings/{id}` 查询账单。

## 启动

```bash
cp .env.example .env
docker compose up --build -d --wait
docker compose exec -T backend python -m scripts.seed_demo
```

API 网关 `http://127.0.0.1:18269`。直接后端端口为 `19269`，数据库端口为 `17769`。
查看 `/health`、`/api/profile` 和 `/openapi.json`。各端口默认仅监听本地回环地址。

| 服务 | 职责 |
|---|---|
| gateway | NGINX API 反向代理 |
| backend | Python 3.11、FastAPI、Pydantic、SQLAlchemy |
| worker | SQL 持久队列、业务执行和运行证据 |
| db | MySQL 8.0 / 输入、任务、证据和审计 |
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

1. 访问 `http://127.0.0.1:18269/health`，确认数据库与 worker 就绪。
2. POST `/api/auth/login` 取得操作员 JWT。随后的鉴权请求使用 `Authorization: Bearer <access_token>`。
3. GET `/api/batches` 获取交班样本 ID，再 GET `/api/batches/{id}` 读取输入和校验和。
4. POST `/api/batches` 保存这次交班快照，请求示例如下。
5. POST `/api/runs` 携带 `{"input_id":"<新批次 ID>"}` 创建后台执行。
6. GET `/api/runs/{id}` 直到状态为 `succeeded`。20:35 登记两条测线，20:37 在样点区间 [4,17) 查 ≥500 µm 的刀槽和堆脊，20:45 下载编码页给制冰技师确认补面位置。
7. GET `/api/runs/{id}/export` 下载 JSON。管理员可以从 `/api/audit` 查到创建、排队和完成记录。

```json
{
  "label": "交班验证",
  "data": {
    "sweeps": [
      {
        "line_id": "LANE-EAST-4",
        "sample_pitch_mm": 20,
        "readings": [
          {
            "surface": "clear",
            "pass_code": "P-1",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-1",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-1",
            "depth_um": 0
          },
          {
            "surface": "groove",
            "pass_code": "P-1",
            "depth_um": 800
          },
          {
            "surface": "groove",
            "pass_code": "P-1",
            "depth_um": 800
          },
          {
            "surface": "groove",
            "pass_code": "P-1",
            "depth_um": 800
          },
          {
            "surface": "groove",
            "pass_code": "P-1",
            "depth_um": 800
          },
          {
            "surface": "ridge",
            "pass_code": "P-2",
            "depth_um": 900
          },
          {
            "surface": "ridge",
            "pass_code": "P-2",
            "depth_um": 900
          },
          {
            "surface": "ridge",
            "pass_code": "P-2",
            "depth_um": 900
          },
          {
            "surface": "ridge",
            "pass_code": "P-2",
            "depth_um": 900
          },
          {
            "surface": "ridge",
            "pass_code": "P-2",
            "depth_um": 200
          },
          {
            "surface": "ridge",
            "pass_code": "P-2",
            "depth_um": 200
          },
          {
            "surface": "groove",
            "pass_code": "P-3",
            "depth_um": 900
          },
          {
            "surface": "groove",
            "pass_code": "P-3",
            "depth_um": 900
          },
          {
            "surface": "clear",
            "pass_code": "P-3",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-3",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-3",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-3",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-3",
            "depth_um": 0
          }
        ]
      },
      {
        "line_id": "LANE-TURN-2",
        "sample_pitch_mm": 25,
        "readings": [
          {
            "surface": "clear",
            "pass_code": "P-2",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-2",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-2",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-2",
            "depth_um": 0
          },
          {
            "surface": "clear",
            "pass_code": "P-2",
            "depth_um": 0
          },
          {
            "surface": "groove",
            "pass_code": "P-2",
            "depth_um": 650
          },
          {
            "surface": "groove",
            "pass_code": "P-2",
            "depth_um": 650
          },
          {
            "surface": "soft",
            "pass_code": "P-3",
            "depth_um": 800
          },
          {
            "surface": "soft",
            "pass_code": "P-3",
            "depth_um": 800
          },
          {
            "surface": "soft",
            "pass_code": "P-3",
            "depth_um": 800
          },
          {
            "surface": "soft",
            "pass_code": "P-3",
            "depth_um": 800
          }
        ]
      }
    ],
    "inspection": {
      "surfaces": [
        "groove",
        "ridge"
      ],
      "minimum_depth_um": 500,
      "first_sample": 4,
      "past_last_sample": 17,
      "service_samples": 4
    }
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
