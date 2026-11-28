"""Character critique rounds: synthetic stills only, no project-specific inputs."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

try:
    from PIL import Image
    PILLOW = True
except ImportError:
    PILLOW = False

from studio_tools.character_critique import plan, rounds
from studio_tools.character_critique.__main__ import main
from studio_tools.common import StudioError


def answer(root, critic="second-model", fail=(), rechecks=None, digest=None):
    """A critic.json from the round's template: every row passes except `fail` = {(row, subject): defect id}."""
    data = json.loads((root / "critic.template.json").read_text())
    manifest = json.loads((root / "manifest.json").read_text())
    sheet = manifest["sheets"][0]["path"]
    data["critic"] = critic
    data["manifest_checked"] = True
    if digest:
        data["candidate"]["content_digest"] = digest
    data["defects"] = []
    for v in data["verdicts"]:
        key = (v["criterion_id"], v["subject"])
        v["verdict"] = "fail" if key in fail else "pass"
        v["evidence"] = [{"path": sheet, "location": "top left panel"}]
        if key in fail and fail[key]:
            data["defects"].append({"defect_id": fail[key], "criterion_id": key[0], "subject": key[1], "observed_defect": "hair is shredded at the back",
                                    "requested_outcome": "whole locks", "evidence": [sheet]})
    for r in data["rechecks"]:
        r["verdict"] = (rechecks or {}).get(r["defect_id"], "not_met")
        r["evidence"] = [sheet]
    (root / "critic.json").write_text(json.dumps(data))
    return data


