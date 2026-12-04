# 设备巡检工单系统 · 测试实战项目

![Python 3.13](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white) ![pytest 9.2](https://img.shields.io/badge/pytest-9.2-blueviolet?logo=pytest&logoColor=white) ![Selenium 4.54](https://img.shields.io/badge/Selenium-4.54-green?logo=selenium&logoColor=white) ![47 passed](https://img.shields.io/badge/tests-47%20passed-brightgreen)

仓库：https://github.com/AILIKEMU18/workorder-test-lab

一套按企业测试流程完整交付的项目：**需求规格与接口文档 → 中文功能测试用例 → 手工执行与缺陷提报 → 接口 / UI 自动化 → 缺陷修复后回归 → 测试报告**。

| 项 | 内容 |
|---|---|
| 被测系统 | 自建设备巡检工单系统，7 个接口 + 前端页面；内置 3 个可复现缺陷，并提供修复版 |
| 测试设计 | 42 条中文用例，覆盖登录鉴权、字段校验、状态机、分页查询、角色权限，附需求追踪矩阵（RTM） |
| 自动化 | pytest + requests + Selenium；fixture 管理登录态与数据重置，参数化驱动边界数据 |
| 最终结果 | **47 Passed / 0 Skipped / 0 Failed / 0 Errors**，3 张缺陷单全部回归通过并关闭 |

---

## 一、快速开始

依赖：Python 3.13，包清单在 `04_自动化脚本/requirements.txt`（pytest / requests / selenium / pytest-html）。

```powershell
python -m pip install -r 04_自动化脚本\requirements.txt
```

**窗口 1 —— 启动被测系统（服务窗口保持运行）**

```powershell
cd workorder-test-lab
$env:FIX_BUGS = "1"
python 02_被测系统\server.py
```

**窗口 2 —— 运行全量测试**

```powershell
cd workorder-test-lab\04_自动化脚本
python -m pytest -v
```

浏览器打开 `http://127.0.0.1:5001/` 可手工操作页面，测试账号见 `02_被测系统/README.md`。

> 3 条缺陷验证用例已转为正式回归用例，因此全量测试必须针对**修复版**服务运行；未修复版会得到 3 条 failed。
> `FIX_BUGS` 只在服务启动时读取一次，修改后需重启服务。

### 常用命令

```powershell
# 只跑接口用例
python -m pytest testcases\api -v

# 跑 UI 用例（需先设开关）
$env:RUN_UI = "1"
python -m pytest testcases\ui -v

# 重新生成 HTML 报告
python -m pytest --html=..\05_报告\report.html --self-contained-html
```

`RUN_UI` 是环境变量开关，pytest 在收集阶段读取一次，需**先设再跑**；不设时 4 条 UI 用例标记为 skipped，避免浏览器与驱动依赖影响接口用例的执行。

| 执行方式 | 结果 | 说明 |
|---|---|---|
| 不设开关，跑全量 | `43 passed, 4 skipped` | UI 被保护跳过 |
| 不设开关，单跑 `testcases\ui` | `4 skipped` | 开关未生效 |
| 设 `RUN_UI=1`，跑全量 | `47 passed, 0 skipped` | 最终报告采用此口径 |

`pytest.ini` 中 `testpaths = testcases` 限定正式用例范围；`python -m pytest` 需在 `04_自动化脚本/` 目录执行（`pytest.ini` 与 `conftest.py` 位于该层）。

---

## 二、目录结构

```
workorder-test-lab/
├── README.md
├── 01_需求与接口文档/
│   ├── 需求规格说明.md            BR-01 ~ BR-25，判断功能是否正确的依据
│   └── 接口文档.md                7 个接口的路径、参数、响应
├── 02_被测系统/
│   ├── server.py                  被测系统源码（含缺陷版 / 修复版开关）
│   ├── static/index.html          前端页面
│   └── README.md                  启动方式与测试账号
├── 03_测试设计/
│   ├── 测试计划.md                测试范围、准入准出、进度与风险
│   ├── 测试用例表.md              42 条中文用例 + RTM + 不自动化清单
│   ├── 缺陷报告.md                BUG-001 ~ BUG-003
│   └── 回归记录表.md              逐缺陷回归结果与全量结论
├── 04_自动化脚本/
│   ├── conftest.py                fixture 公共层：登录态、token、数据重置
│   ├── pytest.ini / requirements.txt
│   ├── demo_token.py              token 鉴权过程的独立演示脚本
│   ├── manual_check.py            三条重点缺陷的预期 / 实际对照脚本
│   ├── data/login_cases.json      登录用例参数化数据
│   └── testcases/
│       ├── api/                   登录、工单、状态、分页、权限、缺陷回归
│       ├── ui/                    4 条 UI 冒烟用例
│       └── test_mine.py / test_practice.py   早期边界值示范用例（计入全量）
└── 05_报告/
    ├── report.html                最终测试报告（pytest-html）
    └── report_summary.png         报告汇总行截图
```

---

## 三、测试环节与交付物

| 测试环节 | 交付物 |
|---|---|
| 需求评审 | `需求规格说明.md`（BR-01~25）、`接口文档.md`（7 个接口） |
| 测试计划 | `测试计划.md`：范围、策略、准入准出、风险 |
| 功能测试设计 | `测试用例表.md`：42 条中文用例、等价类 / 边界值 / 状态迁移法、RTM 覆盖矩阵 |
| 手工执行与缺陷管理 | `缺陷报告.md`：BUG-001~003，含严重程度、复现步骤、预期与实际结果、排查思路 |
| 接口自动化 | `testcases/api/`：43 条接口用例，fixture / 参数化 / requests |
| UI 自动化 | `testcases/ui/`：4 条冒烟用例，Selenium + Edge headless |
| 回归测试 | `回归记录表.md` + `FIX_BUGS=1` 修复版服务 |
| 测试报告 | `report.html`：47 Passed / 0 Failed / 0 Errors |

**范围说明**：本项目聚焦功能测试与接口 / UI 自动化；不包含 Docker、CI/CD、性能测试与 Page Object 模式。接口自动化是执行主体，UI 仅保留 4 条冒烟 —— 前端页面改动不会影响接口用例结果，因此需要少量 UI 用例守住页面链路。

---

## 四、三个缺陷的闭环

被测系统内置 3 个真实缺陷，均走完「发现 → 提单 → 修复 → 回归 → 关闭」：

| 编号 | 缺陷 | 修复前 | 修复后 |
|---|---|---|---|
| BUG-001 | `size=0` 分页参数未校验 | HTTP 200、`list=[]` | HTTP 400、`data=null` |
| BUG-002 | 搜索大小写敏感 | 小写 `dev-1001` 查 0 条 | 命中 `DEV-1001` 1 条 |
| BUG-003 | 水平越权：工程师可删除工单 | HTTP 200，工单真被删除 | HTTP 403，工单仍在 |

回归过程：缺陷版 3 条用例标记 `xfail` → 修复版出现 `3 XPASS` → 摘除标记转为正式回归用例（**断言未改动**）→ 填写回归记录表 → 重出报告 → 缺陷单关闭。BUG-003 的两处表现分别出现在网页删除按钮与接口层，根因是后端缺少角色校验；前端隐藏按钮只是体验优化，不能替代后端鉴权。

---

## 五、测试设计要点

- **用例设计**：从 25 条 BR 逐条推导；边界值拆正反一对（标题 50 / 51 字，分页 `size` 0 / 1 / 50 / 51）；状态机用状态迁移法列全合法与非法流转；用 RTM 检查覆盖缺口。每条用例的预期结果都写成可判定的具体值（HTTP 码 + 响应字段）。
- **不自动化范围**：视觉与布局判断、探索性测试、token 真实等待 1800 秒过期等，在用例表中登记并标注「自动化=否」，以手工方式执行。等价逻辑改由伪造 token → 401 等可自动判定的用例覆盖。
- **状态机验证**：非法流转除判定 400 外，会再请求一次详情接口，确认状态未被静默改写；越权操作会返回 403 而非 400。
- **用例质量自检**：采用变异自检 —— 故意删掉关键步骤或改坏断言期望值，观察用例是否由绿转红。本项目据此修正过请求头格式、遗漏的 `assert`、空列表恒真断言、以及未真正生效的 UI 等待条件。

---

## 六、测试报告

![最终测试报告：47 Passed / 0 Failed / 0 Errors](05_报告/report_summary.png)

`report.html` 由 pytest-html 生成（2026-12-03），设置 `RUN_UI=1` 后 4 条 UI 用例一并执行，结果为 **47 Passed / 0 Skipped / 0 Failed / 0 Errors**，XFAIL 与 XPASS 均为 0。

### 数字口径

| 数字 | 含义 |
|---|---|
| 42 | 《测试用例表.md》中的中文设计用例行数 |
| 47 | pytest 全量执行条数（43 条接口 + 4 条 UI），最终报告全通过 |
| 43 | 未启用 UI 时的通过数；此时 4 条 UI 默认跳过，`回归记录表.md` 采用此口径 |
| 3 | 发现并关闭的缺陷数 |

`43/4` 与 `47/0` 是同一套用例在 UI 开关关闭 / 开启下的两次执行结果，不存在冲突。
