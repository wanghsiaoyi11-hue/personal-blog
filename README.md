# 个人博客 · Blog

Python Programming · Project 3 的个人博客实现：首页介绍作者并列出全部文章，游客可读全部内容，
登录用户可以写文章、编辑自己的文章；另外带一个后台可维护的**项目展示位**，用来陈列后续作品。

界面语言为中文，配色清淡偏暖；不使用任何外链资源（字体、图标、图片全部本地或系统内置），离线打开即可完整呈现。

## 作业要求与实现的对应关系

| 作业要求 | 实现位置 |
| --- | --- |
| 首页自我介绍（名字、写什么） | `Blog/settings.py` 的 `SITE_PROFILE` → `blogs/context_processors.py` → `templates/blogs/home.html` |
| 按日期列出全部文章（标题 + 日期） | `blogs/views.py::HomeView`，模型 `Meta.ordering = ["-date_added", "-id"]` |
| 全文容易找到 | `blogs:post_detail` 文章详情页 |
| 起始两篇文章（超级用户 + 后台添加） | `python manage.py seed_demo`；也可在 `/admin/` 手动添加 |
| 项目名 Blog、应用 blogs | `Blog/`（settings 包）+ `blogs/`（应用） |
| 模型 BlogPost：title / text / date_added / owner | `blogs/models.py` |
| 新建表单：保存时把 owner 设为当前用户 | `blogs/views.py::PostCreateView.form_valid` |
| 编辑表单：载入原值并更新同一条记录 | `blogs/views.py::PostUpdateView`（`UpdateView` 直接更新原对象） |
| 游客可读、游客不能写、作者可改、他人被拒绝 | `blogs/views.py::PostUpdateView.test_func` + `blogs/tests.py` 四条用例 |
| 提交 GitHub 仓库 + PDF 报告 | 见文末「提交清单」 |

## 目录结构

```
personal-blog/
├─ Blog/                  # 项目配置（settings / 根路由）
├─ blogs/                 # 博客应用
│  ├─ models.py           # BlogPost（文章）、Project（项目展示）
│  ├─ forms.py            # 新建/编辑共用的 BlogPostForm
│  ├─ views.py            # 首页、详情、新建、编辑、项目页
│  ├─ urls.py             # 应用路由（命名空间 blogs）
│  ├─ admin.py            # 后台注册
│  ├─ context_processors.py  # 把署名信息注入所有模板
│  ├─ management/commands/seed_demo.py  # 一键生成演示数据
│  └─ tests.py            # 访问规则与展示位的自动化用例
├─ templates/             # 全部页面模板
├─ static/css/style.css   # 主题样式（暖色系）
├─ requirements.txt
└─ manage.py
```

## 本地运行

```bash
cd personal-blog
python -m venv .venv                 # 需要 Python 3.12+（Django 6.x）
.venv\Scripts\activate               # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo           # 可选：超级用户 + 两个账号 + 两篇文章 + 项目数据
python manage.py runserver
```

浏览器打开 <http://127.0.0.1:8000/>。

`seed_demo` 可以重复执行，不会产生重复数据；如果想从零开始，删掉 `db.sqlite3` 再 `migrate` 即可。

## 演示账号

| 账号 | 密码 | 用途 |
| --- | --- | --- |
| `admin` | `admin12345` | 超级用户，进 `/admin/` 写文章、维护项目展示位 |
| `mina` | `blogpass123` | 作者账号，发布并编辑自己的文章 |
| `kai` | `blogpass123` | 另一个登录账号，用来验证「不能改别人的文章」 |

也可以直接打开 `/accounts/register/` 自己注册（注册后自动登录）；注册出来的账号仍然只能改自己的文章。

## 权限验证（对应 PPT 第 4 页的四行）

1. **游客**：退出登录，首页与任意文章都能读；点「写文章」会跳到登录页（带 `?next=`，登录后回到原地址）。
2. **游客**：直接访问 `/post/new/` 或 `/post/<id>/edit/`，一律 302 到登录页。
3. **mina**：登录后发布一篇文章，再编辑它的标题，同一篇文章显示新标题，数据库里不会多出一条。
4. **kai**：登录后打开 mina 那篇文章的编辑地址，得到 403 说明页，POST 提交的修改同样被拒绝，原文不变。

第 4 条的关键在校验时机：`UserPassesTestMixin.dispatch` 在表单处理之前就比对 `post.owner` 与 `request.user`，
不匹配的请求进不到 `form_valid`。

自动化版本：

```bash
python manage.py test -v 2
```

## 项目展示位

