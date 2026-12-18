# Independent Agent Workspace

Use this workflow when `workspace.mode: independent_agent`. The working checkout, code and saved notebooks remain in the OCI project directory, commonly on the Google Drive mount. HPC holds deployed code, data and complete results, and runs scientific tests and analysis. Mac synchronization is optional and requires an explicit user request. A task does not depend on Mac connectivity or a Mac Git remote by default.

## Project setup

Keep the OCI checkout on storage that survives sessions. Verify the Google Drive mount before using a mount-dependent project path. Save notebooks and code there; keep full scientific results and logs on HPC. Do not create a Mac remote, fetch Mac branches or check Mac connectivity during default setup.

If the user requests synchronization to Mac, first agree on the destination and file scope. A Git-over-SSH handoff may use an existing agreed bare repository and a separate viewing checkout. Configure that route only when requested, preserve existing history, and never force a migration of unrelated repositories.

Use the existing HPC settings in `config/project.yaml`. `workspace.mode: independent_agent` needs no Mac fields. Add the optional Mac settings below only when the user requests synchronization through this route; these names are examples.

```yaml
workspace:
  mode: independent_agent
  mac:
    machine_profile: <mac-profile-id>
    project_root: <absolute-mac-project-root>
    git_repository: <absolute-mac-bare-repository-path>
    incoming_branch: user/edits
    delivery_branch: agent/delivery
```

For explicitly requested Mac Git synchronization, keep SSH aliases, routes and authentication in the private machine profiles or SSH configuration they reference. Use `remote-hpc-operator` for both SSH paths. Verify the agreed Mac repository and checkout paths from the agent host. The Mac profile must cover SSH access from that host. The user can push locally from their Mac checkout to the bare repository. The agent fetches and pushes to that same repository over SSH, so the Mac needs no SSH route to the agent. Keep these branches distinct. Setting up a missing repository or checkout is a project setup action. Once configured, requested Mac handoffs use only the agreed remote and branches; their existence does not enable automatic synchronization.

During explicitly requested first-time Mac handoff setup, identify the common baseline commit from the existing project history, or use the initial commit for a new project. Create the incoming and delivery refs from that baseline if absent. Preserve existing refs and verify their history descends from the agreed baseline before using them. Verify that the agent can fetch both refs over SSH and that the Mac viewing checkout can check out the delivery branch. A missing ref during requested Mac synchronization is a handoff failure. Investigate it before any recreation.

## Adopt the user's commits before work

This section applies only when the user requests adoption of external edits or a Mac synchronization that requires integration. Ordinary OCI editing and HPC verification do not require a Mac fetch. If Mac is offline, continue from the confirmed OCI state unless the task specifically depends on unsynchronized Mac edits; pause only that dependent part.

1. For the requested Mac integration, fetch the user-designated incoming branch and the delivery branch from the agreed Mac remote before changing files that depend on that integration. Respect a different incoming branch explicitly named for the task. Verify the refs and compare the incoming tip with the agent's working branch. Report a missing expected ref or failed fetch. If that prevents checking changes the task depends on, stop before the dependent work. Independent work may continue with the last confirmed base, with that limitation reported.
2. Keep existing uncommitted or staged work intact. Before a merge or fast-forward can change a notebook bound to the agent's Jupyter session, verify that its edits and outputs are saved, then release the document binding. If there are unsaved or uncertain changes, or the live binding cannot be safely released, integrate in an isolated Git worktree and leave the original document untouched. Apply this check again before any later retry that integrates changes. Use the [document rebinding checks](jupyter-mcp.md#bind-the-notebook-after-git-integration) before executing the integrated notebook.
3. Reconcile any newer delivery tip before starting work. If the incoming tip is already an ancestor, continue. Fast-forward when possible. When histories diverge from a common ancestor, merge the incoming branch so its original commit IDs and authors are preserved. If a previously fetched branch was rewritten or the histories are unrelated, inspect the divergence and establish the intended base before merging. Do not force-push or rewrite published commits.
4. Verify that the adopted tip is in the resulting history. Record the adopted branch and commit for handoff. Tell the user to commit and push Mac-side edits they want included. If they separately ask the agent to inspect uncommitted changes, review them without treating them as branch contents or discarding them.

### Resolve notebook changes by cell

