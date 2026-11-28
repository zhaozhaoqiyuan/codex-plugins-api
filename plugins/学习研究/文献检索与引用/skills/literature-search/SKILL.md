---
name: literature-search
description: "使用附带的 Crossref 查询脚本按主题或 DOI 检索真实文献元数据，核对引用并整理文献筛选清单。"
---

# 文献检索与引用核对

先提取主题、关键词、时间范围和纳入条件。将自然语言问题转换成若干明确检索词；首轮结果不足时只做有限次数的调整，并记录实际执行的查询。筛选依据是与问题相关性和可获得的证据，不能仅凭引用量排名。

本插件附带 `scripts/find_references.ps1`，位置是从本 SKILL.md 向上两级的插件根目录。使用该脚本的绝对路径运行：

```powershell
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "<插件根目录>/scripts/find_references.ps1" -Query "retrieval augmented generation" -Limit 5
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "<插件根目录>/scripts/find_references.ps1" -Doi "10.1038/171737a0"
```

脚本输出 JSON；查询词或 DOI 会发送给公开 Crossref 服务，不需要额外账号或密钥。日志位于 `%LOCALAPPDATA%/CodexApiPlugins/logs/literature-search/`；测试环境可设置 CODEX_API_PLUGIN_CACHE。网络故障和服务限流会明确报错并记录，不把缓存知识当作检索结果补齐。

检索结果包含标题、作者、年份、类型、期刊、DOI 和来源链接。Crossref 元数据不等于论文全文、同行评审确认或撤稿状态确认；不得编造摘要、研究发现或声称已读全文。需要总结发现时再读取真实摘要/全文并标明范围。不同来源同一 DOI 去重；缺少 DOI 的记录用标题/作者/年份人工核对。

按用户要求整理阅读顺序或引用格式。具体版本化格式要求应核实原始标准或使用用户模板；元数据不足时保留缺失标记。网络不可用时可以整理用户已经提供的参考文献，明确未进行在线核验。
