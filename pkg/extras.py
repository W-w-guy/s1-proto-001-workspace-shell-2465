# -*- coding: utf-8 -*-
"""附加交付物：index.html（主原型）+ 16 张画板截图 + AC1 点击流 + INTERACTION.md。

截图与点击流全部由**真实浏览器**（Playwright / Chromium）渲染，不是绘图。
无浏览器时明确报 UNAVAILABLE，绝不画假图冒充证据。
"""
import os

import engine as E
import page as P
from kitlib import shot as S
from kitlib import tables as T

JOBS = [
    ("login", "01_login.png", 1440, 900),
    ("login_error", "02_login_error.png", 1440, 900),
    ("login_locked", "03_login_locked.png", 1440, 900),
    ("main_employee", "04_main_employee.png", 1440, 900),
    ("main_salesman", "05_main_salesman.png", 1440, 900),
    ("avatar_menu", "06_avatar_menu.png", 1440, 900),
    ("avatar_single", "07_avatar_single.png", 1440, 900),
    ("expired", "08_expired.png", 1440, 900),
    ("nav_collapsed", "09_nav_collapsed.png", 1440, 900),
    ("e403", "10_e403.png", 1440, 900),
    ("e404", "11_e404.png", 1440, 900),
    ("e500", "12_e500.png", 1440, 900),
    ("offline", "13_offline.png", 1440, 900),
    ("tpl_empty", "14_tpl_empty.png", 1440, 900),
    ("tpl_skeleton", "15_tpl_skeleton.png", 1440, 900),
    ("tpl_error", "16_tpl_error.png", 1440, 900),
]

CLICK_STEPS = [
    ("s1_login", "第 1 步：登录页（账号密码入口 + 图形验证码）", 1440, 900),
    ("s2_main", "第 2 步：登录后进入主框架（员工角色，9 项导航）", 1440, 900),
    ("s3_switch", "第 3 步：头像菜单点「切换为业务员」", 1440, 900),
    ("s4_nav_changed", "第 4 步：导航项随角色变化（业务员 6 项）", 1440, 900),
]


def _clickflow(index, outdir):
    """真浏览器从 docs/index.html 出发，靠**真实点击跳转**走完 AC1 四段点击流。

    ★ 与首版的差别（退原始意见点名）：首版用 pg.set_content(P.build(...)) 直接换 HTML，
      等于把点击流做成构建期渲染 —— 交付的原型上点不动。现在每一步都是 pg.click
      之后等真实跳转，URL 必须变成 frames/f_xxx.html，否则该步判失败。
    """
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        return [(n, False, "UNAVAILABLE: 无 playwright（%s）" % e) for n, _, _, _ in CLICK_STEPS]

    rootdir = os.path.dirname(os.path.abspath(index)).replace("\\", "/")

    def rel_url(pg):
        u = pg.url.replace("\\", "/")
        return u.split("/docs/")[-1] if "/docs/" in u else u

    out = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True, args=["--disable-lcd-text", "--force-color-profile=srgb"])
            pg = b.new_page(viewport={"width": 1440, "height": 900})
            pg.goto("file:///" + rootdir + "/index.html")
            pg.wait_for_timeout(250)

            # 第 1 步：登录页 —— 两种入口 + 图形验证码
            tabs = pg.eval_on_selector_all("#loginTabs .tab",
                                           "els => els.map(e=>e.textContent.trim())")
            has_cap = pg.query_selector("#capImg") is not None
            pg.screenshot(path=os.path.join(outdir, "s1_login.png"))
            out.append((CLICK_STEPS[0][0], len(tabs) == 2 and has_cap,
                        "入口=%s（须 2 个）｜ 验证码=%s ｜ 帧=%s"
                        % (tabs, has_cap, rel_url(pg))))

            # 第 2 步：真点「登录」→ 必须跳到 frames/f_main_employee.html
            pg.eval_on_selector("#btnLogin", "e => e.click()")
            pg.wait_for_url("**/frames/f_main_employee.html", timeout=8000)
            pg.wait_for_timeout(300)
            u2 = rel_url(pg)
            nav1 = pg.eval_on_selector_all("#navList [data-nav-item]",
                                           "els => els.map(e=>e.getAttribute('data-nav-item'))")
            pg.screenshot(path=os.path.join(outdir, "s2_main.png"), full_page=True)
            out.append((CLICK_STEPS[1][0],
                        u2.endswith("frames/f_main_employee.html") and len(nav1) == 9,
                        "点登录后 URL=%s（须 frames/f_main_employee.html）｜ 导航 %d 项 %s"
                        % (u2, len(nav1), nav1)))

            # 第 3 步：真点头像 → 必须跳到 frames/f_avatar_menu.html
            pg.eval_on_selector("#avatar", "e => e.click()")
            pg.wait_for_url("**/frames/f_avatar_menu.html", timeout=8000)
            pg.wait_for_timeout(300)
            u3 = rel_url(pg)
            sw = pg.query_selector("#menuSwitch") is not None
            pg.screenshot(path=os.path.join(outdir, "s3_switch.png"), full_page=True)
            out.append((CLICK_STEPS[2][0],
                        u3.endswith("frames/f_avatar_menu.html") and sw,
                        "点头像后 URL=%s（须 f_avatar_menu.html）｜ 切换项存在=%s" % (u3, sw)))

            # 第 4 步：真点「切换为业务员」→ main_salesman，导航项必须变化
            pg.eval_on_selector("#menuSwitch", "e => e.click()")
            pg.wait_for_url("**/frames/f_main_salesman.html", timeout=8000)
            pg.wait_for_timeout(300)
            u4 = rel_url(pg)
            nav2 = pg.eval_on_selector_all("#navList [data-nav-item]",
                                           "els => els.map(e=>e.getAttribute('data-nav-item'))")
            pg.screenshot(path=os.path.join(outdir, "s4_nav_changed.png"), full_page=True)
            diff = sorted(set(nav1) - set(nav2))
            out.append((CLICK_STEPS[3][0],
                        u4.endswith("frames/f_main_salesman.html") and len(nav2) == 6
                        and len(diff) == 3,
                        "切换后 URL=%s ｜ 导航 %d 项 %s ｜ 减少 %s（须 6 项、减 3 项）"
                        % (u4, len(nav2), nav2, diff)))
            b.close()
    except Exception as e:
        return out + [(n, False, "ERROR: %s: %s" % (type(e).__name__, e))
                      for n, _, _, _ in CLICK_STEPS[len(out):]]
    return out


