# -*- coding: utf-8 -*-
"""注入测试：往【交付物】里注入缺陷，每处都必须让 verify 变红。

与 mutate.py 的分工（板上 #2597 那条）：
  · mutate.py 改**引擎口径**（改规则，然后先 gen 再断言）；
  · inject.py 改**已经生成的交付物**（删文件、改坏产物、让取值函数失明），
    所以**绝不能先跑 gen** —— 否则注入会被重新生成覆盖，全部静默通过
    （#2809 的 I06/I07/I08 就是这样全部 MISSED 的）。

★ 其中 3 类属于「让检查器本身失明」（#2584 拿 acceptance 0.59 的关键之一）：
  把取值 helper 改成恒返回期望值 / 恒返回某个固定值，此时正向断言抓不到，
  只有「另一条断言」或「冗余保护」才能发现。这类缺陷只有注入测试能暴露。
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

# (编号, 说明, 相对路径, 注入方式, 锚点/新内容, 类型)
#   注入方式 t=文本替换（锚点必须存在） d=删除文件 z=截断到 N 字节
INJECTIONS = [
    ("I01", "删除主原型 index.html", "docs/index.html", "d", "", "产物缺失"),
    ("I02", "删除页面清单 frames.md", "docs/frames.md", "d", "", "产物缺失"),
    ("I03", "删除交互说明 INTERACTION.md", "docs/INTERACTION.md", "d", "", "产物缺失"),
    ("I04", "删除 403 异常页截图", "docs/shots/10_e403.png", "d", "", "产物缺失"),
    ("I05", "删除骨架屏截图", "docs/shots/15_tpl_skeleton.png", "d", "", "产物缺失"),
    ("I06", "把网络断开截图截成 10 字节（空壳产物）", "docs/shots/13_offline.png", "z",
     "10", "空壳产物"),
    ("I07", "把 index.html 截成 200 字节（体积不足）", "docs/index.html", "z", "200", "空壳产物"),
    # ── 以下三条是「让检查器本身失明」型 ──
    ("I08", "取值 helper _nav_items 恒返回员工满载导航（检查器失明）",
     "pkg/checks.py", "t", "BLIND_NAV", "检查器失明"),
    ("I09", "取值 helper _codes 恒返回 ['403']（检查器失明）",
     "pkg/checks.py", "t", "BLIND_CODES", "检查器失明"),
    ("I10", "取值 helper _actions 恒返回 ['返回']（检查器失明）",
     "pkg/checks.py", "t", "BLIND_ACTIONS", "检查器失明"),
    # ── 以下四条对应 #2465 退回 blocker：「16 帧只在引擎里、包里只有登录页」 ──
    ("I11", "删除主框架帧 docs/frames/f_main_employee.html（点击链第 2 段目标）",
     "docs/frames/f_main_employee.html", "d", "", "产物缺失"),
    ("I12", "删除 403 异常页帧 docs/frames/f_e403.html（异常页只剩截图）",
     "docs/frames/f_e403.html", "d", "", "产物缺失"),
    ("I13", "把报错态帧截成 200 字节（空壳帧，名字在但打不开）",
     "docs/frames/f_tpl_error.html", "z", "200", "空壳产物"),
    ("I14", "把 index.html 的点击链目标改成不存在的帧（死链接）",
     "docs/index.html", "r", "goFrame('main_salesman')|||goFrame('main_salesman_x')", "死链接"),
    ("I15", "删除一帧 + 让 _deliver_frames 恒报全在（复合：证明有第二条独立路径）",
     "pkg/checks.py", "td", "BLIND_FRAMES", "检查器失明"),
    # ── 退回项原样复现：买家实测 docs/index.html 把 frame 硬编码成 login、
    #    全文件无 location.search，于是 ?frame= 与整条点击链都不成立。
    #    把 location.search 换成空串 = 退回那一版的等价形态，verify 必须变红。
    ("I16", "删掉 index.html 的 ?frame= 查询参数实现（退回『frame 硬编码 login』）",
     "docs/index.html", "r", 'location.search|||""', "退回项复现"),
    # ── 退回意见（第 2 轮）：中保真灰度线框，不做品牌视觉 ──
    #    把一帧的灰阶色值改回退回意见点名的品牌蓝 #2563eb，CSS 灰阶断言必须变红。
    ("I17", "把 f_main_employee.html 的头像按钮改回品牌蓝 #2563eb（灰度要求被破坏）",
     "docs/frames/f_main_employee.html", "r",
     ".av{background:#333333|||.av{background:#2563eb", "彩色强调"),
]


BLIND_PATCH = {
    "BLIND_NAV": ('def _nav_items(html):\n    """只从 <ul class="nav" id="navList"> ... </ul> 里取导航项。"""',
                  'def _nav_items(html):\n    """只从 <ul class="nav" id="navList"> ... </ul> 里取导航项。"""\n'
                  '    return list(E.NAV_ALL)  # 注入：恒返回员工满载导航'),
    "BLIND_CODES": ("def _codes(html):\n    return re.findall",
                    "def _codes(html):\n    return ['403']  # 注入：恒返回 403\n    return re.findall"),
    "BLIND_ACTIONS": ("def _actions(html):\n    return re.findall",
                      "def _actions(html):\n    return ['返回']  # 注入：恒返回『返回』\n    return re.findall"),
    # 恒报「16 帧都在」= 把逐帧存在性检查变成恒真，删掉任何帧都发现不了
    "BLIND_FRAMES": ("def _deliver_frames():\n    out = {}\n",
                     "def _deliver_frames():\n    return {f: os.path.join(FRAMES_DIR, 'f_%s.html' % f)"
                     "\n                  for f in P.FRAMES}  # 注入：恒返回全部帧\n    out = {}\n"),
}


def _sha_tree(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ("__pycache__", "report", ".pytest_cache", ".git")]
        for fn in fns:
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = \
                hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def _run(root):
    """跑 verify。★ 不跑 gen：注入改的就是 gen 的产物，先 gen 会把注入覆盖掉。"""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", AGENT_SKIP_SHOTS="1",
               CLAWHUNT_SKIP_BROWSER="1")
    env.pop("CLAWHUNT_REQUIRE_BROWSER", None)
    r = subprocess.run([sys.executable, os.path.join("tools", "verify.py")], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = (r.stdout or "").strip().splitlines()
    fails = [l for l in tail if l.startswith("[FAIL]")]
    return r.returncode, (fails[:1] or tail[-1:]), len(fails)


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    before = _sha_tree(root)

    tmp = tempfile.mkdtemp(prefix="inj_")
    base = os.path.join(tmp, "base")
    shutil.copytree(root, base, ignore=shutil.ignore_patterns(
        "__pycache__", "*.zip", "report", ".pytest_cache", ".git"))
    rc, tail, nf = _run(base)
    ok = rc == 0
    print("[%s] 原件必须全绿 rc=%d%s" % ("OK" if ok else "FAIL", rc, "" if ok else "  " + str(tail)))
    bad = 0 if ok else 1
    invalid = 0

    for item in INJECTIONS:
        iid, desc, rel, how = item[0], item[1], item[2], item[3]
        kind = item[-1]
        d2 = tempfile.mkdtemp(prefix="inj1_")
        cand = os.path.join(d2, "c")
        shutil.copytree(root, cand, ignore=shutil.ignore_patterns(
            "__pycache__", "*.zip", "report", ".pytest_cache", ".git"))
        fp = os.path.join(cand, rel.replace("/", os.sep))
        changed = False

        if how == "d":
            if os.path.exists(fp):
                os.remove(fp)
                changed = True
        elif how == "z":
            if os.path.exists(fp):
                target = int(item[4])
                raw = open(fp, "rb").read()[:target]
                open(fp, "wb").write(raw)
                changed = len(raw) == target
        elif how == "r":
            old_s, new_s = item[4].split("|||")
            if os.path.exists(fp):
                src = open(fp, encoding="utf-8").read()
                if old_s in src:
                    open(fp, "w", encoding="utf-8", newline="\n").write(
                        src.replace(old_s, new_s, 1))
                    changed = True
        elif how == "td":
            victim = os.path.join(cand, "docs", "frames", "f_e403.html")
            if os.path.exists(victim):
                os.remove(victim)
            marker = item[4]
            old, new = BLIND_PATCH[marker]
            if os.path.exists(fp):
                src = open(fp, encoding="utf-8").read()
                if old in src:
                    open(fp, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
                    changed = True
        elif how == "t":
            marker = item[4]
            old, new = BLIND_PATCH[marker]
            if os.path.exists(fp):
                src = open(fp, encoding="utf-8").read()
                if old in src:
                    open(fp, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
                    changed = True

        if not changed:
            print("[INVALID] %s %s -> 注入没生效（锚点未命中或文件不存在）" % (iid, desc))
            invalid += 1
            continue

        rc, tail, nf = _run(cand)
        caught = rc != 0
        # 抓到的判据：有 FAIL 行（只有非零退出码而没用例级失败，说明是别的原因，记 WEAK）
        strong = caught and nf > 0
        print("[%s] %s %s -> %s  %s"
              % (" OK " if strong else ("WEAK" if caught else "FAIL"),
                 iid, desc, "被抓到（%d 条 FAIL）" % nf if strong else ("仅非零退出" if caught else "未被抓到"),
                 (tail[0][:90] if tail else "")))
        bad += 0 if strong else 1

    after = _sha_tree(root)
    same = before == after
    diff = sorted(set(before) ^ set(after)) or [k for k in before if before.get(k) != after.get(k)]
    print("[%s] 交付树只读校验（注入全程不得改动交付树）差异=%d %s"
          % (" OK " if same else "FAIL", len(diff), diff[:5]))
    bad += 0 if same else 1

    print("INJECT SUMMARY  抓到 %d/%d，未抓 %d，失效 %d"
          % (len(INJECTIONS) - bad, len(INJECTIONS), bad, invalid))
    return 0 if (bad == 0 and invalid == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
