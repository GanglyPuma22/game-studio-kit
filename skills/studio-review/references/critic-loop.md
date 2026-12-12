# Critic loop for visible assets

A game opts in to this loop for anything a player looks at: models, ground and scatter, materials, creatures. The kit does not run it by itself, and a project without `art_pipeline.critic` keeps its own review practice. Once opted in, a builder runs it before showing the owner, so the owner's time goes to work that already clears the game's declared checks. It feeds [`review revision`](../../../docs/review-revisions.md) records; it does not grant acceptance, which stays with [acceptance](../../../references/acceptance.md) and the owner.

Per-game values live in the project record's `art_pipeline.critic` block ([project template](../../../templates/project.json)): `round_cap`, `stall_rounds`, `closest_view` and `review_place`. An unset value is undecided, not zero, except `round_cap`, which falls back to 10. Two optional blocks change how a loop is run: `prework` (the groundwork below is required before round 1) and `score_bar` (a scored, play-based bar instead of pass and fail rows alone).

## Before round 1

Lesson from one game, 2026-12-11: most stalled loops patched a candidate with no picture of where they were going. When `art_pipeline.critic.prework` is true, no building starts until this groundwork is written into the builder's brief:

- **Approach audit**: what the piece does in play, what the last attempt got wrong and why, and which approach fits (a kit model, procedural code, dressing over existing collision, reuse of an existing asset).
- **Method and tools search**, web included: how others build this kind of piece in a similar style, and free tools or techniques that make it faster or better.
- **Library and reuse search**: the game's shipped models and kits, shared materials and detail textures, openly licensed surfaces and reference sheets the project already holds (see [studio-assets](../../studio-assets/SKILL.md)).
- **Target picture**: one image (a reference sheet, a paint-over or a picture of a shipped piece) that shows what the target score looks like for this piece. It is the absolute reference for judging rule 1.

Freeze the views before round 1 as well: a camera file per subject (far, in play, close; for a whole map also spawns, objectives, the middle, player eye level and overhead), the same in every round. A builder that can run the engine renders and checks its own work from those views before handing off.

## Scored bar (optional)

Lesson from one game, 2026-12-10: across about 200 critic tables, a bar set above the game's own shipped look stalled every loop a point short. Pass and fail rows answer "is anything broken". A `score_bar` also answers "is it good enough to stop", which pass and fail rows alone leave to taste. Write the bar as a short file the game owns, judged on what a player sees in play, not on study:

| Score | Means |
|---|---|
| 1-2 | Placeholder or broken. |
| 3-4 | Unfinished or wrong: a player notices at a glance. |
| 5 | Finished but plain, or a little off the style. The floor a shipped piece may sit at. |
| 6 | Good: fits the game's look, nothing breaks the read in play. The usual target. |
| 7 | Polished, as in a released, well-reviewed game in this style. |
| 8+ | A standout players remember. |

