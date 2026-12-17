# -*- coding: utf-8 -*-
"""工作台外壳原型 —— 页面构建（Python 服务端渲染，JS 只做交互）。

内容必须渲染进 HTML，不能留空容器让 JS 运行时填：
  · 买家断网双击就能看到完整画板
  · 断言可以直接读 HTML 判定「该出现的元素是否都在」
JS 只负责：登录入口切换、头像菜单开合、角色切换、导航折叠。

★ 每个关键元素都带 data-* 锚点，断言只认锚点，不靠文字子串猜测。
"""
import json

import engine as E
from kitlib import html as H

FRAMES = ["login", "login_error", "login_locked", "main_employee", "main_salesman",
          "avatar_menu", "avatar_single", "expired", "nav_collapsed",
          "e403", "e404", "e500", "offline", "tpl_empty", "tpl_skeleton", "tpl_error"]

FRAME_TITLE = {
    "login": "登录页：账号密码 + 企业微信扫码两种入口、图形验证码",
    "login_error": "登录失败提示：第 4 次失败，提示剩余 1 次",
    "login_locked": "登录锁定：第 5 次失败后锁定 15 分钟",
    "main_employee": "主框架·员工角色：左侧 9 项一级导航 + 顶栏 4 项",
    "main_salesman": "主框架·业务员角色：导航项随角色变化",
    "avatar_menu": "头像菜单：含角色切换入口（双角色账号）",
    "avatar_single": "头像菜单·单一角色账号：无切换项（边界）",
    "expired": "会话过期弹窗：含重新登录按钮",
    "nav_collapsed": "导航折叠态：仅显示图标位",
    "e403": "异常页 403 无权限：返回按钮",
    "e404": "异常页 404 页面不存在：返回按钮",
    "e500": "异常页 500 服务异常：重试按钮",
    "offline": "异常页 网络断开：重试按钮",
    "tpl_empty": "三态·表格空态：插画占位 + 引导按钮",
    "tpl_skeleton": "三态·骨架屏加载态：骨架 8 行、数据行 0",
    "tpl_error": "三态·接口报错态：错误编号 + 错误说明 + 重试",
}

# 每帧的页面状态（服务端按此渲染，不靠 JS 切换）
FRAME_STATE = {
    "login":         dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "login_error":   dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "login_locked":  dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "main_employee": dict(panel="pwd",  role="员工",   collapsed=False, menu=False, expired=False),
    "main_salesman": dict(panel="pwd",  role="业务员", collapsed=False, menu=False, expired=False),
    "avatar_menu":   dict(panel="pwd",  role="员工", collapsed=False, menu=True,  expired=False),
    "avatar_single": dict(panel="pwd",  role="员工", collapsed=False, menu=True,  expired=False),
    "expired":       dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=True),
    "nav_collapsed": dict(panel="pwd",  role="员工", collapsed=True,  menu=False, expired=False),
    "e403":          dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "e404":          dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "e500":          dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "offline":       dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "tpl_empty":     dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "tpl_skeleton":  dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
    "tpl_error":     dict(panel="pwd",  role="员工", collapsed=False, menu=False, expired=False),
}


def _login(frame):
    """登录页：两种入口 + 图形验证码 + 错误/锁定提示。"""
    L = ['<div class="login-wrap">',
         '<div class="login-box">',
         '<div class="brand">会员空间平台</div>',
         '<div class="sub">员工工作台 · 示例空间一号站（虚构）</div>',
         '<div class="tabs" id="loginTabs">',
         '<button class="tab on" data-panel="pwd">账号密码登录</button>',
         '<button class="tab" data-panel="wx">企业微信扫码</button>',
         '</div>']
    L.append('<div class="panel" data-panel-name="pwd">')
    L.append('<label>账号<input id="acc" value="%s" readonly></label>' % H.esc(E.DEFAULT_ACCOUNT))
    L.append('<label>密码<input id="pwd" type="password" value="········" readonly></label>')
    L.append('<label>图形验证码<span class="cap-row">'
             '<input id="cap" value="7K3D" readonly>'
             '<span class="cap" id="capImg">7 K 3 D</span></span></label>')
    L.append('<button class="btn primary" id="btnLogin">登 录</button>')
    L.append("</div>")
    L.append('<div class="panel" data-panel-name="wx" style="display:none">')
    L.append('<div class="qr" id="wxQr">二维码占位</div>')
    L.append('<div class="sub">请用企业微信扫描上方二维码</div>')
    L.append('<button class="btn ghost" id="btnQrRefresh">刷新二维码</button>')
    L.append("</div>")
    if frame == "login_error":
        st, msg = E.login_attempt(E.MAX_FAIL_BEFORE_LOCK)      # 第 4 次失败
        L.append('<div class="alert fail" id="loginMsg" data-login-state="%s">%s</div>'
                 % (st, H.esc(msg)))
    elif frame == "login_locked":
        st, msg = E.login_attempt(E.LOCK_THRESHOLD)            # 第 5 次失败 → 锁定
        L.append('<div class="alert locked" id="loginMsg" data-login-state="%s">%s</div>'
                 % (st, H.esc(msg)))
    L += ['<div class="sub small">账号与站点均为虚构，仅用于原型演示</div>',
          "</div>", "</div>"]
    return "\n".join(L)


