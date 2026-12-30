# @ID@ 的按需笔记服务

本项目使用 @MACHINE@ 的 @MODE@ 模式，内核 @SPEC@，工作目录 @CWD@。本文件及项目真实配置不入 Git。先核对私有机器档案、软件索引、节点授权、源码版本、输入、依赖和指定单元。特殊节点每次都需明确选择。服务总时限 @SECONDS@ 秒，空闲 @IDLE@ 秒自动关闭，单元超时 @WAIT@ 秒，排队与 SSH 时间另计。

~~~bash
mountpoint -q "$HOME/GoogleDrive" || exit 1
cd @PROJECT@ || exit 1
tools="$HOME/.agents/skills/research-notebook-analysis/scripts"
nb=@NOTEBOOK@
"$tools/notebookctl" status "$PWD" "$nb"
# 仅在明确请求、确需新建时运行
"$tools/notebookctl" start-remote "$PWD" "$nb" @MODE@
# 就绪后检查
"$tools/call-mcp" "$PWD" "$nb" check
# 替换为指定单元 ID、刚核验的摘要和内核 ID
"$tools/call-mcp" "$PWD" "$nb" execute CELL_ID SHA256 KERNEL_ID
~~~

远程客户端的 HOME 可能不同，先用 getent passwd 核对账户主目录。检查返回的实际主机、目录、环境、剩余时间与内核 ID。只有确认新上下文时才使用 new。重新打开保存的文件核对结果。冲突时会返回私有暂存路径，保留用户编辑并手动合并。执行结果不明时禁止重跑。每次调用结束即释放文档服务和 SSH 通道。确认服务归属、空闲且允许停止后，填写准确的运行 ID。

~~~bash
"$tools/notebookctl" stop-remote "$PWD" "$nb" RUN_ID
~~~

重启已停止服务前阅读两份技能的托管流程与恢复指南。昂贵步骤必须先获得执行授权。

输出超限时检查 truncated、archive 和 archive_complete。只要执行完成就不要为了取回完整输出重跑。完整的 JSONL 留在超算，归档不完整时明确报告。用 validate 查询本项目实际限制。

短单元可在 check 和 execute 两条命令末尾都加 `--timeout 60`，范围为 10 到 @WAIT@ 秒。执行时再加 `--run RUN_ID`。核对 service_ok 与 mcp_ok。客户端最多重连一次，仅限尚未发送。服务不足时不要强行缩短长任务或自动重启。结果未知时先查原运行记录。
