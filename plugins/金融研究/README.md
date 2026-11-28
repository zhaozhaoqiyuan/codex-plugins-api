# 金融研究

本分类发布 5 个 Codex 插件、7 个主动技能、1 个本地 MCP（3 个工具）。支持既有 API 登录配置，不使用 ChatGPT 账号连接器。研究技能使用客户当前模型；历史统计、价格转换和 DCF 通过真实本地代码计算。

| 中文目录 / 显示名称 | 插件 ID | 能力与来源 |
| --- | --- | --- |
| 公司财报与估值 | company-financial-research | 财务报表解读、估值研究；本机 company-value-analyzer 与 stock-financial-analysis 原稿 |
| 投资研究与风险梳理 | investment-research | 研究论点、反证与风险；本机 investment-research-analyst、stock-investment-expert-zip 原稿 |
| 市场复盘与技术观察 | market-review | 行情/技术复盘、加密资料研究；本机 ac-stock-ultrashort、three-line-dragon-stock、crypto-trading-master 原稿 |
| 金融数据来源与导入 | financial-data-sources | 数据口径和导入规划；本机 tushare-finance 原稿及客户端、参考实际上传 |
| 收益回撤与估值计算 | financial-calculations | 累计/年化收益、波动、回撤、Sharpe、价格转收益、DCF；实际集成 GitHub quantopian/empyrical 的选定函数 |

原稿合计 235 个文件，保留于各插件 source-archive/；逐文件 SHA256 见 local-source-hashes.json。仅新建的 skills/ 中七个入口参与发现，原平台的强制多代理、自动交易、平台命令和依赖不会自动执行。

添加市场可浏览插件；批量安装及自动更新执行根 install-all.cmd。已安装用户后续联网更新会安装新增插件，重启或新会话生效。客户设置、API 地址和密钥不随插件更新覆盖。

- 基础使用无需行情服务 Token：可以研究用户给的报表/数据，使用本地计算工具。
- Tushare 原稿被归档，不会被主动代码导入或后台连接。Tushare 是可选外部服务，真实调用需额外 Token、接口权限和网络；不承诺免费实时行情或所有接口可用。
- 数据日期、币种、证券代码、复权和频率须明确。历史计算要求严格递增 ISO 日期、完整有限数值；不自动推断交易日历和补缺失，年化频率需指定。
- DCF 是用户参数下的期末 FCFF / 永续增长情景，不自动预测参数。零方差 Sharpe 返回 null，统计溢出明确报告；研究和情景不保证未来回报。
- 本分类没有交易下单、钱包连接或自动投资服务。

来源提交、许可和适配细节见各插件 SOURCES.md。empyrical 选段保留 Apache-2.0 和修改声明；Tushare 原稿 metadata 与上游 LICENSE 不一致的情况也已记录。它们是本仓库维护的 Codex 适配包。

验证结果见[验证记录](验证记录.md)。
