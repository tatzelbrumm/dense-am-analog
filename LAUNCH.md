# Launch checklist: cloud task "dense-am-analog"

One step at a time. Tick it, then look at the next one only.

Assumptions (change them if wrong):

- A1. The task is to verify the hidden-neuron circuit of arXiv:2512.15002 by ngspice simulation, with IHP SG13G2
  models for the PDK devices (see `TASK.md`).
- A2. A new **public** GitHub repository `tatzelbrumm/dense-am-analog`. The Claude GitHub App needs access to it,
  because both the chat and the cloud session push to it. Reading a public repo needs no app; pushing does.
- A3. A new cloud environment `ihp-sg13g2`, built by `setup-ihp-sg13g2.sh` from tatzelbrumm/claude-cloud-config
  (branch `add-ihp-sg13g2`). The script downloads the prebuilt tools from that repo's `main` branch, which already
  has them, so the branch does not need to be merged first.
- A4. You start the session from Firefox at claude.ai/code. Claude Desktop is not needed.

## Steps

- [ ] **1. Make the repo.** Open https://github.com/new . Owner: `tatzelbrumm`. Repository name: `dense-am-analog`.
      Visibility: Public. Turn on the README option. Click **Create repository**. Tell Claude "done".
- [ ] **2. Give the Claude GitHub App access to the repo.** Open https://github.com/settings/installations . In the
      row **Claude**, click **Configure**. Under **Repository access** (it is set to **Only select repositories**),
      open **Select repositories**, add `dense-am-analog`, click **Save**. Tell Claude "done".
- [ ] **3. (Claude)** Claude attaches the repo to the chat and commits `TASK.md`, `CLAUDE.md`, `LAUNCH.md` and
      `chat-2026-12-16-rockwood-dense-am.md`. Nothing to do for you.
- [ ] **4. Download the setup script.** Save `setup-ihp-sg13g2.sh` from its file card in the chat.
- [ ] **5. Open Claude Code on the web.** Open https://claude.ai/code . If it asks to connect GitHub, follow it and
      approve.
- [ ] **6. Start a new environment.** On the new-session screen, click the first control in the row under the message
      box (the environment selector). Click **New environment** at the bottom of the menu. If the dialog has a name
      field, type `ihp-sg13g2`.
- [ ] **7. Network access.** Click the **Network access** row. Choose **Limited**. Keep **Allow package managers**
      checked. In **Allowed domains**, type these three lines:
      ```
      www.klayout.org
      arxiv.org
      *.arxiv.org
      ```
- [ ] **8. Environment variables.** Click the **Environment variables** row. Type these two lines:
      ```
      PDK_ROOT=/foss/pdks
      PDK=ihp-sg13g2
      ```
- [ ] **9. Setup script.** Click the **Setup script** row. Click **Choose file** and pick `setup-ihp-sg13g2.sh`.
      Click **Add environment**.
- [ ] **10. Pick repo and mode.** Click the repository selector below the message box, choose
      `tatzelbrumm/dense-am-analog`. In the permission mode control choose **Auto** (if grayed out: **Accept edits**).
- [ ] **11. Launch.** Type exactly:
      ```
      Read CLAUDE.md and TASK.md, then carry out TASK.md.
      ```
      Press Enter. Wait until Claude starts step 0 of `TASK.md`. Then go to sleep.

## Afterwards

- The session keeps running when you close the tab. Check it later at https://claude.ai/code or in the Claude phone app.
- Results land in the repo: `report/REPORT.md`, `LOG.md`.
- Still open: merge https://github.com/tatzelbrumm/claude-cloud-config/pull/new/add-ihp-sg13g2 whenever you like.

## Docs used for this checklist

- https://code.claude.com/docs/en/web-quickstart
- https://code.claude.com/docs/en/cloud-environments
- https://code.claude.com/docs/en/claude-code-on-the-web
