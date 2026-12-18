# Managed Jupyter MCP v1 · 按需执行

[Install or recover · 首装与灾后恢复](bootstrap.md) · [Pinned HPC revision](hpc-revision.txt) · [Project settings](../assets/managed/project.example.yaml)

## Choose the workflow · 选择流程

Use this branch for a verified independent_agent project on the account's GoogleDrive mount with a jupyter.strategy value. Existing projects with their own Jupyter workflows keep their current settings until an explicit migration. For managed projects, this page replaces the generic tunnel and local-document startup steps only. The execution scope, scientific review, replay, data, environment and saving rules still apply. Do not start services on project creation, opening a conversation, review or editing. Confirm the user wants a notebook execution or explicitly wants a service. Starting the service alone never runs a cell.

本入口面向配置了 jupyter.strategy 的独立模式项目。旧项目保留原流程。只替代原先的连接与文档启动步骤，科研授权、重放、数据与保存规则仍适用。打开课题、打开对话、编辑和审阅不启动服务。仅请求启动服务时不执行单元。

1. Verify the mount, project, current source revision, destination paths, software inventory and inputs. Compare with the HPC skill's `references/managed.md`. Identify the required notebook and cell IDs. Check that approved prerequisite state exists before use. Never assume another run's variables survive.
2. Merge the managed example into private config/project.yaml. Use a stable unique project.id per checkout, distinct remote roots for independent experiments, a confirmed profile and a canonical existing remote.project_root under its work root. Keep the same environment for server and kernel. The remote project root is the kernel working directory. Set cell_timeout below seconds with startup and shutdown margin. Confirm actual scheduler resources from the private machine rule. Changes require a reviewed transition. Keep execution disabled until ready.
3. Keep config/project.yaml and jupyter/ ignored locally. Use the guides command only for new guides. For existing instructions compare with [English](../assets/managed/JUPYTER_START.md) and [中文](../assets/managed/JUPYTER_START.zh-CN.md) and merge by hand. Preserve private workflows and user edits.
4. Choose exactly one strategy. Pass direct or tmux only when the user explicitly selected the special node for this task. A saved preference is insufficient. A pending or expired allocation never grants a different route.

先确认挂载、项目版本、输入和依赖，核对超算软件及路径。每个独立工作树使用自己的稳定 ID 与远端根目录。资源、激活脚本和白名单取自私有档案。配置文件及双语项目指南不入 Git。打开新课题只填写差异项。特殊节点仍须本次明确选择。

## Environment and compatibility · 环境与兼容性

Choose jupyter.environment from the private machine's approved names for the strategy. Each project has its own server even when the same environment is selected. One notebook gets one kernel per run. Prefer separate remote roots and stable IDs. Do not change an active run's environment, ports or resource policy. Existing managed projects can continue to specify server.prefix and kernel.kernelspec_name instead of a name if the pair matches exactly one approved entry. Explicit fields must agree.

不填端口时，远端从 18880、本地临时文档端从 18890 各自尝试 100 个候选。保留原首选端口，span 为 1 时严格固定。各节点可以使用相同端口。实际远端端口见 status 的 evidence.port。每个课题一个独立服务，停止时只传该项目的 run ID。

For an explicit request to use the managed launcher with an old direct project, validate first. The in-memory adapter recognizes resources.interactive.execution_mode=direct, server.node_role=direct-interactive-compute, same_environment=true, matching server and kernel environment mappings with a name, and kernel.kernelspec. It keeps ports.local and ports.remote as preferences. With no explicit overrides it uses project.name as the ID, independent_agent for a missing workspace, 1200 seconds lifetime and a 90 second cell timeout. Confirm these choices, the dedicated node grant and the absence of a separate legacy session before starting. Never infer approval from an old config. Leave other formats and shared workspaces on their existing launchers.

旧直连项目仅在主动使用本入口时做内存转换，原 YAML 不写回。先用 validate 核对解析结果，确认独立模式、运行时限、节点授权和旧服务状态。该命令只读本机配置，不证明远端软件可用。其他格式保留原入口，不自动改写或改投。

## Control commands · 操作命令

```bash
set -eu
account_home=$(getent passwd "$(id -u)" | cut -d: -f6)
tools="$account_home/.agents/skills/research-notebook-analysis/scripts"
mountpoint -q "$account_home/GoogleDrive"
cd "$account_home/GoogleDrive/$PROJECT"
# Prepare only when missing, outside normal per-project use
test -x "$account_home/.local/share/jupyter-mcp/current/bin/python" || "$tools/install-client"
"$tools/notebookctl" validate "$PWD" "$NOTEBOOK"
"$tools/notebookctl" guides "$PWD" "$NOTEBOOK"
"$tools/notebookctl" status "$PWD" "$NOTEBOOK"
# Stop here unless a service or execution was requested.
"$tools/notebookctl" start-remote "$PWD" "$NOTEBOOK" "$STRATEGY"
"$tools/notebookctl" status "$PWD" "$NOTEBOOK"
# Once ready, for authorized notebook work
"$tools/notebookctl" connect "$PWD" "$NOTEBOOK"
"$tools/call-mcp" "$PWD" "$NOTEBOOK" check
# Inspect the returned hash, kernel, run, host, previous execution and remaining time.
"$tools/call-mcp" "$PWD" "$NOTEBOOK" execute "$CELL_ID" "$SHA256" "$KERNEL_ID"
"$tools/notebookctl" disconnect "$PWD" "$NOTEBOOK"
# Only when separately appropriate and the exact idle run is owned by this task
"$tools/notebookctl" stop-remote "$PWD" "$NOTEBOOK" "$RUN_ID"
```

