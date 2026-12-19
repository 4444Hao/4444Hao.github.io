# 4444hao · DIPTYCH / V3.7

两个入口，一套投放即发布系统。首页是门扉选择界面，不展示文章列表、计数、头像或宣传语。走心旁白使用白纸漫画索引，数字工坊使用黑色石墨索引。

## 日常维护

1. 将 UTF-8 单文件 HTML 或含 `index.html` 的网页包放到 `content/journal/`（走心旁白）或 `content/workshop/`（数字工坊）。普通文字可从 `templates/journal.html` 复制起稿。
2. 在仓库根目录运行 `python scripts/align.py`。Windows 可直接双击 `align.cmd`，成功后在浏览器打开 `http://127.0.0.1:8000/` 预览，按 Ctrl+C 停止服务。
3. 核对预览及 `git status`，将确认发布的源文件和资源一并提交并推送到 `main`。GitHub Actions 自动构建和部署。对齐和构建均不执行 Git 写操作。

| 命令 | 用途 |
| --- | --- |
| `python scripts/align.py --check` | 只读检查元数据。返回 0 表示已对齐，1 表示待写入，2 表示存在错误 |
| `python scripts/align.py` | 登记缺失的永久标识和首发日期，校验并生成 `dist/` |
| `python scripts/align.py --update my-post` | 用文章的 slug 指定一篇已登记的文章，记录本次更新并构建 |
| `python scripts/build.py` | 直接从源文件构建，与 GitHub Pages 使用同一入口 |

## HTML 发布协议

HTML 的 `<head>` 中提供字符编码、移动端 viewport 和非空的 `<title>`，保留完整的 `</head>`。对齐只维护入口文件头部的 `blog:slug`、`blog:published` 和主动登记的 `blog:updated`。正文、样式、模块、SVG、Canvas、Three.js 和媒体均可自行设计。网页包用相对路径引用脚本、模型、贴图等资源，在 HTTP 预览中验证交互。普通文章模板会在详情页读取首发和更新日期。自定义页面可自行读取相同字段。

支持中文文件名。首次对齐会按文件名或网页包目录名固定 `blog:slug`。以后重命名、移动分类或用新版 HTML 替换时，保留原有 slug 和日期字段。公开仓库不可放入秘密、草稿或未授权素材。`blog:status=draft` 只排除对齐和部署。

例如，一篇走心旁白短记可以使用以下头部。除标题和基础文档声明外，其他字段均可省略。

```html
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>我的新内容</title>
<meta name="description" content="摘要">
<meta name="blog:tags" content="日常,阅读">
<meta name="blog:type" content="短记">
</head>
```

Journal 的 `blog:type` 可用随笔（默认）、短记、摘录、专题整理。新旧文章共用类型目录。Workshop 可用 note / research / guide / project / experiment / art 或自定义类型。标签以中英文逗号分隔。Journal 缺少摘要时截取正文开头。

### 日期、排序与历史稿

- `blog:published` 是首发日期，支持 `2026-12-17` 或 `2026-12-17T21:10:35+08:00` 等 ISO 日期时间。省略时区按北京时间解析。新稿首次正式对齐时自动登记到秒，如需指定真实首发时间可在对齐前填写。
- 普通文章优先使用明确提供的 `blog:published`，再兼容旧 `blog:date`，再查完整 Git 历史中的首次加入时间。直接构建遇到无日期或日期无效时会提示并置后。脚本不读取文件修改时间作为日期。
- `blog:updated` 独立记录最近一次主动登记的更新。日常编辑或重复构建沿用已登记的值。列表、归档、类型目录、标签过滤与 RSS 按首发时间倒序，同一时刻及缺少首发时间时用原顺序字段及 slug 保持稳定。首页保留双门。
- `blog:legacy=true` 只用于迁移稿，其中 `blog:date` 表示写作日期，`blog:updated` 表示整理更新日期。缺少首发记录时，列表标明“写于”或“更新”，RSS 省略 pubDate。对齐跳过这些历史源文件。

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

GitHub 仓库 4444Hao/4444hao.github.io，main 分支，Settings → Pages → Source = GitHub Actions。`.github/workflows/pages.yml` 获取完整历史，安装 Pillow 并运行构建器，发布 `dist/` 到 `4444hao.top`。

旧版 `/essays/{slug}/`、旧文章类型入口保留，`/knowledge/` 跳转 `/workshop/`，`/notes/` 保留历史短记入口。旧 `content/notes/` 如果还有文件，应先迁移到 workshop；构建器拒绝静默丢弃。原 Markdown 归档单独保存在历史私人包，不放入公开仓库。

## 注意

HTML 为任意可执行网页，应只发布可信内容，特别是 JavaScript 和外部依赖。构建器验证常见本地 HTML 资源引用，不保证所有 CSS/JS 动态加载路径、外部服务、浏览器交互均正常。原 GitHub Pages 部署凭证及真实浏览器效果需实际验证。
