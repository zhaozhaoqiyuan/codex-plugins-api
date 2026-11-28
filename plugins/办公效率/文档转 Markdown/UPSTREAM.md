# 来源与修改

原项目：https://github.com/dorlanpabon/markitdown-codex
固定来源提交：019036977d903bcd62ce4ac21d3125968c4d2146
原作者：dorlanpabon，MIT 许可证，原 LICENSE 保留。

本市场修改：中文展示信息、便携 Python 启动、独立客户配置、启动日志、依赖哈希锁定，以及 --check 健康检查。convert.py 沿用原项目的 MarkItDown 转换方式，并增加本地路径检查、文件大小限制、分页与只读 MCP 接口；原 uv 锁文件仅作为来源记录，实际安装采用 requirements.lock.txt。

兼容性修复：固定 lxml==6.0.2；实际 DOCX 测试发现 lxml 6.2.0 与当前预处理链组合会丢失 XML 命名空间，导致 Mammoth 无法找到正文。其余全部传递依赖亦固定版本及 SHA256。
