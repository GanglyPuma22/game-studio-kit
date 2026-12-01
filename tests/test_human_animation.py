"""The animation entry routes by body, and the human branch's Kimodo procedure keeps its promises."""

from pathlib import Path
import importlib.util
import json
import py_compile
import re
import unittest

from studio_tools.common import read_json

ROOT = Path(__file__).resolve().parents[1]
ANIM = ROOT / "skills/studio-animation"
SKILL = ANIM / "SKILL.md"
HUMAN = ANIM / "references/human/human-motion.md"
KIMODO = ANIM / "references/human/kimodo.md"
SCRIPTS = ANIM / "scripts/kimodo"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AnimationEntryTests(unittest.TestCase):
    def test_entry_routes_by_body_to_both_branches(self):
        skill = SKILL.read_text(encoding="utf-8")
        description = re.search(r"^description: (.+)$", skill, re.M).group(1)
        for word in ("human branch", "non-human branch", "Kimodo"):
            self.assertIn(word, description)
        for link in ("references/human/human-motion.md", "references/human/kimodo.md",
                     "references/runtime-block-rigs.md", "references/generated-mesh-skin.md",
                     "references/move-check.md"):
            self.assertIn(f"]({link})", skill)
        self.assertIn("## Non-human branch", skill)
        # A two-legged giant is not a person: human tools stay on the human branch.
        self.assertIn("still takes the non-human branch", skill)
        self.assertIn("Decide the branch on the actual rig", skill)

    def test_human_branch_files_are_declared(self):
        resources = read_json(ROOT / "studio-kit.json")["resources"]
        for path in (HUMAN, KIMODO, *sorted(SCRIPTS.iterdir())):
            if path.name == "__pycache__":
                continue
            self.assertIn(path.relative_to(ROOT).as_posix(), resources)


class KimodoProcedureTests(unittest.TestCase):
    def test_licence_and_token_rules_are_stated(self):
        text = KIMODO.read_text(encoding="utf-8")
        self.assertIn("Kimodo-SOMA-RP-v1.2", text)
        self.assertIn("Never the SMPL-X model", text)
        self.assertIn("read-only", text)
        self.assertIn("HF_HUB_OFFLINE=1", text)
        self.assertIn("never goes into a file", text)
        self.assertIn("peft==0.18.1", text)
        self.assertIn("read -rsp", text)
        self.assertNotIn("HF_TOKEN=<", text)
        self.assertIn("somaskel30", text)
        run = (SCRIPTS / "kimodo_run.py").read_text(encoding="utf-8")
        self.assertIn('MODEL = "Kimodo-SOMA-RP-v1.2"', run)

    def test_no_token_or_private_path_is_shipped(self):
        for path in (SKILL, HUMAN, KIMODO, *SCRIPTS.glob("*.*")):
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"hf_[A-Za-z0-9]{20,}", text), path)
            self.assertNotIn("/home/user", text, path)
            self.assertNotIn("/mnt/", text, path)

    def test_scripts_compile_and_takes_example_is_valid(self):
        for name in ("kimodo_run.py", "kimodo_to_frames.py"):
            py_compile.compile(str(SCRIPTS / name), doraise=True)
        takes = json.loads((SCRIPTS / "takes.example.json").read_text(encoding="utf-8"))
        self.assertTrue(takes)
        for entry in takes:
            self.assertTrue({"name", "prompt", "duration", "samples", "seed"} <= set(entry))
            if isinstance(entry["prompt"], list):
                self.assertEqual(len(entry["prompt"]), len(entry["duration"]))

    def test_takes_file_is_checked_before_any_model_loads(self):
        run = load_script("kimodo_run")  # stdlib-only at import time
        example = json.loads((SCRIPTS / "takes.example.json").read_text(encoding="utf-8"))
        self.assertEqual(run.check_spec(example), [])
        problems = run.check_spec([
            {"name": "a b", "prompt": ["x", "y"], "duration": [1], "samples": 0},
            {"name": "z", "prompt": "p"},
            {"name": "z", "prompt": ""},
            {"name": "long", "prompt": "p", "duration": 12, "seed": "1"},
        ])
        for words in ("name must be", "2 sentences but 1 durations", "samples must be",
                      "duplicate name z", "prompt must be", "duration must be", "seed must be"):
            self.assertTrue(any(words in p for p in problems), words)
        self.assertEqual(run.check_spec([]), ["the takes file must be a non-empty JSON list"])

    def test_converter_forward_kinematics_matches_a_hand_computed_chain(self):
        try:
            import numpy as np
            from scipy.spatial.transform import Rotation as R
        except ImportError:
            self.skipTest("numpy/scipy not installed")
        conv = load_script("kimodo_to_frames")
        parents = [-1, 0, 1]
        offsets = np.array([[0.0, 0.0, 0.0], [0.0, 0.5, 0.0], [0.0, 0.5, 0.0]])
        turn = R.from_euler("z", 90, degrees=True).as_matrix()
        take = {
            "local_rot_mats": np.stack([np.eye(3), turn, np.eye(3)])[None],
            "root_positions": np.array([[1.0, 0.9, 0.0]]),
        }
        frames = conv.frames(take, offsets)
        self.assertEqual(frames.shape, (1, 3, 7))
        pos = conv.fk(parents, frames[0])
        # Root at its translation; the second joint 0.5 m up; the third turned 90 deg about z.
        np.testing.assert_allclose(pos, [[1.0, 0.9, 0.0], [1.0, 1.4, 0.0], [0.5, 1.4, 0.0]], atol=1e-9)
        # The check covers every frame and refuses anything not finite or off by more than 2 mm.
        take["posed_joints"] = pos[None]
        self.assertLess(conv.check(parents, take, frames), 1e-9)
        take["posed_joints"] = pos[None] + 0.003
        self.assertGreater(conv.check(parents, take, frames), conv.TOLERANCE_M)
        take["posed_joints"] = np.full((1, 3, 3), np.nan)
        self.assertEqual(conv.check(parents, take, frames), float("inf"))


if __name__ == "__main__":
    unittest.main()
