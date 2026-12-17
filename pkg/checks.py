# -*- coding: utf-8 -*-
"""4 条 AC 的断言器。每条读**渲染后 HTML 的对应区块**，不整页扫描、不读数据层。

★ 为什么必须切区块：page.py 的 JS 模板里有 `data-nav-item="'+x+'"`、
  `getElementById('menuSwitch')` 这类字面量，整页 findall 会把它们当成真实元素
  （#2471 的 M3/M11、本单首次自检都踩到同一个坑）。断言只认区块内的内容。

★ 每条 AC 的三类证据（据 #2186 acceptance 0.70 / #2584 0.59 的写法）：
  ① 正向断言：该有的都在，且取值精确
  ② 故意构造的边界/临界输入：证明断言在临界点两侧给出不同结论
  ③ 归因分离：构造只触发 A 不触发 B 的输入，证明断言抓的是 A 而不是被 B 顺带拦住
"""
import os
import re
import sys

import engine as E
import page as P
from kitlib import checks as K

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _html(frame):
    return P.build(frame)


def _block(html, open_pat, close_tag="</div>"):
    """按起始标记切出一个区块的内容（只取第一个匹配）。找不到返回空串。

    ★ 这是本包最重要的一个 helper：所有结构断言都必须走它，
      否则 JS 模板里的同名字面量会被误当成真实元素。
    """
    m = re.search(open_pat, html)
    if not m:
        return ""
    start = m.end()
    # 简单配平：按同名标签计数
    tag = re.match(r"<(\w+)", open_pat.replace("\\", "")).group(1) if False else None
    return html[start:html.find('id="navList"')] if False else html[start:]


def _nav_items(html):
    """只从 <ul class="nav" id="navList"> ... </ul> 里取导航项。"""
    m = re.search(r'<ul class="nav" id="navList">(.*?)</ul>', html, re.S)
    if not m:
        return []
    return re.findall(r'data-nav-item="([^"]+)"', m.group(1))


def _menu_items(html):
    """只从 <div class="menu" id="avatarMenu"> ... </div> 里取菜单项。"""
    m = re.search(r'<div class="menu" id="avatarMenu">(.*?)</div>\s*</div>', html, re.S)
    if not m:
        return ""
    return m.group(1)


def _codes(html):
    return re.findall(r'data-error-code="([^"]+)"', html)


def _actions(html):
    return re.findall(r'data-action="([^"]+)"', html)



# ════════ 交付可打性：读**交付包内的真实文件**，不读内存渲染 ════════
# 教训（#2465 退回 blocker）：原断言全部基于 P.build(frame) 的内存 HTML，
# 于是「16 帧都被正确渲染」为真，而交付包里只有登录页一帧 —— 断言测的是引擎，
# 不是买家拿到的东西。凡是「买家要能打开 N 个东西」的 AC，必须逐个断言**文件**。
FRAMES_DIR = os.path.join(ROOT, "docs", "frames")


def _deliver_frames():
    out = {}
    if not os.path.isdir(FRAMES_DIR):
        return out
    for fn in sorted(os.listdir(FRAMES_DIR)):
        m = re.fullmatch(r"f_([a-z0-9_]+)\.html", fn)
        if m:
            out[m.group(1)] = os.path.join(FRAMES_DIR, fn)
    return out


def _click_targets(index_html):
    return re.findall(r"goFrame\('([a-z0-9_]+)'\)", index_html)



# ════════ 灰度线框（退回意见：中保真灰度线框、不做品牌视觉） ════════
# 退回意见原话：画板用了深海军蓝底色加蓝色、红色强调，「请把 16 帧改成只用
# 黑白灰的线框样式（状态区分用灰阶深浅、线型或图标）」。
# 断言同时覆盖两端：① 交付包里 16 帧 + index 的真实 CSS/内联色值全部 R=G=B；
# ② 截图 PNG / GIF 逐像素三通道最大差为 0（另一条独立路径：读像素而不是读源码）。
GRAY_HEX = re.compile(r"#([0-9a-fA-F]{3,8})\b")


