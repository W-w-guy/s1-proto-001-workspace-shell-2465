# -*- coding: utf-8 -*-
"""工作台外壳原型 —— 虚构数据层（本单唯一的数据真相源）。

只放数据与派生计算：角色与导航、账号、虚构人名/站点、异常页、三态模板、登录锁定。
页面在 page.py，断言在 checks.py。

★ 本文件是被变异测试改写的目标（spec.mutations 的 rel 指向这里），
  所以所有「口径常量」都提到模块顶部，一行一个可定位的赋值。
"""
from datetime import date

BASE_DAY = date(2026, 3, 2)      # 固定基准日，不读系统时间

# ── 角色与导航（口径常量） ────────────────────────────────────
ROLES = ["员工", "业务员"]

NAV_EMPLOYEE = ["会员", "SOP", "商机", "知识", "线索", "招商", "报价", "房态", "业绩"]
NAV_SALESMAN = ["线索", "招商", "商机", "报价", "业绩", "会员"]

NAV_BY_ROLE = {"员工": NAV_EMPLOYEE, "业务员": NAV_SALESMAN}

# 工单点名的一级导航全集（员工角色 9 项，逐字）
NAV_ALL = ["会员", "SOP", "商机", "知识", "线索", "招商", "报价", "房态", "业绩"]

# ── 顶栏 4 项（工单点名） ─────────────────────────────────────
TOPBAR = ["站点切换", "全局搜索", "消息铃铛", "头像菜单"]
UNREAD = 3                        # 消息铃铛未读数

# ── 账号：双角色可切换 / 单角色不可切换（AC1 的边界） ──────────
ACCOUNTS = [
    dict(name="张三（虚构）", roles=["员工", "业务员"]),
    dict(name="李四（虚构）", roles=["员工"]),
    dict(name="王五（虚构）", roles=["业务员"]),
]
DEFAULT_ACCOUNT = "张三（虚构）"

# ── 站点：一律「示例」前缀（AC4 的边界：站点规则与人名规则不同） ──
SITES = ["示例空间一号站", "示例空间二号站", "示例空间三号站"]

# ── 人名：一律「（虚构）」全角后缀 ────────────────────────────
PEOPLE_SUFFIX = "（虚构）"
PEOPLE = ["张三", "李四", "王五"]

# ── 登录锁定（AC 相关边界：第 4 次 vs 第 5 次） ────────────────
LOCK_THRESHOLD = 5                # 连续失败次数阈值
LOCK_MINUTES = 15                 # 锁定分钟数
MAX_FAIL_BEFORE_LOCK = LOCK_THRESHOLD - 1   # 4：提示剩余次数


def login_attempt(fails):
    """fails = 本次之前的连续失败次数；返回 (状态, 文案)。

    边界就在第 4 次和第 5 次之间：
      fails=0..3 → 登录失败，提示剩余次数
      fails=4    → 登录失败，提示剩余 1 次（第 5 次将锁定）
      fails>=5   → 已锁定，提示 LOCK_MINUTES
    """
    if fails >= LOCK_THRESHOLD:
        return "locked", "账号已锁定，请 %d 分钟后重试" % LOCK_MINUTES
    left = LOCK_THRESHOLD - fails
    return "fail", "账号或密码错误，还可尝试 %d 次" % left


# ── 4 张异常页（AC2） ────────────────────────────────────────
# action 只允许「返回」或「重试」——工单原文「各有返回或重试按钮」
ALLOWED_ACTIONS = ["返回", "重试"]

ERROR_PAGES = [
    dict(id="e403", code="403", title="无权限访问", action="返回",
         desc="你没有访问该页面的权限，请联系管理员开通。"),
    dict(id="e404", code="404", title="页面不存在", action="返回",
         desc="你访问的页面已被移除或地址有误。"),
    dict(id="e500", code="500", title="服务异常", action="重试",
         desc="服务器开小差了，请稍后重试。"),
    dict(id="offline", code="网络已断开", title="网络已断开", action="重试",
         desc="请检查网络连接后重试。"),
]
ERR_BY_ID = {e["id"]: e for e in ERROR_PAGES}
# 网络断开页不写三位 HTTP 码；其余三张必须是各自的三位码
HTTP_CODE_IDS = ["e403", "e404", "e500"]

# ── 三态模板（AC3） ──────────────────────────────────────────
STATES = ["tpl_empty", "tpl_skeleton", "tpl_error"]
SKELETON_ROWS = 8                 # 骨架行数（阈值 >=6）
SKELETON_DATA_ROWS = 0            # 骨架态数据行必须为 0（防假加载）

TPL_EMPTY = dict(title="还没有数据", guide="新建第一条",
                 illustration="empty-table.svg", has_retry=False)
TPL_ERROR = dict(title="数据加载失败", error_code="E-TBL-500",
                 retry_text="重试", has_retry=True)

# 空态与报错态严格互斥的文案（AC3 归因分离的关键）
EMPTY_ONLY_WORDS = ["暂无数据", "还没有数据", "新建第一条"]
ERROR_ONLY_WORDS = ["重试", "错误编号", "加载失败"]

