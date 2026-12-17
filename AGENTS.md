# 4444hao maintenance contract

- 固定两个公开内容目录：content/journal 与 content/workshop。不得增加一级内容栏目。知识手记是 workshop 内的类型。
- 首页只显示 4444hao 与两扇门的入口；不加头像、最近文章、宣传语、统计。
- Journal 是浅色漫画档案；Workshop 是深色石墨终端。统一紧凑导航和索引结构。艺术素材可替换，禁止把整张含 UI 文字的概念图当成页面；真实文字、链接和焦点状态须由 HTML 实现。
- Drop-to-Publish：新 HTML 或网页包自动索引，分类由目录确定；封面和其他元数据可选，不能要求编辑手工索引。
- 封面规则见 README。不要自动改写新 HTML 正文、CSS、JS，不要将未授权头像重复用作插画。保留历史原文、slug、日期、RSS GUID；保留 /essays/{slug}/ 与 /notes/ 等兼容路径。
- 禁止将 dist、私人原稿、草稿或凭证提交到公开仓库。不要修改 .git，不使用 force push。修改后先运行 python scripts/build.py；检查 50 篇历史文章、两分类、旧链接、样式、搜索与封面。
- 现有 Cloudflare 工作流是可选双部署，不要随意修改域名/项目名或泄露 secrets。