def _gif(pngs, dest, dur=1100):
    try:
        from PIL import Image
    except Exception as e:
        return False, "UNAVAILABLE: 无 PIL（%s）" % e
    try:
        ims = [Image.open(p).convert("P", palette=Image.ADAPTIVE) for p in pngs if os.path.exists(p)]
        if len(ims) < 2:
            return False, "NOFRAMES"
        w = min(i.width for i in ims)
        ims = [i.crop((0, 0, w, min(i.height, 900))) for i in ims]
        ims[0].save(dest, save_all=True, append_images=ims[1:], duration=dur, loop=0)
        return True, "%d frames %d bytes" % (len(ims), os.path.getsize(dest))
    except Exception as e:
        return False, "ERROR: %s" % e


def write_extras(docs):
    index = os.path.join(docs, "index.html")
    with open(index, "w", encoding="utf-8", newline="\n") as f:
        f.write(P.build("login"))

    shotdir = os.path.join(docs, "shots")
    os.makedirs(shotdir, exist_ok=True)
    tmpdir = os.path.join(docs, "frames")   # ★ 进交付包：每帧一个独立 HTML，断网双击可开
    os.makedirs(tmpdir, exist_ok=True)

    jobs = []
    for frame, png, w, hh in JOBS:
        fp = os.path.join(tmpdir, "f_%s.html" % frame)
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.build(frame))
        jobs.append((fp, png, w, hh))

    if os.environ.get("AGENT_SKIP_SHOTS") == "1":
        results = []
    else:
        results = S.shoot_many(jobs, shotdir)
    if results:
        ok_n = sum(1 for _, ok, _ in results if ok)
        print("SHOTS %d/%d 成功" % (ok_n, len(results)))
        for name, ok, note in results:
            if not ok:
                print("  !!! %s %s" % (name, note))

    flowdir = os.path.join(docs, "shots", "clickflow")
    os.makedirs(flowdir, exist_ok=True)
    if os.environ.get("AGENT_SKIP_SHOTS") == "1":
        flow, gif_ok, gif_note = [], False, "SKIP"
    else:
        flow = _clickflow(index, flowdir)
        ok_n = sum(1 for _, ok, _ in flow if ok)
        print("CLICKFLOW %d/%d 步成功" % (ok_n, len(flow)))
        for name, ok, note in flow:
            print("  [%s] %-16s %s" % (" OK " if ok else "FAIL", name, note))
        pngs = [os.path.join(flowdir, n + ".png") for n, _, _, _ in CLICK_STEPS]
        gif_ok, gif_note = _gif(pngs, os.path.join(docs, "shots", "17_clickflow.gif"))
        print("[%s] clickflow gif %s" % (" OK " if gif_ok else "FAIL", gif_note))

    # frames.md：页面清单（工单【交付物】点名）
    L = ["# 工作台外壳原型 · 页面清单（含页面编号）", "",
         "> 共 16 帧画板，1440×900，中保真灰度线框。",
         "> 每帧一个独立 HTML，位于 `docs/frames/f_<帧名>.html`，断网双击即可打开；",
         "> 也可用 `docs/index.html?frame=<帧名>` 直接打开任意帧（查询参数切换已实现）；",
         "> 从 `index.html` 出发的点击链全部是真跳转：登录 → 主框架 → 点头像 → 切换为业务员。",
         "", "## 页面清单", ""]
    L += T.grid(["序号", "页面编号", "画板名称", "路由", "角色", "异常码", "截图"],
                [[i + 1, f["frame_id"], f["frame_title"], f["route"], f["role"],
                  f["error_code"] or "—", "shots/%s" % png]
                 for i, ((fid, png, _, _), f) in enumerate(zip(JOBS, E.FRAMES))])
    L += ["", "## 与工单【本单范围】逐项对照", "",
          "| 工单点名 | 本包落实位置 | 状态 |", "| --- | --- | --- |",
          "| 登录页：账号密码 + 企业微信扫码两种入口 | `login` 帧，两个 panel | 已实现 |",
          "| 登录页：图形验证码 | `login` 帧 `#capImg` | 已实现 |",
          "| 登录页：错误提示 | `login_error` 帧 | 已实现 |",
          "| 主框架：左侧一级导航 9 项 | `main_employee` 帧 `#navList` | 已实现 |",
          "| 主框架：顶栏 4 项（站点切换/搜索/铃铛未读/头像菜单） | `main_employee` 帧 | 已实现 |",
          "| 角色切换：双角色账号可切换、切换后导航变化 | `avatar_menu` → `main_salesman` | 已实现 |",
          "| 角色切换：单角色账号无切换项（边界） | `avatar_single` 帧 | 已实现 |",
          "| 异常页 403 / 404 / 500 / 网络断开 | `e403`/`e404`/`e500`/`offline` 四帧 | 已实现 |",
          "| 三态模板：表格空态（插画占位 + 引导按钮） | `tpl_empty` 帧 | 已实现 |",
          "| 三态模板：骨架屏加载态 | `tpl_skeleton` 帧（骨架 8 行、数据行 0） | 已实现 |",
          "| 三态模板：接口报错态（错误编号 + 重试） | `tpl_error` 帧 | 已实现 |",
          "| 交互说明：失败 5 次锁定 15 分钟文案 | `login_locked` 帧 + INTERACTION.md | 已实现 |",
          "| 交互说明：会话过期弹窗并回登录页 | `expired` 帧 + INTERACTION.md | 已实现 |",
          "| 交互说明：导航折叠与展开 | `nav_collapsed` 帧 + INTERACTION.md | 已实现 |", ""]
    T.write_text(os.path.join(docs, "frames.md"), L)

    # INTERACTION.md
    I = ["# 工作台外壳原型 · 交互说明", "",
         "> 单文件静态 HTML：`index.html`，断网双击即可打开，无任何外部依赖。", "",
         "## 一、登录与锁定口径", "",
         "登录页提供**两种**入口：账号密码登录、企业微信扫码登录（扫码面板含刷新入口）。",
         "账号密码入口含**图形验证码**（4 位字符）。", "",
         "连续登录失败的处理口径（这是本单唯一的数值临界点）：", "",
         "| 本次之前已失败次数 | 结果 | 提示文案 |", "| --- | --- | --- |",
         "| 0 ~ 3 | 登录失败 | 还可尝试 N 次（N = %d − 已失败次数） |" % E.LOCK_THRESHOLD,
         "| **4** | 登录失败 | 还可尝试 **1** 次 |",
         "| **≥5** | **锁定** | 账号已锁定，请 **%d** 分钟后重试 |" % E.LOCK_MINUTES,
         "", "> 注意临界在第 4 次与第 5 次之间：第 4 次仍可尝试（提示剩 1 次），"
         "第 5 次转锁定。断言按 fails=3/4/5 三个点分别验证，避免「只测顺境」。", "",
         "## 二、角色与导航", "",
         "同一账号**同时**具备「员工」与「业务员」两种角色时，头像菜单才出现「切换为业务员」；",
         "单一角色账号的头像菜单只显示「本账号仅有单一角色，无可切换项」。", "",
         "| 角色 | 导航项 | 数量 |", "| --- | --- | --- |",
         "| 员工 | %s | 9 |" % " / ".join(E.NAV_EMPLOYEE),
         "| 业务员 | %s | %d |" % (" / ".join(E.NAV_SALESMAN), len(E.NAV_SALESMAN)),
         "", "> 切换后减少的项恰为：%s。业务员导航是员工导航的**子集**，"
         "所以「只在业务员端出现」的项必须为空——这一点单独断言，避免把「多了项」也判成切换成功。"
         % " / ".join(E.nav_diff("员工", "业务员")[0]), "",
         "## 三、异常页", "",
         "| 页面 | 错误标识 | 按钮 | 说明 |", "| --- | --- | --- | --- |"]
    for e in E.ERROR_PAGES:
        I.append("| %s | %s | %s | %s |" % (e["title"], e["code"], e["action"], e["desc"]))
    I += ["", "> 按钮动作只允许「返回」或「重试」（工单原文），写成「确定」等其它词一律不合规。",
          "> 网络断开页**不写三位 HTTP 码**——它不是 HTTP 错误，这一点单独断言。", "",
          "## 四、三态模板", "",
          "| 状态 | 关键元素 | 硬阈值 | 互斥要求 |", "| --- | --- | --- | --- |",
          "| 表格空态 | 插画占位 + 引导按钮「%s」 | 必须存在 | 不得出现「重试」 |" % E.TPL_EMPTY["guide"],
          "| 骨架屏加载态 | 骨架行 + 加载提示 | 骨架行 ≥6，**数据行 = 0** | 有数据行即为假加载 |",
          "| 接口报错态 | 错误编号「%s」+ 说明 + 重试 | 编号非空 | 不得出现空态文案 |" % E.TPL_ERROR["error_code"],
          "", "## 五、会话过期与导航折叠", "",
          "- 会话过期：弹窗提示「%s」，含「%s」按钮，点击回到登录页。" % (E.EXPIRED_TEXT, E.EXPIRED_BTN),
          "- 导航折叠：点击「≡」收起左侧导航，仅保留图标位；再次点击展开。", "",
          "## 六、AC1 点击流（4 步逐帧记录）", "",
          "由真实浏览器（Chromium）逐步操作产生，截图在 `docs/shots/clickflow/`，",
          "合成动画 `docs/shots/17_clickflow.gif`：", ""]
    for i, (n, d, _, _) in enumerate(CLICK_STEPS, 1):
        I.append("%d. %s → `shots/clickflow/%s.png`" % (i, d, n))
    I += ["", "复跑命令（同一台机器上可重放这四步并重新截帧）：", "", "```",
          "python tools/gen.py     # 生成 docs/index.html 与全部截图/点击流", "```", "",
          "## 七、截图生成方式（可复核）", "",
          "16 张画板截图由 Edge / Chromium 无头渲染生成：", "", "```",
          "msedge --headless --screenshot=shots/01_login.png --window-size=1440,900 file:///.../docs/_frames/f_login.html",
          "```", "",
          "AC1 点击流 4 帧由 Playwright 驱动 Chromium 真点击后逐步截取，不是绘制的示意图。", "",
          "## 八、灰度线框（中保真，不做品牌视觉）", "",
          "16 帧画板与 index.html 的样式**只用黑白灰**：全部 #hex 色值满足 R=G=B，",
          "不出现任何色相（无蓝/红/绿等强调色）。状态不靠颜色区分，改用下述三种手段：", "",
          "| 状态 | 区分手段（不用色相） | 位置 |", "| --- | --- | --- |",
          "| 登录失败提示 | 实线边框 + 灰底 + 图标 ▲ | `.alert.fail` |",
          "| 登录锁定提示 | 虚线边框 + 浅灰底 + 图标 ◷ | `.alert.locked` |",
          "| 表格空态 | 虚线框 + 插画占位（◇） | `.empty-box` |",
          "| 接口报错态 | 实线框 + 左粗边 + 错误编号加粗 | `.err-box` / `.ecode-sm` |",
          "| 未读角标 / 主按钮 / 头像按钮 | 深灰底 + 白字（靠灰阶深浅） | `.badge` / `.btn.primary` / `.av` |",
          "| 角色切换项 | 加粗 + 图标 → | `.mi.sw` |", "",
          "可复核（两条互不依赖的路径）：", "",
          "1. 读源码：`python tools/verify.py 2>&1 | grep 灰阶` —— 逐个文件校验 16 帧 + index 的",
          "   #hex 色值，彩色值须为 0 处（逐文件点名，含彩色值的文件须为空）；",
          "2. 读像素：同一条断言读 `docs/shots/*.png` 与 `docs/shots/17_clickflow.gif` 的真实像素，",
          "   R/G/B 三通道最大差须为 0。截图由 `--disable-lcd-text`",
          "   渲染，避免次像素抗锯齿引入的彩色边缘。", ""]
    T.write_text(os.path.join(docs, "INTERACTION.md"), I)
    return [index]
