# -*- coding: utf-8 -*-
"""
设备巡检工单系统 —— 模拟「被测系统」（SUT, System Under Test）

写给使用者（测试方）：
    这是本次练习里"开发交付给我们测试的系统"。真实企业中，测试工程师
    **不看这份代码**，只看《需求规格说明》和《接口文档》来设计用例。
    所以除非我在文档里明确请你看，否则你不需要读这个文件。

启动：python server.py            （默认 http://127.0.0.1:5001）
     FIX_BUGS=1 python server.py （缺陷已修复的版本，用于演示回归测试）

技术说明：只用 Python 标准库，不装 Flask / 不连数据库 / 数据放内存，
重启即恢复初始状态。这样测试练习不会被环境问题打断。
"""
from __future__ import annotations

import json
import math
import os
import re
import threading
import time
import uuid
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

# FIX_BUGS=1 时，系统内埋设的 3 个缺陷会被修复，用来演示「修复 → 回归」
FIX_BUGS = os.environ.get("FIX_BUGS", "0") == "1"
HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "5001"))

# ---------------------------------------------------------------- 账号与规则
USERS = {
    "admin": {"password": "admin123", "role": "admin", "name": "张班长"},
    "engineer": {"password": "eng123", "role": "engineer", "name": "李工"},
    "engineer2": {"password": "eng456", "role": "engineer", "name": "王工"},
}
VALID_STATUS = ("open", "processing", "closed")
VALID_PRIORITY = ("low", "mid", "high")
# 状态机：只能一档一档往前走，不能跨级、不能回退、终态不可再改
ALLOWED_TRANSITIONS = {"open": ["processing"], "processing": ["closed"], "closed": []}
DEVICE_NO_PATTERN = re.compile(r"DEV-\d{4}")

SEED_ORDERS = [
    {"device_no": "DEV-1001", "title": "1号风机轴承温度偏高", "priority": "high",
     "description": "巡检测得 82℃，超过告警线，需停机检查", "status": "open", "created_by": "engineer"},
    {"device_no": "DEV-1002", "title": "配电柜异响", "priority": "mid",
     "description": "夜间巡检发现轻微异响", "status": "processing", "created_by": "engineer"},
    {"device_no": "DEV-1003", "title": "传感器读数漂移", "priority": "low",
     "description": "与标准表对比偏差约 3%", "status": "closed", "created_by": "engineer2"},
    {"device_no": "DEV-1004", "title": "传送带电机温升异常", "priority": "high",
     "description": "连续运行两小时后壳体温度偏高", "status": "open", "created_by": "engineer2"},
    {"device_no": "DEV-1005", "title": "冷却水泵压力不足", "priority": "mid",
     "description": "出口压力低于额定值", "status": "processing", "created_by": "engineer"},
    {"device_no": "DEV-1006", "title": "控制柜指示灯故障", "priority": "low",
     "description": "运行指示灯不亮", "status": "open", "created_by": "admin"},
]

_lock = threading.Lock()
_state = {"orders": [], "next_id": 1, "tokens": {}}


def reset_data():
    """把内存数据恢复成初始 6 条工单，并让所有 token 失效（测试前置条件用）。"""
    with _lock:
        _state["tokens"] = {}
        _state["orders"] = []
        base = datetime(2026, 11, 20, 9, 0, 0)
        for i, seed in enumerate(SEED_ORDERS):
            order = dict(seed)
            order["id"] = i + 1
            order["created_at"] = (base + timedelta(hours=i)).strftime("%Y-%m-%d %H:%M:%S")
            _state["orders"].append(order)
        _state["next_id"] = len(_state["orders"]) + 1


def find_order(order_id):
    return next((o for o in _state["orders"] if o["id"] == order_id), None)


reset_data()