class PlanTests(unittest.TestCase):
    def test_starter_rows_name_only_planned_views(self):
        ids = {v["id"] for v in plan.views("human")["views"]}
        rows = plan.criteria("human")["criteria"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for row in rows:
            self.assertTrue(set(row["views"]) <= ids, row["id"])
            self.assertTrue(row["pass_rule"].strip())

    def test_hair_is_judged_from_the_back_and_sides(self):
        hair = next(r for r in plan.criteria("human")["criteria"] if r["id"] == "H1")
        self.assertTrue({"head_back", "head_side_left", "head_side_right", "head_top"} <= set(hair["views"]))
        self.assertTrue(hair["structural"])


@unittest.skipUnless(PILLOW, "Install Pillow")
class RoundTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.loop = self.root / "loop"
        for name in ("views", "criteria"):
            self.assertEqual(main([name, "--out", str(self.root / f"{name}.json")]), 0)
        self.views = [v["id"] for v in plan.views("human")["views"]]
        (self.root / "ada.glb").write_bytes(b"glb one")
        Image.new("RGB", (60, 80), (200, 120, 90)).save(self.root / "card.png")
        (self.root / "subjects.json").write_text(json.dumps({"ada": {"intent": "A wiry scout with a red scarf.", "references": {"concept": "card.png"},
                                                                     "candidate": ["ada.glb"]}}))

    def stills(self, name, colour=(90, 90, 90), views=None):
        raw = self.root / name
        raw.mkdir()
        for v in views or self.views:
            Image.new("RGB", (60, 80), colour).save(raw / f"ada__{v}.png")
        return raw

    def prepare(self, number, raw, builder="builder"):
        return rounds.prepare(self.loop, number, rounds.load_subjects(self.root / "subjects.json"), raw,
                              rounds.load_criteria(self.root / "criteria.json"), rounds.load_views(self.root / "views.json"), builder, "commit abc")

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(list(args))

    def check(self, number, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            return rounds.check(self.loop, number, **kw)

    def test_prepare_writes_a_round_a_critic_can_judge(self):
        root = self.prepare(1, self.stills("raw1"))
        for name in ("manifest.json", "brief.md", "critic.template.json", "sheets/ada_head.jpg", "sheets/ada_paint.jpg",
                     "sheets/ada_body.jpg", "sheets/ada_intent.jpg", "candidate/ada/ada.glb", "raw/ada__head_back.png"):
            self.assertTrue((root / name).is_file(), name)
        brief = (root / "brief.md").read_text()
        self.assertIn("A wiry scout with a red scarf.", brief)
        self.assertIn("H1. Hair holds its shape from every side", brief)
        self.assertIn(json.loads((root / "manifest.json").read_text())["content_digest"], brief)
        with self.assertRaises(StudioError):
            self.prepare(1, self.root / "raw1")

    def test_all_rows_passing_is_a_pass(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root)
        verdict, errors = self.check(1)
        self.assertEqual((errors, verdict["result"], verdict["subjects"]["ada"]["result"]), ([], "pass", "pass"))
        self.assertEqual(self.cli("check", "--loop", str(self.loop), "--round", "1"), 0)

    def test_the_builder_cannot_be_the_critic_and_the_digest_must_match(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, critic="builder")
        self.assertTrue(any("must not be the builder" in e for e in self.check(1)[1]))
        answer(root, digest="0" * 64)
        self.assertTrue(any("manifest digest" in e for e in self.check(1)[1]))
        self.assertFalse((root / "verdict.json").exists())

    def test_a_changed_still_makes_the_round_stale(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root)
        Image.new("RGB", (60, 80), (1, 2, 3)).save(root / "raw" / "ada__head_back.png")
        self.assertTrue(any("stale round" in e for e in self.check(1)[1]))

    def test_a_fail_needs_a_defect_and_an_undeclared_row_cannot_be_judged(self):
        root = self.prepare(1, self.stills("raw1"))
        data = answer(root, fail={("H1", "ada"): None})
        self.assertTrue(any("fails without a defect" in e for e in self.check(1)[1]))
        data = answer(root)
        data["verdicts"].append({**data["verdicts"][0], "criterion_id": "X9"})
        (root / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("not a planned row" in e for e in self.check(1)[1]))
        data = answer(root)
        data["verdicts"].pop()
        (root / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("has no verdict" in e for e in self.check(1)[1]))

    def test_open_defects_carry_until_a_recheck_closes_them(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, fail={("H1", "ada"): "D1"})
        verdict, errors = self.check(1)
        self.assertEqual((errors, verdict["result"], verdict["subjects"]["ada"]["structural_open"]), ([], "open", ["H1"]))
        self.assertEqual(self.cli("check", "--loop", str(self.loop), "--round", "1"), 1)
        (self.root / "ada.glb").write_bytes(b"glb two")
        root2 = self.prepare(2, self.stills("raw2", (120, 120, 120)))
        self.assertIn("D1", (root2 / "brief.md").read_text())
        self.assertTrue((root2 / "sheets" / "ada_recheck.jpg").is_file())
        self.assertEqual(json.loads((root2 / "changes.json").read_text())["subjects"]["ada"]["changed"], ["candidate/ada/ada.glb"])
        # still open: the row cannot pass, and its id cannot be reused
        answer(root2, rechecks={"D1": "partly"})
        self.assertTrue(any("cannot pass while D1" in e for e in self.check(2)[1]))
        answer(root2, fail={("H2", "ada"): "D1"}, rechecks={"D1": "met"})
        self.assertTrue(any("was used before" in e for e in self.check(2)[1]))
        answer(root2, rechecks={"D1": "met"})
        verdict, errors = self.check(2)
        self.assertEqual((errors, verdict["result"], verdict["closed_defects"], verdict["open_defects"]), ([], "pass", ["D1"], []))
        report = rounds.status(self.loop)
        self.assertEqual((report["best_round"], [r["result"] for r in report["rounds"]]), (2, ["open", "pass"]))

    def test_round_cap_and_stall_stop_the_loop(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, fail={("H1", "ada"): "D1"})
        self.assertIn("round cap 1", self.check(1, round_cap=1)[0]["stop"])
        root2 = self.prepare(2, self.stills("raw2"))
        data = answer(root2, fail={("H1", "ada"): None}, rechecks={"D1": "not_met"})
        verdict, errors = self.check(2, stall_rounds=1)
        self.assertEqual(errors, [])
        self.assertIn("stall limit 1", verdict["stop"])

    def test_missing_views_are_named_in_the_template(self):
        root = self.prepare(1, self.stills("raw1", views=["head_front", "body_front"]))
        rows = json.loads((root / "critic.template.json").read_text())["verdicts"]
        self.assertEqual(next(r for r in rows if r["criterion_id"] == "H4")["inspected_scope"], [])
        data = answer(root)
        for v in data["verdicts"]:
            if not v["inspected_scope"]:
                v.update(verdict="not_judged", not_judged_reason="no view for this row this round")
        (root / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(1)
        self.assertEqual((errors, verdict["result"], verdict["subjects"]["ada"]["not_judged"]), ([], "open", ["H12", "H4"]))
        data["verdicts"][0]["inspected_scope"] = ["head_back"]
        (root / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("each one a still of this round" in e for e in self.check(1)[1]))


if __name__ == "__main__":
    unittest.main()
