# -*- coding: utf-8 -*-
r"""三条重点缺陷的预期 / 实际结果对照脚本。

仅使用 Python 标准库 urllib / json，无需额外依赖。
前提：另一个终端已启动被测系统（缺陷版，不设置 FIX_BUGS）。
运行：python manual_check.py

脚本开头会调用 /api/reset，已登录页面会失效，需重新登录（BR-25）。
"""

import json
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError, URLError

BASE = "http://127.0.0.1:5001"

# 强制不走系统代理：否则访问本机 127.0.0.1 也可能被代理拦成 502
OPENER = build_opener(ProxyHandler({}))


def call(method, path, headers=None, body=None):
    """发一个请求，返回 (HTTP 状态码, 解析后的 JSON 字典)。"""
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = Request(BASE + path, data=data, headers=h, method=method)
    try:
        with OPENER.open(req, timeout=5) as resp:
            status, raw = resp.status, resp.read().decode("utf-8")
    except HTTPError as e:
        # 400 / 401 / 403 / 404 也会带 JSON 响应体，要读出来才能写进缺陷单
        status, raw = e.code, e.read().decode("utf-8")
    try:
        parsed = json.loads(raw)
    except ValueError:
        parsed = {"code": None, "msg": raw[:120], "data": None}
    return status, parsed


def login(username, password):
    """登录，返回能直接放进请求头的 Authorization。"""
    status, body = call("POST", "/api/login",
                        body={"username": username, "password": password})
    if status != 200:
        raise RuntimeError(f"登录失败：HTTP {status}，{body}。请检查账号密码与服务是否启动。")
    return {"Authorization": "Bearer " + body["data"]["token"]}


def show(case_id, title, expected, actual, passed):
    """一条用例打印一次，格式固定，方便照抄进缺陷单。"""
    print("=" * 64)
    print(f"{case_id}  {title}")
    print(f"  预期结果：{expected}")
    print(f"  实际结果：{actual}")
    if passed:
        print("  结论：一致 → 通过")
    else:
        print("  结论：★ 不一致 → 这就是缺陷，去《缺陷报告.md》填单子 ★")
    print()
    return passed


def main():
    # BR-25：每次执行前先恢复初始 6 条工单，保证结果不被上一次操作污染
    call("POST", "/api/reset")
    results = []

    # ---------- TC_QRY_002：size=0 应被拒绝（BUG-001 示范单，用来对格式）----------
    admin = login("admin", "admin123")
    status, body = call("GET", "/api/orders?size=0", headers=admin)
    data = body.get("data") or {}
    actual = (f"HTTP {status}，code={body.get('code')}，msg={body.get('msg')}，"
              f"data.total={data.get('total')}，data.list 长度={len(data.get('list') or [])}")
    results.append(show(
        "TC_QRY_002", "size=0 应被拒绝（BR-15）",
        "HTTP 400，code=400，data=null，msg 说明 size 越界",
        actual, status == 400))

    # ---------- TC_QRY_006：keyword 忽略大小写（对应 BUG-002，你来填）----------
    status, body = call("GET", "/api/orders?keyword=dev-1001", headers=admin)
    nos = [o["device_no"] for o in (body.get("data") or {}).get("list", [])]
    actual = f"HTTP {status}，返回 {len(nos)} 条，device_no = {nos}"
    results.append(show(
        "TC_QRY_006", "小写 dev-1001 应能搜到 DEV-1001（BR-18）",
        "HTTP 200，且 list 中含 device_no=DEV-1001",
        actual, status == 200 and "DEV-1001" in nos))

    # ---------- TC_PERM_003：工程师不能删除（对应 BUG-003，你来填）----------
    engineer = login("engineer", "eng123")
    status, body = call("DELETE", "/api/orders/1", headers=engineer)
    actual = (f"HTTP {status}，code={body.get('code')}，msg={body.get('msg')}，"
              f"data={body.get('data')}")
    # 再查一次详情：工单到底还在不在，这是缺陷单里最有力的证据
    status2, _ = call("GET", "/api/orders/1", headers=engineer)
    evidence = "工单还在" if status2 == 200 else "工单已消失"
    results.append(show(
        "TC_PERM_003", "engineer 调 DELETE 应被拒绝（BR-03）",
        "HTTP 403，code=403，data=null，工单仍可查到",
        actual + f"；删除后再查 ID 1 → HTTP {status2}（{evidence}）",
        status == 403))

    print("=" * 64)
    if all(results):
        print("三条全通过 → 当前跑的多半是修复版（FIX_BUGS=1）。")
        print("请 Ctrl+C 停掉服务，用默认方式重新启动缺陷版再跑一次。")
    else:
        print("说明：第 1 条 TC_QRY_002 对应 BUG-001，缺陷单已经填好了，")
        print("      你照它学格式就行，不用再填一遍。")
        print("下一步：打开 03_测试设计/缺陷报告.md，把后两条带 ★ 的「实际结果」")
        print("      抄进 BUG-002 / BUG-003，并补上：标题、关联用例、")
        print("      关联需求、复现步骤、严重程度。")
    # 跑完把数据恢复，避免刚才 DELETE 把 ID 1 删掉影响你后续手工点页面
    call("POST", "/api/reset")
    print("（已自动调 /api/reset 恢复初始 6 条工单）")
    print("=" * 64)


if __name__ == "__main__":
    try:
        main()
    except URLError as e:
        print("连不上 http://127.0.0.1:5001 —— 多半是服务没启动。")
        print("先在另一个 PowerShell 窗口执行：")
        print('  cd "E:\\下载\\workbudy\\2026-11-09-09-34-10\\workorder-test-lab"')
        print("  python 02_被测系统\\server.py")
        print("看到服务输出后再回来重跑本脚本。原始错误：", e.reason)
