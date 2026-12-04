# -*- coding: utf-8 -*-
"""token 鉴权演示：登录 → 无 token → 合法 token → 伪造 token，输出 200 / 401 / 200 / 401（BR-01、BR-07）。

运行前先启动被测系统：python 02_被测系统/server.py
运行：python demo_token.py
"""
import requests

BASE = "http://127.0.0.1:5001"

# trust_env=False：绕开系统代理，否则本机请求可能被拦成 502
s = requests.Session()
s.trust_env = False

# ① 登录：服务器在响应里发回一张通行证
resp = s.post(BASE + "/api/login",
              json={"username": "engineer", "password": "eng123"}, timeout=5)
token = resp.json()["data"]["token"]
print("① 登录成功，服务器发来通行证：")
print("   token =", token)
print("   同时还给了 role =", resp.json()["data"]["role"],
      "，name =", resp.json()["data"]["name"])

# ② 不带通行证去查列表
resp = s.get(BASE + "/api/orders", timeout=5)
print("② 不带通行证查列表 ->", resp.status_code, "|", resp.json()["msg"])

# ③ 带上通行证（放在「请求头」里，写法固定：Bearer + 空格 + token）
headers = {"Authorization": "Bearer " + token}
resp = s.get(BASE + "/api/orders", headers=headers, timeout=5)
print("③ 带通行证查列表 ->", resp.status_code,
      "| 看得见的工单", resp.json()["data"]["total"], "条")

# ④ 编一张假通行证
resp = s.get(BASE + "/api/orders",
             headers={"Authorization": "Bearer fake-token-000"}, timeout=5)
print("④ 用假通行证查列表 ->", resp.status_code, "|", resp.json()["msg"])

print()
print("结论：除了登录 /api/login 和重置 /api/reset，")
print("      每个接口都要在请求头带 Authorization: Bearer <token>（BR-01）。")
print("      浏览器里这一步由网页 JS 自动做，所以页面上你看不见 token；")
print("      写自动化脚本时必须自己做，否则一律 401。")