- 数据来自 `Project` 模型：项目名、一句话简介、详细说明、技术栈、卡片配色、状态、仓库/在线地址、是否在首页展示、排序。
- 点任意项目卡片会弹出详情窗口（完整说明、技术栈、GitHub 仓库链接）；首页展示条与 `/projects/` 都能打开，Esc 或点遮罩关闭。
- 登录 `/admin/` → 「项目」→ 新增即可；勾选「在首页展示」并填一个较小的排序数字，它就会出现在首页展示条。
- 首页最多展示 3 个项目，`/projects/` 展示全部（按排序号）。
- 卡片配色五选一：暖沙 / 陶土 / 鼠尾草 / 雾蓝 / 琥珀。
- GitHub 链接填在后台的「仓库地址」字段，留空时弹窗会提示「链接稍后补上」。

## 账号与个人设置

- `/accounts/register/`：自助注册（用户名 + 两次密码），成功后直接登录。密码规则用 Django 自带的校验器，提示随 `zh-hans` 已中文化。
- `/accounts/settings/`：个人设置页，需要登录。里面是账号信息（用户名、加入时间、已发布篇数）、页面色调开关，以及自己最近 10 篇文章的入口。导航右上角的用户名就是进这里的入口。
- 注册不会改变权限规则：新账号能读全部文章、能写自己的、改别人的照样 403。

## 色调开关

- 登录后在 `/accounts/settings/` 的个人设置页里有「色调」四个开关：暖白（默认）/ 冷白 / 淡蓝 / 夜间；点选立即生效，存在 localStorage，刷新和跳页都保持（换账号或退出也不会丢，它记在这台浏览器上）。
- 四套色板在 `static/css/style.css` 顶部：`:root` 是暖白，`[data-theme="cool"|"blue"|"dark"]` 是另外三套，每套只定义二十来个变量。
- 边框、悬停底色、遮罩、投影这些不重复写，用 `color-mix()` 从主色推导（`:root` 里「由上面推导」那一段），所以换色只要改色值。
- 想加第五套：复制一个 `[data-theme="xxx"]` 块改名改色值，再在 `templates/blogs/settings.html` 的色调开关里加一个 `<button class="theme-chip" data-theme-set="xxx">`，`theme.js` 会自动接管，不用改脚本。

## 随机背景

- 图源开关在 `static/js/random-bg.js` 顶部的 `ENABLED_SOURCES`，现在是 `['lolicon']`：**只用 Lolicon，dmoe 已隔离**（代码还在 `sources` 里，不参与轮换；想恢复双源轮换改成 `['lolicon', 'dmoe']` 即可，每次加载或点右下角「换一张背景」轮到下一个，失败自动换另一个）。
  - **Lolicon API**（`https://api.lolicon.app/setu/v2`）：服务端代取，接口是 `GET /api/background/`（`blogs/views.py::random_background`，用 PyPI 的 `lolicon-api` 包，已写进 `requirements.txt`）。浏览器直连带 `Origin` 的请求会被它 403，所以必须走服务端。请求参数：`r18=0`、`excludeAI=true`、`aspectRatio=gt1`（横图，宽 > 高）、`num=20`、`size=[regular, original]`；拿到一批候选后缓存成「图池」随机取（见下）。
  - **dmoe**（`https://www.dmoe.cc/random.php`）：浏览器直接取 JPEG，样本基本都是 1920×1080 或 2048×1152。
- 比例：只接受**横图（宽 > 高）**，不再卡 16:9。Lolicon 那边用 `aspectRatio=gt1` 在服务端筛；dmoe 没有比例参数，由浏览器预加载后检查 `naturalWidth > naturalHeight`，不满足就当作这个源失败。显示层是 `position: fixed; inset: -8px; background-size: auto 100%; background-position: center`：**上下顶格、按比例缩放**——图比屏幕宽就居中裁掉两侧，图比屏幕窄两侧就露出底色（`--bg`）。
- 标签过滤留了位置：`Blog/settings.py` 的 `BACKGROUND_TAGS`（默认 `[]` 不限制）。规则照 Lolicon 文档：列表项之间是 AND（最多 3 项），同一项里用 `|` 表示 OR，例如 `['風景', 'blue_sky|sky']`；填了之后 `/api/background/` 会带 `tag=` 去取。
- 内容提醒：Lolicon 只过滤了 `r18=0` 和 `excludeAI`，实际抽到的图仍可能是泳装或擦边题材（测试时就抽到过）。要更干净就用 `BACKGROUND_TAGS` 收窄题材，或者把 `ENABLED_SOURCES` 改回 `['dmoe']` / `['lolicon', 'dmoe']`。
- 加载策略（`static/js/random-bg.js`）：
  - **失败快判**：接口出错、图片 `onerror`、比例不对，立刻判失败并在同一轮里马上再抽一张；
  - **抢答**：一张图 3.5 秒还没好，就并行再抽一张，谁先成功显示谁，其余取消（一轮最多 3 张）；
  - **超时**：等服务端给地址 6 秒、等单张图 15 秒；一轮 3 张都失败就保留当前背景（首次失败保持纯暖色底）；
  - **连点「换一张背景」**：250 毫秒内的多次点击合并成一次；加载中再点 = 取消当前这一轮重新抽；每轮有独立编号，旧一轮迟到的结果一律丢弃，不会把新图盖掉；
  - **站内跳页不重抽**：抽到的图地址存进 `sessionStorage`（键 `bg-photo`）。点首页 / 项目 / 写文章等链接或前进后退时（`performance.getEntriesByType('navigation')[0].type` 不是 `reload`）直接复用同一张，**0 次接口请求**；只有 F5 刷新、首次打开或点「换一张背景」才重新抽。
  - **429 不再重试**：Lolicon 限流时服务端回 429（`error: rate_limited`），前端收到 `err.fatal` 就停止这一轮，保留当前背景。
