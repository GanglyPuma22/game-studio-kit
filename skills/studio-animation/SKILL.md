---
name: studio-animation
description: Rig, author, retarget or validate character and prop motion for a game. Pick the human branch (text-to-motion with Kimodo, key-pose in-betweens, capture, retarget onto the game rig) or the non-human branch (giants, creatures, props, block rigs, one skin on a generated mesh), then author named clips and validate loops, stress poses, move checks and runtime transitions.
---

# Studio animation

Use this skill to rig, author, retarget or validate character and prop motion. Pick the branch by **body**, then the route by **job**. Each route is a procedure in `references/`; read only the one the task needs.

- **Human branch:** the skeleton and movement are a person's (human proportions and joints, realistic or stylised). Read [human motion](references/human/human-motion.md) first: it picks the source and holds what every human route shares (bone map, retarget, hands on props, gameplay timing). Its procedures live beside it in `references/human/`:
  - [Kimodo text-to-motion](references/human/kimodo.md): first takes of a move from a sentence.
  - Key-pose in-betweens, capture or filmed people, hand-keying: routes named in the human branch.
- **Non-human branch:** built differently from a person (most giants and creatures, robots with odd joints, props, machines). Rig, deformation and clips in Blender are below. Its procedures:
  - [runtime block rigs](references/runtime-block-rigs.md) and [block motion rules](references/block-motion-rules.md): blocks posed in the engine from gameplay state; [primitive planning](references/primitive-planning.md) when boxes-first is asked for.
  - [one skin on a generated mesh](references/generated-mesh-skin.md): a generated or sculpted skin animated as it is.
- **Both branches:** [move check](references/move-check.md) before anyone reviews a recorded move.

Human tools are trained on human skeletons and proportions. Decide the branch on the actual rig: a two-legged giant or creature that is not built like a person still takes the non-human branch (the human branch says how to check). Both branches end the same way: clip metadata to [Godot](../studio-godot/SKILL.md), the move check, then [review](../studio-review/SKILL.md).

## Non-human branch

Inputs: editable mesh and dimensions, intended motion language, rig eligibility, rest/stress poses, clip/event table and root-motion policy. Output an editable rig, named clips with metadata, explicit GLB and source/runtime motion evidence.

**Experimental, opt-in:** when the user explicitly requests boxes-first, bounding-box or primitive-planned animation, read [primitive planning](references/primitive-planning.md). It plans motion with editable proxy controls before transferring it to the detailed character. This is not the default animation workflow; an ordinary animation request continues through the guidance below. Opt-in applies to the named task, not future tasks or other games. For blocks posed in the engine from gameplay state, also read [runtime block rigs](references/runtime-block-rigs.md) (per-move gameplay coverage, iteration loop, review built for decisions, pitfalls checklist) and [block motion rules](references/block-motion-rules.md) (ten physical rules, conflict order, gaits, stepper defaults, checker). Reusable Godot helpers (whole-chain and two-bone IK, gaits, no-slide stepper, rule checker and their golden self-test) are in [scripts/block_anim/](scripts/block_anim/); the rig description template is [block-rig.json](../../templates/block-rig.json).

For a one-piece generated or sculpted character that should be animated as it is (no regenerate, no cutting into rigid pieces), read [one skin on a generated mesh](references/generated-mesh-skin.md): weld-then-weight in Blender, the four weight cleanups, loose shells, what to measure, and the motion rules that made an engine-posed skin read as fluid.

Choose the motion source before animating: read [motion source](references/motion-source.md) for when to start from a captured or filmed person and when to hand-key.

Use [Blender](../studio-blender/SKILL.md) for nonhumanoid bones, shape keys or procedural/keyframed motion. A simple two-bone or deforming setup is sufficient for a bounded response when it preserves silhouette and readable contact. For humanoid services, verify provider-specific body/topology/texture eligibility first; never assume an alien body is supported.

Establish a neutral rest pose and deliberate pivot/root, name deform bones and weight groups, and check weight sums and parent dependencies. Test the maximum intended bend/twist, compressed/extended shapes and attachment points before animating. Save rest and stress evidence even if the rig is small.

Author at least the clips needed by the work card, each with name, duration, sample rate, loop flag and in-place/root-motion rule. Use named NLA tracks for the packaged collection exporter. Keep unrelated actions and competing live action/NLA evaluation out of the export. Check first/last frame equality for loops and intentional anticipation/settling for responses.

The original `blender fixture` creates a nonhumanoid harbor bell with `Root`/`Frond`, a two-second `idle` loop, one-second `response`, and ten rest/stress/motion images. This is a deformation pipeline test, not a finished creature performance. Its scripts are [fixture authoring](../../studio_tools/blender_scripts/fixture.py) and [hierarchy export](../../studio_tools/blender_scripts/export.py).

Know what a GLB clip can carry before a review asks for it. glTF animation carries node transforms, skin and morph weights; an animated material value such as emission strength needs `KHR_animation_pointer`, which the target importer may not support, so drive it from a runtime hook (a game-side material parameter) and say so in the clip metadata. A critic should not fail a clip for an effect the format cannot hold. Shoot animation strips from a camera yaw chosen per part (from the moving part's plane), or from two yaws, so thin parts are not edge-on in every frame.

Before anyone reviews a recorded move, run the game's move check on it and iterate until it passes on both ticks. Read [move check](references/move-check.md) for the standard checks, which ones block, how to record, the known-problem ratchet and where the check is enforced (review send, CI gate, written rule).

Reimport the GLB into a fresh Blender process and inspect skin, bones, clips, duration and dimensions. In Godot, explicitly set the loop policy and idle→response→idle transition/blend. Observe at least two loops and a response via ordinary input. Pose-change assertions are useful technical evidence but cannot establish appealing motion or contact.

Identify face/lip-sync, retargeting or root-motion integration as separate scoped requirements when needed; do not add a full talking-character system by default. Hand clip/event metadata to [Godot](../studio-godot/SKILL.md) and timed cues to [audio](../studio-audio/SKILL.md), then use [review](../studio-review/SKILL.md).