- Use the merge base and both notebook versions. Compare cells by persistent cell ID, or by an unambiguous marker, heading, source, and position when IDs are missing. Check notebooks changed on both sides even if Git's text merge reports success.
- Combine independent edits while preserving cell order, IDs, and required metadata, including paired English and Chinese Markdown. Resolve compatible edits to the same cell against the base. Include explicit additions, moves, and deletions. If intent is ambiguous, preserve both versions in Git and report the exact cell and decision needed.
- Keep outputs that still match the merged code and inputs. Clear affected outputs and execution counts when they no longer apply. Validate the merged file as a notebook and confirm it contains the intended cells. Apply the normal HPC run scope to regenerate affected outputs when appropriate. Complete the merge before deploying or running the affected notebook.

## Deploy and run on HPC

1. By default, when implementing or fixing runnable code, the agent deploys the files required to run or verify the change. Build an explicit file list and use a scoped SSH transfer for changed source under `src/` or `tools/`, runtime configuration, and required job or Jupyter launchers. Include only the configuration consumed on HPC. Keep Mac settings, notebooks for MCP execution, datasets, results, credentials, caches, environments, and runtime state out of this transfer. Apply the tool-specific exclusions in [project-tools.md](project-tools.md).
2. Use a preview or itemized transfer to check the destination and file selection. Keep unrelated files and avoid deletion. If deployed files contain independent HPC edits or their origin is uncertain, inspect differences before replacing them. Verify transfer success and the source version used for the run. Resolve a failed deployment before running dependent code. When reusing a live kernel, account for loaded modules and variables that depend on changed code according to the project's reload and replay guidance.
3. For queued jobs or runs with possible overlapping deployments, use the same file-list transfer to prepare a run-specific source directory in HPC storage allowed by the machine profile and visible to the executing node. Include all required source and runtime configuration, even files unchanged since the previous run. Keep that directory fixed while the run is pending or active. Make the actual kernel or job load from that directory and verify the import and configuration paths. Preserve the project's existing data and result paths. If the project must use a shared source directory, run there only when deployment and execution can be kept exclusive against all writers from transfer through completion. When neither path is available, stop before the dependent run and report the missing condition.
4. Run the affected code or focused checks on the configured HPC environment and permitted node or allocation. Record the exact source version from a commit that matches the deployed files, or a file-and-hash list when they include uncommitted changes. Keep the source directory and run or job ID with the execution record. For notebooks, identify the smallest relevant cell scope and use [Jupyter MCP](jupyter-mcp.md) only when the user explicitly requests notebook execution and readiness passes. If readiness fails, finish independent source checks and permitted delivery, and report the unrun cells. Follow the user's requested scope and the execution rules in [SKILL.md](../SKILL.md#core-philosophy). Keep complete files, logs, and large intermediates on HPC.

## Save on OCI and optional Mac synchronization

1. Save the notebook in the OCI project directory and verify actual executed outputs are written to disk. Keep display output compact and scientifically useful. Record the complete HPC result path, source version and job ID when applicable. Do not copy full result trees to OCI as part of saving a notebook.
2. Commit the intended code, documentation and saved notebooks in the OCI checkout when appropriate, staging by path and preserving unrelated work. Exclude credentials, private runtime state, caches and large scientific files. A local commit does not authorize a push to Mac or another remote.
3. Complete the normal handoff with the OCI notebook path, local commit, HPC deployment/results and any unrun cells. Without an explicit Mac synchronization request, do not contact Mac or describe Mac delivery as pending. Mac offline status does not block task completion.
4. Only when the user requests Mac synchronization, confirm the destination, scope and configured route. For Git-over-SSH, fetch the agreed incoming/delivery refs, reconcile new commits without discarding edits, and push only the reviewed commit to the explicit destination branch. Verify the target ref. Fast-forward a viewing checkout only on the expected branch when clean; preserve editing directories, divergent history and unsaved notebooks. For whole-project style unification, retain the separate [review and acceptance gate](project-style-unification.md#5-human-inspection-accepted-snapshot-next-notebook).
5. Report the actual Mac path/ref only for that requested synchronization. If Mac is offline, keep the saved work on OCI and report that specific requested synchronization as pending; do not repeatedly reconnect. Resume it when the user requests or confirms the authorized continuation, checking the remote state first. Do not rerun valid HPC work merely to retry synchronization.

For an explicitly requested end-to-end check, use disposable branches and a small notebook. Verify that an incoming Mac commit remains in the delivered history, a notebook conflict preserves compatible edits, and a dirty Mac checkout remains untouched. Verify that the delivered notebook shows the HPC-generated preview and that the full result remains at its recorded HPC path.
