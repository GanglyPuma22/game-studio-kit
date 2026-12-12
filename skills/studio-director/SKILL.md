---
name: studio-director
description: Coordinate a bounded game-scene production task through the studio package, selecting internal skills, capabilities and evidence for a concrete player outcome.
---

# Studio director

Start from the next player-facing outcome. Inputs are the declared game directory, project record, work card, approved references and existing candidate. Preserve established decisions and session authorization. If inputs are thin, draft a small work card from available facts and expose only material open questions; continue independent work.

Resolve this file's location to the package root (`../../`), then read [portability](../../references/portability.md) once per host setup. Run the absolute [helper entrypoint](../../scripts/studio.py) with an explicit game/output root. Do not assume the current directory is this package or write into its cache. Read [production contracts](../../references/production-contracts.md) when creating/changing the relevant records, and only the needed capability row in [tool routing](../../references/tool-routing.md).

For Claude Code, read the [runtime notes](../../docs/claude-code.md) before using host-specific execution or connector examples. The plugin shares these skills; it does not supply desktop/MCP tools or choose the host's worker model.

For overnight work resolve development-default mode and actual stop authority
before work using [run policy](../../references/run-policy.md). A target miss or
nonzero command result feeds triage; it does not authorize final Return while a
safe authorized lane and overall budget remain.

1. Before execution, record four facts: next visible outcome/uncertainty; authoritative artifact and owner; smallest operation/capability; evidence needed to advance. For families, [asset production](../studio-art-direction/references/asset-production.md) requires a close/play-scale comparison and deliberate choice **before replication**. For authorized unattended work, choose provisionally with rationale and limits; do not add an automatic user-approval gate. Read or create the [project record](../../templates/project.json) and [work card](../../templates/work-card.md). State scope, owner, time/provider/iteration budget, reference identities, normal-input route and the question the candidate must answer.
2. Run `doctor --config <host-file>` offline on first use or when capability assumptions change. Distinguish installed tools from tested operations, credentials from live entitlement and host computer use from a Python report. `setup` produces missing actions; reuse working tools and preserve completed assets.
3. Before allocating a checkout, asset copy, cache or evidence payload, follow [storage lifecycle](../../references/storage-lifecycle.md). Reuse a suitable active checkout with its owner; record any isolation allocation and retirement condition in the work card. Route only the current production need to the internal entrypoint below. A session may perform several roles sequentially. Delegation is optional, follows the user's/host's authorization and never creates competing writers or desktop operators.
4. Produce editable source and explicit runtime outputs with hashes. Review import and behavior before multiplying asset variants. When an observed defect is inside the work card, make a bounded correction and rerun the affected check. Stop ambiguous paid submissions, exhausted budgets or missing required user decisions; continue unrelated local work.
5. Build a candidate with source/content/workflow identity. Route to review. Report separate visual, interaction, motion, audio and performance results, the concrete artifact location and remaining decision. Never promote provider completion or a technical fixture into artistic acceptance.

At the first safely inspectable integration, use the [review loop](../studio-review/references/validation-loop.md) for a connected ordinary route with declared fluidity, action and sound criteria. Record the bounded capture/analysis checkpoint before further integrated expansion. A failed mandatory experience criterion sets the next repair/recheck; preserve useful independent source work and specimen strengths.

Reuse the compact routing receipt in [production contracts](../../references/production-contracts.md)
when those reads/capabilities are unchanged. For repeated or background commands,
follow [process and evidence lifecycle](../../references/execution-evidence.md):
preserve unique run logs and classify completed output before reporting status.