class Handler(BaseHTTPRequestHandler):
    server_version = "WorkOrderSUT/1.0"

    def log_message(self, fmt, *args):
        if os.environ.get("VERBOSE") == "1":
            super().log_message(fmt, *args)

    # ------------------------------------------------------------ 工具方法
    def _send_json(self, http_status, code, msg, data=None):
        raw = json.dumps({"code": code, "msg": msg, "data": data},
                         ensure_ascii=False).encode("utf-8")
        self.send_response(http_status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, content):
        raw = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            value = json.loads(raw.decode("utf-8"))
            return value if isinstance(value, dict) else {}
        except Exception:
            return {}

    def _auth(self):
        """从 Authorization: Bearer xxx 里取当前登录用户，失败返回 None。"""
        header = self.headers.get("Authorization") or ""
        if not header.startswith("Bearer "):
            return None
        token = header[7:].strip()
        info = _state["tokens"].get(token)
        if not info or info["expire"] < time.time():
            return None
        return info["username"]

    def _require_auth(self):
        user = self._auth()
        if user is None:
            self._send_json(401, 401, "未登录或登录已过期")
        return user

    # ------------------------------------------------------------ 路由
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "static", "index.html")
            try:
                with open(html_path, encoding="utf-8") as fh:
                    self._send_html(fh.read())
            except OSError:
                self._send_json(500, 500, "页面文件缺失")
            return
        if path == "/api/orders":
            self._list_orders()
            return
        match = re.fullmatch(r"/api/orders/(\d+)", path)
        if match:
            self._order_detail(int(match.group(1)))
            return
        self._send_json(404, 404, "接口不存在")

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/login":
            self._login()
        elif path == "/api/orders":
            self._create_order()
        elif path == "/api/reset":
            reset_data()
            self._send_json(200, 200, "数据已重置", {"total": len(_state["orders"])})
        else:
            self._send_json(404, 404, "接口不存在")

    def do_PATCH(self):
        match = re.fullmatch(r"/api/orders/(\d+)/status", urlparse(self.path).path)
        if match:
            self._change_status(int(match.group(1)))
        else:
            self._send_json(404, 404, "接口不存在")

    def do_DELETE(self):
        match = re.fullmatch(r"/api/orders/(\d+)", urlparse(self.path).path)
        if match:
            self._delete_order(int(match.group(1)))
        else:
            self._send_json(404, 404, "接口不存在")

    # ------------------------------------------------------------ 业务实现
    def _login(self):
        body = self._read_json()
        username = str(body.get("username") or "").strip()
        password = str(body.get("password") or "").strip()
        if not username or not password:
            return self._send_json(400, 400, "用户名和密码不能为空")
        user = USERS.get(username)
        if not user or user["password"] != password:
            return self._send_json(401, 401, "用户名或密码错误")
        token = uuid.uuid4().hex
        with _lock:
            _state["tokens"][token] = {"username": username, "expire": time.time() + 1800}
        self._send_json(200, 200, "登录成功", {
            "token": token, "username": username,
            "role": user["role"], "name": user["name"], "expires_in": 1800,
        })

    def _list_orders(self):
        user = self._require_auth()
        if user is None:
            return
        q = parse_qs(urlparse(self.path).query)
        page_raw = (q.get("page") or ["1"])[0]
        size_raw = (q.get("size") or ["10"])[0]
        try:
            page = int(page_raw)
        except ValueError:
            return self._send_json(400, 400, "page 必须是整数")
        try:
            size = int(size_raw)
        except ValueError:
            return self._send_json(400, 400, "size 必须是整数")
        if page < 1:
            return self._send_json(400, 400, "page 必须大于等于 1")
        # 【BUG-001】需求要求 size 在 1~50 之间；未修复时漏掉了这段校验
        if FIX_BUGS and not (1 <= size <= 50):
            return self._send_json(400, 400, "size 必须在 1~50 之间")

        with _lock:
            rows = [dict(o) for o in _state["orders"]]
            role = USERS[user]["role"]
            if role != "admin":
                rows = [o for o in rows if o["created_by"] == user]

            status_filter = (q.get("status") or [""])[0].strip()
            if status_filter:
                if status_filter not in VALID_STATUS:
                    return self._send_json(400, 400, "status 参数非法")
                rows = [o for o in rows if o["status"] == status_filter]

            keyword = (q.get("keyword") or [""])[0].strip()
            if keyword:
                if FIX_BUGS:
                    k = keyword.lower()
                    rows = [o for o in rows
                            if k in o["title"].lower() or k in o["device_no"].lower()]
                else:
                    # 【BUG-002】需求要求「忽略大小写」，未修复时是大小写敏感比较
                    rows = [o for o in rows
                            if keyword in o["title"] or keyword in o["device_no"]]

            rows.sort(key=lambda o: o["id"], reverse=True)
            total = len(rows)
            pages = math.ceil(total / size) if size > 0 else 0
            start = (page - 1) * size
            page_rows = rows[start:start + size] if size > 0 else []

        self._send_json(200, 200, "ok", {
            "total": total, "page": page, "size": size,
            "pages": pages, "list": page_rows,
        })

    def _order_detail(self, order_id):
        user = self._require_auth()
        if user is None:
            return
        with _lock:
            order = find_order(order_id)
            if not order:
                return self._send_json(404, 404, "工单不存在")
            if USERS[user]["role"] != "admin" and order["created_by"] != user:
                return self._send_json(403, 403, "无权查看该工单")
            self._send_json(200, 200, "ok", dict(order))

    def _create_order(self):
        user = self._require_auth()
        if user is None:
            return
        body = self._read_json()
        device_no = str(body.get("device_no") or "").strip()
        title = str(body.get("title") or "").strip()
        priority = str(body.get("priority") or "").strip()
        description = str(body.get("description") or "").strip()
        if not DEVICE_NO_PATTERN.fullmatch(device_no):
            return self._send_json(400, 400, "device_no 格式应为 DEV-加4位数字")
        if not (1 <= len(title) <= 50):
            return self._send_json(400, 400, "title 长度须在 1~50 之间")
        if priority not in VALID_PRIORITY:
            return self._send_json(400, 400, "priority 只能是 low/mid/high")
        if len(description) > 200:
            return self._send_json(400, 400, "description 不能超过 200 字")
        with _lock:
            order = {
                "id": _state["next_id"], "device_no": device_no, "title": title,
                "priority": priority, "description": description,
                "status": "open", "created_by": user,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            _state["next_id"] += 1
            _state["orders"].append(order)
        self._send_json(201, 201, "创建成功", dict(order))

    def _change_status(self, order_id):
        user = self._require_auth()
        if user is None:
            return
        target = str(self._read_json().get("status") or "").strip()
        if target not in ("processing", "closed"):
            return self._send_json(400, 400, "目标状态非法")
        with _lock:
            order = find_order(order_id)
            if not order:
                return self._send_json(404, 404, "工单不存在")
            if USERS[user]["role"] != "admin" and order["created_by"] != user:
                return self._send_json(403, 403, "无权修改该工单")
            if target not in ALLOWED_TRANSITIONS.get(order["status"], []):
                return self._send_json(400, 400,
                                       "不允许从 %s 变更为 %s" % (order["status"], target))
            order["status"] = target
            order["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._send_json(200, 200, "状态更新成功", dict(order))

    def _delete_order(self, order_id):
        user = self._require_auth()
        if user is None:
            return
        with _lock:
            order = find_order(order_id)
            if not order:
                return self._send_json(404, 404, "工单不存在")
            # 【BUG-003】需求要求「仅管理员可删除」；未修复时漏掉了角色校验
            if FIX_BUGS and USERS[user]["role"] != "admin":
                return self._send_json(403, 403, "只有管理员可以删除工单")
            _state["orders"].remove(order)
            self._send_json(200, 200, "删除成功", {"id": order_id})


def main():
    print("设备巡检工单系统（被测系统）已启动")
    print("  页面:   http://%s:%d/" % (HOST, PORT))
    print("  接口:   http://%s:%d/api/..." % (HOST, PORT))
    print("  缺陷已修复: %s" % ("是 (FIX_BUGS=1)" if FIX_BUGS else "否"))
    print("  Ctrl+C 停止；数据每次启动或调用 /api/reset 都会重置")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
