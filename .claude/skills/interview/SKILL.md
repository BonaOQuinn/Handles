---
name: interview
description: Interview user in-depth to create a detailed spec
allowed-tools: AskUserQuestion, Write, Agent
---

<!-- Adapted from https://github.com/23jmo/jmo-skills (MIT license). -->

Follow the user instructions and interview me in detail using the AskUserQuestion tool about the planning stage of this project.

**The project:** HandleWork. We are turning its basketball ball-tracking code into an app.

**Before asking anything**, gain whatever context you can from the codebase and from the project's Notion page ("Final Project"). Do not ask what the code or the page already answers.

**Then interview me relentlessly** about any questions you have about the development process: technology used, timeframe, UI/UX design, security, etc. Cover at least:

- Platform
- Who uses it
- First feature
- Where the model runs
- Video privacy
- Cost
- The Ultralytics AGPL-3.0 license

**How to ask:** I am new to app development. Explain terms in plain language and recommend an option for each question.

**Scope:** define what is in the first version and what waits for later, with a checkable definition of done for each feature.

**Rules:** work on the `planning` branch. Do not write app code during the interview.

When the interview is complete, write the spec to a file.

**Save location:** `<cwd>/.plans/<relevant-name>.md`

- `<cwd>` = the current working directory — the project you are actually working in. Specs live with the code they describe so they are easy to find, open in an editor, and commit alongside the work.
- `<relevant-name>` = a short kebab-case slug describing the spec topic, ending in `-spec.md` (e.g. `friends-tab-redesign-spec.md`).
- Create the `.plans/` directory if it does not exist — the Write tool creates parent directories automatically.
- Always resolve and write the absolute path, and state the path you wrote to in your reply.
- Do not save specs under `~/.claude/` — they become impossible to find there.

<instructions>$ARGUMENTS</instructions>