| Task | Read next |
|---|---|
| Gameplay action, story/companion state | [studio-game-design](../studio-game-design/SKILL.md) |
| What kind of fun a role or mode promises, scored from playtests; respawn and dead-time rules; death readability; the death-screen progress display | [studio-fun-audit](../studio-fun-audit/SKILL.md) |
| Reference/style contract and concept comparison | [studio-art-direction](../studio-art-direction/SKILL.md) |
| Modeling, material, render, GLB | [studio-blender](../studio-blender/SKILL.md) |
| Is this Blender question perceptual (silhouette, proportion, construction language, reference match, composition, material response, camera readability) or deterministic (import, export, bake, reduce, measure, qualify, replay a settled edit)? | Perceptual: a persistent [live scene](../studio-blender/SKILL.md#live-sessions-journal-then-save-announce-stop). Deterministic: an owned background job, `blender run`, the row below. Decide it on this row, because a monolithic background generator answers a look question with one take nobody watched being made |
| Blender script to execute headlessly (bake, export, mesh repair) | `studio blender run` with an explicit `--source`, `--script` and each `--result` it must produce |
| Provider mesh arrived, is it usable? | `studio blender inspect`: per-mesh topology, because a triangle count inside budget is not a usable mesh |
| Mesh too dense or defective for a rig or collision | `studio blender reduce` from the intact archived original, not a second paid remesh |
| Generated asset candidate or provider preprocessing | Follow the user's selected provider and verified operation: [studio-tripo](../studio-tripo/SKILL.md) or optional [studio-meshy](../studio-meshy/SKILL.md); local Blender first for trivial repairs. Tripo has a workflow skill only, no `studio tripo` command |
| Heightfield, authored terrain, Gaea | [studio-terrain](../studio-terrain/SKILL.md) |
| Any animation: rig, clips, transitions; human moves (text-to-motion, capture, retarget) or non-human ones (giants, creatures, props) | [studio-animation](../studio-animation/SKILL.md), which picks the branch |
| Effects, ambience, foley, voice, music | [studio-audio](../studio-audio/SKILL.md) |
| Import, runtime composition and bounded wiring | [studio-godot](../studio-godot/SKILL.md) |
| Several launches known before the first one starts | `studio batch --plan <file>` instead of repeated `launch` calls, unless a run's arguments depend on the previous run's verdict |
| Playing a build to see how it feels; route and session choice | [studio-playtest](../studio-playtest/SKILL.md) |
| Test space for every player verb: inventory, greybox rooms with measured limits, room checks | [studio-gym](../studio-gym/SKILL.md) |
| Free textures, materials, HDRIs, base meshes or modular kits from public libraries, with licence tracking | [studio-assets](../studio-assets/SKILL.md) |
| Scripted clips, stills or captures drawn with nobody at the machine: here in a cloud box, or on a Colab GPU through the shared queue | [studio-cloudrun](../studio-cloudrun/SKILL.md) |
| Sound effects or music from open models on a Colab GPU (model-run recipes) | [studio-audio](../studio-audio/SKILL.md) Colab models route, run by [studio-cloudrun](../studio-cloudrun/SKILL.md) |
| Trailer or story cinematic made with video-generation models (blockout, look stills, renders, edit) | [studio-cinematic](../studio-cinematic/SKILL.md); paid renders through [studio-video-gen](../studio-video-gen/SKILL.md) |
| Native appearance/input/motion/mix acceptance | [studio-review](../studio-review/SKILL.md) |
| A whole character end to end (concept and voice approved by the owner, then model, QA, animation, voice lines, effects, sounds, integration and one review page) | [character pipeline](references/character-pipeline.md) with a [character run record](../../templates/character-run.json) |
| Making one character look right in few owner rounds: what "final" is, whether a body is good enough to keep, which look to build | [studio-character-design](../studio-character-design/SKILL.md): target sheet, body report card, grey body, look bench, one production pass |
| Overnight, unattended or production-contract run | [overnight-run](references/overnight-run.md) |

First use: follow [Windows setup](../../docs/setup-windows.md) or [Linux setup](../../docs/setup-linux.md). A functional, original [harbor example](../../examples/harbor-pocket/README.md) works independently of any private game. Return a work card, capability result, candidate pointer and decision ledger that another session can consume without this conversation.