- Cells are distances (`far`, `in_play`, `close`, with metres from the game's cameras) or, for motion, aspects (weight, timing, silhouette, follow-through, contact, body). The lowest cell is the round's score.
- `accept` names the cells that must reach `target` and the floor for the rest, plus "no defect a player notices at a glance". A pass-or-fail row that fails still blocks, whatever the score.
- Anchor the scale before the first loop: have two blind critics score two or three pieces the game already ships. If the game's own shipped work lands below the target, the bar is too high; a bar above the game's own look pushes builders toward photoreal detail and every loop stalls a point short. Re-score old rounds on a new bar before comparing them.
- Do not open rounds to chase a score above `target`. Rounds go to silhouette, value grouping, readable parts and fit with neighbours, not to detail that only shows on study.


## Criteria

The game owns one criteria file; the kit owns how it is shaped. Each row has an `id`, a short title, a `pass_rule` a critic can point at in an image, `reference_ids` naming the absolute references it is judged against, and these fields, which the critic reads before judging:

- `evidence`: the kinds that can judge it (`still`, `frame_strip`, `clip`, `orbit`, `mesh_test`, `metric`, `in_game`). A round is planned from this list, so a criterion that needs a clip is never left to stills and marked "cannot judge".
- `authoritative`: which renderer or environment closes it (`engine`, `lab`, `either`). Lab renders can open a defect or pre-check one; only authoritative evidence closes it. Anything that depends on a custom shader, transparency, depth or fog is `engine`.
- `views`: which views count (a flat, ground-hugging asset needs a three-quarter-above view; side views alone make it a bar).
- `metric` (optional): a measured value with its tool and threshold, kept separate from the visual rule. A number is evidence unless the owner calibrated it; uncalibrated numbers are reported and never fail a row on their own.
- `owner` (optional): who owns the check when it is not the asset builder, for example placement on slopes or grouping in the world. A model-only round records such rows as `not_applicable` with that owner instead of failing them.
- A difference threshold names its measure, for example a colour difference in Lab ΔE between two regions, so a "small colour difference" is repeatable.
- Budgets are maxima. State them per size class in the game's settings; a small asset far under budget passes.

A starter set of model rows most games can adopt and reword: triangle budget per size class; no visible clipping, measured on every LOD (see below); attached parts touch, measured (see below); readable silhouette at play distance; close-up detail at the closest view; no visible pop at LOD switches; gradual far fade; grounded contact with what it stands on; palette fit to the setting; animation reads at a normal distance; rigid units stay together in motion (eye stalks, head plates and shells do not tear apart across frames). Lighting states (day, dusk, night) need their own rows when the game has them. Materials need a standard preview: scale bar, low and high sun, dry and wet variants when relevant, and normal and roughness thumbnails.

Two structural rows are worth adopting as written, because a critic looking at stills misses them and a builder can game the loose wording:

- **No visible clipping (measured).** A pinned script splits the exported file of every LOD into connected parts and finds every pair whose triangles cross (box pruning plus exact edge-through-face points). A crossing is allowed when one part is seated in a closed part and comes out as one piece (a root in its socket, a stem in a crown), when every crossing point lies inside some other closed part, when the parts meet only within a few millimetres of their own vertices (leaf bases on a stem), or when one part is the terrain a plant stands in. Anything else is a clip: major when a closed part is involved or the crossing spans more than about a centimetre, minor otherwise. The row fails on any major clip, or on more than a small owner-set number of minor clips per hundred parts. Animated models are checked per sampled pose. The report gives the location and sample vertices of both parts, so a builder can find the pieces.
- **Attached parts touch (measured).** Every part that grows from or rests on another touches or is seated into it, at rest and in every clip. A pinned script splits the model into parts and flags any part farther than the limit from the anchor part, or from a part already attached; the limit is about one rendered pixel at the closest gameplay view, set in millimetres by the owner from the camera. A part free by design is declared, with a reason the critic accepts. Without this row, a "no crossing" rule rewards floating parts: builders add clearance, and a part hovering a few millimetres off its parent passes every other check.

Both rows count as calibrated (rule 4): their measurement alone can fail them. The critic runs both scripts on the candidate file itself and quotes the output; the builder's numbers are not evidence. Builders run them before every hand-off and put the counts in the note. A note that a part hovers, floats, is gapped or detached maps to the attached-parts row, not to a style or concept note.

Characters have their own starter rows (hair from every side, seams, facial structure, proportions, shade, drift from the concept) and a tool that plans the views, builds the round folder and checks the critic's answer: see [character critique rounds](../../../docs/character-critique.md).

When an asset has an [approved concept](../../studio-art-direction/references/concept-and-bases.md), fit to it (silhouette, proportions, palette) is the craft row. Without one, craft concerns are notes for the owner.

## Round folder

One folder per round, `<loop>/roundN/`, holding:

- `candidate/`: a copy, or hashed references at a commit, of exactly what is judged, snapshotted before the next fix starts. Never a live working tree; an overwritten round cannot be judged again.
- `sheets/` for composed comparison images, `raw/` for the per-view stills they were made from, `clips/` for motion, `metrics/` for tool output (mesh tests, pop and colour measures). Critics compare far better than they judge alone, so every sheet puts the candidate beside a reference: the approved concept, the current shipped build or the previous round.
- `manifest.json`: build or content identity, engine version, flags, camera settings and the exact capture and metric script versions. A critic checks it against `candidate/` before judging; a stale capture is the most expensive mistake a loop can make. When content streams in or builds after start, the manifest also records a readiness probe (the layer or tile reported built before the capture), so a capture that missed a feature is not read as a candidate that lacks it.
- `changes.json`: a factual diff against the previous round (files changed, per-mesh triangle counts, texture hashes, which mesh parts moved), so the critic does not have to tell "not built" from "not visible".
- `critic.json`: the critic's output, shaped like the [critic template](../../../templates/critic.json).

Capture from the exported runtime file re-imported, not from the editable source: shader-only detail that the export drops must not pass. Hide collision and helper meshes the game hides. Frame every LOD on the full model's bounds, not the level's own (a far card's bounds are its whole plane). Pin capture and metric scripts in the game's repository and name their commit, so numbers compare across rounds and lanes.

## Independent critic

The critic is never the builder, and is best a different model family from it. Name the roles in the loop's notes: a builder (models or code), an image maker when the loop needs target pictures or paint-overs, a critic, a fallback critic used at once when the first runs out of quota, and a manager that plans, renders, compares and reports without building. Record each round's builder, critic and model ids beside its scores. With a `score_bar`, the critic is blind to order: it sees candidates as X and Y, never which is newer or who built it, never earlier scores, and a fresh context each round. When a new round scores lower than the last, keep the last.

The critic is never the builder. Give it a fresh context with: the criteria rows it judges, the image and clip paths, the approved concept, the previous round's open defects to recheck, these judging rules, and the output template. It judges only what the evidence shows, gives each row `pass`, `fail`, `not_judged` (the evidence could not show it) or `not_applicable` (the row's `owner` is someone else and this round cannot reach it; name that owner) with the image and location, measures where it can, names what it could not judge and why, and writes `critic.json`. A shared brief file plus one round path per critic works well when several assets are reviewed in parallel; group assets by family per critic.

## Judging rules

1. Judge against an absolute reference (the approved concept, an owner-approved still or a reference photo set), not only the previous round. A candidate can win every relative comparison and still miss the look the owner wants.
2. Only declared criterion ids can fail. A concern without an id is a note for the owner. A lane that needs a new check asks the criteria owner to add it.
3. Close-up checks are judged at 1:1 game pixels from the closest view the player camera can reach (`closest_view`: resolution, FOV, eye height, distance). Upscaled or magnified crops are not evidence for a fail.
4. Numbers are evidence, not pass rules, unless the owner calibrated them. A visual row fails only when the critic can point at the defect in a game-distance image or a clip. Budgets and owner-calibrated metrics fail on the measurement itself, with the tool and value cited.
5. Gloss, wet, glass and translucent materials are judged only in a sky-lit scene (a lit 3D viewer or the game), never on a flat backdrop.
6. Motion rows (LOD pop, far fade, animation, shimmer) are judged from clips or frame strips. Do not mark them not judged when a clip can be made.
7. "Better than last shown" is a verdict that can go to the owner, with the open rows named, so one open defect does not hold back an asset the owner would want to see. Structural defects are the exception: a floating part, a visible clip, a hole or a torn seam fails in the round it appears and cannot be waved through this way, including on owner-approved assets (rule 10). If a round cap ends the loop with one still open, the question to the owner names it first, in plain words.
8. In-game rounds record the build identity and flags, and the critic checks them before judging.
9. Context questions (placement, use, feeding and reacting, groups, anything judged against its neighbours) go to an in-game capture before another lab round.
10. The owner's verdict outranks the critic. An owner-approved asset stops looping; from then on the critic checks only budgets and regressions against the approved round. Where the owner passes what the critic failed, add a calibration row to the game's criteria log; the criteria owner then loosens that check or makes it advisory.

## When to stop

- Stop when the planned rows pass and, with a `score_bar`, the round meets `accept`; that is the only successful stop. Also stop when the only remaining blockers belong to another owner: name that owner and tell the person.
- `round_cap` (10 when the critic block leaves it out; the template sets 10): after that many rounds without a pass (with a `score_bar`, without meeting `accept`), stop, put the best round in front of the owner with the failing rows and their measured gaps, and move on.
- `extra_round` (optional, with a `score_bar`): one round past `round_cap` is allowed only when the last round still raised the lowest cell by at least `min_gain` AND the extra round tries a new approach (a new target picture, materials, method or builder), not more of the same.
- With a `score_bar`, two rounds with no better lowest cell also stop the loop, whatever `stall_rounds` says. A capped or stalled stop is a hand-off to the owner, never a pass.
- `stall_rounds` (optional): once only one row is failing, it gets at most this many more rounds before the best round goes to the owner. Unset means no stall limit. Separately, as a diagnostic that stops nothing, a row that fails the same way across several rounds is worth checking for a criterion the critic cannot judge from the evidence it gets; log it in the friction log.
- Best rounds go to the game's one review place (`review_place`, for example a 3D model viewer the owner uses), not a new page per asset.

## Recording the loop

Map each round into a `review-revision` record: candidate manifests, one evidence row per criterion and subject, and defects linked to before and after evidence with the critic's and root's rechecks. `python <KIT>/scripts/studio.py review revision --project <loop> --evidence roundN/review.json` checks the linkage and prints the report as JSON; to keep it, save that output to a new file in the round folder (for example `roundN/review-report.json`), so each round has its own. A critic `partly` recheck stays `open` in the record. Keep the owner's verdict out of the record until the owner has looked.

The record's schema is narrower than the loop's vocabulary, so translate when recording and keep the loop-only fields (`pass_rule`, `reference_ids`, `metric`, `owner`, `views`) in the game's criteria file:

| Loop | `review-revision` record |
|---|---|
| criterion row | `kind` (`visual` for stills and for budget or calibrated-metric rows judged from `mesh_test`/`metric` evidence, `temporal` for motion rows, `interaction` as below), `subjects`, `required_scope` from the row's `views`, `environment` |
| `authoritative: engine` / `lab` / `either` | criterion `environment: native` / `lab` (or `blender` for Blender renders) / `any` |
| evidence `still`, orbit stills, `frame_strip` for a visual row | method `still` (a frame strip is several retained stills) |
| evidence `frame_strip` for a temporal row | method `scene_inspection` with `temporal_inspection: true`, `interval` and `duration_seconds` of the source clip, `context` naming the clip, and `actions` listing the frame times inspected |
| evidence `clip`, orbit and approach clips (in-game clips too) | method `clip`, with `media`, `interval` and `duration_seconds`; for a temporal row also `temporal_inspection: true`, without which the report never counts the row as covered |
| evidence `mesh_test`, `metric` for a budget or an owner-calibrated metric | method `model_inspection`; retain the tool's output file, and put the tool, command, value, threshold and who calibrated it in `location` |
| an uncalibrated number | not an evidence row of its own (it cannot decide the row, rule 4): retain the tool output and cite it in the `location` or `unknowns` of the still or clip row that does decide it |
| evidence `in_game` for a visual or temporal row | environment `native` (method `still` or `clip`, as above) |
| an interaction row (placement, use, reacting to the player) | criterion `kind: interaction`, `environment: native`; evidence method `clip` or `live_interaction` with `input_route` (`ordinary` or `human`), `context` and `actions`, plus `temporal_inspection: true` for a clip. A still cannot close an interaction row |
| a `critic.json` verdict | one evidence row per verdict; its `method`, `environment`, `inspection`, `capability`, `inspected_scope` (the views the critic actually looked at, not the row's required `views`) and `unknowns` carry over as written |
| a `critic.json` recheck | the defect's `critic_recheck`; its `evidence` lists the IDs of the defect's `after_evidence` rows (the critic names the row IDs it was given, not file paths), and its `inspected_scope`, `unknowns` and candidate identity carry over as written |
| verdict `not_judged`, `not_applicable` | `inspection: not_run` and `inspected_scope: []` whatever the verdict entry says, with the reason and owner in `unknowns`; the report counts these as gaps |

The record cannot tell a calibrated metric from an uncalibrated one, so that check happens here, at translation: only budgets and owner-calibrated metrics become `model_inspection` rows that can support closure. A dedicated metric method and a `not_applicable` state are not in the schema yet; until they are, `not_judged` and `not_applicable` rows show in the report as gaps, which is what they are.

## Friction log

Keep one log per lane: date, area, what the kit made harder or could not express, and the improvement idea. Send it back to the kit owner; that is how the kit improves.

## Frames and motion

Lesson from one game, 2026-12-11: for anything that moves, or a still frame of a character (a cinematic frame, a card), check physics and contact before style: feet, hands and props rest on the surfaces they use, nothing floats or sinks, and every limb traces from shoulder or hip to hand or foot without passing through the body or bending past its range. Compare against the character sheet. A recorded move runs the game's [move check](../../studio-animation/references/move-check.md) first; the critic judges what the check cannot measure (stiff, floaty, unreadable), and the check stays the gate.

## Pre-critic checks worth running every round

These are cheap and catch builder bugs before a critic run is spent: boundary edges (`blender inspect`) and loose-part counts (see the Blender pitfalls) before and after any reduction, near-black texels inside UV islands after a bake, a UV test pattern after writing any painted texture, a per-mesh diff against the previous round, and the runtime file size against its budget. See [Blender pitfalls](../../studio-blender/references/game-asset-pitfalls.md).
