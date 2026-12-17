# 个人数字空间 · Blog V2.0

HTML-first / Drop-to-Publish v1.0。保留走心旁白的历史内容，另设知识手记、数字工坊。初始公开内容：50 / 0 / 0。

## 一次性替换旧仓库

1. 此包针对旧博客 `4444Hao/4444Hao.github.io` 的根域名站点，非 MyReview。先在原仓库检查 `git status`、`git remote -v`，备份完整仓库及未提交文件；如工作区干净，建议执行 `git tag v1.0-legacy`（若标签未占用）。历史原稿归档包另存于本地或私有仓库，不要解压到公开仓库。
2. 将本 ZIP 解压到独立目录。保留原仓库的 `.git/`（及自己的 `.obsidian/` 等本地配置）。将旧 `content/`、`assets/`、`templates/`、`build.py`、`requirements.txt`、`docs/` 和已被替代的旧部署 workflow 移出仓库至备份位置，再复制本包根目录的全部文件（包括隐藏的 `.github/`、`.gitignore`）。保留并核对其他与本站相关的现有设置（例如自定义域名、其他工作流），不要复制旧生成产物。不要同时保留旧部署工作流，避免竞争发布。原有根目录的静态发布文件如果有，亦应移入备份，不要混入新源码。
3. 本地运行（Python 3.10+，无需安装 pip 依赖）：
   ```powershell
   python scripts/build.py
   python -m http.server 8000 --directory dist
   ```
   打开 http://localhost:8000/ 。按 Ctrl+C 停止预览。不要直接双击生成的门户页面，根路径资源需要 HTTP 服务。
4. GitHub → 仓库 Settings → Pages → Build and deployment → Source 选择 **GitHub Actions**。当前工作流默认 `main`，如你的生产分支不同，先调整两个 workflow 中的分支。保持原域名设置，不需要新建仓库。
5. 在原仓库根目录检查变更，确认没有归档或私人稿件后提交：
   ```powershell
   git status --short
   git add -A
   git diff --cached --stat
   git commit -m "Migrate blog to HTML-first V2.0"
   git push origin main
   ```
   查看 Actions → Build and deploy blog 的执行结果，再访问 https://4444hao.github.io/ 。构建成功才部署。

## 日常维护（唯一需要操作的内容目录）

```
content/
  journal/    走心旁白
  notes/      知识手记
  workshop/   数字工坊
```

将可信 HTML 放到其中一个目录，提交并推送即可。无需修改页面、JSON、导航或分类配置。修改同一文件后重新推送则更新内容；删除则移出网站索引；移动到其他分类则自动变更归属但保留稳定链接。不要删除空分类目录中的 `.gitkeep`，否则 Git 不会跟踪空目录。

- 单文件：`content/notes/linear-algebra.html` → `/p/linear-algebra/`，建议内嵌样式与脚本。可使用中文文件名，但推荐稳定的英文短标识。
- 网页包：`content/workshop/demo/index.html` + 同目录 CSS/JS/images 等 → `/p/demo/`。整个包原样复制；附属 HTML 不额外收录。相对路径资源需留在包中，避免跨内容引用。只扫描分类一级子项。
- `<title>` 缺失时以文件名显示；可选 `<meta name="description" content="摘要">`、`blog:tags`（逗号分隔）、`blog:date`、`blog:updated`（ISO 日期/时间）、`blog:slug`（稳定标识）。新增页面缺失日期时尝试读 Git 记录；没有记录则留空。明确日期优先。
- 所有 slug 全站唯一（不区分大小写），不要修改已有 slug；若必须改文件名，可先在 HTML 中设置原有 `blog:slug`。支持任意自包含 HTML 交互，不会套博客样式、不注入 JS。建议自行提供返回首页链接。旧文章使用公共阅读样式，通过站点访问。
- `blog:status=draft` 和以 `.`/`_` 开头的内容单元不发布，但**公开 Git 仓库中的文件及历史依然可见**。私密文件不要提交。网页包里的所有普通文件都会公开，请先检查。
- 构建检测重复 slug、无效元数据、缺少 index.html、主入口 HTML 的本地静态资源引用等。动态 JS、CSS 内部依赖、外部网络、附属页面仍需手工验证。没有对任意 HTML 做安全沙箱，本站只发布你信任的内容。外链与 CDN 的可用性也由内容作者负责。

## 功能与兼容

首页、三个分类页、全站归档、关键词/标签检索（每页的正文索引截取前 12000 字符）、最近更新、RSS（最新 20 条）、sitemap、404 自动生成。旧 `/essays/{slug}/` 继续是正式永久链接；旧 `/essays/`、`/notes/`、`/excerpts/`、`/collections/` 分类入口仍可访问。旧列表分页跳转到对应完整列表。旧标签链接 `/all/?tag=...#records` 支持。新的知识手记入口使用 `/knowledge/` 避免旧 `/notes/` 冲突。历史标签关系图谱暂未恢复，改为轻量标签筛选；旧视觉素材与阅读样式保留。

构建程序不修改内容源文件，`dist/` 自动生成并忽略，不需提交。自动部署的产物只有 `dist/`。独立新 HTML 按原始字节发布；历史 HTML 仅在构建产物中加入对应域名 canonical。

## Cloudflare（沿用旧版可选第二入口）

旧 README 记录的 Cloudflare 项目 `ipv64-test-4444hao` 与域名 `https://4444hao.home64.de` 已保留在单独 workflow 中。若仓库原有 `CLOUDFLARE_API_TOKEN` 与 `CLOUDFLARE_ACCOUNT_ID` Actions Secrets，推送后将查询现有项目的生产分支并部署；无凭证则跳过，不影响 GitHub Pages。真实线上项目、Secrets 和生产分支尚未验证。不要为测试创建额外的项目。

## 回滚

如果未提交，使用外部备份恢复；如果已提交并推送，优先使用 `git revert <迁移提交哈希>` 后推送，避免重写历史。若旧站使用分支目录而非 Actions 发布，回滚时还需要恢复原 Pages Source 设置。历史原稿归档包保存了提供的旧站文件和迁移映射，不包含未提供的 Git 历史/旧部署 Secrets。