- **Status** is read-only. Absent allows an approved first start. Pending, queued and starting retain the current ID. Inspect the scheduler if the agreed wait elapses. Busy means wait or refuse. Unknown, lost, uncertain and transport errors require diagnosis. Never infer success from an empty queue. After a confirmed terminal state and explicit restart decision, append the previous run ID to start-remote. This creates a fresh run and loses in-memory context. Preserve the old run.
- **Connect and check** are short-lived probes. No persistent local forwards are held. Each invocation creates a private staging copy of the saved notebook, starts a loopback Jupyter document server with the collaboration extension and a blocked local kernel manager, verifies its PID and authentication, then closes it. The remote broker reaches the execution server through its own loopback API. SSH carries bounded messages through the approved shared directory. There is no additional OCI execution port or gateway port. A successful check returns the actual document port used during the call. Disconnect reports the per-call lifetime. To close a long-lived stdio connection, close that specific client.
- **Execution** goes through the paired narrow MCP server. It exposes check and execute only. The call-mcp client uses stdio JSON-RPC. The locked environment includes the general Jupyter MCP package, but this adapter controls the explicit kernel and writes. No fallback to local kernels, shell execution of cells or automatic dependency installation. For a fresh verified context use the literal `new` returned by check and follow the replay rules. The first execution uses an identity probe before user code. Verify the returned prefix, host, cwd, kernel, count, status, input hash and reopened saved outputs. Stop at the first error. Never use cell positions as IDs.
- **Conflicts** leave a private staged notebook under the account's `.local/state/research-jupyter`. Compare and reconcile rather than retrying. Save only the targeted execution count and outputs. Hash checks and rename protect visible local edits. They cannot provide distributed compare-and-swap against a second offline Drive writer. Coordinate a single writer and verify cloud upload when needed.
- **Limits** include Linux, standard approved batch SSH, a low-latency trusted shared directory, a Python kernel in the server environment, stable unique cell IDs, notebooks under 16 MiB, requests up to 128 KiB, and at most 256 KiB of output messages per execution. Keep complete results on HPC. Interactive widgets, stdin, changing display IDs, binary streams and shared-editor sessions need another reviewed workflow. The remote broker uses a clock shared by the login and compute nodes. Large skew or stale metadata requires diagnosis. Do not automatically retry after a client timeout.
- **Ports** use the configured local_port and remote_port independently with span choices on each host. A span of one is fixed. Local leases, OS binding and authenticated probes validate the selected listener. A bind race can fail closed. Leave unrelated listeners alone. Services for different projects can share the same number on different hosts. Local state and server records are private files, with flock locally and exclusive directory creation remotely.

状态查询不启动服务。排队时沿用原 ID，连接失败先诊断原通道。仅在明确确认旧服务终止并决定重新启动后，才在 start-remote 最后追加旧运行 ID。检查返回的端口是本次调用实际使用的临时端口。每次调用自动断开，远端服务独立计时。会话结束应关闭本次客户端。文档端只处理工作笔记的临时快照，禁止本机内核。核对返回的环境、工作目录、内核 ID 和输出。若人工修改导致冲突，原文件保持不变并返回私有暂存位置。Drive 跨客户端并发写入没有全局原子保证，需约定单写者。

## Codex and Agents Anywhere · 接入

A conversation with shell access can use call-mcp immediately without adding a global server. This is a real MCP invocation. It does not hot-add native tools to a running conversation. For native discovery, launch a separate project-scoped Codex process from the authorized project using the following private configuration override. Keep absolute paths in the actual command, with safe TOML quoting. Never embed authentication. Do not enable a global MCP or a restart policy.

```bash
# Example for simple paths with no embedded quotes
codex -c "mcp_servers.notebook.command=\"$tools/notebookctl\"" \
      -c "mcp_servers.notebook.args=[\"mcp\",\"$PWD\",\"$NOTEBOOK\"]" \
      -c 'mcp_servers.notebook.tool_timeout_sec=180'
```

Use the MCP inventory to verify check and execute before use. Set a client timeout sufficient for the approved cell plus the actual connection latency. Each process has an independent GNU timeout supervisor, TERM at 3585 seconds and a 15-second kill deadline. No extension on reuse. Close early. An interrupted tool call may have executed remotely. Reconnect with check and inspect the run before considering another execution.

In Agents Anywhere confirm the connector account, PATH, skills and actual Codex backend. Use the same absolute launcher through the authorized connector shell. Its HOME may differ. If a separate agent backend cannot see the tools or mount, report that boundary. A connector-shell or app-server test does not establish browser UI behavior. Never restart a shared connector just to inject tools.

现有对话可调用 call-mcp，无需全局配置。需要原生工具列表时用单独的项目级 Codex 进程并核对工具发现。Agents Anywhere 先核验连接器实际账户、目录、技能和后端权限。不要为了热加载重启共享服务。每个 MCP 进程启动后独立限时，复用不延长，完成提前关闭。中断后先核实远端记录，禁止自动重算。

## Acceptance · 验收

Record the exact skill pair, lock digest and environment. On an approved test project verify an idle status, two independent projects, a deliberately occupied preferred port, a single approved random marker cell and a second session reading the same marker without replay. Check repeated starts, competing clients, a concurrent edit, denied anonymous access, unavailable mount refusal, a lost transport, an ended job and an actual one-hour cap. Verify only owned services end. Reopen the notebook and verify both outputs and unchanged unrelated cells. Keep operational evidence private.

逐项记录版本、环境、作业、端口、服务归属、内核、唯一标记和清理结果。模拟故障、真实运行、静态检查与未测项目分别标记。灾后演练需单独授权。
