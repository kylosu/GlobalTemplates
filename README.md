# GlobalTemplates

Reusable, opt-in templates for repository documentation, Steam Workshop descriptions, and game mod metadata.

## Purpose

This repository keeps shared templates in one version-controlled location so documentation and metadata rules stay consistent across projects. Templates are inspected or applied only when explicitly requested, except for eligible changelog updates and material updates to an existing testing guide.

The canonical template catalog is [`templates.json`](templates.json). Local paths are resolved from this repository. Cloud environments can use this raw GitHub base URL when local files are unavailable and network access is allowed:

~~~text
https://raw.githubusercontent.com/kylosu/GlobalTemplates/main/
~~~

## Template catalog

| Document | Template | Format | Public copy |
| --- | --- | --- | --- |
| `README.md` | `Git/readme-template.md` | GFM | Yes |
| `CHANGELOG.md` | `Git/change-log-template.md` | GFM | Yes |
| `TESTING.md` | `Git/testing-template.md` | GFM | No |
| `DEVLOG.md` | `Git/devlog-template.md` | GFM | No |
| `steam-description.md` | `Steam/steam-description-template.md` | BBCode | Yes |
| `mod.json` | `Steam/wayward/wayward-mod-json-template.md` | JSON | Yes |
| `About/About.xml` | `Steam/rimworld/rimworld-about-xml-template.md` | XML | Yes |
| `manifest.json` | `Steam/timberborn/timberborn-manifest-template.md` | JSON | Yes |

## Supporting files