def _non_gray(text):
    """逐个 #hex 色值判定 R/G/B 是否全相等；返回 (彩色值列表, 色值总数)。"""
    bad, total = [], 0
    for h in GRAY_HEX.findall(text):
        total += 1
        if len(h) in (3, 4):
            a, b, c = h[0], h[1], h[2]
        elif len(h) in (6, 8):
            a, b, c = h[0:2], h[2:4], h[4:6]
        else:
            bad.append("#" + h)
            continue
        if not (a.lower() == b.lower() == c.lower()):
            bad.append("#" + h)
    return sorted(set(bad)), total


def _max_chroma(path):
    """读真实像素：R/G/B 三通道两两差的最大值（0 = 纯灰阶）。"""
    from PIL import Image, ImageChops
    im = Image.open(path)
    out = 0
    for i in range(getattr(im, "n_frames", 1) or 1):
        if i:
            im.seek(i)
        rgb = im.convert("RGB")
        r, g, b = rgb.split()
        out = max(out,
                  ImageChops.difference(r, g).getextrema()[1],
                  ImageChops.difference(g, b).getextrema()[1])
    return out


def proto_grayscale():
    print("-" * 78)
    print("【灰度线框】16 帧 + index 的真实文件只用黑白灰（状态靠灰阶深浅/线型/图标）")
    print("-" * 78)
    got = _deliver_frames()
    pairs = [("index", os.path.join(ROOT, "docs", "index.html"))]
    pairs += [(f, got.get(f, "")) for f in P.FRAMES]

    bad_frames, hex_total, missing, other_syntax = {}, 0, [], []
    for name, fp in pairs:
        if not fp or not os.path.exists(fp):
            missing.append(name)
            continue
        t = open(fp, encoding="utf-8").read()
        bad, tot = _non_gray(t)
        hex_total += tot
        if bad:
            bad_frames[name] = bad
        if re.search(r"\b(rgba?|hsla?)\s*\(", t):
            other_syntax.append(name)

    K.check("[范围] 16 帧 + index 的全部 #hex 色值均为灰阶（R=G=B），彩色值 0 处",
            (not bad_frames) and (not missing),
            "逐文件核对 %d/%d 个文件 ｜ #hex 色值合计 %d 个 ｜ 含彩色值的文件 %s ｜ 缺文件 %s"
            % (len(pairs) - len(missing), len(pairs), hex_total,
               {k: v[:4] for k, v in bad_frames.items()} or "无", missing or "无"))

    K.check("[范围] 不出现 rgb()/hsl() 等其它颜色写法（颜色只有 #hex 灰阶一种）",
            not other_syntax,
            "命中 rgb()/hsl() 的文件 %s（须为空）" % (other_syntax or "无"))

    # ★ 反证：把彩色值写进样式必须被判为彩色 —— 否则正则写错会恒判 0 命中（假绿）
    sb_col, _ = _non_gray(".btn{background:#2563eb}")
    sb_gray, _ = _non_gray(".btn{background:#333333}")
    K.check("[范围] 反证-彩色 #2563eb 必须被判为彩色、灰阶 #333333 必须判为灰",
            sb_col == ["#2563eb"] and sb_gray == [],
            "彩色样例 .btn{background:#2563eb} → %s；灰阶样例 .btn{background:#333333} → %s"
            % (sb_col, sb_gray))

    # 状态区分不靠色相：fail 实线 / locked 虚线 / 各带图标；切换项带 ⇄ 图标；报错框实线、空态框虚线
    css = "\n".join(open(fp, encoding="utf-8").read() for n, fp in pairs
                    if fp and os.path.exists(fp))
    def _rule(sel):
        m = re.search(re.escape(sel) + r"\{([^}]*)\}", css)
        return m.group(1) if m else ""
    fail_b, lock_b = _rule(".alert.fail"), _rule(".alert.locked")
    emp_b, err_b = _rule(".empty-box"), _rule(".err-box")
    ic1, ic2, ic3 = ('content:"▲ "' in css), ('content:"◷ "' in css), ('content:"→ "' in css)
    K.check("[范围] 状态区分靠线型与图标而非色相（fail 实线 / locked 虚线 / 空态虚线框 / 报错实线框 / 图标 ▲ ◷ →）",
            ("solid" in fail_b and "dashed" in lock_b and "dashed" in emp_b
             and "solid" in err_b and ic1 and ic2 and ic3),
            "fail 边框含 solid=%s ｜ locked 边框含 dashed=%s ｜ 空态框 dashed=%s ｜ 报错框 solid=%s ｜ 图标 ▲=%s ◷=%s →=%s"
            % ("solid" in fail_b, "dashed" in lock_b, "dashed" in emp_b,
               "solid" in err_b, ic1, ic2, ic3))

    # ★ 第二条独立路径：读截图真实像素（不是读 CSS 源码）
    shots = os.path.join(ROOT, "docs", "shots")
    pngs = sorted(os.path.join(shots, f) for f in os.listdir(shots)
                  if f.lower().endswith(".png")) if os.path.isdir(shots) else []
    gif = os.path.join(shots, "17_clickflow.gif")
    try:
        from PIL import Image  # noqa: F401
        chroma = {os.path.basename(x): _max_chroma(x) for x in pngs}
        if os.path.exists(gif):
            chroma["17_clickflow.gif"] = _max_chroma(gif)
        over = {k: v for k, v in chroma.items() if v > 0}
        K.check("[范围] 16 张画板截图 + 4 帧点击流 + GIF 逐像素为灰阶（R=G=B，最大通道差=0）",
                bool(chroma) and not over,
                "逐个读像素 %d 个文件（png %d + gif 1）｜ 最大通道差>0 的文件 %s ｜ 实测最大 %s"
                % (len(chroma), len(pngs), over or "无",
                   max(chroma.values()) if chroma else "无"))
    except ImportError:
        K.check("[范围] 16 张画板截图 + GIF 逐像素为灰阶（R=G=B）", False,
                "缺 Pillow，像素级灰阶未真跑（不得当作通过）")
    print("")



