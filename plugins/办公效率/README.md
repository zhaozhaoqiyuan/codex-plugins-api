# 办公效率插件清单

本分类共 **8 个 Codex 插件**，全部位于 `plugins/办公效率/<中文插件名>/`，通过 `.agents/plugins/marketplace.json` 登记。支持范围：Windows x64、Codex 插件命令、API 登录；不依赖 ChatGPT 账号连接器。

| 插件 / 文件夹名称 | 内部标识 | 版本 | 主要用途 |
|---|---|---|---|
| Office 文档助手 | `office-suite` | 1.0.1 | Word、Excel、PPT 的基础创建与读取 |
| 文档转 Markdown | `markitdown` | 1.0.0 | PDF / Word / Excel / PPT 转 Markdown |
| PDF 实用工具 | `pdf-toolkit` | 1.0.1 | PDF 合并、选页、提取、渲染和文字 PDF |
| Excel 表格工作台 | `excel-workbench` | 1.0.0 | 公式、排序、格式、图表、透视表、CSV 导入导出 |
| Word 文档排版与模板 | `word-workbench` | 1.0.0 | 模板填充、页眉页脚、中文样式、表格排版 |
| PPT 汇报制作 | `presentation-workbench` | 1.0.0 | 商务布局、双栏、可编辑图表、表格、图片、备注 |
| 办公数据理解 | `office-data-insights` | 1.0.0 | 缺失、重复、指标、异常、分组、清洗和多表匹配 |
| 日常办公写作与计划 | `office-workflows` | 1.0.0 | 会议纪要、邮件通知、周报复盘、工作计划 |

文件夹名称与插件显示名称一致。内部英文标识保持不变，供 Codex 安装、版本更新和客户配置文件使用；例如 `plugins/办公效率/Excel 表格工作台/` 对应内部标识 `excel-workbench`。

## 如何选择

- 常规文档快速生成：Office 文档助手。
- Excel 复杂处理：Excel 表格工作台；先复制文件，再修改副本。该插件含 37 个上游工具和 1 个安全复制工具。
- 数据解释与报告：办公数据理解，提供可核对的计算结果，再由客户模型解释。
- 套模板和正式报告：Word 文档排版与模板。
- 工作汇报：PPT 汇报制作。
- 文本类办公：日常办公写作与计划，一个插件内有四个技能。

## 安装

仓库根目录 `install-all.cmd` 添加 GitHub 市场并批量安装所有已发布插件；仅添加市场只会列出插件。首次安装需要联网准备依赖，之后这些本地文档工具无需额外服务账号。更新按每个插件的版本号执行，客户配置与代码目录分离。

## 具体边界

- 处理 Office 文件；不直接控制 Office / WPS 界面，不自动安装微软 Office。
- 基础 Office 工具只保存 Excel 公式；Excel 工作台有上游计算引擎，支持范围以上游返回结果为准，不保证覆盖全部 Excel 函数。数据理解工具读取已有缓存，不重算公式。
- Office 输出可在兼容办公软件中打开；复杂模板、字体、长段落需在客户实际软件检查。PPT 已检查文件结构和可编辑内容，未进行真实办公软件视觉渲染验收。
- PDF 没有 OCR，扫描图片不能保证提取文字；不支持加密 PDF。
- 数据理解要求首行是唯一字段名，最多 50000 行 / 128 列，只处理本地 XLSX/CSV，CSV 支持 UTF-8 与 GB18030。
- 写作技能整理客户材料，不包含录音转写、实际邮件发送、企业网盘连接或日历同步。

## 来源

Excel 工作台直接运行固定版本 `haris-musa/excel-mcp-server==2.3.7`。Word 复用 `GongRzhe/Office-Word-MCP-Server` 的表格工具，PPT 复用 `GongRzhe/Office-PowerPoint-MCP-Server` 的图表修改工具；文档转换沿用 `dorlanpabon/markitdown-codex` 的转换方案。具体提交、适配范围和许可证保留在各插件的 UPSTREAM.md / UPSTREAM-LICENSE 中。其余实现与办公流程为本仓库编写。