def _nav(role, collapsed):
    """左侧一级导航：按角色取项，逐项带 data-nav-item 锚点。"""
    items = E.nav_of(role)
    L = ['<nav class="side%s" id="sideNav" data-role="%s" data-collapsed="%s">'
         % (" collapsed" if collapsed else "", H.esc(role),
            "1" if collapsed else "0")]
    L.append('<div class="side-head">')
    L.append('<button class="fold" id="btnFold" title="折叠/展开">≡</button>')
    L.append('<span class="site" data-site="%s">%s</span>' % (H.esc(E.SITES[0]), H.esc(E.SITES[0])))
    L.append("</div>")
    L.append('<ul class="nav" id="navList">')
    for it in items:
        L.append('<li class="nav-i" data-nav-item="%s"><i class="ic">▤</i><span class="tx">%s</span></li>'
                 % (H.esc(it), H.esc(it)))
    L.append("</ul>")
    L.append("</nav>")
    return "\n".join(L)


def _topbar(account, role, menu_open, switchable):
    """顶栏 4 项：站点切换 / 全局搜索 / 消息铃铛（未读）/ 头像菜单。"""
    L = ['<header class="top" id="topBar">']
    L.append('<div class="tb-i" data-topbar-item="站点切换">'
             '<select id="siteSel">')
    for s in E.SITES:
        L.append('<option data-site="%s">%s</option>' % (H.esc(s), H.esc(s)))
    L += ["</select></div>"]
    L.append('<div class="tb-i" data-topbar-item="全局搜索">'
             '<input id="gsearch" placeholder="搜索会员、SOP、商机…"></div>')
    L.append('<div class="tb-i bell" data-topbar-item="消息铃铛" id="bell">'
             '<span class="ic-msg">铃</span><b class="badge" data-unread="%d">%d</b></div>' % (E.UNREAD, E.UNREAD))
    L.append('<div class="tb-i" data-topbar-item="头像菜单" id="avatar">')
    L.append('<span class="av" data-person="%s">%s</span>' % (H.esc(account), H.esc(account)))
    if menu_open:
        L.append('<div class="menu" id="avatarMenu">')
        L.append('<div class="mi" id="menuRole">当前角色：%s</div>' % H.esc(role))
        if switchable:
            other = [r for r in E.ROLES if r != role][0]
            L.append('<div class="mi sw" id="menuSwitch" data-switch-to="%s">切换为%s</div>'
                     % (H.esc(other), H.esc(other)))
        else:
            L.append('<div class="mi disabled" id="menuNoSwitch">'
                     '本账号仅有单一角色，无可切换项</div>')
        L.append('<div class="mi" id="menuLogout">退出登录</div>')
        L.append("</div>")
    L.append("</div>")
    L.append("</header>")
    return "\n".join(L)


