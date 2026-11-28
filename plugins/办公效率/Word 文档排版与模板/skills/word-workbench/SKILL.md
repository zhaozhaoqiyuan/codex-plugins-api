---
name: word-workbench
description: "处理 Word 商务文档、报告模板、中文排版、页眉页脚、表格美化和模板填充时使用。"
---

# Word 模板与排版

inspect_word_document 先看结构和占位符。创建报告使用 create_business_document；已有模板使用 fill_word_template，键名不含双花括号。format_word_document 将修改保存为新文件。模板填充覆盖普通正文、表格、页眉页脚，也支持占位符被多个 run 分开；不处理文本框、修订记录、域代码或嵌入对象。

不要声称支持直接控制 Word/WPS 界面或保真转 PDF。复杂格式应在客户办公软件打开检查；字体验证取决于本机字体。未提供的姓名、金额、日期、责任人保留待确认，不编造。
