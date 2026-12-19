# 4444hao maintenance contract

- 固定两个公开内容目录：content/journal 与 content/workshop。不得增加一级内容栏目。知识手记是 workshop 内的类型。
- 首页只显示 4444hao 与两扇门的入口；不加头像、最近文章、宣传语、统计。
- Journal 是浅色漫画档案；Workshop 是深色石墨终端。统一紧凑导航和索引结构。艺术素材可替换，禁止把整张含 UI 文字的概念图当成页面；真实文字、链接和焦点状态须由 HTML 实现。
- Drop-to-Publish：新 HTML 或网页包自动索引，分类由目录确定；封面和其他元数据可选，不能要求编辑手工索引。
- 封面规则见 README。不要自动改写新 HTML 正文、CSS、JS，不要将未授权头像重复用作插画。保留历史原文、slug、日期、RSS GUID；保留 /essays/{slug}/ 与 /notes/ 等兼容路径。
- 本地 scripts/align.py 只登记入口 head 内的 blog:slug、blog:published 及主动指定的 blog:updated，跳过历史稿和草稿。scripts/build.py 只读源文件。列表与 RSS 按首发时间倒序，迁移稿保留写作日期、整理日期及原有次序。
- 禁止将 dist、私人原稿、草稿或凭证提交到公开仓库。不要修改 .git，不使用 force push。修改后先运行 python scripts/build.py，按修改前的实际内容清单核对历史文章、两分类、旧链接、样式、搜索与封面。日期和工作流回归检查用 python tests/test_dates.py 及 python tests/smoke.py。
- GitHub Pages 通过 .github/workflows/pages.yml 使用完整 Git 历史构建。Git 提交及推送默认由站点所有者亲自执行。