def _page_resource(frame):
    """主内容区：按当前帧给出三态 / 表格 / 异常页的其中一种。"""
    if frame in ("e403", "e404", "e500", "offline"):
        e = E.ERR_BY_ID[frame]
        L = ['<div class="errpage" id="errorPage" data-error-id="%s">' % H.esc(frame)]
        L.append('<div class="ecode" data-error-code="%s">%s</div>'
                 % (H.esc(e["code"]), H.esc(e["code"])))
        L.append('<div class="etitle">%s</div>' % H.esc(e["title"]))
        L.append('<div class="sub">%s</div>' % H.esc(e["desc"]))
        L.append('<div class="eact">')
        if e["action"] == "返回":
            L.append('<button class="btn" data-action="返回">返回上一页</button>')
        else:
            L.append('<button class="btn primary" data-action="重试">重试</button>')
        L.append("</div>")
        L.append("</div>")
        return "\n".join(L)

    if frame == "tpl_skeleton":
        L = ['<div class="tpl" id="tplSkeleton" data-skeleton-rows="%d">' % E.SKELETON_ROWS]
        L.append('<div class="tbl-h">会员列表</div>')
        for i in range(E.SKELETON_ROWS):
            L.append('<div class="sk-row"><i></i><i></i><i></i><i></i><i></i><i></i></div>')
        L.append('<div class="sk-note">正在加载…</div>')
        # 骨架态数据行必须为 0（防「假加载」）
        L.append('<div class="rows" data-data-rows="%d"></div>' % E.SKELETON_DATA_ROWS)
        L.append("</div>")
        return "\n".join(L)

    if frame == "tpl_empty":
        L = ['<div class="tpl" id="tplEmpty">']
        L.append('<div class="tbl-h">会员列表</div>')
        L.append('<div class="empty-box" data-empty="1">')
        L.append('<div class="illo" data-illustration="%s">◇ 插画占位</div>'
                 % H.esc(E.TPL_EMPTY["illustration"]))
        L.append('<div class="etitle">%s</div>' % H.esc(E.TPL_EMPTY["title"]))
        L.append('<button class="btn primary" data-guide="%s">%s</button>'
                 % (H.esc(E.TPL_EMPTY["guide"]), H.esc(E.TPL_EMPTY["guide"])))
        L.append("</div>")
        L.append("</div>")
        return "\n".join(L)

    if frame == "tpl_error":
        L = ['<div class="tpl" id="tplError">']
        L.append('<div class="tbl-h">会员列表</div>')
        L.append('<div class="err-box" data-error-state="1">')
        L.append('<div class="etitle">%s</div>' % H.esc(E.TPL_ERROR["title"]))
        L.append('<div class="ecode-sm" data-error-code="%s">错误编号：%s</div>'
                 % (H.esc(E.TPL_ERROR["error_code"]), H.esc(E.TPL_ERROR["error_code"])))
        L.append('<div class="sub">表格数据加载失败，请稍后重试。</div>')
        L.append('<button class="btn primary" data-action="%s">%s</button>'
                 % (H.esc(E.TPL_ERROR["retry_text"]), H.esc(E.TPL_ERROR["retry_text"])))
        L.append("</div>")
        L.append("</div>")
        return "\n".join(L)

    # 正常内容区（主框架各帧共用）
    L = ['<div class="content">', '<h2 class="page-h">会员列表</h2>',
         '<div class="sub">共 25 家企业（虚构）· 每页 20 条</div>',
         '<table class="tbl" id="tblDemo">',
         "<thead><tr><th>企业名称</th><th>行业</th><th>等级</th><th>负责员工</th></tr></thead>",
         "<tbody>"]
    demo = [("示例科技有限公司", "信息技术", "核心", "张三（虚构）"),
            ("示例生物医药有限公司", "生物医药", "成长", "李四（虚构）"),
            ("示例物流服务有限公司", "现代物流", "基础", "王五（虚构）")]
    for r in demo:
        L.append("<tr>" + "".join("<td>%s</td>" % H.esc(c) for c in r) + "</tr>")
    L += ["</tbody>", "</table>", "</div>"]
    return "\n".join(L)


def _expired():
    return ('<div class="modal" id="expiredModal" data-expired="1">'
            '<div class="mbox"><div class="mtitle">会话已过期</div>'
            '<div class="sub">%s</div>'
            '<div class="mact"><button class="btn primary" data-action="重新登录">%s</button></div>'
            "</div></div>") % (H.esc(E.EXPIRED_TEXT), H.esc(E.EXPIRED_BTN))