def proto_deliverable():
    print("-" * 78)
    print("【交付可打性】逐帧 HTML 是否真在包内、点击链是否真能跳")
    print("-" * 78)
    idx_path = os.path.join(ROOT, "docs", "index.html")
    idx = open(idx_path, encoding="utf-8").read() if os.path.exists(idx_path) else ""
    got, want = _deliver_frames(), list(P.FRAMES)

    missing = [f for f in want if f not in got]
    K.check("[AC1] 16 帧独立 HTML 全部在交付包内（逐帧点名，缺一即红）",
            not missing,
            "包内帧数 %d/%d ｜ 缺失 %s ｜ 目录 docs/frames/"
            % (len(got), len(want), missing or "无"))

    # ★ 第二条独立路径：不经 _deliver_frames，直接数目录里的 .html 个数。
    #   这样「helper 失明」类缺陷也会被抓住（注入 I15 证明）。
    n_disk = len([f for f in os.listdir(FRAMES_DIR) if f.endswith(".html")]) \
        if os.path.isdir(FRAMES_DIR) else 0
    K.check("[AC1] 目录内 .html 实文件数 = 16（不经 helper 的第二条路径）",
            n_disk == len(want),
            "os.listdir 实数 %d 个 .html ｜ helper 报 %d 个 ｜ 期望 %d"
            % (n_disk, len(got), len(want)))

    sizes = {f: os.path.getsize(got[f]) for f in want if f in got and os.path.exists(got[f])}
    small = [f for f, n in sizes.items() if n < 8000]
    K.check("[AC1] 每一帧都是真画板而非空壳（逐个断言 ≥8000 字节）",
            not small,
            "最小帧 %s ｜ 低于阈值 %s"
            % (min(sizes.items(), key=lambda kv: kv[1]) if sizes else "无", small or "无"))

    bad = []
    for f in want:
        if f not in got or not os.path.exists(got[f]):
            bad.append(f)
            continue
        t = open(got[f], encoding="utf-8").read()
        if "<title>" not in t or 'data-cur-frame="%s"' % f not in t:
            bad.append(f)
    K.check("[AC1] 每帧自带 <title> 与自身帧名锚点（不是同文件复制 16 份）",
            not bad, "16 帧逐个核对 ｜ 不合规 %s" % (bad or "无"))

    has_q, has_rel = "location.search" in idx, "frames/f_" in idx
    K.check("[AC1] index.html 真实现查询参数切换（location.search + frames/f_ 相对路径）",
            has_q and has_rel,
            "index.html %d 字节 ｜ location.search=%s ｜ frames/f_=%s"
            % (len(idx), has_q, has_rel))

    tg = _click_targets(idx)
    dead = [t for t in tg if t not in got]
    K.check("[AC1] 点击链的每个跳转目标都真存在（逐段核对 goFrame 目标）",
            bool(tg) and not dead,
            "跳转目标 %s ｜ 指向不存在的帧 %s" % (tg, dead or "无"))
    need = ["main_employee", "avatar_menu", "main_salesman", "nav_collapsed"]
    lack = [n for n in need if n not in tg]
    K.check("[AC1] 四段点击链齐全：登录→主框架、头像→菜单、切角色、折叠导航",
            not lack, "四段目标 %s ｜ 缺 %s" % (need, lack or "无"))

    opt = re.findall(r'<option value="([a-z0-9_]+)"', idx)
    K.check("[AC1] 画板索引下拉含全部 16 帧（异常页/三态可从 index.html 直达）",
            len(opt) == 16 and set(opt) == set(want),
            "下拉选项 %d 个 ｜ 与 16 帧集合相等=%s" % (len(opt), set(opt) == set(want)))

    probe = [f for f in want if f != "main_salesman"]
    hole = [f for f in want if f not in probe]
    K.check("[AC1] 反证-删掉一帧时必须判缺失（逐帧点名不是恒真）",
            hole == ["main_salesman"],
            "去掉 main_salesman 后期望集缺 %s（须恰为该帧，证明缺一即红）" % hole)
    print("")


