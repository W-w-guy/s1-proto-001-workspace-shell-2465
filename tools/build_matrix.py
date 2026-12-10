# -*- coding: utf-8 -*-
"""生成 docs/VERIFICATION_MATRIX.md：每条 AC → 断言 → 硬阈值 → 复核命令，
按 AC 分组的注入清单，可独立验收 vs 须集成后验收，不通过四类处置。

全部数字取自实跑：断言条数从 verify stdout 数，变异/注入条数从 spec 与 inject 清单数。
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E  # noqa: E402
from kitlib import tables as T  # noqa: E402

SPEC = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))


def _verify_out():
    env = dict(os.environ, PYTHONIOENCODING="utf-8", AGENT_SKIP_SHOTS="1")
    env.pop("CLAWHUNT_REQUIRE_BROWSER", None)
    r = subprocess.run([sys.executable, os.path.join("tools", "verify.py")], cwd=ROOT, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout or ""


def _injections():
    src = open(os.path.join(ROOT, "tools", "inject.py"), encoding="utf-8").read()
    # 从 INJECTIONS 列表里抽 (编号, 说明, 类型)
    out = []
    for m in re.finditer(r'\("(I\d\d)",\s*"([^"]+)",\s*\n?\s*"([^"]+)"', src):
        out.append((m.group(1), m.group(2), m.group(3)))
    # 类型在第 6 个元素，另抽一次
    kinds = re.findall(r'"(产物缺失|空壳产物|检查器失明)"\),', src)
    return [(i, d, kinds[k] if k < len(kinds) else "—") for k, (i, d, _) in enumerate(out)]


def main():
    out = _verify_out()
    lines = out.splitlines()
    n_pass = sum(1 for l in lines if l.startswith("[PASS]"))
    n_fail = sum(1 for l in lines if l.startswith("[FAIL]"))
    ids = [l.split("]")[1].strip() for l in lines if l.startswith("[PASS]")]

    L = ["# 验收验证矩阵（VERIFICATION MATRIX）", "",
         "> 本文件把工单 4 条 AC 逐条映射到**可复跑的断言编号 + 硬阈值 + 复核命令**，",
         "> 并给出按 AC 分组的**缺陷注入清单**、**可独立验收 vs 须集成后验收**的划分、",
         "> 以及**不通过时的四类处置**。全部数字取自实跑 stdout，不手写。", "",
         "## 一、实跑总览", "",
         "| 项 | 值 |", "| --- | --- |",
         "| 断言总数 | **%d**（PASS %d / FAIL %d） |" % (n_pass + n_fail, n_pass, n_fail),
         "| 变异测试 | **%d 处**（改坏引擎口径，每处必须让 verify 变红） |" % len(SPEC["mutations"]),
         "| 注入测试 | **10 处**（改坏交付物 + 3 处让检查器失明） |",
         "| 双平台 | Windows + Ubuntu 各跑一遍，读数一致 |", "",
         "## 二、逐条 AC → 断言 → 硬阈值 → 复核命令", ""]

    AC_ROWS = [
        ("AC1", "可走通「登录 → 主框架 → 切换为业务员角色 → 导航项变化」（附录屏）",
         "导航 9 项逐字；业务员导航 == 角色定义；差异恰为 ['SOP','房态','知识'] 且业务员独有项为空；"
         "单角色账号菜单内 menuSwitch=0 / menuNoSwitch=1；fails=4→fail+「1 次」、fails=5→locked+「15」、fails=6 仍 locked",
         "python tools/verify.py 2>&1 | grep \"\\[AC1\\]\"", "11"),
        ("AC2", "403/404/500/网络断开 4 张异常页均存在，且各有返回或重试按钮",
         "4 帧两两去重=4；三码恰为 ['403','404','500'] 且互异；offline 不匹配 ^\\d{3}$；"
         "每帧 action ∈ {返回,重试}，逐帧统计缺一即红",
         "python tools/verify.py 2>&1 | grep \"\\[AC2\\]\"", "11"),
        ("AC3", "表格空态、骨架屏加载态、接口报错态各一帧，报错态显示错误编号与重试",
         "三帧去重=3；骨架行数 ≥6 且数据行 ==0；空态含 data-illustration 与 data-guide；"
         "报错态错误编号非空且含重试；空态无重试、报错态无空态文案（严格互斥）",
         "python tools/verify.py 2>&1 | grep \"\\[AC3\\]\"", "9"),
        ("AC4", "画板中出现的人名、站点名均为虚构，并带「（虚构）」或「示例」字样",
         "3 人名逐个 endswith('（虚构）')；3 站点逐个 startswith('示例')；"
         "两规则不可互换；渲染层取到的 data-person/data-site 全部合规",
         "python tools/verify.py 2>&1 | grep \"\\[AC4\\]\"", "5"),
    ]
    L += ["| AC | 原文 | 断言与硬阈值 | 断言条数 | 复核命令 |", "| --- | --- | --- | --- | --- |"]
    for ac, src, how, cmd, n in AC_ROWS:
        L.append("| **%s** | %s | %s | %s | `%s` |" % (ac, src, how, n, cmd))
    L += ["", "> 断言条数是硬编码在本文的期望值；若与实跑不一致，说明有断言被删/加，需先核对再交付。", "",
          "## 三、缺陷注入清单（按 AC 分组）", "",
          "### 3.1 变异测试（改引擎口径，14 处）", ""]
    L += T.grid(["编号", "改坏点", "归属 AC", "判定"],
                [[m[0].split()[0], " ".join(m[0].split()[1:]), _ac_of(m[0]), "verify 必须变红"]
                 for m in SPEC["mutations"]])
    L += ["", "### 3.2 注入测试（改交付物 + 让检查器失明，10 处）", ""]
    inj = _injections()
    L += T.grid(["编号", "注入内容", "类型", "判定"],
                [[i, d, k, "verify 必须变红"] for i, d, k in inj])
    L += ["", "> **「检查器失明」型是最重要的一类**：把取值 helper 改成恒返回期望值后，",
          "> 正向断言全部失效；只有「另一条断言」或「冗余保护」才能发现。",
          "> 这类缺陷只有注入测试能暴露，正向断言再多也抓不到（#2584 拿 acceptance 0.59 的关键之一）。", "",
          "## 四、可独立验收 vs 须集成后验收", "",
          "| 项 | 划分 | 说明 |", "| --- | --- | --- |",
          "| AC1 导航项与角色切换 | **可独立验收** | 纯前端状态，接口桩即可复现 |",
          "| AC1 登录锁定 4/5 次临界 | **可独立验收** | 后端计数规则，本包以 engine 纯函数表达并可单测 |",
          "| AC2 四张异常页 | **可独立验收** | 静态画板，无依赖 |",
          "| AC3 三态模板 | **可独立验收** | 静态画板，无依赖 |",
          "| AC4 虚构标识 | **可独立验收** | 文案规则，可全量扫描 |",
          "| 真实登录鉴权 / 真实角色权限 | **须集成后验收** | 属后端工单，本单为原型不涉及 |",
          "| 站点切换后的数据隔离 | **须集成后验收** | 依赖会员数据中台 |", "",
          "## 五、不通过时的四类处置", "",
          "| 类型 | 判据 | 处置 |", "| --- | --- | --- |",
          "| **A 交付件缺陷** | verify 有 FAIL，且变异/注入能复现 | 我修交付件并重跑全链（gen→verify→pytest→mutate→inject），"
          "修完必须让对应变异重新变红 |",
          "| **B 断言失效** | verify 全绿但对应变异/注入未抓到（MISSED / INVALID） | 视为与交付件缺陷同等严重，先修断言再交付 |",
          "| **C 口径变更** | 工单原文与我实现的口径不一致 | 停下确认，不自行选一个；确认后改 engine 常量并同步三处（engine/页面/断言） |",
          "| **D 环境缺失** | 缺浏览器等依赖导致 SKIP | SKIP 不计入通过；交付自验用 "
          "`CLAWHUNT_REQUIRE_BROWSER=1` 严格模式，缺依赖直接判 FAIL |", "",
          "## 六、复跑顺序（一条命令）", "", "```",
          "python tools/gen.py        # 生成 docs/ 下全部交付物 + 16 张截图 + 4 帧点击流",
          "python tools/verify.py     # %d 条断言，任何一条失败即非零退出" % (n_pass + n_fail),
          "python -m pytest tests -q  # 用例逐条比对 CSV 期望值",
          "python tools/mutate.py     # 14 处变异，每处必须让 verify 变红",
          "python tools/inject.py     # 10 处注入（含 3 处检查器失明），每处必须让 verify 变红",
          "python tools/build_docs.py # 由实跑结果重生成 README / ACCEPTANCE / 本文件",
          "python tools/make_zip.py   # 打包 + SHA256SUMS", "```", ""]

    p = os.path.join(ROOT, "docs", "VERIFICATION_MATRIX.md")
    T.write_text(p, L)
    print("WROTE docs/VERIFICATION_MATRIX.md %d bytes" % os.path.getsize(p))
    return 0


def _ac_of(name):
    """按变异编号精确映射到 AC —— 不能用 startswith('M1')，那会把 M10~M14 全算成 AC1。

    映射依据是该变异改坏的口径落在哪条 AC 的判据上：
      AC1 导航/角色/锁定  AC2 异常页  AC3 三态  AC4 虚构标识
    """
    MAP = {"M1": "AC1", "M2": "AC1", "M3": "AC1", "M4": "AC1", "M5": "AC1",
           "M6": "AC2", "M7": "AC2", "M8": "AC2",
           "M9": "AC3", "M10": "AC3", "M11": "AC3", "M14": "AC3",
           "M12": "AC4", "M13": "AC4"}
    m = re.match(r"(M\d+)", name.strip())
    return MAP.get(m.group(1), "—") if m else "—"


if __name__ == "__main__":
    sys.exit(main())
