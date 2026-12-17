# V3.0 验证记录

本地 Python 构建成功：50 篇公开 HTML，journal=50，workshop=0。

- 与 V2 ZIP 比对：50 份历史 HTML 源文件逐字节一致；所有历史文章路由存在。
- 首页仅两入口；栏目 theme 属性分别为 manga / graphite；旧 /knowledge/ 跳转 workshop；旧类型目录保留。
- 自动封面：历史全部匹配；显式指定、网页包 GIF、标签匹配、缺省、关闭封面通过测试；动画首帧生成通过。
- 模拟新增独立 HTML、移动分类（永久链接不变）、删除、重复 slug、缺失本地资源、构建失败保留上一次 dist 均通过。
- 本地页面的 href/src 等静态资源检查通过。
- Chromium 自动预览尝试被环境管理员 URL 策略阻止（ERR_BLOCKED_BY_ADMINISTRATOR），未获得真实浏览器截图、未完成浏览器事件与响应式的实际运行测试。请在本机预览；GitHub Actions 与 Cloudflare 真实部署尚未验证。