- 服务端图池（`blogs/views.py::random_background`）：Lolicon 实测连发两次就会 429，所以一次 `num=20` 的候选在 Django 缓存里存 15 分钟当「图池」，之后每个请求都从池里取、不再打上游；同时记住最近发过的 8 个 pid，从还没给过的候选里随机挑，挑完一轮才回绕，所以不会每次都挑中同一张。宽于 2600px 的原图改发 `regular`（master1200，比例不变），省流量也省等待。
- 注意：`BACKGROUND_TAGS` 会把可用作品缩得很小——`loli|…` 这组在 r18=0、非 AI、16:9 下实测只有 5 张；放宽成横图（`gt1`）后同样条件一次能拿到 20 张。另外记住规则是「元素之间是**与**、同一项里用 `|` 是**或**」：想让标签越多越贴合，要写成多个元素（如 `['loli', 'original']`，两样都得有），而不是把同义词都塞进一个 `|` 组里。
- 加载完成才淡入，盖一层暖色薄纱只当纹理；右下角按钮加载中只是变淡（`.is-loading`），不会被禁用卡死。
- 调浓淡：`static/css/style.css` 里每套色调各自的 `--veil-top` / `--veil-bottom`，数字越大图越淡（暖白现在 0.6，夜间 0.8/0.88，深色底必须更实，否则图会把底色冲白）。
- 代价：每次打开页面多下载 0.5–1MB 的图，完全离线时直接跳过。

## 修改署名

打开 `Blog/settings.py`，改文件末尾的 `SITE_PROFILE`：`name`（站名兼显示名）、`tagline`、`bio`（每段一个字符串）、`focus`，以及可选的 `location`（不填就不显示地点）。
改完刷新页面即可，不需要改任何模板。

## 部署到 Render（免费，拿 `xxx.onrender.com`）

仓库里已经备好 `render.yaml`（Blueprint）和 `build.sh`：

- 构建：`pip install -r requirements.txt` + `python manage.py collectstatic --noinput`（Whitenoise 托管静态文件，`STORAGES` 用 `CompressedManifestStaticFilesStorage`）；
- 启动：`python manage.py migrate --noinput && python manage.py seed_demo && gunicorn Blog.wsgi:application --bind 0.0.0.0:$PORT`；
- 环境变量：`DJANGO_DEBUG=0`、`SECRET_KEY`（Blueprint 里 `generateValue: true` 自动生成）、`PYTHON_VERSION=3.12.7`；`RENDER_EXTERNAL_HOSTNAME` 由 Render 注入，`settings.py` 会自动把它加进 `ALLOWED_HOSTS` 和 `CSRF_TRUSTED_ORIGINS`（并在这种情形下打开 `SECURE_PROXY_SSL_HEADER` 与 Secure Cookie）。

步骤：Render 控制台 → **New +** → **Blueprint** → 选 GitHub 仓库 `personal-blog`（私有仓库需在授权时勾选给它权限）→ Apply。没有 Blueprint 入口就手建 **Web Service**：Runtime 选 Python，Build Command 填 `bash build.sh`，Start Command 抄上面那条，再手动加三个环境变量。

注意：免费实例 15 分钟没人访问会休眠，再次打开要等约 50 秒冷启动；磁盘是临时的，SQLite 数据在重启/重新部署后回到 `seed_demo` 的初始状态（命令是幂等的，每次启动重跑没问题）。

## 提交清单（PPT 第 5 页）

- [ ] GitHub 仓库：包含 Django 源码、`requirements.txt` 和这份 README
- [ ] PDF 报告：页面流程说明 + 个人贡献 + 网站证据截图（公开首页、作者保存的修改、他人编辑被拒绝）
