# 使用与配置

OpenAI 输入 prompt；可选 size/quality/background/output_format/output_compression，单次 n=1。image_path 指向本地图片时调用编辑接口，mask_path 可选。model 必须是客户当前账号实际可用的图片模型，不能沿用已退役模型名称。

配置文件：%LOCALAPPDATA%/CodexApiPlugins/config/openai-image-generation.json（或 CODEX_API_PLUGIN_CACHE 指定的缓存根）。按照 config.example.json 合并字段，保留客户已有 allowedRoot；apiBaseUrl 仅用于本插件，不改 Codex 模型地址。默认 API：https://api.openai.com/v1。令牌环境变量：CODEX_IMAGE_API_KEY。Windows 新增用户环境变量后重启 Codex；不要把客户密钥上传 GitHub。

工具 media_backend_status(probe=false) 仅检查本地设置；probe=true 可对支持的后端做只读连通检查，不生成付费媒体。submit_media_job(model,inputs) 只提交一次；get_media_job(job_id) 查询；save_media_asset(job_id,asset_index,output_path) 下载/保存结果。云长任务支持 cancel_media_job，ComfyUI 仅删除指定排队任务，不全局中断正在运行的任务。OpenAI 图片调用为同步响应，不提供后台取消。

任务数据独立保存在缓存 data/openai-image-generation/jobs/，跨插件更新保留；日志在 logs/openai-image-generation.requests.jsonl。日志记录 UTC 时间、操作、状态、HTTP 状态码和本地任务 ID，不写密钥、提示词或带签名下载地址。不自动重试提交；连接中断、无效响应或提交后解析失败均提示 submission_unknown，须查控制台后再决定。服务明确拒绝请求时返回 rejected 和 HTTP 状态。

下载仅使用任务结果中的服务媒体地址，不接受任意下载 URL。默认 CDN 主机白名单为 ['blob.core.windows.net']；服务确实使用其他域名时由客户核实后在独立配置 downloadHosts 中添加域名。下载不携带服务 Authorization，不允许跳转到白名单之外。HTTP 仅允许 loopback，其他 API/媒体需 HTTPS。

输出最多 100MiB，API JSON 最多 48MiB；文件扩展名必须与实际魔数相符，拒绝覆盖。先刷新完成的任务再选 asset_index。链接过期可能导致无法下载，服务结果保留时间由服务决定。本插件不保证第三方模型持续上架、所有参数永远相同、特定账号有权限或 GPU 满足所有工作流。

ComfyUI 用户必须先自行安装服务、合法获取模型及所需节点；本插件不包含模型权重和服务安装程序。默认工作流参数与配置字段见 config.example.json，图片推荐512方图，Wan默认512×288、33帧、16fps静音短片。一般 API 用户可选云端路线，不要求每台客户电脑配GPU。
