# 开源来源与适配

上游：https://github.com/GongRzhe/Office-PowerPoint-MCP-Server
固定提交：3631ba2ec0c24504476f78bf74d329c9be11caaa
保留源码 tools/chart_tools.py → scripts/vendor/chart_tools.py；唯一改动：register_chart_tools 结尾返回 update_chart_data 函数，供新文件输出包装调用。MIT 许可证见 UPSTREAM-LICENSE。实际复用现有图表替换数据的实现，未声称收录全部上游工具。

其余为本仓库 Codex 适配：本地图片、商务布局、模板复用、讲稿备注、新文件输出、stdio 启动。底层 python-pptx 来源 https://github.com/scanny/python-pptx（MIT），固定版本见 requirements.lock.txt。