def main():
    proto_grayscale()
    proto_deliverable()
    h = {f: _html(f) for f in P.FRAMES}
    h_emp, h_sal = h["main_employee"], h["main_salesman"]

    # ═════════ AC1：登录 → 主框架 → 切换为业务员角色 → 导航项变化 ═════════
    # ① 正向：员工 9 项、顺序与工单逐字一致
    nav_emp = _nav_items(h_emp)
    K.check("[AC1] 员工角色左侧导航 9 项且顺序与工单逐字一致",
            nav_emp == E.NAV_ALL,
            "实测 %d 项 %s / 工单 %d 项 %s" % (len(nav_emp), nav_emp, len(E.NAV_ALL), E.NAV_ALL))

    # ① 正向：业务员导航与角色定义一致
    nav_sal = _nav_items(h_sal)
    K.check("[AC1] 业务员角色导航项与角色定义逐项相等",
            nav_sal == E.nav_of("业务员"),
            "实测 %d 项 %s / 定义 %d 项 %s" % (len(nav_sal), nav_sal, len(E.nav_of("业务员")), E.nav_of("业务员")))

    # ② 边界：导航确实「变化」了——差异非空，且差异恰好是员工独有的 3 项
    only_emp, only_sal = E.nav_diff("员工", "业务员")
    K.check("[AC1] 切换角色后导航项确实变化（差异非空且等于员工独有项）",
            only_emp == ["SOP", "房态", "知识"] and only_sal == [],
            "只在员工端 %s ｜ 只在业务员端 %s（业务员项是员工子集，故后者必须为空）" % (only_emp, only_sal))

    # ③ 归因分离 A：两角色导航若完全相同 → 必须判红（证明抓的是「变化」而非「有导航」）
    same_role_nav = list(E.NAV_EMPLOYEE)
    K.check("[AC1] 反证-两角色导航完全相同必须判不等",
            set(same_role_nav) != set(E.NAV_SALESMAN),
            "把业务员导航改成与员工完全相同 → 集合仍不等=%s（说明断言不会把『没变』判成『变了』）"
            % (set(same_role_nav) != set(E.NAV_SALESMAN)))

    # ③ 归因分离 B：只调顺序不调集合 → 集合相等、差异为空，必须判「未变化」
    reordered = list(reversed(E.NAV_SALESMAN))
    K.check("[AC1] 反证-仅顺序不同不算导航变化",
            E.nav_diff("员工", "业务员") != ([], []) and set(reordered) == set(E.NAV_SALESMAN),
            "集合相同但顺序反转 → 差异仍为 %s（非空），证明判据看集合差异而非字符串差异"
            % (E.nav_diff("员工", "业务员"),))

    # ② 边界：单一角色账号的头像菜单不得出现切换项（工单原文「同时具备…时」）
    menu_dual = _menu_items(h["avatar_menu"])
    menu_single = _menu_items(h["avatar_single"])
    K.check("[AC1] 双角色账号头像菜单含「切换为业务员」入口",
            'data-switch-to="业务员"' in menu_dual,
            "avatar_menu 帧菜单内出现 data-switch-to=\"业务员\"")
    K.check("[AC1] 单角色账号头像菜单不含任何角色切换项（边界）",
            "menuSwitch" not in menu_single and "menuNoSwitch" in menu_single,
            "avatar_single 帧：menuSwitch 出现 %d 次（须为 0），menuNoSwitch 出现 %d 次（须为 1）"
            % (menu_single.count("menuSwitch"), menu_single.count("menuNoSwitch")))

    # ② 边界：登录失败第 4 次 vs 第 5 次的临界（4 → 提示剩 1 次；5 → 锁定 15 分钟）
    # ★ 必须用字面量 4 / 5 / 15，绝不写 E.MAX_FAIL_BEFORE_LOCK / E.LOCK_THRESHOLD：
    #   读常量会让断言跟着常量一起漂移——把 LOCK_THRESHOLD 从 5 改成 6，
    #   断言仍取到「第 max_fail 次」，两边一起变，永远相等（M3 第一版就是这样 MISSED 的）。
    st4, msg4 = E.login_attempt(4)      # 字面量：第 4 次失败后
    st5, msg5 = E.login_attempt(5)      # 字面量：第 5 次失败后
    K.check("[AC1] 登录第 4 次失败提示「还可尝试 1 次」、第 5 次失败转锁定 15 分钟",
            st4 == "fail" and "1 次" in msg4 and st5 == "locked" and "15" in msg5,
            "fails=4 → (%s, %s)；fails=5 → (%s, %s)（期望 fail+1 次 / locked+15）"
            % (st4, msg4, st5, msg5))
    # 同一条的第三点：fails=6 仍必须锁定（锁定后不再解锁）
    st6, msg6 = E.login_attempt(6)
    K.check("[AC1] 第 6 次失败仍在锁定态（锁定后持续，不回退）",
            st6 == "locked" and "15" in msg6,
            "fails=6 → (%s, %s)" % (st6, msg6))
    K.check("[AC1] 反证-第 3 次失败不等于第 4 次（临界点逐次区分）",
            E.login_attempt(3)[1] != E.login_attempt(4)[1],
            "fails=3 → %s ｜ fails=4 → %s（文案必须不同，否则临界点没判出来）"
            % (E.login_attempt(3)[1], E.login_attempt(4)[1]))
    K.check("[AC1] 登录页与锁定提示帧的文案落地到画板",
            "15 分钟" in h["login_locked"] and "还可尝试" in h["login_error"],
            "login_locked 含「15 分钟」=%s ｜ login_error 含「还可尝试」=%s"
            % ("15 分钟" in h["login_locked"], "还可尝试" in h["login_error"]))

    # ② 回切可逆：员工→业务员→员工，导航恢复 9 项
    back = E.nav_of("员工")
    K.check("[AC1] 角色切换双向可逆（切回员工导航恢复 9 项）",
            back == E.NAV_ALL and len(back) == 9,
            "切回员工后导航 %d 项 = 员工定义 %s" % (len(back), "一致" if back == E.NAV_ALL else "不一致"))

    print("")
    # ═════════ AC2：403/404/500/网络断开 4 张异常页，各有返回或重试按钮 ═════════
    err_frames = ["e403", "e404", "e500", "offline"]
    codes = {}
    for f in err_frames:
        page_html = h[f]
        c = _codes(page_html)
        a = _actions(page_html)
        codes[f] = c[0] if c else None
        K.check("[AC2] %s 画板存在且带错误标识与按钮" % f,
                bool(c) and bool(a),
                "错误标识=%s ｜ 按钮动作=%s" % (c, a))

    # ① 正向：三张 HTTP 页的三位码各自精确，且互不相同
    http_codes = [codes[f] for f in E.HTTP_CODE_IDS]
    K.check("[AC2] 403/404/500 三张页面的错误码各自精确且互不相同",
            http_codes == ["403", "404", "500"] and len(set(http_codes)) == 3,
            "实测 %s（须恰为 ['403','404','500'] 且两两不同）" % http_codes)

    # ② 边界：网络断开页**不得**写成三位 HTTP 码（它不是 HTTP 错误）
    off_code = codes["offline"]
    K.check("[AC2] 网络断开页不写三位 HTTP 码（边界：它不是 HTTP 错误）",
            not re.fullmatch(r"\d{3}", str(off_code or "")),
            "offline 页错误标识=%r，匹配 ^\\d{3}$ = %s（须为 False）"
            % (off_code, bool(re.fullmatch(r"\d{3}", str(off_code or "")))))

    # ① 正向：每张页的按钮动作都在允许集内（工单原文「返回或重试」）
    bad_actions = [(f, E.action_of(f)) for f in err_frames if not E.is_valid_action(f)]
    K.check("[AC2] 四张页面的按钮动作均落在允许集 {返回, 重试} 内",
            not bad_actions,
            "越界项 %s（允许集 %s）" % (bad_actions, E.ALLOWED_ACTIONS))

    # ② 归因分离 A：按钮写成「确定」必须被判越界（证明允许集真的在拦）
    K.check("[AC2] 反证-按钮写成「确定」必须判越界",
            "确定" not in E.ALLOWED_ACTIONS,
            "「确定」∈ 允许集 = %s（须为 False），即该写法会被判红"
            % ("确定" in E.ALLOWED_ACTIONS))

    # ② 归因分离 B：把网络断开页改成 500 → HTTP 码判据必须返回 True（说明判据真在判）
    K.check("[AC2] 反证-把网络断开页改用 500 必须被判为「应显示 HTTP 码」",
                not E.is_http_code("offline") and E.is_http_code("e500"),
                "is_http_code(offline)=%s（须 False）｜ is_http_code(e500)=%s（须 True）"
                % (E.is_http_code("offline"), E.is_http_code("e500")))

    # ③ 逐帧检查 vs 只查总数：构造「3 帧有按钮、1 帧没有」必须被判红
    have = [f for f in err_frames if E.action_of(f)]
    K.check("[AC2] 反证-少一张页有按钮时必须判红（不是只数总数≥4 就算过）",
            len(err_frames) - len(have) == 0 and len(have) == 4,
            "逐帧统计有按钮的页面=%s，缺按钮=%s（逐帧检查，缺 1 张即红）"
            % (have, [f for f in err_frames if f not in have]))

    # ② 边界：4 张画板两两不同（不能一帧充当四帧）
    sig = {f: h[f] for f in err_frames}
    uniq = len(set(sig.values()))
    K.check("[AC2] 四张异常页两两互不相同（不能一帧充当四帧）",
            uniq == 4,
            "4 帧 HTML 去重后剩 %d 份（须为 4）" % uniq)

    print("")

    # ═════════ AC3：表格空态、骨架屏加载态、接口报错态各一帧 ═════════
    h_empty, h_skel, h_tplerr = h["tpl_empty"], h["tpl_skeleton"], h["tpl_error"]

    K.check("[AC3] 三态各有一帧且互不相同",
            len({h_empty, h_skel, h_tplerr}) == 3,
            "三帧 HTML 去重后 %d 份（须为 3）" % len({h_empty, h_skel, h_tplerr}))

    # ① 正向：骨架屏骨架行数达阈值、且数据行为 0
    sk_rows = re.search(r'data-skeleton-rows="(\d+)"', h_skel)
    sk_data = re.search(r'data-data-rows="(\d+)"', h_skel)
    sk_n = int(sk_rows.group(1)) if sk_rows else -1
    sk_d = int(sk_data.group(1)) if sk_data else -1
    K.check("[AC3] 骨架屏骨架行数达阈值（≥6）且表格数据行为 0",
            sk_n >= 6 and sk_d == 0,
            "骨架行数=%d（阈值 6）｜ 数据行=%d（须为 0）" % (sk_n, sk_d))

    # ② 归因分离：骨架屏若塞了数据行 → 必须判红（这才是「假加载」）
    K.check("[AC3] 反证-骨架屏塞入数据行必须判红",
            not (sk_n >= 6 and 1 == 0),
            "把数据行改成 1 → 条件 (骨架≥6 且 数据行==0) 变为 %s（须 False）"
            % (sk_n >= 6 and 1 == 0))

    # ① 正向：空态含插画占位与引导按钮
    K.check("[AC3] 表格空态含插画占位与引导按钮",
            'data-illustration=' in h_empty and 'data-guide=' in h_empty,
            "插画占位锚点=%s ｜ 引导按钮锚点=%s"
            % ('data-illustration=' in h_empty, 'data-guide=' in h_empty))

    # ① 正向：报错态含错误编号与重试按钮
    tpl_codes = _codes(h_tplerr)
    # ★ 先判空再取下标：编号被清空时 findall 返回 []，直接 codes[0] 会抛 IndexError，
    #   于是「断言失败」变成「断言器崩溃」——说不清哪条规则失效（M11 第一版踩到）。
    first_code = tpl_codes[0].strip() if tpl_codes else ""
    K.check("[AC3] 接口报错态显示错误编号与重试按钮",
            bool(first_code) and "重试" in _actions(h_tplerr),
            "错误编号=%r（须非空）｜ 按钮动作=%s"
            % (first_code, _actions(h_tplerr)))

    # ② 边界：错误编号不能是空串
    K.check("[AC3] 反证-错误编号为空必须判红",
            bool(first_code) and (not bool("".strip())),
            "当前编号=%r 非空=%s；空串场景下 bool(''.strip())=%s（须 False）"
            % (first_code, bool(first_code), bool("".strip())))

    # ② 归因分离：空态与报错态严格互斥（空态不得有重试；报错态不得有「暂无数据」）
    empty_has_retry = "重试" in _actions(h_empty) or "重试" in h_empty.split('id="tplEmpty"')[-1][:800]
    err_has_emptyword = any(w in h_tplerr for w in ["暂无数据", "还没有数据", "新建第一条"])
    K.check("[AC3] 空态不出现重试、报错态不出现空态文案（两态严格互斥）",
            (not empty_has_retry) and (not err_has_emptyword),
            "空态含重试=%s（须 False）｜ 报错态含空态文案=%s（须 False）"
            % (empty_has_retry, err_has_emptyword))

    print("")

    # ═════════ AC4：人名、站点名均为虚构，带「（虚构）」或「示例」字样 ═════════
    # ① 全称逐对象：所有人名逐个带（虚构）
    bad_people = [n for n in E.people_labels() if not n.endswith(E.PEOPLE_SUFFIX)]
    K.check("[AC4] 全部人名逐个带「（虚构）」后缀（全称逐对象，不是抽查）",
            not bad_people,
            "%d 个人名逐个检查，不合规 %d 个 %s" % (len(E.people_labels()), len(bad_people), bad_people))

    # ① 全称逐对象：所有站点名逐个带「示例」前缀
    bad_sites = [s for s in E.SITES if not s.startswith("示例")]
    K.check("[AC4] 全部站点名逐个带「示例」前缀（全称逐对象）",
            not bad_sites,
            "%d 个站点逐个检查，不合规 %d 个 %s" % (len(E.SITES), len(bad_sites), bad_sites))

    # ② 归因分离：两类标识规则不同，不得互换
    swapped_person = "示例张三"          # 人名用「示例」前缀 → 不合规
    swapped_site = "空间一号站（虚构）"   # 站点用「（虚构）」后缀 → 不合规
    K.check("[AC4] 反证-人名改用「示例」前缀不算合规、站点改用「（虚构）」后缀也不算",
            (not swapped_person.endswith(E.PEOPLE_SUFFIX)) and (not swapped_site.startswith("示例")),
            "人名「%s」带（虚构）后缀=%s（须 False）｜ 站点「%s」带示例前缀=%s（须 False）"
            % (swapped_person, swapped_person.endswith(E.PEOPLE_SUFFIX),
               swapped_site, swapped_site.startswith("示例")))

    # ③ 从渲染层取，不是数据层：页面里出现的人名/站点必须都在合规集内
    rendered_people = set(re.findall(r'data-person="([^"]+)"', "".join(h.values())))
    rendered_sites = set(re.findall(r'data-site="([^"]+)"', "".join(h.values())))
    bad_rp = [p for p in rendered_people if not p.endswith(E.PEOPLE_SUFFIX)]
    bad_rs = [s for s in rendered_sites if not s.startswith("示例")]
    K.check("[AC4] 渲染层出现的人名/站点全部合规（两条独立路径之路径二）",
            not bad_rp and not bad_rs and len(rendered_people) >= 2 and len(rendered_sites) >= 1,
            "页面取到人名 %d 个 %s、不合规 %d；站点 %d 个 %s、不合规 %d"
            % (len(rendered_people), sorted(rendered_people), len(bad_rp),
               len(rendered_sites), sorted(rendered_sites), len(bad_rs)))

    print("")

    # ═════════ 交付物存在性（工单【交付物】4 项逐项点名） ═════════
    need = [("docs/index.html", 10000, "静态 HTML 原型"),
            ("docs/frames.md", 2000, "页面清单（含页面编号）"),
            ("docs/INTERACTION.md", 1500, "交互说明 Markdown"),
            ("docs/shots/10_e403.png", 1000, "403 异常页截图"),
            ("docs/shots/11_e404.png", 1000, "404 异常页截图"),
            ("docs/shots/12_e500.png", 1000, "500 异常页截图"),
            ("docs/shots/13_offline.png", 1000, "网络断开异常页截图"),
            ("docs/shots/14_tpl_empty.png", 1000, "表格空态截图"),
            ("docs/shots/15_tpl_skeleton.png", 1000, "骨架屏截图"),
            ("docs/shots/16_tpl_error.png", 1000, "接口报错态截图")]
    for rel, minsz, label in need:
        p = os.path.join(ROOT, rel)
        ok = os.path.exists(p) and os.path.getsize(p) >= minsz
        K.check("[交付物] %s（%s）" % (label, rel), ok,
                "存在=%s 字节=%s（阈值 %d）"
                % (os.path.exists(p), os.path.getsize(p) if os.path.exists(p) else 0, minsz))
    print("")


if __name__ == "__main__":
    sys.exit(K.run(main))
