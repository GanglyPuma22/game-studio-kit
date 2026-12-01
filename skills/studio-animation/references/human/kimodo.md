# Kimodo text-to-motion (human branch)

NVIDIA Kimodo (github.com/nv-tlabs/kimodo) turns a sentence into a full-body human motion clip,
several takes per sentence, up to about 10 s each. Use it for **starter takes** of moves a person
could act out: idles, hit reactions, cowers, taunts, celebrations, deaths, simple locomotion. Read
the [human branch](human-motion.md) first; this file is one of its sources.

**Why it sits in the human branch:** every Kimodo model is trained on human motion capture. NVIDIA
also ships a model for one humanoid robot (Unitree G1), which is human motion fitted to a robot, and
none for creatures, quadrupeds or other bodies. A two-legged character built close enough to a person
can borrow a take through the human branch's retarget check; anything else needs a non-human route.

The SOMA model predicts motion on a reduced 30-joint SOMA skeleton (`somaskel30`: body, head, jaw,
eyes, one thumb and one middle-finger end per hand) and converts it to the full 77-joint skeleton
(`somaskel77`) on output. The extra finger joints are filled in by that conversion, not generated:
**finger motion and grips always come from the game's own clips.** All training data is on one
uniform SOMA body, so expect the retarget onto the game's proportions to need checking.

Found in one game's trial (Dec 2026): eight moves for one spear-carrying human character, four takes
each, made in a 4-core cloud box with no GPU, with the real gated text encoder, retargeted and shown
in the game's renderer. The kit scripts below are that trial's scripts made project-neutral; the kit
copy was rerun with the real motion model and a stubbed text embedding. Dated, so re-check against
the current Kimodo release.

## Licences and access (check before the first run)

- **Code:** Apache-2.0.
- **Model:** use **Kimodo-SOMA-RP-v1.2** (NVIDIA Open Model License: commercial use allowed, NVIDIA
  claims no ownership of outputs). **Never the SMPL-X model**: it is under NVIDIA's R&D licence, not
  for commercial work. Record the model name with every take.
- **Text model:** Meta Llama 3 8B Instruct with LLM2Vec adapters, gated on Hugging Face. The owner
  accepts Meta's licence once on their own account (Meta reviews the request; allow time), then makes
  a **read-only** token. The token is needed only to download; it never goes into a file, a log, a
  commit, a memory note or a later message. After the download, runs use `HF_HUB_OFFLINE=1` and need
  no token. Remind the owner to delete the token once the download ends. The text model runs locally
  and is not part of anything the game ships.

## Where it runs

| Machine | Setup | Speed seen |
|---|---|---|
| CPU only, 16 GB RAM, 4 cores | Optional swap (below) so the 16 GB text model fits; the script encodes every sentence first, caches, frees the text model, then generates | 4 takes of 3-4 s: about 5-8 min per sentence at 100 steps. Encoding: 2-6 s per sentence once loaded |
| GPU with about 8 GB | Default: text model on the CPU in system RAM (about 16 GB); the motion model uses the GPU (under 3 GB) | Not timed |
| GPU with about 17 GB or more | Set `TEXT_ENCODER_DEVICE=cuda` so the text model also runs on the GPU | Not timed |

[kimodo_run.py](../../scripts/kimodo/kimodo_run.py) puts the motion model on the GPU when there is
one, and the text model on `TEXT_ENCODER_DEVICE` (default `cpu`).

## Setup (once per machine)

Tested with Kimodo commit `e1c219c99b4b94ba48be1fb6a1cbc64ecee4c954` (2026-10-15), Python 3.13, Torch
2.15.0 (CPU wheel), transformers 5.1.0, peft 0.18.1, accelerate 1.13.0. Pin these; move one at a time.

```sh
KIT="/path/to/game-studio-kit"   # this repository
K="$HOME/kimodo"                 # tools and venv, outside the game and the kit
W="$HOME/kimodo-work"            # takes and conversions for this job
git clone https://github.com/nv-tlabs/kimodo.git "$K/src"
git -C "$K/src" checkout e1c219c99b4b94ba48be1fb6a1cbc64ecee4c954
python3 -m venv "$K/venv"
"$K/venv/bin/pip" install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu   # or the matching CUDA wheel
"$K/venv/bin/pip" install -e "$K/src[soma]" peft==0.18.1 accelerate==1.13.0
```

Optional, CPU boxes with 16 GB RAM only (needs root; skip it with 32 GB or more):

```sh
sudo fallocate -l 20G /swapfile-kimodo && sudo chmod 600 /swapfile-kimodo \
  && sudo mkswap /swapfile-kimodo && sudo swapon /swapfile-kimodo
```

