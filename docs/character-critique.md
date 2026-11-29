# Character critique rounds

Model QA measures a character: floating parts, clips, holes, budgets. It cannot say that the hair is shredded from behind, that the eyes sit on the face like stickers, or that the model is no longer the person on the concept sheet. Those are judged by eye, and the builder's eye is the wrong one: it has watched the model improve and reads every round as progress. `studio_tools.character_critique` runs the [critic loop](../skills/studio-review/references/critic-loop.md) for characters, so that an independent critic sees the same views of every character every round and its answer is checked before the round counts.

The game renders; the kit plans, lays out and checks. Nothing here calls a model or a provider. The critic is whoever the project names: another model with image input, a second agent with a fresh context, or a person. It is never the builder.

## A round

```text
python -m studio_tools.character_critique views    --out views.json      # once: the starter view plan
python -m studio_tools.character_critique criteria --out criteria.json   # once: the starter rows, to adopt and reword (--baseline: see below)
<the game's capture script renders raw/<character>__<view>.png for every view in views.json>
python -m studio_tools.character_critique prepare --loop <loop> --round 1 --subjects subjects.json --raw raw/ \
    --criteria criteria.json --views views.json --builder <who built it> --build <commit or build id>
<the critic reads <loop>/round1/brief.md, looks at the images, writes <loop>/round1/critic.json>
python -m studio_tools.character_critique check  --loop <loop> --round 1   # exit 0 pass, 1 open, 2 answer not valid
python -m studio_tools.character_critique status --loop <loop>
```

`prepare` needs Pillow for the sheets. It refuses to write over an existing round, and refuses round N+1 until round N has a checked verdict.

### Views

A view names where the camera is, what it frames and how it is lit: `{id, frame: head | body | play | far, azimuth_deg, elevation_deg, light: key | shadow | flat}`. Azimuth 0 faces the character, +90 is its left side, 180 its back. `play` is the game's own camera at 1:1 game pixels. `far` is the head from that same play distance through a long lens, so that whatever the game changes with distance (an outline of fixed width on screen, level of detail, mip levels) is judged at close-up size; in a play still the same faults are a few pixels of noise, and a close-up does not have them at all. `shadow` puts the light behind the far shoulder; `flat` is the paint alone, unlit.

The human plan has twenty-two views: the head from nine sides (front, both quarters, both sides, both back quarters, back, top), from below, once in shade and twice as flat paint; the body from four sides; the play camera from front and back; and the head from play distance through a long lens from the front, a quarter and the back. The back and side views are in the plan because a head built from a front-facing concept is finished at the front and guessed everywhere else. A game adds views (a hat off, a hood down, a signature pose) and removes none without a reason in its criteria log.

The capture script belongs to the game and is pinned in its repository: it builds each character the way the game does (run-time parts, shaders, the look the player sees) and renders it in the renderer the row names as authoritative. A capture from the editable source, or from a viewer that draws the model differently, is lab evidence.

### Criteria

`criteria --kind human` writes fourteen rows in the critic loop's shape (`id`, `title`, `pass_rule`, `reference_ids`, `evidence`, `authoritative`, `views`), plus `structural` for rows that fail in the round they appear and are never waved through as "better than last shown":

| Row | What it catches |
|---|---|
| H1 Hair holds its shape from every side (structural) | warped, shredded or collapsed hair at the back and sides |
| H2 Hair covers what it should (structural) | skin through holes, bald patches, a dotted or blocky hairline |
| H3 No stray marks on the skin | hair or shadow blobs on the neck or cheek, strands painted over an eye |
| H4 No seams (structural) | a line down the back of the neck, a tone step at the neck join |
| H5 The face is built, not pasted on | uneven eyes, features that read as stickers or smear along the jaw |
| H6 Proportions | head to body, eye line and spacing, ears, neck and jaw |
| H7 Reads in light and in shade | a flat dark mask on the shaded side, lighting baked into the paint |
| H8 Clean paint | scratch lines, smears, blotches, speckle |
| H9 Eyes | misaligned iris and lids, a crossed or blank gaze |
| H10 Head, neck and headwear sit together (structural) | a gap or tone jump at the neck, a floating or cutting hat |
| H11 It is the character that was asked for | drift from the concept and the written intent |
| H12 Reads at play distance | an unreadable or look-alike head at the game's camera; a face the far outline swallows or scribbles over |
| H14 Joined parts are drawn as one (structural) | broad flat patches above fine locks, highlights that stop at a join, an outline on one part and none on its neighbour |
| H15 Hair reads as hair of its kind (structural) | spots or camouflage patches on a dark mass, a painted helmet, curls drawn as blobs, one tone with no structure |

Reword the rules for the game's style and add its own rows. A round holds stills, so every row here lists `still` in its `evidence`; a row that needs a clip or a measurement (animation, LOD pop, budgets) is refused, and belongs in a critic-loop round that makes that evidence. Keep each rule something a critic can point at in an image. Only declared rows can fail; anything else the critic sees is a note for the owner.

### Showing the owner work between rounds

A critic round costs time and often money, so a builder shows the owner options before one. Say then what the owner is looking at: "not yet judged by the critic", the round the last verdict came from, and the rows it left open for that character. An option sheet without that line reads as a candidate that passed.

### A baseline, when the character already exists

