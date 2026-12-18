# Research Notebook Analysis

[首次安装与灾后重建 · OCI recovery](references/bootstrap.md) · [Managed Jupyter MCP](references/managed.md)

[中文说明](README.zh-CN.md)

## The way we want to work

We want a collaborative research workflow built around VS Code and an AI agent, where researchers can follow the reasoning and analysis step by step, moving forward through observation, discussion, and exploration.

The researcher stays in the driver's seat: choosing the questions, deciding which evidence matters, interpreting results, and setting the next direction. The AI agent is a copilot. It helps frame questions, prepare code, explain methods, diagnose errors, and carry out the specific work the researcher points to. You can ask questions, change direction, or request an explanation before any edits.

As exploration proceeds, the project develops a collection of notebooks that reflects the progress of the research. The notebooks connect the analysis stages, show key technical choices and actual results, and explain what those results mean. They record or explicitly reference the data provenance, environments, parameters, code, and steps needed for reproduction. A future reader should be able to understand why the work was done this way, what the evidence supports, and how to obtain the results again.

## How notebooks carry the research

Each notebook covers a meaningful scientific stage, and the notebooks connect in analysis dependency order. Important parameters and calls remain visible where they are used. Complex methods receive the definitions they need; simple operations need only a brief cue. Figure captions explain how to read the results. Longer implementations can live in `src/`, and complete independent tools can live in `tools/`, with their entry points retained in the research notebooks.

The research record should develop with the work: actual observations, the judgments they support, limitations that affect interpretation, and unresolved questions belong near the relevant analysis. Proposed ideas should be distinguishable from existing evidence. Calculation and plotting are separate, and substantial steps save results so the next round of exploration can continue from completed work.

During development and debugging, adjacent English and Chinese Markdown cells share one set of code cells in each notebook. This makes comparison and revision easier. At final publication preparation, separate language directories can be generated if useful for readers.

## Start with a concrete question

You do not need a complete research plan. You can name `research-notebook-analysis` in your request, describe the current question and available materials, and identify the next step you want help with. For example:

> Use research-notebook-analysis. I have genotype data and sample environmental metadata, and I want to study environmental adaptation. I do not have a full plan yet. Help me understand the available materials and choose a useful first step.

You can also ask for specific work in an existing project:

> Read this notebook and explain its research logic, key assumptions, and what evidence is still missing. Discuss it first without editing code.

> Add a comparison to this section. Keep the existing samples and filtering criteria, make the method and parameters clear, and tell me how to run it when the code is ready.

> Adjust this figure's layout and caption using the statistics already saved.

> This step failed. Here are the notebook path and error output. Diagnose the cause in context.

File locations, data formats, relevant sections, existing outputs, and what you want changed or preserved are often more useful than a long specification. Data descriptions or small examples are enough to begin; large datasets usually stay remote.

## Working with the agent

Advance one meaningful step at a time. The agent inspects existing materials, explains its understanding and unresolved choices, and prepares notebooks and code. You run the work, inspect the results, and continue the discussion from what you observe. If a method is unclear, ask about its assumptions and scope. If a result is uncertain, ask for a diagnosis or a comparison before expanding the analysis.

You own the research goals, scientific choices, and interpretation. The agent helps express those choices as readable, operable, reproducible analyses. In shared mode, you run the work by default. In independent mode, the agent usually deploys and runs the affected code on HPC as part of implementation. In a project configured for Jupyter MCP, you can specify particular cells, a target cell, or an entire notebook. Jupyter starts only when you explicitly need to run a notebook task. Each OCI-local MCP process shuts down automatically within one hour of its own startup. HPC Jupyter follows the project's configured lifetime. The agent saves outputs to the working notebook. The companion `remote-hpc-operator` skill governs machine, environment, and resource choices.

When a new kernel is needed, the agent restores context from the beginning through the target cell. As the research evolves, use brief notes beside the relevant cells to say what should rerun, when saved results can be reused, and which steps require a deliberate run. See the [MCP execution workflow](references/jupyter-mcp.md).

You control VS Code. For interactive work, the agent provides the Jupyter address verified for your machine, how to retrieve the authenticated URL, and the kernel or live session to select. Saved outputs in a delivered notebook can be viewed directly.

After an edit, the agent should explain what changed, whether synchronization is needed, which cells to run next, and what output to inspect. Bring actual results, errors, or specific questions back into the conversation. For example: “This distribution differs from what I expected; first check sample alignment and the denominator.” That feedback becomes the starting point for the next step.

## Workspace modes and remote computation

Choose a workspace mode per project:

- **Shared local workspace** (`shared_local`). You and the agent work on the same saved project files. You synchronize the source to HPC with a manual VS Code task. The private Jupyter startup guide explains how to connect.
- **Independent agent workspace** (`independent_agent`). Commit and push your Mac edits to the agreed Git branch. Before starting, the agent adopts your commits over SSH. It deploys and runs affected code on HPC by default, then pushes code and notebooks with saved outputs to a delivery branch on your Mac. Open the delivered notebook in VS Code to inspect its outputs and Git history. Full results stay on HPC, where you can inspect them over SSH. See the [independent workflow](references/independent-agent-workspace.md).

Notebooks record the analysis and reference supporting environment documentation, data inventories, and source code. The project README explains notebook order and where reproduction begins. Git preserves the evolution of code and research documentation; data and results need to be retained in their actual storage locations. Together, these records keep the research context with the project so later collaboration can continue from the work already done.

Keep project-specific Jupyter launchers, maintenance code, and startup guides under `jupyter/`. Git ignores this directory. Include the specific launch files in HPC synchronization when needed. Keep `src/` for research code.

## Further reading

- [SKILL.md](SKILL.md): the detailed working conventions followed by the agent.
- [Example reading index](references/authoring-examples.md): how to organize explanations, code cells, and captions at different levels of complexity.
- [Example notebook](assets/project-template/notebooks/style_example.ipynb): an unexecuted reference for bilingual narrative, parameters, calculation, and plotting.
- [remote-hpc-operator](../remote-hpc-operator/SKILL.md): companion conventions for machines, environments, and remote operations.
