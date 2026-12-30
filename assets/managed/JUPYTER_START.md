# @ID@ · on-demand notebook control

This private project uses @MODE@ on @MACHINE@ with @SPEC@ in @CWD@. Keep both guides and the actual config out of Git. Recheck the private machine profile, software index, grant, source revision, inputs, prerequisites and requested cell IDs first. Server lifetime is @SECONDS@ seconds with an idle timeout of @IDLE@ seconds. Each cell has a @WAIT@ second timeout. Queue and SSH delays are separate. Check status before submitting. Explicit selection of any special node is required on every task.

~~~bash
mountpoint -q "$HOME/GoogleDrive" || exit 1
cd @PROJECT@ || exit 1
tools="$HOME/.agents/skills/research-notebook-analysis/scripts"
nb=@NOTEBOOK@
"$tools/notebookctl" status "$PWD" "$nb"
# Only for a requested new session with confirmed scope
"$tools/notebookctl" start-remote "$PWD" "$nb" @MODE@
# After ready
"$tools/call-mcp" "$PWD" "$nb" check
# Replace placeholders from the check. One approved cell per invocation.
"$tools/call-mcp" "$PWD" "$nb" execute CELL_ID SHA256 KERNEL_ID
~~~

For connector shells use the account home from getent passwd. Read the returned host, path, environment, remaining time and live kernel ID. Use new only for a confirmed fresh context. Verify outputs after reopening the saved file. A conflict returns a private staging path. Preserve edits and reconcile manually. Never retry an ambiguous execution. Each call closes its document endpoint and SSH channel. To stop only a confirmed owned idle service use the following command with the exact current run ID.

~~~bash
"$tools/notebookctl" stop-remote "$PWD" "$nb" RUN_ID
~~~

Read the managed workflow and recovery reference in both skills before restarting a stopped run. Do not replay expensive work without authorization.

Check truncated, archive and archive_complete before reporting outputs. Do not repeat completed work to retrieve output. Inspect the remote JSONL and report any incomplete capture. Use validate for effective limits.

For a short cell append e.g. `--timeout 60` to check and execute (10 through @WAIT@ seconds). Pass `--run RUN_ID` on execute. Verify service_ok and mcp_ok. Only an unsent request can reconnect once. Never shorten long work just to fit, restart automatically or replay an uncertain execution.
