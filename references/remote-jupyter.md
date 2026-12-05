# Remote Jupyter Session

Read this guide completely before starting, reconnecting, diagnosing, or stopping remote Jupyter. Use `remote-hpc-operator` throughout; its machine profile and software policy are authoritative.

Project setup generates private bilingual guides under `jupyter/` with verified startup, forwarding, VS Code, and shutdown instructions. Use this reference for an explicit infrastructure request or an in-scope notebook run under [the Jupyter MCP workflow](jupyter-mcp.md).

## Preconditions and Authorization

Do not start until `config/project.yaml` passes the readiness gate in [project-setup.md](project-setup.md).

Use the already confirmed project configuration for an unchanged connection. Resolve missing or materially changed choices with the user before using them:

- machine profile and remote project root;
- Jupyter server environment and command;
- notebook kernelspec and environment;
- target node role and direct/interactive mode;
- scheduler submission method, resources, and walltime when applicable;
- forwarding host, client-side port, and HPC server port.

An in-scope cell or notebook run in an MCP-enabled project includes use or startup of this agreed infrastructure within its limits. A standalone service request authorizes only its named infrastructure action. During project setup or editing, prepare or update the private guide.

## Verified Startup Sequence

1. Read the remote machine index, selected profile, software-root index, and relevant environment documentation.
2. Verify SSH access, the allowed project path, activation scripts, Jupyter executable, intended kernelspec, scheduler mode, and node role using minimal read-only checks.
3. If the project directory is absent, stop for creation authorization. If Jupyter or an environment is absent or incomplete, stop for environment selection or installation/repair authorization.
4. When the profile requires scheduling, use the agreed service submission method and record the exact job or allocation ID and assigned node. Verify the allowed node role before launching Jupyter. For an MCP run, first check for a reusable service, pending job, or missing forward.
5. Start the server on the verified node, from the remote project root, inside the configured server environment:

   ```text
   jupyter lab --no-browser --ip=127.0.0.1 --port=<remote-port>
   ```

   Keep token authentication enabled. Add only profile- or version-required arguments; never bind to `0.0.0.0`.
6. Prefer `remote-hpc-operator` long-task tooling when it is compatible with the verified direct/compute-node topology. For scheduler-owned interactive sessions, use the profile's persistent execution method. Record the exact run/allocation ID, process identity, stdout/stderr location, node, and remote port.
7. Read the actual server log to confirm the process remains alive and obtain its loopback URL/token. Do not write the token or temporary URL into tracked project files.
8. Build the forwarding route from the machine profile so it reaches the compute node's Jupyter loopback socket. When the profile allows SSH forwarding directly to that node, use the topology-equivalent form of:

   ```text
   ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
     -L <local-port>:127.0.0.1:<remote-port> <verified-final-target>
   ```

   If the compute node is reachable only through the scheduler, use a profile-compatible persistent forwarding step within the assigned allocation, carried over the SSH connection to the login node. Use a single long-lived relay for MCP HTTP and WebSocket connections. Add ProxyJump or nested-hop behavior only as documented by the profile. Bind the listener to loopback on the client-side forwarding host. In independent mode, the agent-side forward serves MCP. Preserve the exact relay process identity.
9. Verify that the tunnel remains alive, the port is listening, and `http://127.0.0.1:<local-port>/` reaches Jupyter from the client that will connect. A check from the agent shell alone does not prove that a separately hosted MCP service or the user's Mac can connect.

If any layer fails, stop the later steps, retain exact logs, and diagnose that layer. Do not disable authentication, choose an arbitrary port without updating the project configuration, or fall back to a forbidden node.

## VS Code Connection

In independent mode, the user can open the delivered notebook and inspect its saved outputs directly. For interactive use from the Mac, generate these connection steps using the Mac's own verified route and forward. Reserve the agent-side loopback address for the agent's clients.

The user configures and runs VS Code. After verification, provide the exact forwarded local address with its port, the private location or command to obtain the token-bearing URL, and the exact kernel or live session label to select. Keep the token out of chat. The URL the user enters has the following form:

```text
http://127.0.0.1:<local-port>/?token=<current-token>
```

Guide the user through:

1. open the local notebook in VS Code;
2. open **Kernel Picker**;
3. choose **Select Another Kernel**;
4. choose **Existing Jupyter Server**;
5. enter the verified URL;
6. select the project's existing live notebook session to share an MCP kernel, or the configured kernelspec when starting a new session;
7. run only the notebook initialization/verification cell when ready.

Verify that hostname, working directory, `sys.executable`, and environment prefix match the configured kernel and project. For an MCP execution request, continue with the requested scope in the MCP reference.

## Session Handoff and Shutdown

Report:

- verified Jupyter node;
- allocation and/or remote run ID;
- server stdout/stderr log location;
- server environment and selected kernelspec;
- forwarding host and local and remote ports;
- whether the client-side tunnel is currently alive;
- how to obtain the current VS Code URL privately when the Mac has a verified connection;
- exact steps to stop this tunnel, this Jupyter process, and its allocation when applicable.

Stop only identifiers created for this session. Use `remote-hpc-operator` task checking to recover the exact recorded PID/run metadata, then stop that PID and the exact allocation ID when applicable. Never use broad process matching such as `pkill jupyter`, and never cancel an allocation that may contain unrelated work.

Tunnel shutdown must target the exact managed local PTY/process. Stopping the tunnel does not stop Jupyter; stopping Jupyter does not automatically release a scheduler allocation. State each lifecycle action separately.