- [RimWorld agent read route](Steam/rimworld/agent-guide.md) locates the shared test harness and task-specific artwork guidance.
- [RimWorld mask editor guide](Steam/rimworld/mask-editor-guide.md) explains cross-mod gallery, painting, review and recipe workflows.
- [RimWorld artwork guide](Steam/rimworld/rimworld-art-guide.md) covers sprites, directions, masks and native rendering.
- [Timberborn agent read route](Steam/timberborn/agent-guide.md) covers starting code and data mods, publishing, and the [game facts](Steam/timberborn/game-facts.md) checked against the installed game.
- `Steam/workshop-page-guide.md` explains how to build an illustrated Workshop page.
- `Steam/workshop-thumbnail.py` composes a Workshop preview image in the house format from in-game captures and a title. It needs Pillow.
- `Steam/preview-workshop.py` renders a `steam-description.md` file to a local HTML preview. It needs Python 3.9 or newer.
- `Git/matt-pocock-workflow.md` shows which engineering skill to use for each kind of work.
- `tools/rimworld-dev-tests` is a shared C# runner and Python launcher for in-game RimWorld mod tests. Start with its `AGENTS.md`.
- `tools/timberborn-dev-tests` is the same kind of runner and launcher for in-game Timberborn mod tests. Start with its `AGENTS.md`.
- `tools/dev-tests-core` holds the launcher code both test harnesses share. A game's launcher imports it; you don't run it directly.
- `tools/rimworld-textures` extracts vanilla RimWorld 1.7 textures from the game's files to PNG, for reference art and Workshop images. It needs Pillow, zstandard and the .NET SDK.
- `tools/rimworld-mask-editor` is a mask painter, artwork gallery and recipe exporter for RimWorld mods. Start with its `README.md`.
- `tools/rimworld-translate` checks, extracts, exports and imports RimWorld mod translations; the `rimworld-translate` skill drives it.
- `tools/contact-sheet` renders before-and-after sheets of artwork for sharing; the `contact-sheet` skill drives it.
- `tools/clip-compare` joins video clips into a labelled before-and-after video for sharing; the `clip-compare` skill drives it.
- `tools/copy-lint/copy_lint.py` fails on em dashes and the banned words listed in `writing-copy.md`. With `--staged` it checks only added lines, so it works as a pre-commit hook.
- `tools/tickets/tickets.py` prints one line per Markdown ticket under a repo's `.scratch/` folder, so an agent can see what is open without reading every ticket.
- `tools/hooks/ffmpeg-yuv420p.py` is a Claude Code hook that refuses a libx264 ffmpeg command without `-pix_fmt yuv420p`. Its header shows how to wire it into `~/.claude/settings.json`.
- `mods/ctx` is a Claude Code mod that shows the session's context tokens in the status line with a green, orange or red dot.
- The `unslop` skill removes AI writing patterns from reader-facing prose, then checks that no name, number, command or link changed.
- The `devlog-post` skill turns a `DEVLOG.md` entry into a Discord post, using the two tools above for its image or clip.
- The `discord-search` skill searches a Discord channel for answers to one development question, reading it through your signed-in browser.
- `profiles/` holds author profiles; see [Author details](#author-details).

## Install

Clone this repository anywhere. Below, `<templates-root>` means that folder.

1. **Load the shared rules in every project.** Add one line to your user-level agent instructions. Keep shared rules in `AGENTS.md` rather than copying them into each file.
   - Codex, `~/.codex/AGENTS.md`: `Read and apply <templates-root>/AGENTS.md.`
   - Claude Code, `~/.claude/CLAUDE.md`: `@<templates-root>/AGENTS.md`
   - Other agents: the equivalent user-level instruction file.
2. **Register the bundled skills.** Link each folder in `.agents/skills` into the skill folder your agent reads: `~/.agents/skills` or `~/.codex/skills` for Codex, and `~/.claude/skills` for Claude Code. A link keeps the skill current when you pull.

   ~~~powershell
   # Windows: a directory junction needs no admin rights
   cmd /c mklink /J "%USERPROFILE%\.claude\skills\steam-workshop-utils" "<templates-root>\.agents\skills\steam-workshop-utils"
   ~~~

   ~~~bash
   # macOS and Linux
   ln -s "<templates-root>/.agents/skills/steam-workshop-utils" ~/.claude/skills/steam-workshop-utils
   ~~~

   Repeat for `unslop`, `review-mod`, `rimworld-translate`, `contact-sheet`, `clip-compare`, `devlog-post` and `discord-search`, and for the Codex folder. Optional `agents/openai.yaml` files are Codex metadata; other agents use `SKILL.md` alone. See [skill lookup](skill-lookup.md) for discovery and fallback rules.
3. **Install the engineering skills** (optional). `AGENTS.md` routes planning and implementation to the Matt Pocock skills, verified at v1.3.2; see [the workflow guide](Git/matt-pocock-workflow.md). Install that version for each agent you use. Without them, agents do the same work directly.
4. **Name your author profile** (optional). See [Author details](#author-details).
5. **Set local game paths** for the RimWorld test harness, if you use it. See its README's "Local paths".

## Usage

When template-backed work is requested:

- Read the relevant template and any file it points to.
- Inspect the target project and existing document before writing.
- Update existing files instead of creating duplicates.
- Preserve useful project-specific content and confirmed identifiers.
- Write the target file and return a concise change and validation summary.
- Do not edit this source repository unless template maintenance is explicitly requested.

Templates marked as public copy run their reader-facing prose through the bundled `unslop` skill before delivery. For `mod.json`, this covers `description`; for `About/About.xml`, it covers `<description>`; for a Timberborn `manifest.json`, it covers `Description`. When the skill is unavailable, the agent applies the repository writing rules manually and reports that `unslop` was unavailable.

Automatic work follows the triggers in `template-routing.md`. A `CHANGELOG.md` may be created or updated after a completed change with useful user, maintainer, or operational impact. An existing `TESTING.md` may be updated when its repeatable procedures, expectations, or evidence materially change; create it only on explicit request. An existing `DEVLOG.md` gains an entry when a session produces a moment worth showing to players; create it only on explicit request.

## Author details

The README and Steam description templates have two author-specific parts: a Ko-fi badge (`{kofi-url}`) and an AI disclosure section. Both come from an author profile:

1. Copy `profiles/example.md` to `profiles/<your-name>.md` and fill it in. Keep or delete each section.
2. Name it in the same user-level file as the shared rules: `Author profile: <templates-root>/profiles/<your-name>.md`.

Agents use only the profile your instructions name, never another file in `profiles/`. With no profile named, they leave out the Ko-fi badge and the AI disclosure instead of publishing a placeholder.

A `discord-url` adds a Discord badge to Steam descriptions. A profile can also list `discord-channels`, the community channels the `discord-search` skill searches when you name no channel.

## Adding or changing templates

1. Use a descriptive kebab-case filename ending in `-template.md`.
2. Include exactly one `## Use when`, `## Evidence`, `## Update rules`, `## Validation`, and `## Delivery` heading. Public-facing templates also require exactly one `## Public copy` heading. Name the target file under `Use when`.
3. Keep project-specific detail only in narrow platform templates.
4. Update `templates.json`, this catalog, and the mapping in `template-routing.md`.
5. Run the repository validator and its failure tests. They need PowerShell 7 (`pwsh`), or Windows PowerShell 5.1 on Windows. The Python preview tool and bundled scripts do not require PowerShell.

~~~powershell
pwsh -NoProfile -File scripts/validate-templates.ps1
pwsh -NoProfile -File scripts/test-validator.ps1
~~~

With Windows PowerShell 5.1, run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/validate-templates.ps1` instead, since its default policy blocks unsigned scripts.

## Contributing

Contributions, issues, and feature requests are welcome.

## License

Released under the **GNU General Public License v3.0**. See [`LICENSE`](LICENSE) for details.

Copyright (C) 2026 kylosu.

Commercial use is allowed under GPLv3. Distributed modified versions must remain under GPLv3 and make corresponding source available as required by the license.

## Links

Support me on Ko-fi.

[![Support me on Ko-fi](https://img.shields.io/badge/Support_me_on_Ko--fi-72a4f2?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/I7L525WMJ6)
[![GitHub Repository](https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/kylosu/GlobalTemplates)
