# Human motion branch

Use this branch when the character's skeleton and intended movement are a person's: two arms, two
legs, human proportions and joint limits, whether realistic or stylised. Decide it on the actual
rig, not on the character's name: put the target skeleton beside a human one and compare limb ratios,
joint count and the moves it needs. A body that is two-legged but not proportioned or jointed like a
person (very long arms on short legs, extra joints, a different balance) usually goes to the
non-human branch in [SKILL.md](../../SKILL.md); when unsure, retarget one human take onto it and look.

## Why human motion is its own branch

Found in one game (Nov to Dec 2026), after its human characters and its giants were animated with
the same tools. Dated, so re-check against the tools in use.

- **Viewers read human motion very precisely.** A walk, a flinch or a fall that is slightly wrong
  reads as wrong at once, so human moves need a better source than hand-posed in-betweens.
- **The strong human tools are trained on human motion.** Text-to-motion and in-between models,
  motion capture libraries and video-to-motion trackers work on a human skeleton (SOMA, SMPL, Mixamo,
  UE-style names). Their proportions, reach and balance are a person's, so on a body built
  differently they need a retarget check and often fail it.
- **Human work keeps the same three hard parts:** moving a human-skeleton clip onto the game's own
  rig, keeping hands on a held prop, and fitting the clip to gameplay timing. Solve them once per
  game and every human source below reuses the answer.

## Pick the source

| You have | Route |
|---|---|
| A sentence describing the move, and want several first takes to choose from | [Kimodo text-to-motion](kimodo.md) |
| Key poses that are right, and the motion between them looks wrong | Key-pose in-betweens on the same SOMA skeleton (MotionBricks; its procedure joins this branch when it lands) |
| A move a person can act out, and capture or a filmed person is available | Motion capture or video of a person, retargeted onto the game's rig |
| A move no person can act (superhuman reach, impossible timing) | Hand-keyed poses, then the human checks below |

Text-to-motion and capture give a **starting take**, never a finished one. Expect to adjust the
hands, the contact frames and the timing on the game's rig.

## Retarget onto the game's rig

Bone map for the common naming schemes (SOMA is Kimodo's; extend the table for the game's rig and
keep it in the game's repository):

| SOMA | UE / Quaternius style | Mixamo (each with the `mixamorig:` prefix) |
|---|---|---|
| Hips | pelvis | Hips |
| Spine1, Spine2, Chest | spine_01, spine_02, spine_03 | Spine, Spine1, Spine2 |
| Neck1 (+ Neck2), Head | neck_01, head | Neck, Head |
| LeftShoulder, LeftArm, LeftForeArm, LeftHand | clavicle_l, upperarm_l, lowerarm_l, hand_l | LeftShoulder, LeftArm, LeftForeArm, LeftHand |
| LeftLeg, LeftShin, LeftFoot, LeftToeBase | thigh_l, calf_l, foot_l, ball_l | LeftUpLeg, LeftLeg, LeftFoot, LeftToeBase |
| Right… | …_r | Right… |

SOMA's `LeftLeg` is the thigh and `LeftShin` the lower leg; Mixamo's `LeftUpLeg` is the thigh and
`LeftLeg` the lower leg. Getting that row wrong is the usual cause of a knee bending at the hip.

Rules:
- **Axes:** convert both rigs to one frame (Kimodo: Y up, facing +Z, left = +X) before comparing.
- **Rotation:** each mapped body bone copies the source bone's world turn away from its rest pose,
  after a swing that lines the two rests' bone directions up, so a T-pose and an A-pose rest both work.
- **Root motion:** decide per move and write it down. Either the clip stays in place and the game
  moves the character (strip horizontal hip travel, keep the vertical), or the clip carries root
  motion, scaled by the ratio of the two rigs' leg lengths so the feet do not slide.
- **Check it in two places:** forward kinematics of the converted source lands on the source's own
  joints (within 2 mm), and on the target rig the planted feet do not slide more than the game's
  move check allows.

## Steps every human route shares

1. **Write the move's gameplay phases first:** wind-up, contact, recovery and their lengths, with the
   named gameplay events (hit frame, footfall, release) in the game's ticks. The clip is cut and
   retimed to these; gameplay values do not move to fit a clip.
2. **Retarget** with the map and rules above.
3. **Keep the hands on the prop.** A human-motion model or a capture without the prop knows nothing
   about it. Keep the character's own hand and finger turn from the clip that holds the prop
   correctly (usually the idle), take the body from the new clip, and check the grip point stays on
   the hand on every frame. Aiming a held weapon or tool is a separate job: key it, or constrain the
   hands where the source allows it.
4. **Bake into the form the game reads.** If the game keeps a cosmetic switch for new clips, ship the
   new clip behind it until the owner has seen it in the game; otherwise keep the old clip on a
   branch for the side-by-side.
5. **Run the move check** ([move check](../move-check.md)) on the game's rig at each named gameplay
   event, then show the take in the game's own renderer beside the clip it would replace. Label every
   take shown between rounds as dev / not in build.

Numbers (crouch depth, foot spread, touchdown frame) rank takes. They do not approve one; the owner's
look does.