A loop can clear its rows by making a character worse. A critic that sees only the concept and the rows will pass a face whose smears were cured by repainting it flat, and hair whose holes were cured by swapping it for simpler shapes: every row is cleaner, and the shading, the expression and the likeness went with the fix. No row above asks whether the candidate is still as good as the model the loop started from.

When the character existed before the loop and its owner likes it, say so in the round. Give each subject a `baseline` reference, one image of the model as it stood before the loop (a sheet of the head from the front, a quarter, the side and the back is enough), and write the criteria with `criteria --baseline`. That adds a structural row:

| Row | What it catches |
|---|---|
| H13 Nothing lost against the baseline (structural) | a face gone flatter, blander or less like itself, hair swapped for simpler shapes, even where the change cures another row |

`prepare` lays each reference beside the candidate in `<character>_intent.jpg`, so the critic sees the two together. The row cannot pass for a subject without the reference. A flaw the baseline already has is judged in its own row; the fix for it is the narrowest change that cures it, on the paint and mesh that are there. The baseline is fixed for the whole loop: do not replace it with a later round.

### Subjects

`subjects.json` maps each character to what it is meant to be and what is being judged. Paths are relative to the file. A reference id is one plain name (it becomes part of a file name in the round).

```json
{
  "scout": {
    "intent": "A wiry scout in her thirties, cropped grey hair, a red scarf, a tired half-smile.",
    "references": {"concept": "concepts/scout.png"},
    "candidate": ["models/scout.glb", "models/scout_head.glb"]
  }
}
```

The intent text carries what the concept image cannot: decisions made after it was drawn, and which of its features are the point. Where the two disagree, say which wins. A row that names the `concept` or `intent` reference is judged against these.

### What `prepare` writes

`<loop>/round<N>/` holds `candidate/` (copies of the judged files), `raw/` (every still), `references/`, `sheets/` (per character: the head from every side, the flat paint, the body and play camera, the references beside the candidate, and from round 2 the last round beside this one for the rows that were open; plus a roster sheet when there are several characters), `manifest.json` (every file's hash, the build, the capture flags, the criteria and views as judged, one digest over all of it), `changes.json` (which candidate files changed since the last round), `brief.md` and `critic.template.json`.

`brief.md` is the whole of what the critic gets: what the review protects, where each image is, each character's intent, every row with its views, the judging rules, the defects still open from the last round, and the answer format. Give the critic the round folder and that file, nothing from the builder's conversation.

### What `check` enforces

- The round is the one that was prepared: every file still matches the manifest, and the critic's answer quotes the manifest digest. A stale capture is the most expensive mistake a loop can make.
- The critic is named and is not the builder.
- Every row has one verdict per character, and only declared rows are judged.
- A `pass` or `fail` names images in the round, where to look in each, and the views inspected, each of which was captured. An image in the round is one the manifest lists as shown to the critic (a still, a sheet, a reference): a file that only exists there, such as the manifest or a candidate model, is not evidence, and neither is a path outside the round.
- A `pass` or `fail` is on an inspection the critic performed, with a capability that supports it (`inspection: performed`, `capability: supported`, as the template gives them). A critic that did not look, or could not, answers `not_judged`.
- `not_applicable` is only for a row that names another `owner`, and the verdict names that owner. A row the round could not show is `not_judged`, which leaves the round open.
- A `pass` is on evidence from the renderer the row names as authoritative (`environment`: `native` for an `engine` row). Evidence from another renderer can open a defect, never close a row.
- A `pass` on a row that names references needs the character to have them: its concept image, and for `intent` a written intent. Without them the row is `not_judged`.
- A `pass` inspects every view its row names. One view can show a defect; only all of them can show there is none. A row with a view that was not captured can fail on what was captured, and otherwise is `not_judged`, which leaves the round open.
- Every `fail` has a defect that says what was seen and what is wanted. Every defect open from the last round has a recheck; `partly` and `not_met` keep it open, its row can then be neither `pass` nor `not_applicable`, and its character stays open. A recheck closes a defect only when it names this round's candidate (`candidate_id` and `content_digest`, as the template gives them) and inspected every view the defect's row names, each of them captured in this round, with the references that row is judged against present, on evidence from a renderer that closes the row. `prepare` refuses a round that leaves out a row or a character that still has an open defect. Defect ids are never reused.
- An answer that is not shaped like the template (a list that is not a list, an entry that is not an object) is an invalid answer, exit 2, not a crash.

It writes `verdict.json`: per character `pass` or `open` with the failing, not-judged and structural rows, the open and closed defects, and `stop` when the round cap or the stall limit says the best round goes to the owner. A character passes when every row is `pass` or `not_applicable` and none of its defects is open. A check that finds the round invalid removes any `verdict.json` an earlier check of that round wrote, so `status` and the next `prepare` never build on a round that no longer checks. The owner's verdict still outranks the critic's (critic loop, rule 10): a pass here means the round is worth the owner's time, not that the character is accepted.

## Running the critic

Use a critic that sees differently from the builder: a different model family is the cheapest way to get a second pair of eyes. Start it in a fresh context in the round folder with one instruction, to follow `brief.md` and write `critic.json`. With a command-line agent that reads images from disk, that is a single non-interactive run in that folder. Keep its raw final message beside `critic.json` when the tool gives one.

Fix what the defects name, render again, and prepare the next round. Do not edit a judged round, argue with a verdict inside it, drop a row to get a pass, or replace what was good to cure what was not; if a row cannot be judged from the evidence it gets, add the view it needs.
