# 工作台外壳原型 · 页面清单（含页面编号）

> 共 16 帧画板，1440×900，中保真灰度线框。
> 每帧一个独立 HTML，位于 `docs/frames/f_<帧名>.html`，断网双击即可打开；
> 也可用 `docs/index.html?frame=<帧名>` 直接打开任意帧（查询参数切换已实现）；
> 从 `index.html` 出发的点击链全部是真跳转：登录 → 主框架 → 点头像 → 切换为业务员。

## 页面清单

| 序号 | 页面编号 | 画板名称 | 路由 | 角色 | 异常码 | 截图 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | login | 登录页 | /login | — | — | shots/01_login.png |
| 2 | login_error | 登录失败提示 | /login | — | — | shots/02_login_error.png |
| 3 | login_locked | 登录锁定提示 | /login | — | — | shots/03_login_locked.png |
| 4 | main_employee | 主框架·员工角色 | /home | 员工 | — | shots/04_main_employee.png |
| 5 | main_salesman | 主框架·业务员角色 | /home | 业务员 | — | shots/05_main_salesman.png |
| 6 | avatar_menu | 头像菜单·双角色 | /home | 员工 | — | shots/06_avatar_menu.png |
| 7 | avatar_single | 头像菜单·单角色(边界) | /home | 员工 | — | shots/07_avatar_single.png |
| 8 | expired | 会话过期弹窗 | /login | — | — | shots/08_expired.png |
| 9 | nav_collapsed | 导航折叠态 | /home | 员工 | — | shots/09_nav_collapsed.png |
| 10 | e403 | 异常页 403 无权限 | /403 | — | 403 | shots/10_e403.png |
| 11 | e404 | 异常页 404 页面不存在 | /404 | — | 404 | shots/11_e404.png |
| 12 | e500 | 异常页 500 服务异常 | /500 | — | 500 | shots/12_e500.png |
| 13 | offline | 异常页 网络断开 | /offline | — | 网络已断开 | shots/13_offline.png |
| 14 | tpl_empty | 三态·表格空态 | /members | 员工 | — | shots/14_tpl_empty.png |
| 15 | tpl_skeleton | 三态·骨架屏加载态 | /members | 员工 | — | shots/15_tpl_skeleton.png |
| 16 | tpl_error | 三态·接口报错态 | /members | 员工 | E-TBL-500 | shots/16_tpl_error.png |

## 与工单【本单范围】逐项对照

| 工单点名 | 本包落实位置 | 状态 |
| --- | --- | --- |
| 登录页：账号密码 + 企业微信扫码两种入口 | `login` 帧，两个 panel | 已实现 |
| 登录页：图形验证码 | `login` 帧 `#capImg` | 已实现 |
| 登录页：错误提示 | `login_error` 帧 | 已实现 |
| 主框架：左侧一级导航 9 项 | `main_employee` 帧 `#navList` | 已实现 |
| 主框架：顶栏 4 项（站点切换/搜索/铃铛未读/头像菜单） | `main_employee` 帧 | 已实现 |
| 角色切换：双角色账号可切换、切换后导航变化 | `avatar_menu` → `main_salesman` | 已实现 |
| 角色切换：单角色账号无切换项（边界） | `avatar_single` 帧 | 已实现 |
| 异常页 403 / 404 / 500 / 网络断开 | `e403`/`e404`/`e500`/`offline` 四帧 | 已实现 |
| 三态模板：表格空态（插画占位 + 引导按钮） | `tpl_empty` 帧 | 已实现 |
| 三态模板：骨架屏加载态 | `tpl_skeleton` 帧（骨架 8 行、数据行 0） | 已实现 |
| 三态模板：接口报错态（错误编号 + 重试） | `tpl_error` 帧 | 已实现 |
| 交互说明：失败 5 次锁定 15 分钟文案 | `login_locked` 帧 + INTERACTION.md | 已实现 |
| 交互说明：会话过期弹窗并回登录页 | `expired` 帧 + INTERACTION.md | 已实现 |
| 交互说明：导航折叠与展开 | `nav_collapsed` 帧 + INTERACTION.md | 已实现 |

