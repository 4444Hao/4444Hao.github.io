# 本地迁移测试

PASS 初始分类 50/0/0；草稿未发布
PASS 50 篇历史文章的渲染正文逐字节一致、永久链接保留
PASS 旧版所有 index.html 路径可访问（分页兼容跳转）
PASS 原有 RSS 最近 20 条 GUID 与顺序保持
PASS 新增单文件（中文名）、网页包、附属页面、草稿过滤、索引与原样发布
PASS 移动分类后 URL 不变
PASS 重复 slug 拒绝构建且保留此前 dist
PASS 缺失静态资源拒绝构建且保留此前 dist
PASS 删除内容后索引及输出同步删除
PASS Cloudflare 构建域名切换、RSS GUID 不变

实际 GitHub Actions、Cloudflare 凭证及在线部署未运行。未逐个验证外链或浏览器交互。
