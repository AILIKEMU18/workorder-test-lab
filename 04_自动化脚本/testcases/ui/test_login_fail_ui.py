# -*- coding: utf-8 -*-
r"""TC_UI_004：用户名正确、密码少输一位 → 应登录失败。

UI 冒烟用例：用 Selenium 模拟登录操作，断言页面提示与页面状态。
与其他 UI 用例一样默认跳过，设置 RUN_UI=1 后执行（Windows PowerShell）：
    $env:RUN_UI = "1"
    python -m pytest testcases\ui\test_login_fail_ui.py -v
"""
import os

import pytest

# selenium 相关的 import 故意放在函数里面：
# 这样即使某个环境没装 selenium，全量 pytest 也只是 skip，不会在收集阶段就报错。
RUN_UI = os.environ.get("RUN_UI") == "1"

pytestmark = pytest.mark.skipif(
    not RUN_UI,
    reason="UI 用例默认跳过；单独跑时设 RUN_UI=1，并用 Windows PowerShell",
)


def test_001_password_missing_one_char():
    """用户名 engineer 正确、密码 eng12 少一位 → 页面提示「登录失败：用户名或密码错误」"""
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.edge.options import Options
    from selenium.webdriver.support.ui import WebDriverWait

    # ① 准备浏览器。headless = 不弹出窗口，跑得更快，也不会挡住你干别的事
    options = Options()
    options.add_argument("--headless=new")
    wd = webdriver.Edge(options=options)

    try:
        wd.get("http://127.0.0.1:5001/")

        # ② 给输入：send_keys 就是「往输入框打字」，它没有返回值，别写成 element = ...
        wd.find_element(By.ID, "username").send_keys("engineer")
        wd.find_element(By.ID, "password").send_keys("eng12")   # 正确是 eng123，故意少一位
        wd.find_element(By.ID, "login-btn").click()             # 页面上是连字符 -，不是下划线 _

        # ③ 拿结果：登录是异步请求，要等提示文字真的被填进来，
        #    否则元素虽在、text 却是空的，断言会莫名其妙失败
        msg = WebDriverWait(wd, 5).until(
            lambda d: d.find_element(By.ID, "msg").text)

        # ④ 断言：用 in 判断更稳（提示文案以后加个标点也不会误报）
        assert "登录失败" in msg
        assert "用户名或密码错误" in msg
    finally:
        wd.quit()   # 不管通过还是失败都关掉浏览器，否则后台残留一堆进程
