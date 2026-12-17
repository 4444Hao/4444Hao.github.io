# 4444hao · DIPTYCH / V3.0

两个入口，一套投放即发布系统。首页是门扉选择界面，不展示文章列表、计数、头像或宣传语。走心旁白使用白纸漫画索引，数字工坊使用黑色石墨索引。

## 日常维护

- `content/journal/`：文字、随笔、生活与思考；初始 50 篇历史 HTML。
- `content/workshop/`：知识手记、科研、技术、项目与实验；初始为空。
- 文件名或网页包目录名为默认永久标识。移动分类不改链接，改名会改默认标识，需保持原 `blog:slug`。
- 新增、修改或删除内容后 `git add -A`、`git commit -m "Update content"`、`git push`。Actions 自动重建与部署，无需编辑索引。

单文件 HTML 放入对应目录，支持中文文件名；UTF-8 编码。多文件网页用 `content/workshop/my-project/index.html`，资源相对路径保持不变。任意独立 HTML 正文的 CSS/JS 不被门户主题改写。公开仓库不可放入秘密、草稿或未授权素材。`blog:status=draft` 只是排除部署，并不使公开仓库文件私密。

可选元数据（仅 title 也可以）：

```html
<title>我的新内容</title>
<meta name="description" content="摘要">
<meta name="blog:tags" content="数学,AI">
<meta name="blog:type" content="note">
<meta name="blog:date" content="2026-12-17">
<meta name="blog:cover" content="/assets/visual/workshop/covers/default/room.webp">
```

`blog:type` 可用 note / research / guide / project / experiment / art，或其他自定义类型。未提供标题时使用文件名；未提供日期时尝试 Git 历史。未找到日期则留空。

## 自动封面

优先级：`blog:cover`（本地公共素材或自身网页包内资源）→ 网页包 `cover.webp` / `cover.png` / `cover.jpg` / `cover.jpeg` / `cover.gif` / `cover.svg` → `site.json` 中标签对应的素材组 → 本栏目 default 素材。缺失显式封面时警告并尝试下一级。使用 `blog:cover=none` 隐藏缩略图。素材通过 slug 与文件名的确定性散列匹配，同一素材库下重复构建不会改变配图。添加新素材可能使部分配图重新匹配。

`assets/visual/journal/covers/` 与 `assets/visual/workshop/covers/` 为可替换艺术素材库（初始 24 + 6 张，从已选概念图裁切）。这些装饰画不代表文章中的真实场景。GIF / 动画 WebP / APNG 缩略图自动生成首帧静态 WebP，支持鼠标悬停播放，触屏与减少动态效果时保持静止。SVG 可作为静态图使用，SVG 自带动画不由此机制控制。

## 视觉替换

`site.json` 中 `home.scene`、`home.journal`、`home.workshop` 及栏目 `banner`、`sidebar` 控制图像。桌面门扉图默认比例 1672:941；更换时保持两扇门的相对位置，或者同步调整 `assets/home.css` 的定位。移动端独立使用两个门扉图。栏目 banner/sidebar 可设为 null 自动隐藏。图片、GIF、WebP 等本地资源可替换。首页、栏目主题与独立 HTML 内容分离。首页原选图已去除嵌入文字，标题及入口为真实 HTML；去字处保留轻微修补纹理。

## 构建和预览

Python 3.11+，Pillow 用于生成动图首帧。

```powershell
python -m pip install -r requirements.txt
python scripts/build.py
python -m http.server 8000 --directory dist
```

访问 `http://localhost:8000/`，Ctrl+C 结束。`dist/` 是自动生成的部署目录，不提交 Git。

## 部署

GitHub 仓库 4444Hao/4444hao.github.io，main 分支，Settings → Pages → Source = GitHub Actions。保留 `.git` 与原 Pages 配置。原 Cloudflare Pages 工作流保留：凭证缺失时跳过，有凭证时部署既有项目（需线上验证）。两套 Actions 安装 Pillow 后运行构建器。

旧版 `/essays/{slug}/`、旧文章类型入口保留，`/knowledge/` 跳转 `/workshop/`，`/notes/` 保留历史短记入口。旧 `content/notes/` 如果还有文件，应先迁移到 workshop；构建器拒绝静默丢弃。原 Markdown 归档单独保存在历史私人包，不放入公开仓库。

## 注意

HTML 为任意可执行网页，应只发布可信内容，特别是 JavaScript 和外部依赖。构建器验证常见本地 HTML 资源引用，不保证所有 CSS/JS 动态加载路径、外部服务、浏览器交互均正常。原 GitHub Pages 部署凭证及真实浏览器效果需实际验证。