JS = r"""
// ═══════════ 画板切换：16 帧各一个独立 HTML（docs/frames/f_*.html），
// 相对路径引用 → 断网双击 index.html 也能逐帧跳转打开 ═══════════
function __fb(){
  // 当前页在 docs/ 还是在 docs/frames/ 下 —— 决定相对路径前缀，
  // 否则从 frames/f_x.html 里再跳会变成 frames/frames/f_y.html（ERR_FILE_NOT_FOUND）
  return /\/frames\//.test(location.pathname) ? '' : 'frames/';
}
function goFrame(f){
  if(!f || !/^[a-z0-9_]+$/.test(f)) return;
  location.href = __fb() + 'f_' + f + '.html';
}
// 文档承诺的切换方式：index.html?frame=xxx —— 这里是真实现，不是文案
(function(){
  var m = /[?&]frame=([a-z0-9_]+)/i.exec(location.search || '');
  if(!m) return;
  var want = m[1].toLowerCase();
  var cur = (window.__DATA__ && window.__DATA__.frame) || '';
  if(want !== cur){ location.replace(__fb() + 'f_' + want + '.html'); }
})();
// 画板索引下拉：任意一帧直达（异常页/三态也在这里能打开）
var fj = document.getElementById('frameJump');
if(fj){ fj.addEventListener('change', function(){ goFrame(fj.value); }); }
// 头像点击 → 头像菜单帧
var av = document.getElementById('avatar');
if(av){ av.style.cursor='pointer';
  av.addEventListener('click', function(ev){
    // ★ 菜单在 #avatar 内部：点菜单项会冒泡到这里，若不放行就变成
    //   「点切换角色 → 先跳回头像菜单帧 → 260ms 后的切角色跳转被卸载吞掉」
    if(ev.target && ev.target.closest && ev.target.closest('#avatarMenu')) return;
    setTimeout(function(){ goFrame('avatar_menu'); }, 120);
  }); }

// 登录入口切换
document.querySelectorAll('#loginTabs .tab').forEach(function(t){
  t.addEventListener('click',function(){
    document.querySelectorAll('#loginTabs .tab').forEach(function(x){x.classList.remove('on');});
    t.classList.add('on');
    var name=t.getAttribute('data-panel');
    document.querySelectorAll('.panel[data-panel-name]').forEach(function(p){
      p.style.display = (p.getAttribute('data-panel-name')===name)?'':'none';
    });
    document.body.setAttribute('data-login-panel', name);
  });
});

// 角色切换（只在双角色账号出现入口）
function bindSwitch(){
  var sw=document.getElementById('menuSwitch');
  if(sw && !sw.__b){
    sw.__b=1;
    sw.addEventListener('click',function(){
      var to=sw.getAttribute('data-switch-to');
      document.body.setAttribute('data-switched-to', to);
      var nav=document.getElementById('sideNav');
      if(nav){ nav.setAttribute('data-role', to); }
      setTimeout(function(){ goFrame('main_salesman'); }, 260);
      // 按新角色重建导航项
      var ul=document.getElementById('navList');
      if(ul && window.__DATA__ && window.__DATA__.navByRole){
        var items=window.__DATA__.navByRole[to] || [];
        ul.innerHTML=items.map(function(x){
          return '<li class="nav-i" data-nav-item="'+x+'"><i class="ic">▤</i><span class="tx">'+x+'</span></li>';
        }).join('');
        document.body.setAttribute('data-nav-count', String(items.length));
        document.body.setAttribute('data-nav-items', items.join(','));
      }
    });
  }
}

// 导航折叠
var fold=document.getElementById('btnFold');
if(fold){ fold.addEventListener('click',function(){
  var nav=document.getElementById('sideNav');
  if(!nav) return;
  var c=nav.getAttribute('data-collapsed')==='1';
  nav.setAttribute('data-collapsed', c?'0':'1');
  nav.classList.toggle('collapsed');
  document.body.setAttribute('data-collapsed', c?'0':'1');
  setTimeout(function(){ goFrame('nav_collapsed'); }, 200);
});}

// 登录按钮
var bl=document.getElementById('btnLogin');
if(bl){ bl.addEventListener('click',function(){
  var m=document.getElementById('loginMsg');
  if(m){ document.body.setAttribute('data-login-state', m.getAttribute('data-login-state')); }
  document.body.setAttribute('data-login-clicked','1');
  setTimeout(function(){ goFrame('main_employee'); }, 220);
});}

if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',bindSwitch);}else{bindSwitch();}
"""