# ── 会话过期 ────────────────────────────────────────────────
EXPIRED_TEXT = "登录状态已过期，请重新登录"
EXPIRED_BTN = "重新登录"


# ── 派生计算（页面与断言都用这些，避免各自算一遍） ──────────────
def nav_of(role):
    """某角色下的导航项；未知角色返回空列表（不许静默返回全集）。"""
    return list(NAV_BY_ROLE.get(role, []))


def can_switch(account_name):
    """账号是否可切换角色：必须同时具备两种角色（AC1 边界）。"""
    for a in ACCOUNTS:
        if a["name"] == account_name:
            return set(ROLES).issubset(set(a["roles"]))
    return False


def nav_diff(role_a, role_b):
    """两个角色导航项的差异：返回 (只在 A、只在 B)。"""
    a, b = set(nav_of(role_a)), set(nav_of(role_b))
    return sorted(a - b), sorted(b - a)


def action_of(err_id):
    """异常页的按钮文字；未知 id 返回 None（不猜）。"""
    e = ERR_BY_ID.get(err_id)
    return e["action"] if e else None


def is_valid_action(err_id):
    a = action_of(err_id)
    return a in ALLOWED_ACTIONS


def is_http_code(err_id):
    """该异常页是否应该显示三位 HTTP 码。"""
    return err_id in HTTP_CODE_IDS


def person_label(name):
    """人名一律带「（虚构）」。"""
    return name + PEOPLE_SUFFIX


def people_labels():
    return [person_label(n) for n in PEOPLE]


def site_labels():
    """站点名一律以「示例」开头。"""
    return [s for s in SITES if s.startswith("示例")]


# ── CSV 行（16 帧，供买家核对画板清单） ───────────────────────
FRAMES = [
    dict(frame_id="login",          frame_title="登录页",             route="/login",         role="—",   has_back="", has_retry="", error_code=""),
    dict(frame_id="login_error",    frame_title="登录失败提示",       route="/login",         role="—",   has_back="", has_retry="", error_code=""),
    dict(frame_id="login_locked",   frame_title="登录锁定提示",       route="/login",         role="—",   has_back="", has_retry="", error_code=""),
    dict(frame_id="main_employee",  frame_title="主框架·员工角色",    route="/home",          role="员工", has_back="", has_retry="", error_code=""),
    dict(frame_id="main_salesman",  frame_title="主框架·业务员角色",  route="/home",          role="业务员", has_back="", has_retry="", error_code=""),
    dict(frame_id="avatar_menu",    frame_title="头像菜单·双角色",    route="/home",          role="员工", has_back="", has_retry="", error_code=""),
    dict(frame_id="avatar_single",  frame_title="头像菜单·单角色(边界)", route="/home",       role="员工", has_back="", has_retry="", error_code=""),
    dict(frame_id="expired",        frame_title="会话过期弹窗",       route="/login",         role="—",   has_back="", has_retry="", error_code=""),
    dict(frame_id="nav_collapsed",  frame_title="导航折叠态",         route="/home",          role="员工", has_back="", has_retry="", error_code=""),
    dict(frame_id="e403",           frame_title="异常页 403 无权限",  route="/403",           role="—",   has_back="是", has_retry="", error_code="403"),
    dict(frame_id="e404",           frame_title="异常页 404 页面不存在", route="/404",        role="—",   has_back="是", has_retry="", error_code="404"),
    dict(frame_id="e500",           frame_title="异常页 500 服务异常", route="/500",          role="—",   has_back="", has_retry="是", error_code="500"),
    dict(frame_id="offline",        frame_title="异常页 网络断开",    route="/offline",       role="—",   has_back="", has_retry="是", error_code="网络已断开"),
    dict(frame_id="tpl_empty",      frame_title="三态·表格空态",      route="/members",       role="员工", has_back="", has_retry="", error_code=""),
    dict(frame_id="tpl_skeleton",   frame_title="三态·骨架屏加载态",  route="/members",       role="员工", has_back="", has_retry="", error_code=""),
    dict(frame_id="tpl_error",      frame_title="三态·接口报错态",    route="/members",       role="员工", has_back="", has_retry="是", error_code="E-TBL-500"),
]

CASES = FRAMES


def case_id(c):
    return c["frame_id"]


def cats_of(c):
    """每帧归属的 AC 组，供覆盖表核对。"""
    fid = c["frame_id"]
    out = []
    if fid in ("login", "login_error", "login_locked", "main_employee", "main_salesman",
               "avatar_menu", "avatar_single"):
        out.append("AC1")
    if fid in ("e403", "e404", "e500", "offline"):
        out.append("AC2")
    if fid in ("tpl_empty", "tpl_skeleton", "tpl_error"):
        out.append("AC3")
    if fid in ("main_employee", "main_salesman", "avatar_menu", "expired"):
        out.append("AC4")
    return out or ["OTHER"]


def row_of(c):
    return dict(c)


CATS = [("AC1", "AC1 登录→主框架→角色切换→导航变化"),
        ("AC2", "AC2 四张异常页"),
        ("AC3", "AC3 三态模板"),
        ("AC4", "AC4 人名站点虚构标识"),
        ("OTHER", "其他（导航折叠等）")]
