# 小红书全域智能获客系统 · 产品落地页

对外展示页，源码仓库保持私有。

- 在线地址：https://hgm778899.github.io/spider-xhs-site/
- 联系方式：微信 `18205592320` · 邮箱 `953133774@qq.com`
- 页面截图使用隔离演示库中的演示数据（由主仓库 `scripts/seed_demo.py` 生成），不包含真实账号 Cookie 或生产数据。
- 页面包含能力总览、29 秒演示视频（`assets/videos/demo.mp4`，H.264）、真实界面截图、版本演进、适用场景、交付流程、对比、常见问题（含 FAQPage 结构化数据）与联系方式（含微信二维码）。
- 演示视频由真实界面截图渲染生成：1280×720 / 24 fps / 29.75 秒（21 个功能场景），无音轨，体积约 3.9 MB。

## 本地预览

```bash
python3 -m http.server 8080
# 打开 http://127.0.0.1:8080
```

## 静态自检

提交前运行（仅依赖 Python 标准库）：

```bash
python3 scripts/check_site.py
```

会检查本地资源是否存在、页内锚点、meta / Open Graph、JSON-LD、FAQ 与结构化数据是否同步、robots / sitemap / `.nojekyll`、联系方式以及是否误链到私有主仓库。GitHub Actions 工作流 `.github/workflows/site-check.yml` 会在每次 push / PR 时执行同样的检查并做本地 HTTP 冒烟。

## 修改提示

- 页面为纯静态 HTML / CSS / 原生 JS，不依赖外部 CDN 或字体。
- 修改 FAQ 文案时，同步更新 `index.html` 中 `FAQPage` JSON-LD，否则自检会失败。
- 新增本地图片后同步检查 `index.html` 引用与 `sitemap.xml` 的 `lastmod`。