def _framebar(cur):
    """画板索引条：任何一帧都能从 index.html 下拉直达，也可 ?frame=xxx 直开。"""
    L = ['<div class="framebar" id="frameJumpBar" data-frame-count="%d">' % len(FRAMES),
         '<span class="fb-l">画板索引</span>',
         '<select id="frameJump" data-cur="%s">' % H.esc(cur)]
    for i, f in enumerate(FRAMES, 1):
        L.append('<option value="%s"%s>%02d %s</option>'
                 % (H.esc(f), " selected" if f == cur else "", i,
                    H.esc(FRAME_TITLE.get(f, f))))
    L.append("</select>")
    L.append('<span class="fb-r">当前帧 <b data-cur-frame="%s">%s</b>'
             ' ｜ 直开任意帧：<code>index.html?frame=xxx</code></span>'
             % (H.esc(cur), H.esc(cur)))
    L.append("</div>")
    return "\n".join(L)


def build(frame="login"):
    st = FRAME_STATE.get(frame, FRAME_STATE["login"])
    account = E.DEFAULT_ACCOUNT
    if frame == "avatar_single":
        account = "李四（虚构）"          # 单角色账号：不可切换
    role, collapsed, menu_open = st["role"], st["collapsed"], st["menu"]
    switchable = E.can_switch(account)

    if frame in ("login", "login_error", "login_locked"):
        body = [_framebar(frame), '<div class="wrap-login">', _login(frame), "</div>"]
    else:
        body = [_framebar(frame), '<div class="shell" data-frame="%s">' % H.esc(frame),
                _nav(role, collapsed),
                '<div class="main">',
                _topbar(account, role, menu_open, switchable),
                _page_resource(frame),
                "</div>", "</div>"]
        if st["expired"]:
            body.append(_expired())

    data = dict(frame=frame, role=role, account=account, switchable=switchable,
                navByRole={r: E.nav_of(r) for r in E.ROLES},
                navAll=E.NAV_ALL, topbar=E.TOPBAR, unread=E.UNREAD,
                sites=E.SITES, people=E.people_labels())
    return H.page("工作台外壳原型 %s" % FRAME_TITLE.get(frame, frame),
                  H.BASE_CSS + CSS, "\n".join(body),
                  json.dumps(data, ensure_ascii=False), JS)


