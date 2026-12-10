# -*- coding: utf-8 -*-
"""Markdown 渲染：页面清单 + 每帧一小节（供 MD ↔ CSV 一致性核对）。"""
import engine as E
from kitlib import tables as T


def md_head():
    L = ["# 工作台外壳原型 · 页面清单与字段说明（全部虚构）", "",
         "> 本文件是原型的画板清单，供买家核对 16 帧是否齐备；",
         "> 可点击原型见 `index.html`，交互与三态说明见 `INTERACTION.md`，",
         "> 截图见 `docs/shots/`（16 帧，真实浏览器渲染，1440×900）。", "",
         "## 一、画板清单（16 帧，含页面编号）", ""]
    L += T.grid(["序号", "页面编号", "画板名称", "路由", "角色", "异常码"],
                [[i + 1, f["frame_id"], f["frame_title"], f["route"],
                  f["role"], f["error_code"] or "—"] for i, f in enumerate(E.FRAMES)])
    L += ["", "## 二、一级导航（工单点名 9 项，员工角色逐字）", ""]
    L += T.grid(["序号", "导航项", "员工角色", "业务员角色"],
                [[i + 1, n, "有", "有" if n in E.NAV_SALESMAN else "无"] for i, n in enumerate(E.NAV_ALL)])
    L += ["", "> 员工 9 项 / 业务员 %d 项；业务员导航是员工的子集，"
          "切换后减少的项恰为：%s。" % (len(E.NAV_SALESMAN), " / ".join(E.nav_diff("员工", "业务员")[0])), "",
          "## 三、顶栏 4 项", ""]
    L += T.grid(["序号", "项", "说明"], [
        [1, "站点切换", "下拉选择站点，全部以「示例」开头"],
        [2, "全局搜索", "跨会员/SOP/商机搜索"],
        [3, "消息铃铛", "带未读数，本次未读数 = %d" % E.UNREAD],
        [4, "头像菜单", "含当前角色、角色切换（双角色时）、退出登录"],
    ])
    L += ["", "## 四、异常页（4 张）", ""]
    L += T.grid(["页面", "错误标识", "标题", "按钮动作", "是否 HTTP 三位码"],
                [[e["id"], e["code"], e["title"], e["action"],
                  "是" if E.is_http_code(e["id"]) else "否（网络层错误）"] for e in E.ERROR_PAGES])
    L += ["", "> 按钮动作只允许「返回」或「重试」两项（工单原文「各有返回或重试按钮」）。", "",
          "## 五、三态模板", ""]
    L += T.grid(["状态", "关键元素", "硬阈值"], [
        ["表格空态", "插画占位 + 引导按钮「%s」" % E.TPL_EMPTY["guide"], "不得出现「重试」"],
        ["骨架屏加载态", "骨架行 + 加载提示", "骨架行 ≥6，数据行 = 0"],
        ["接口报错态", "错误编号「%s」+ 错误说明 + 重试" % E.TPL_ERROR["error_code"], "不得出现空态文案"],
    ])
    L += ["", "## 六、登录与账号", ""]
    L += T.grid(["项", "值"], [
        ["登录入口", "账号密码登录 / 企业微信扫码登录（两种）"],
        ["图形验证码", "4 位字符"],
        ["失败锁定", "连续失败 %d 次锁定 %d 分钟；第 %d 次提示剩余 1 次"
         % (E.LOCK_THRESHOLD, E.LOCK_MINUTES, E.LOCK_THRESHOLD - 1)],
        ["可切换角色的账号", "、".join(a["name"] for a in E.ACCOUNTS if set(E.ROLES).issubset(set(a["roles"])))],
        ["单角色账号（边界）", "、".join(a["name"] for a in E.ACCOUNTS if not set(E.ROLES).issubset(set(a["roles"])))],
    ])
    L += ["", "## 七、逐帧明细", ""]
    return L


def md_section(c):
    L = ["### %s（%s）" % (c["frame_title"], c["frame_id"]), "",
         "| 项 | 值 |", "| --- | --- |",
         "| 路由 | %s |" % c["route"],
         "| 角色 | %s |" % c["role"],
         "| 返回按钮 | %s |" % (c["has_back"] or "—"),
         "| 重试按钮 | %s |" % (c["has_retry"] or "—"),
         "| 错误标识 | %s |" % (c["error_code"] or "—"),
         "| 归属 AC | %s |" % " / ".join(E.cats_of(c)), "",
         "结果：页面编号 **%s** / 路由 **%s** / 角色 **%s** / 归属 **%s**"
         % (c["frame_id"], c["route"], c["role"], " / ".join(E.cats_of(c))), ""]
    return L
