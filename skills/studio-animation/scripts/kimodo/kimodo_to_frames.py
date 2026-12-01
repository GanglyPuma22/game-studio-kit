"""Put Kimodo takes into a plain rest + frames form that a SOMA retargeter reads.

python -I kimodo_to_frames.py <work dir> <take.npz> [<take.npz> ...]

Writes into <work dir>:
  names.json    SOMA-77 joint names, in Kimodo's order
  parents.npy   parent index per joint (-1 for the root)
  soma_ref.npy  rest pose, local [J, 7] = offset (m) + quaternion xyzw; the hips are raised so the
                toes stand on y = 0, as in Kimodo's output
  <take>.frames.npy  per take, local [T, J, 7]; joint 0 carries the root translation in metres
  <take>.json        per take: fps, frames, prompt, model, seed, steps, foot_contacts, fk_error_mm
Axes: Y up, facing +Z, left = +X (Kimodo's own).

Each take is checked before anything is written for it: forward kinematics of its frames must land
on Kimodo's own posed_joints on every frame, within TOLERANCE_M. A take that fails (or has non-finite
values) is named and skipped, and the script exits 1. A failure means this conversion is wrong, not
the take. Needs numpy, scipy and the kimodo package (for the SOMA skeleton definition).
See ../../references/human/kimodo.md.
"""
import json
import os
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R

TOLERANCE_M = 0.002


def fk(parents, local):
    """World positions of one frame of local [J, 7] rows (offset + quaternion xyzw)."""
    n = len(local)
    pos = np.zeros((n, 3))
    rot = [None] * n
    for i in range(n):
        q = R.from_quat(local[i, 3:])
        p = parents[i]
        if p < 0:
            pos[i], rot[i] = local[i, :3], q
        else:
            pos[i] = pos[p] + rot[p].apply(local[i, :3])
            rot[i] = rot[p] * q
    return pos


def rest(skeleton):
    names = list(skeleton.bone_order_names)
    parents = skeleton.joint_parents.numpy().astype(int)
    joints = skeleton.neutral_joints.numpy().astype(float)
    offsets = joints.copy()
    for i, p in enumerate(parents):
        if p >= 0:
            offsets[i] = joints[i] - joints[p]
    ref = np.zeros((len(names), 7))
    ref[:, :3] = offsets
    ref[:, 6] = 1.0
    ref[0, :3] = [0.0, -joints[names.index("LeftToeEnd"), 1], 0.0]
    return names, parents, offsets, ref


def frames(take, offsets):
    local_rot = take["local_rot_mats"]
    count, joints = local_rot.shape[:2]
    out = np.zeros((count, joints, 7))
    out[:, :, :3] = offsets
    out[:, :, 3:] = R.from_matrix(local_rot.reshape(-1, 3, 3)).as_quat().reshape(count, joints, 4)
    out[:, 0, :3] = take["root_positions"]
    return out


def scalar(take, key):
    if key not in take:
        return None
    value = take[key]
    value = value.item() if getattr(value, "shape", None) == () else value.tolist()
    if key == "prompt" and isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def check(parents, take, fr):
    """Largest FK error over every frame, in metres (inf when anything is not finite)."""
    posed = take["posed_joints"]
    if len(posed) != len(fr) or not (np.isfinite(fr).all() and np.isfinite(posed).all()):
        return float("inf")
    return max(float(np.abs(fk(parents, fr[t]) - posed[t]).max()) for t in range(len(fr)))


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    from kimodo.skeleton.definitions import SOMASkeleton77

    work = argv[1]
    os.makedirs(work, exist_ok=True)
    names, parents, offsets, ref = rest(SOMASkeleton77())
    with open(os.path.join(work, "names.json"), "w", encoding="utf-8") as f:
        json.dump(names, f)
    np.save(os.path.join(work, "parents.npy"), parents)
    np.save(os.path.join(work, "soma_ref.npy"), ref)
    failed = []
    for path in argv[2:]:
        stem = os.path.basename(path)[:-4]
        take = np.load(path)
        fr = frames(take, offsets)
        err = check(parents, take, fr)
        if not err <= TOLERANCE_M:
            failed.append(stem)
            print(f"FAIL {stem}: fk error {err * 1000:.2f} mm (limit {TOLERANCE_M * 1000:.0f} mm), not written")
            continue
        np.save(os.path.join(work, stem + ".frames.npy"), fr)
        meta = {k: scalar(take, k) for k in ("fps", "prompt", "model", "seed", "steps", "foot_contacts")}
        meta.update(frames=len(fr), fk_error_mm=round(err * 1000, 3))
        with open(os.path.join(work, stem + ".json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)
        print(f"ok {stem}: {len(fr)} frames, fk error {err * 1000:.2f} mm")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