CSS = """
.framebar{display:flex;align-items:center;gap:10px;padding:7px 14px;background:#f0f0f0;
border-bottom:1px solid #c8c8c8;font-size:12px;color:#666666}
.framebar select{background:#eeeeee;color:#1a1a1a;border:1px solid #999999;border-radius:6px;
padding:4px 8px;font-size:12px;max-width:520px}
.framebar .fb-r{margin-left:auto;color:#666666}
.framebar code{background:#eeeeee;border:1px solid #c8c8c8;border-radius:4px;padding:1px 5px;
color:#333333}
.wrap-login{min-height:100vh;display:flex;align-items:center;justify-content:center}
.login-box{width:380px;background:#f7f7f7;border:1px solid #c8c8c8;border-radius:12px;padding:26px}
.brand{font-size:20px;font-weight:600;margin-bottom:4px}
.login-box label{display:block;margin-top:12px;font-size:12px;color:#666666}
.login-box input{width:100%;margin-top:4px}
.cap-row{display:flex;gap:8px;align-items:center}
.cap-row input{flex:1}
.cap{background:#ffffff;border:1px solid #999999;border-radius:6px;padding:7px 12px;
letter-spacing:4px;font-family:monospace;color:#333333}
.tabs{display:flex;gap:6px;margin:14px 0 4px;border-bottom:1px solid #c8c8c8;padding-bottom:8px}
.tab{background:transparent;border:0;color:#666666;padding:6px 10px;cursor:pointer;font-size:13px}
.tab.on{color:#111111;font-weight:600;border-bottom:2px solid #111111}
.qr{width:150px;height:150px;margin:18px auto;border:1px dashed #999999;border-radius:8px;
display:flex;align-items:center;justify-content:center;color:#666666;font-size:12px}
.alert{margin-top:12px;padding:9px 12px;border-radius:8px;font-size:12px}
.alert.fail{background:#e0e0e0;border:1px solid #222222;border-left:4px solid #111111;color:#111111}
.alert.fail::before{content:"▲ ";font-weight:700}
.alert.locked{background:#f2f2f2;border:1px dashed #444444;border-left:4px dashed #444444;color:#222222}
.alert.locked::before{content:"◷ ";font-weight:700}
.shell{display:grid;grid-template-columns:220px 1fr;min-height:100vh}
.shell:has(.side.collapsed){grid-template-columns:64px 1fr}
.side{background:#f7f7f7;border-right:1px solid #c8c8c8}
.side.collapsed .tx,.side.collapsed .site{display:none}
.side-head{display:flex;align-items:center;gap:8px;padding:12px;border-bottom:1px solid #c8c8c8}
.fold{background:transparent;border:1px solid #999999;color:#333333;border-radius:6px;
width:26px;height:26px;cursor:pointer}
.site{font-size:12px;color:#666666}
.nav{list-style:none;margin:0;padding:8px}
.nav-i{display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:6px;
font-size:13px;color:#333333;cursor:pointer}
.nav-i:hover{background:#e0e0e0}
.nav-i .ic{font-size:11px;color:#666666}
.main{display:flex;flex-direction:column}
.top{display:flex;align-items:center;gap:14px;padding:10px 18px;border-bottom:1px solid #c8c8c8;
background:#eeeeee}
.tb-i{font-size:12px;color:#333333;position:relative}
.tb-i select,.tb-i input{width:auto;min-width:120px;padding:5px 8px}
.ic-msg{display:inline-block;border:1px solid #666666;border-radius:3px;font-size:11px;
line-height:14px;padding:0 3px;margin-right:2px;color:#333333;vertical-align:middle}
.bell .badge{background:#333333;color:#ffffff;border-radius:999px;font-size:10px;
padding:1px 6px;margin-left:3px}
.tb-i:last-child{margin-left:auto}
.av{background:#333333;color:#ffffff;border-radius:999px;padding:5px 12px;font-size:12px;cursor:pointer}
.menu{position:absolute;right:0;top:32px;background:#f7f7f7;border:1px solid #c8c8c8;
border-radius:8px;min-width:190px;padding:6px;z-index:9}
.mi{padding:8px 10px;border-radius:6px;font-size:12px;cursor:pointer}
.mi:hover{background:#e0e0e0}
.mi.disabled{color:#999999;cursor:default}
.mi.disabled:hover{background:transparent}
.mi.sw{color:#111111;font-weight:600}
.mi.sw::before{content:"→ "}
.content{padding:18px}
.page-h{font-size:16px;margin:0 0 4px}
.errpage{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;
padding:60px 20px;text-align:center}
.ecode{font-size:56px;font-weight:700;color:#999999;line-height:1.1;font-family:monospace}
.etitle{font-size:16px;margin:8px 0 6px}
.eact{margin-top:18px}
.tpl{padding:18px}
.tbl-h{font-size:14px;font-weight:600;margin-bottom:12px}
.sk-row{display:grid;grid-template-columns:repeat(6,1fr);gap:8px;margin-bottom:8px}
.sk-row i{display:block;height:12px;background:#c8c8c8;border-radius:3px;animation:p 1.2s infinite}
@keyframes p{0%,100%{opacity:.45}50%{opacity:.9}}
.sk-note{text-align:center;color:#666666;font-size:12px;margin-top:10px}
.empty-box{border:1px dashed #999999;border-radius:10px;padding:44px;text-align:center}
.err-box{border:1px solid #333333;border-left:4px solid #111111;border-radius:10px;padding:44px;text-align:center}
.illo{font-size:12px;color:#666666;margin-bottom:14px}
.ecode-sm{font-family:monospace;color:#111111;font-weight:700;font-size:12px;margin:6px 0}
.modal{position:fixed;inset:0;background:#00000066;display:flex;align-items:center;justify-content:center}
.mbox{background:#f7f7f7;border:1px solid #c8c8c8;border-radius:12px;padding:22px;width:380px;text-align:center}
.mtitle{font-size:15px;margin-bottom:8px}
.mact{margin-top:16px}
.tbl{width:100%;border-collapse:collapse;font-size:12px}
.tbl th,.tbl td{border-bottom:1px solid #c8c8c8;padding:7px 9px;text-align:left}
.tbl th{color:#666666;font-weight:500;background:#eeeeee}
.btn{background:#333333;color:#ffffff;border:0;border-radius:8px;padding:8px 16px;
cursor:pointer;font-size:12px}
.btn.primary{background:#1f1f1f}
.btn.ghost{background:#777777}
"""
