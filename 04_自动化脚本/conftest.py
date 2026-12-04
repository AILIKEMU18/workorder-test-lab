# -*- coding: utf-8 -*-
"""
conftest.py —— 企业框架里的「公共层」

为什么要有这个文件：
    用例里反复出现的东西（服务地址、登录、请求头、数据重置）统一放这里，
    pytest 会自动发现它并注入到用例里，用例本身只关心「测什么」。

对应用例里的三段式：
    resp = engineer.get("/api/orders")   # 发请求（地址/token/超时都由这里管）
    body = resp.json()                   # 取结果
    assert body["code"] == 200           # 下断言
"""
import os

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5001")


class ApiClient:
    """把「拼地址 + 带请求头 + 超时」收在一处，用例里只写 /api/xxx。

    这是企业框架里最常见的薄封装。你只要会用它提供的 4 个方法即可，
    不需要自己写类。
    """

    def __init__(self, session, base_url, headers=None):
        self.session = session
        self.base_url = base_url
        self.headers = headers or {}

    def request(self, method, path, **kwargs):
        kwargs.setdefault("timeout", 5)
        merged = dict(self.headers)
        merged.update(kwargs.pop("headers", {}) or {})
        return self.session.request(method, self.base_url + path,
                                    headers=merged, **kwargs)

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path, **kwargs):
        return self.request("POST", path, **kwargs)

    def patch(self, path, **kwargs):
        return self.request("PATCH", path, **kwargs)

    def delete(self, path, **kwargs):
        return self.request("DELETE", path, **kwargs)


@pytest.fixture(scope="session")
def base_url():
    """服务地址。换环境时只改环境变量 BASE_URL，不用动任何用例。"""
    return BASE_URL


@pytest.fixture(scope="session")
def session():
    """复用一条 HTTP 会话；trust_env=False 用来绕开系统代理（本机请求被拦成 502 的坑）。"""
    s = requests.Session()
    s.trust_env = False
    return s


@pytest.fixture(autouse=True)
def reset_data(session, base_url):
    """每条用例执行前重置数据 —— 企业里叫「用例独立性 / 测试数据准备」。

    autouse=True 表示所有用例自动生效，不需要在用例参数里写它。
    没有这一步，上一条用例新建的工单会污染下一条的断言。
    """
    resp = session.post(base_url + "/api/reset", timeout=5)
    assert resp.status_code == 200, "服务没启动？先在另一个终端运行 python server.py"
    return resp.json()


def _login(session, base_url, username, password):
    resp = session.post(base_url + "/api/login",
                        json={"username": username, "password": password}, timeout=5)
    assert resp.status_code == 200, "登录失败：%s" % resp.text
    return resp.json()["data"]["token"]


@pytest.fixture
def client(session, base_url, reset_data):
    """未登录客户端：测登录接口、测 401 未登录场景用。"""
    return ApiClient(session, base_url)


@pytest.fixture
def engineer(session, base_url, reset_data):
    """已登录的普通工程师客户端。"""
    token = _login(session, base_url, "engineer", "eng123")
    return ApiClient(session, base_url, {"Authorization": "Bearer " + token})


@pytest.fixture
def engineer2(session, base_url, reset_data):
    """已登录的另一名工程师，用于测「看不到他人数据」。"""
    token = _login(session, base_url, "engineer2", "eng456")
    return ApiClient(session, base_url, {"Authorization": "Bearer " + token})


@pytest.fixture
def admin(session, base_url, reset_data):
    """已登录的管理员客户端。"""
    token = _login(session, base_url, "admin", "admin123")
    return ApiClient(session, base_url, {"Authorization": "Bearer " + token})


# ---------------------------------------------------------------------------
# 新建工单 fixture：供查询与跨接口一致性用例复用
# ---------------------------------------------------------------------------
@pytest.fixture
def new_order(admin):
    
    resp = admin.post("/api/orders", json={"device_no":"DEV-1009","title":"巡检工单","priority":"high","description":"温度告警"})
    assert resp.status_code == 201,resp.text
    return resp.json()["data"]["id"]
  
    
    
