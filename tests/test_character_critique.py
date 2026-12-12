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


    def test_the_baseline_row_is_asked_for_and_judged_against_the_baseline(self):
        self.assertNotIn("baseline", {ref for r in plan.criteria("human")["criteria"] for ref in r["reference_ids"]})
        rows = plan.criteria("human", baseline=True)["criteria"]
        self.assertEqual(len(rows), len(plan.criteria("human")["criteria"]) + 1)
        row = rows[-1]
        self.assertEqual(row["reference_ids"], ["baseline"])
        self.assertTrue(row["structural"])
        self.assertTrue(set(row["views"]) <= {v["id"] for v in plan.views("human")["views"]})
        self.assertEqual(len({r["id"] for r in rows}), len(rows))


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
        self.assertTrue(any("cannot be pass while D1" in e for e in self.check(2)[1]))
        # nor can the row step aside as not applicable and let the character through with the defect open
        data = answer(root2, rechecks={"D1": "not_met"})
        next(v for v in data["verdicts"] if v["criterion_id"] == "H1").update(verdict="not_applicable")
        (root2 / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("cannot be not_applicable while D1" in e for e in self.check(2)[1]))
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
        # a row passes only on every view it names: with two stills, no row of the starter plan can
        answer(root)
        self.assertTrue(any("H1 / ada cannot pass: this round has no still of" in e for e in self.check(1)[1]))
        data = answer(root)
        for v in data["verdicts"]:
            v.update(verdict="not_judged", not_judged_reason="this round lacks views the row names")
        (root / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(1)
        self.assertEqual((errors, verdict["result"], len(verdict["subjects"]["ada"]["not_judged"])), ([], "open", len(plan.criteria("human")["criteria"])))
        data["verdicts"][0].update(verdict="fail", inspected_scope=["head_back"])
        (root / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("each one a still of this round" in e for e in self.check(1)[1]))

    def test_a_pass_inspects_every_view_the_row_names(self):
        root = self.prepare(1, self.stills("raw1"))
        data = answer(root)
        row = next(v for v in data["verdicts"] if v["criterion_id"] == "H4")
        row["inspected_scope"] = row["inspected_scope"][:1]
        (root / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("H4 / ada: a pass inspects every view the row names" in e for e in self.check(1)[1]))

    def test_evidence_is_an_image_of_this_round(self):
        root = self.prepare(1, self.stills("raw1"))
        for path in ("manifest.json", "brief.md", "candidate/ada/ada.glb", str(self.root / "card.png"), "../raw1/ada__head_front.png"):
            data = answer(root)
            data["verdicts"][0]["evidence"] = [{"path": path, "location": "anywhere"}]
            (root / "critic.json").write_text(json.dumps(data))
            self.assertTrue(any("names images in this round" in e for e in self.check(1)[1]), path)
        data = answer(root)
        data["verdicts"][0]["evidence"] = [{"path": "raw/ada__head_front.png", "location": "the fringe"}]
        (root / "critic.json").write_text(json.dumps(data))
        self.assertEqual(self.check(1)[1], [])

    def test_a_failed_check_withdraws_the_saved_verdict(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root)
        self.assertEqual(self.check(1)[1], [])
        self.assertTrue((root / "verdict.json").is_file())
        Image.new("RGB", (60, 80), (1, 2, 3)).save(root / "raw" / "ada__head_back.png")
        self.assertEqual(self.cli("check", "--loop", str(self.loop), "--round", "1"), 2)
        self.assertFalse((root / "verdict.json").exists())
        self.assertEqual(rounds.status(self.loop)["rounds"], [])
        with self.assertRaisesRegex(StudioError, "no checked verdict"):
            self.prepare(2, self.stills("raw2"))

    def test_a_malformed_answer_is_invalid_not_a_crash(self):
        root = self.prepare(1, self.stills("raw1"))
        good = answer(root)
        for change in ({"verdicts": None}, {"verdicts": ["pass"]}, {"defects": {"D1": "x"}}, {"rechecks": [3]}, {"candidate": None},
                       {"verdicts": [{"criterion_id": ["H1"], "subject": "ada", "verdict": "pass"}]},
                       {"verdicts": [{**good["verdicts"][0], "inspected_scope": [["head_front"]]}]},
                       {"verdicts": [{**good["verdicts"][0], "evidence": "sheets"}]},
                       {"defects": [{"defect_id": 1, "criterion_id": "H1", "subject": "ada"}]}):
            (root / "critic.json").write_text(json.dumps({**good, **change}))
            verdict, errors = self.check(1)
            self.assertEqual(verdict["result"], "invalid", change)
            self.assertTrue(errors)
            self.assertEqual(self.cli("check", "--loop", str(self.loop), "--round", "1"), 2)

    def test_two_candidate_files_of_one_name_are_refused(self):
        for folder in ("body", "head"):
            (self.root / folder).mkdir()
            (self.root / folder / "model.glb").write_bytes(folder.encode())
        (self.root / "subjects.json").write_text(json.dumps({"ada": {"intent": "A scout.", "references": {}, "candidate": ["body/model.glb", "head/model.glb"]}}))
        with self.assertRaisesRegex(StudioError, "two candidate files are named model.glb"):
            rounds.load_subjects(self.root / "subjects.json")

    def test_a_reference_id_is_a_plain_name(self):
        outside = self.root / "outside.png"
        for ref_id in ("x/../../../outside", "../outside", "a__b", "Concept", ""):
            (self.root / "subjects.json").write_text(json.dumps({"ada": {"intent": "A scout.", "references": {ref_id: "card.png"}, "candidate": ["ada.glb"]}}))
            with self.assertRaisesRegex(StudioError, "reference id"):
                rounds.load_subjects(self.root / "subjects.json")
        self.assertFalse(outside.exists())

    def test_a_verdict_needs_an_inspection_that_was_performed(self):
        root = self.prepare(1, self.stills("raw1"))
        for field, value in (("inspection", "not_run"), ("capability", "unsupported")):
            data = answer(root)
            next(v for v in data["verdicts"] if v["criterion_id"] == "H1")[field] = value
            (root / "critic.json").write_text(json.dumps(data))
            verdict, errors = self.check(1)
            self.assertTrue(any("H1 / ada: a pass is on an inspection that was performed" in e for e in errors), errors)
            self.assertEqual(self.cli("check", "--loop", str(self.loop), "--round", "1"), 2)
        # a row the critic could not inspect is not judged, which leaves the round open
        data = answer(root)
        row = next(v for v in data["verdicts"] if v["criterion_id"] == "H1")
        row.update({"verdict": "not_judged", "inspection": "not_run", "evidence": [], "inspected_scope": [], "not_judged_reason": "The images did not load."})
        (root / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(1)
        self.assertEqual((errors, verdict["result"]), ([], "open"))

    def test_a_pass_needs_evidence_from_the_renderer_that_closes_the_row(self):
        root = self.prepare(1, self.stills("raw1"))
        data = answer(root)
        row = next(v for v in data["verdicts"] if v["criterion_id"] == "H1")     # closed by the engine
        row["environment"] = "lab"
        (root / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(1)
        self.assertTrue(any("H1 / ada cannot pass on 'lab' evidence" in e for e in errors), errors)
        self.assertEqual(self.cli("check", "--loop", str(self.loop), "--round", "1"), 2)
        # lab evidence can still open a defect on that row, and close a row either renderer closes
        data = answer(root, fail={("H1", "ada"): "D1"})
        next(v for v in data["verdicts"] if v["criterion_id"] == "H1")["environment"] = "lab"
        next(v for v in data["verdicts"] if v["criterion_id"] == "H11")["environment"] = "lab"
        (root / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(1)
        self.assertEqual((errors, verdict["result"]), ([], "open"))

    def test_a_recheck_closes_a_defect_only_for_this_rounds_candidate(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, fail={("H1", "ada"): "D1"})
        self.check(1)
        (self.root / "ada.glb").write_bytes(b"glb two")
        root2 = self.prepare(2, self.stills("raw2", (120, 120, 120)))
        old = json.loads((root / "manifest.json").read_text())["content_digest"]
        for stale in ({"candidate_id": "round1", "content_digest": old}, {"content_digest": old}, {"candidate_id": "round1"}):
            data = answer(root2, rechecks={"D1": "met"})
            data["rechecks"][0].update(stale)
            (root2 / "critic.json").write_text(json.dumps(data))
            verdict, errors = self.check(2)
            self.assertTrue(any("recheck of D1 is not of this round's candidate" in e for e in errors), errors)
            self.assertFalse((root2 / "verdict.json").exists())
        answer(root2, rechecks={"D1": "met"})
        verdict, errors = self.check(2)
        self.assertEqual((errors, verdict["closed_defects"]), ([], ["D1"]))


    def test_only_a_row_with_another_owner_can_be_not_applicable(self):
        root = self.prepare(1, self.stills("raw1"))
        data = answer(root)
        for v in data["verdicts"]:
            v.update(verdict="not_applicable", evidence=[], inspected_scope=[])
        (root / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(1)
        self.assertTrue(any("H1 / ada cannot be not_applicable" in e for e in errors), errors)
        self.assertEqual(self.cli("check", "--loop", str(self.loop), "--round", "1"), 2)
        # a row the criteria give to another owner can step aside, when the verdict names that owner
        criteria = json.loads((self.root / "criteria.json").read_text())
        criteria["criteria"].append({"id": "W1", "title": "Sits on slopes", "pass_rule": "Feet meet the ground on a slope.", "reference_ids": [],
                                     "evidence": ["still"], "authoritative": "engine", "views": ["body_front"], "owner": "level-builder"})
        (self.root / "criteria.json").write_text(json.dumps(criteria))
        self.loop = self.root / "loop2"
        root = self.prepare(1, self.stills("raw2"))
        data = answer(root)
        row = next(v for v in data["verdicts"] if v["criterion_id"] == "W1")
        row.update(verdict="not_applicable", evidence=[], inspected_scope=[], owner="someone-else")
        (root / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("not_applicable names the row's owner (level-builder)" in e for e in self.check(1)[1]))
        row["owner"] = "level-builder"
        (root / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(1)
        self.assertEqual((errors, verdict["result"]), ([], "pass"))


    def test_a_defect_is_closed_only_from_every_view_of_its_row(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, fail={("H1", "ada"): "D1"})
        self.check(1)
        # a later round without the back of the head cannot show the hair there is mended
        (self.root / "ada.glb").write_bytes(b"glb two")
        root2 = self.prepare(2, self.stills("raw2", (120, 120, 120), views=["head_front"]))
        data = answer(root2, rechecks={"D1": "met"})
        for v in data["verdicts"]:
            v.update(verdict="not_judged", not_judged_reason="the round has one view")
        data["rechecks"][0]["inspected_scope"] = []
        (root2 / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(2)
        self.assertTrue(any("recheck of D1 cannot be met: this round has no still of" in e for e in errors), errors)
        data["rechecks"][0].update(verdict="not_met")
        (root2 / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(2)
        self.assertEqual((errors, [d["defect_id"] for d in verdict["open_defects"]], verdict["closed_defects"]), ([], ["D1"], []))
        # with every view captured, the recheck still has to have looked at each of them
        self.loop = self.root / "loop2"
        root = self.prepare(1, self.stills("raw3"))
        answer(root, fail={("H1", "ada"): "D1"})
        self.check(1)
        (self.root / "ada.glb").write_bytes(b"glb three")
        root2 = self.prepare(2, self.stills("raw4", (120, 120, 120)))
        data = answer(root2, rechecks={"D1": "met"})
        self.assertIn("head_back", data["rechecks"][0]["inspected_scope"])       # the template lists the row's views
        data["rechecks"][0]["inspected_scope"] = ["head_front"]
        (root2 / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("recheck of D1 cannot be met: inspected_scope leaves out" in e for e in self.check(2)[1]))
        answer(root2, rechecks={"D1": "met"})
        verdict, errors = self.check(2)
        self.assertEqual((errors, verdict["closed_defects"]), ([], ["D1"]))


    def test_the_starter_rows_ask_about_joins_and_about_hair_reading_as_hair(self):
        rows = {r["id"]: r for r in plan.criteria("human")["criteria"]}
        for row_id in ("H14", "H15"):
            self.assertTrue(rows[row_id]["structural"])
            self.assertTrue({"head_back", "head_back_q_left", "head_back_q_right", "far_back"} <= set(rows[row_id]["views"]))
            self.assertTrue(set(rows[row_id]["views"]) <= {v["id"] for v in plan.views("human")["views"]})
        self.assertIn("join", rows["H14"]["pass_rule"])
        self.assertEqual(rows["H15"]["reference_ids"], ["concept"])

    def test_a_row_judged_against_a_reference_needs_the_reference(self):
        (self.root / "subjects.json").write_text(json.dumps({"ada": {"intent": "", "references": {}, "candidate": ["ada.glb"]}}))
        root = self.prepare(1, self.stills("raw1"))
        answer(root)
        verdict, errors = self.check(1)
        self.assertTrue(any("H11 / ada cannot pass: this round gives ada no concept or intent" in e for e in errors), errors)
        self.assertTrue(any("H3 / ada cannot pass: this round gives ada no concept" in e for e in errors), errors)
        self.assertFalse(any(e.startswith("H1 /") for e in errors), errors)
        data = answer(root)
        for v in data["verdicts"]:
            if v["criterion_id"] in ("H3", "H6", "H10", "H11", "H15"):
                v.update(verdict="not_judged", not_judged_reason="no concept image or intent was given")
        (root / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(1)
        self.assertEqual((errors, verdict["result"], verdict["subjects"]["ada"]["not_judged"]), ([], "open", ["H10", "H11", "H15", "H3", "H6"]))

    def test_a_defect_is_not_closed_without_the_references_its_row_is_judged_against(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, fail={("H11", "ada"): "D1"})
        self.check(1)
        (self.root / "ada.glb").write_bytes(b"glb two")
        (self.root / "subjects.json").write_text(json.dumps({"ada": {"intent": "", "references": {}, "candidate": ["ada.glb"]}}))
        root2 = self.prepare(2, self.stills("raw2", (120, 120, 120)))
        data = answer(root2, rechecks={"D1": "met"})
        for v in data["verdicts"]:
            if v["criterion_id"] in ("H3", "H6", "H10", "H11", "H15"):
                v.update(verdict="not_judged", not_judged_reason="no concept image or intent was given")
        (root2 / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(2)
        self.assertTrue(any("recheck of D1 cannot be met: this round gives no concept or intent" in e for e in errors), errors)
        data["rechecks"][0]["verdict"] = "not_met"
        (root2 / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(2)
        self.assertEqual((errors, [d["defect_id"] for d in verdict["open_defects"]], verdict["closed_defects"]), ([], ["D1"], []))

    def test_a_recheck_closes_a_defect_only_on_evidence_that_closes_its_row(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, fail={("H1", "ada"): "D1"})
        self.check(1)
        (self.root / "ada.glb").write_bytes(b"glb two")
        root2 = self.prepare(2, self.stills("raw2", (120, 120, 120)))
        data = answer(root2, rechecks={"D1": "met"})
        self.assertEqual(data["rechecks"][0]["environment"], "native")
        data["rechecks"][0]["environment"] = "lab"
        next(v for v in data["verdicts"] if v["criterion_id"] == "H1").update(verdict="not_judged", not_judged_reason="no engine capture")
        (root2 / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("recheck of D1 cannot be met: 'lab' evidence does not close its row" in e for e in self.check(2)[1]))
        # a recheck that names no environment was made in the one its row was judged in
        del data["rechecks"][0]["environment"]
        next(v for v in data["verdicts"] if v["criterion_id"] == "H1")["environment"] = "lab"
        (root2 / "critic.json").write_text(json.dumps(data))
        self.assertTrue(any("recheck of D1 cannot be met: 'lab' evidence" in e for e in self.check(2)[1]))
        next(v for v in data["verdicts"] if v["criterion_id"] == "H1").update(verdict="pass", environment="native")
        (root2 / "critic.json").write_text(json.dumps(data))
        verdict, errors = self.check(2)
        self.assertEqual((errors, verdict["closed_defects"]), ([], ["D1"]))

    def test_a_row_or_character_with_an_open_defect_stays_in_the_loop(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, fail={("H1", "ada"): "D1"})
        self.check(1)
        criteria = json.loads((self.root / "criteria.json").read_text())
        criteria["criteria"] = [r for r in criteria["criteria"] if r["id"] != "H1"]
        (self.root / "criteria.json").write_text(json.dumps(criteria))
        with self.assertRaisesRegex(StudioError, "round2 leaves out H1 / ada, which still has D1 open"):
            self.prepare(2, self.stills("raw2"))
        self.assertFalse((self.loop / "round2").exists())

    def test_a_row_that_needs_a_clip_is_refused(self):
        criteria = json.loads((self.root / "criteria.json").read_text())
        criteria["criteria"].append({"id": "A1", "title": "The run reads", "pass_rule": "The run cycle reads at play distance.",
                                     "evidence": ["clip"], "views": ["play_front"]})
        (self.root / "criteria.json").write_text(json.dumps(criteria))
        with self.assertRaisesRegex(StudioError, "A1: a character critique round judges stills"):
            rounds.load_criteria(self.root / "criteria.json")
        criteria["criteria"][-1]["evidence"] = ["clip", "still"]
        (self.root / "criteria.json").write_text(json.dumps(criteria))
        self.assertEqual(rounds.load_criteria(self.root / "criteria.json")[-1]["id"], "A1")

    def test_a_stall_limit_of_zero_is_a_limit(self):
        root = self.prepare(1, self.stills("raw1"))
        answer(root, fail={("H1", "ada"): "D1"})
        self.assertIsNone(self.check(1)[0]["stop"])
        self.assertIn("stall limit 0", self.check(1, stall_rounds=0)[0]["stop"])


if __name__ == "__main__":
    unittest.main()