Download the weights. The gated text model needs the owner's read-only token, typed at a hidden
prompt (an agent takes it from the host's secret store instead) and dropped right after:

```sh
read -rsp "Hugging Face read token: " HF_TOKEN && export HF_TOKEN && echo
"$K/venv/bin/python" -c "from huggingface_hub import snapshot_download as s; \
  s('meta-llama/Meta-Llama-3-8B-Instruct', allow_patterns=['*.json','*.safetensors','LICENSE','USE_POLICY.md'])"
unset HF_TOKEN
"$K/venv/bin/python" -c "from huggingface_hub import snapshot_download as s; \
  [s(r) for r in ('nvidia/Kimodo-SOMA-RP-v1.2', 'McGill-NLP/LLM2Vec-Meta-Llama-3-8B-Instruct-mntp', \
                  'McGill-NLP/LLM2Vec-Meta-Llama-3-8B-Instruct-mntp-supervised')]"
```

- **Pin `peft==0.18.1`** (Kimodo's tested version; 0.22 was untested).
- `MISSING lora` lines in the load report are harmless: the adapter is loaded again and merged.
- The weights cache lives on that machine only. A fresh cloud box downloads again (and needs a token
  again), so batch the sentences you want into one session.
- Kimodo's interactive web demo needs its own extra dependencies (`[demo]` or `[all]`); the scripts
  here do not.

## Make takes

Write a takes file ([example](../../scripts/kimodo/takes.example.json)): one entry per move with a
unique name (letters, digits, `_` and `-`), a sentence, a length in seconds, the number of takes and a
seed. A `prompt` may be a list of sentences with a list of lengths of the same size, for a move in
segments. Then:

```sh
HF_HUB_OFFLINE=1 "$K/venv/bin/python" -I "$KIT/skills/studio-animation/scripts/kimodo/kimodo_run.py" takes.json "$W/r1"
```

[kimodo_run.py](../../scripts/kimodo/kimodo_run.py) checks the takes file before loading anything,
encodes every sentence first (cached in `$W/r1/text_cache.pt` under the text model's name, so a second
run with the same sentences and text model skips it), frees the text model, then writes
`<name>_<take>.npz` per take: Kimodo's own arrays (`local_rot_mats`, `root_positions`,
`posed_joints`, `foot_contacts` ...) plus `fps`, `prompt`, `model`, `seed` and `steps`. `--only a,b`
runs part of the file; `--steps` changes the diffusion steps (100 by default).

The script passes **no constraints**. For a take pinned to a pose, a path or a hand position, use
Kimodo's own `kimodo_gen --constraints <file>` CLI or its web demo (the easy way to author
constraints), then convert its NPZ the same way below.

## Writing sentences

- Describe the body, not the story: "a person staggers two steps backward, then recovers" beats
  "the guard is hurt".
- **Props pull the whole body.** "Stands ready holding a long spear" came out as a wide, crouched
  fighting stance (feet 0.8-1.2 m apart). For idles say "relaxed, upright, feet shoulder width apart,
  shifting weight slightly".
- Reactions and emotes read clearly at once: flinch, cower, taunt, victory, death.
- Ask for 4 takes per sentence and pick by eye; seeds change a lot.
- Keep the length close to the gameplay window; retiming a long take loses its weight.

## Onto the game's rig

1. Convert the takes:
   ```sh
   "$K/venv/bin/python" -I "$KIT/skills/studio-animation/scripts/kimodo/kimodo_to_frames.py" "$W/soma" "$W"/r1/*.npz
   ```
   [kimodo_to_frames.py](../../scripts/kimodo/kimodo_to_frames.py) writes the SOMA-77 rest
   (`names.json`, `parents.npy`, `soma_ref.npy`) and, per take, `<take>.frames.npy` (`[T, J, 7]`:
   local offset + quaternion xyzw, root translation in metres) and `<take>.json` (fps, frame count,
   prompt, model, seed and `foot_contacts`). Axes: Y up, facing +Z, left = +X. It runs its own
   forward kinematics on **every** frame against Kimodo's joints and writes a take only when the
   largest error is under 2 mm; otherwise it names the take and exits non-zero. An error there means
   the conversion is wrong, not the take.
2. Retarget with the human branch's [bone map and rules](human-motion.md#retarget-onto-the-games-rig).
   A game that already retargets SOMA (for example for key-pose in-betweens) reuses that map unchanged.
3. Or, for a Blender route: `kimodo_convert take.npz take.bvh` (Kimodo's own converter) writes a SOMA
   BVH, which Blender imports natively for retargeting there.
4. Render each take on the game's character in the game's renderer, side by side with the clip it
   would replace, front and three-quarter views, labelled "Kimodo text-to-motion, dev only".

The retarget onto the game's own proportions is the main quality unknown: check every take there, not
on the SOMA stick figure.

## Hands and held props

The takes have no prop, and no generated fingers. Keep the hand and finger turn from the game's
prop-holding clip, then **check the grip on the target rig**: the prop's grip point stays within the
game's tolerance of the hand on every frame, and the prop does not pass through the body. Keeping the
wrist turn alone does not keep a hand on a two-handed prop when the arms move. For aiming a held
weapon, Kimodo accepts end-effector constraints (`left-hand`, `right-hand`, `end-effector` with
positions and rotations at chosen frames) and full-body keyframes through `kimodo_gen --constraints`;
this was **not tried** in the trial and is the first thing to test when weapon aim matters.

## What to keep with each take

Model name and version, Kimodo commit, sentence, seed, steps, take index, length, the kit script
versions, the conversion check result, and the owner's verdict. Nothing generated here ships raw: the
game reads only the baked, checked clip.
