# PH Infra Watch V11.2 — 原版界面恢复部署包

本包从原 V11 离线预览恢复原布局、两个页面、266 条项目、237 家企业档案、25 组原采集源配置，保留 V11.2 角色筛选及商机提示。不是原 V11.1 生产仓库的逐行升级：原后台源码未找到，采集器按原 JSON 接口重建。离线虚构新闻和模拟状态全部删除，真实历史新闻库未找到，初始为空。

## 部署
1. 解压到新 GitHub 仓库根目录，包含隐藏目录 `.github`。建议先备份旧仓库及其 data 文件，特别是 media_leads.json，避免丢失历史真实新闻；如果迁移旧新闻，请先确认其结构为 `{"leads":[...]}`，保留原 ID 和字段。
2. Settings → Pages → Source → GitHub Actions。仓库默认分支 main，允许 Actions 写入仓库（Settings → Actions → General → Workflow permissions）。
3. Actions → Collect and publish → Run workflow。查看日志和 Settings → Pages 的网址。
4. 自动运行 UTC 00:17、08:17、16:17，即菲律宾 08:17、16:17、00:17。GitHub 调度可能延迟。

## 数据及限制
原25组来源按配置执行直接 RSS 或 Google News 索引；每轮滚动30天，保留旧记录，同 URL 或同标题同媒体去重。直接 RSS 不保证能回补完整30天；本地关键词地理过滤会漏掉没有明确菲律宾地名的文章，新闻发现不是全面覆盖。每个源失败单独记录，全部失败仍保存报告并将 workflow 标为失败。未联网验证各源，不保证可用。
目前仅标题及RSS有限摘要，未抓取全文、未接入自动翻译、未实现独立 AI Agents、未确认项目角色或合同。新闻优先级暂为1，原有翻译及证据字段在增量合并时保留。企业数据保持静态原始档案，不自动编造关联或刷新。角色提示为关键词线索，不是已确认需求。原界面排行按新闻提及及历史项目关联数，不代表实力。未增加新页面。

本地预览：`python -m http.server 8000`，访问 http://localhost:8000 。测试：`python -m unittest discover -s tests -v`。
