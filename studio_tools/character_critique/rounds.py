"""Round folders for a character critique loop: prepare one from stills, check the critic's answer, report the loop."""
from pathlib import Path
import re
import shutil

from studio_tools.common import StudioError, digest, read_json, sha256, write_json
from . import sheets

NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
VERDICTS = ("pass", "fail", "not_judged", "not_applicable")
RECHECKS = ("met", "partly", "not_met")
STILL_EVIDENCE = {"still", "in_game"}     # the kinds of evidence a round of stills is (in_game: a still from the game)
# which declared environments close a row, by its `authoritative` (critic loop: engine = native, lab = lab or blender)
ENVIRONMENTS = {"engine": ("native",), "lab": ("lab", "blender"), "either": ("native", "lab", "blender")}
ROW_KEYS = {"id", "title", "pass_rule", "reference_ids", "evidence", "authoritative", "views", "structural", "metric", "owner"}
STILL_KINDS = {"still", "orbit", "in_game"}


def load_criteria(path):
    data = read_json(path)
    rows = data.get("criteria") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise StudioError("Criteria file needs a non-empty 'criteria' list")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) - ROW_KEYS:
            raise StudioError("Criteria row keys: " + ", ".join(sorted(ROW_KEYS)))
        for key in ("id", "title", "pass_rule"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise StudioError(f"Criteria row needs a non-empty {key}")
        if row["id"] in seen:
            raise StudioError(f"Criteria id {row['id']} is declared twice")
        seen.add(row["id"])
        if not isinstance(row.get("views"), list) or not row["views"]:
            raise StudioError(f"Criteria row {row['id']} needs the views that can judge it")
        if row.get("authoritative", "either") not in ("engine", "lab", "either"):
            raise StudioError(f"Criteria row {row['id']}: authoritative is engine, lab or either")
        kinds = row.get("evidence", ["still"])
        if not isinstance(kinds, list) or not set(kinds) & STILL_EVIDENCE:
            # these rounds hold stills and nothing else: a row that needs a clip or a measurement cannot be closed here
            raise StudioError(f"Criteria row {row['id']}: a character critique round judges stills, and this row's evidence "
                              f"is {kinds!r}. Judge it in a round that makes that evidence (critic loop), or add 'still'.")
    return rows


def load_views(path):
    data = read_json(path)
    views = data.get("views") if isinstance(data, dict) else None
    if not isinstance(views, list) or not views or not all(isinstance(v, dict) and NAME.match(str(v.get("id", ""))) for v in views):
        raise StudioError("View plan needs a 'views' list whose ids are lower-case names")
    return views


def load_subjects(path):
    data = read_json(path)
    if not isinstance(data, dict) or not data:
        raise StudioError("Subjects file maps each character to {intent, references, candidate}")
    base = Path(path).resolve().parent
    out = {}
    for name, entry in data.items():
        if not NAME.match(name) or "__" in name or not isinstance(entry, dict):
            raise StudioError(f"Subject name {name!r}: lower-case letters, digits, '-' and single '_'")
        intent = entry.get("intent", "")
        refs = entry.get("references", {})
        files = entry.get("candidate", [])
        if not isinstance(intent, str) or not isinstance(refs, dict) or not isinstance(files, list) or not files:
            raise StudioError(f"Subject {name}: intent is text, references a map of id to image, candidate a list of files")
        # a reference id becomes part of a file name in the round: one plain name, never a path
        for ref_id, src in refs.items():
            if not isinstance(ref_id, str) or not NAME.match(ref_id) or "__" in ref_id or not isinstance(src, str):
                raise StudioError(f"Subject {name}: reference id {ref_id!r} is lower-case letters, digits, '-' and single '_', and names an image file")
        if not all(isinstance(f, str) for f in files):
            raise StudioError(f"Subject {name}: candidate is a list of file paths")
        out[name] = {"intent": intent.strip(), "references": {k: (base / v).resolve() for k, v in refs.items()},
                     "candidate": [(base / f).resolve() for f in files]}
        for p in [*out[name]["references"].values(), *out[name]["candidate"]]:
            if not p.is_file():
                raise StudioError(f"Subject {name}: no file {p.name}")
        names = [p.name for p in out[name]["candidate"]]
        twice = sorted({n for n in names if names.count(n) > 1})
        if twice:      # the snapshot keeps each file under its own name; two of one name would overwrite each other
            raise StudioError(f"Subject {name}: two candidate files are named {twice[0]}; rename one so both are kept")
    return out


def round_dir(loop, number):
    return Path(loop) / f"round{number}"


def _entry(root, path):
    return {"path": Path(path).relative_to(root).as_posix(), "sha256": sha256(path)}


def _manifest_digest(manifest):
    return digest({k: v for k, v in manifest.items() if k != "content_digest"})


def _row_views(row, captured):
    return [v for v in row["views"] if v in captured]


def _no_reference(row, record):
    """The references a row is judged against that this character does not have (`intent` is its written intent)."""
    return [r for r in row.get("reference_ids") or []
            if (not record.get("intent", "").strip() if r == "intent" else r not in record["references"])]


def _unseen(row, record, scope, environment):
    """Why a recheck cannot show a row's defect is gone ("" when it can): the row and the character are in the round,
    the evidence is from a renderer that closes the row, the character has the references the row is judged against,
    and every view the row names is a still of the round and was inspected."""
    if row is None or record is None:
        return "its row or its character is not in this round (answer partly or not_met)"
    closes = ENVIRONMENTS[row.get("authoritative", "either")]
    if environment not in closes:
        return f"{environment!r} evidence does not close its row, which is closed by {' or '.join(closes)} (environment)"
    missing = _no_reference(row, record)
    if missing:
        return f"this round gives no {' or '.join(missing)} to judge against (answer partly or not_met)"
    captured = record["raw"]
    if not isinstance(scope, list) or not all(isinstance(x, str) for x in scope) or not set(scope) <= set(captured):
        return "inspected_scope lists the views inspected, each one a still of this round"
    lacking = [x for x in row["views"] if x not in captured]
    if lacking:
        return f"this round has no still of {', '.join(lacking)} (answer partly or not_met)"
    unseen = [x for x in row["views"] if x not in scope]
    return f"inspected_scope leaves out {', '.join(unseen)}, which its row names" if unseen else ""


def prepare(loop, number, subjects, raw, criteria, views, builder, build, capture_tool="", flags=None, lighting_note=""):
    """Snapshot the candidate files and stills into <loop>/round<number>/, build its sheets, manifest and brief."""
    loop, raw = Path(loop), Path(raw)
    root = round_dir(loop, number)
    if root.exists():
        raise StudioError(f"{root.name} exists; a judged round is never overwritten")
    if number > 1 and not (round_dir(loop, number - 1) / "verdict.json").is_file():
        raise StudioError(f"round{number - 1} has no checked verdict yet")
    previous = read_json(round_dir(loop, number - 1) / "verdict.json") if number > 1 else None
    previous_manifest = read_json(round_dir(loop, number - 1) / "manifest.json") if number > 1 else None
    for d in (previous or {}).get("open_defects", []):
        # a defect is closed by a recheck, never by leaving its row or its character out of the next round
        if d["criterion_id"] not in {row["id"] for row in criteria} or d["subject"] not in subjects:
            raise StudioError(f"round{number} leaves out {d['criterion_id']} / {d['subject']}, which still has {d['defect_id']} open")
    plan = [v["id"] for v in views]
    manifest = {"schema_version": 1, "kind": "character-critique-round", "round": number, "builder": builder, "build": build,
                "capture_tool": capture_tool, "flags": flags or {}, "views": views, "criteria": criteria,
                "subjects": {}, "sheets": []}
    stills = {}
    for name, subject in subjects.items():
        stills[name] = {v: raw / f"{name}__{v}.png" for v in plan if (raw / f"{name}__{v}.png").is_file()}
        if not stills[name]:
            raise StudioError(f"No stills for {name}: expected {name}__<view>.png in {raw.name}")
    (root / "raw").mkdir(parents=True)
    for name, subject in subjects.items():
        record = {"intent": subject["intent"], "candidate": [], "references": {}, "raw": {}}
        for src in subject["candidate"]:
            dst = root / "candidate" / name / src.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            record["candidate"].append(_entry(root, dst))
        for ref_id, src in subject["references"].items():
            dst = root / "references" / f"{name}__{ref_id}{src.suffix.lower()}"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            record["references"][ref_id] = _entry(root, dst)
        for view, src in stills[name].items():
            dst = root / "raw" / src.name
            shutil.copy2(src, dst)
            record["raw"][view] = _entry(root, dst)
        manifest["subjects"][name] = record

    def sheet(file_name, cells, shows, **kw):
        if cells:
            out = sheets.grid(cells, root / "sheets" / file_name, **kw)
            manifest["sheets"].append({**_entry(root, out), "shows": shows})

    light = {v["id"]: v.get("light", "key") for v in views}
    frame = {v["id"]: v.get("frame", "head") for v in views}
    for name, record in manifest["subjects"].items():
        have = record["raw"]
        at = lambda v: root / have[v]["path"]
        sheet(f"{name}_head.jpg", [(v, at(v)) for v in plan if v in have and frame[v] == "head" and light[v] != "flat"],
              f"{name}: the head from every planned side, in the game's light", title=f"{name}  round {number}  head")
        sheet(f"{name}_paint.jpg", [(v, at(v)) for v in plan if v in have and light[v] == "flat"],
              f"{name}: the paint alone, unlit (lab evidence: it can open a defect, not close one)", title=f"{name}  round {number}  paint only")
        sheet(f"{name}_body.jpg", [(v, at(v)) for v in plan if v in have and frame[v] != "head"],
              f"{name}: the whole figure, the game's usual camera (play_*), and the head from play distance through a long lens (far_*)",
              title=f"{name}  round {number}  body and play distance")
        refs = [(f"reference: {ref_id}", root / entry["path"]) for ref_id, entry in record["references"].items()]
        beside = [(f"candidate: {v}", at(v)) for v in ("head_front", "head_q_left", "body_front") if v in have]
        if refs and beside:
            sheet(f"{name}_intent.jpg", refs + beside, f"{name}: its references beside the candidate", title=f"{name}  round {number}  references | candidate")
        if previous_manifest and name in previous_manifest["subjects"]:
            before = previous_manifest["subjects"][name]["raw"]
            old_root = round_dir(loop, number - 1)
            open_rows = {d["criterion_id"] for d in previous["open_defects"] if d["subject"] == name}
            wanted = [v for row in criteria if row["id"] in open_rows for v in row["views"]]
            pairs = []
            for v in dict.fromkeys(wanted):
                if v in before and v in have:
                    pairs += [(f"round {number - 1}: {v}", old_root / before[v]["path"]), (f"round {number}: {v}", at(v))]
            sheet(f"{name}_recheck.jpg", pairs, f"{name}: last round beside this round, for the rows that were open",
                  columns=4, title=f"{name}  round {number - 1} | round {number}")
    if len(subjects) > 1:
        view = next((v for v in ("play_front", "body_front", "head_front") if all(v in manifest["subjects"][n]["raw"] for n in subjects)), None)
        if view:
            sheet("roster.jpg", [(n, root / manifest["subjects"][n]["raw"][view]["path"]) for n in subjects],
                  f"every character at {view}, to tell them apart", columns=len(subjects), title=f"roster  round {number}  {view}")
    manifest["lighting_note"] = lighting_note
    manifest["open_defects_in"] = previous["open_defects"] if previous else []
    manifest["next_defect_number"] = previous["next_defect_number"] if previous else 1
    manifest["content_digest"] = _manifest_digest(manifest)
    write_json(root / "manifest.json", manifest)
    if previous_manifest:
        changes = {}
        for name, record in manifest["subjects"].items():
            old = {e["path"]: e["sha256"] for e in previous_manifest["subjects"].get(name, {}).get("candidate", [])}
            changes[name] = {"changed": [e["path"] for e in record["candidate"] if old.get(e["path"]) not in (None, e["sha256"])],
                             "added": [e["path"] for e in record["candidate"] if e["path"] not in old],
                             "unchanged": [e["path"] for e in record["candidate"] if old.get(e["path"]) == e["sha256"]]}
        write_json(root / "changes.json", {"against": f"round{number - 1}", "subjects": changes})
    (root / "brief.md").write_text(brief(manifest), encoding="utf-8")
    write_json(root / "critic.template.json", template(manifest))
    return root


def _recheck_views(manifest, defect):
    row = next((r for r in manifest["criteria"] if r["id"] == defect["criterion_id"]), None)
    record = manifest["subjects"].get(defect["subject"])
    return _row_views(row, record["raw"]) if row and record else []


def template(manifest):
    rows = []
    for name, record in manifest["subjects"].items():
        for row in manifest["criteria"]:
            rows.append({"criterion_id": row["id"], "subject": name, "verdict": "not_judged",
                         "evidence": [{"path": "sheets/<file>.jpg", "location": "which panel, where in it"}],
                         "method": "still", "environment": "native", "inspection": "performed", "capability": "supported",
                         "inspected_scope": _row_views(row, record["raw"]), "unknowns": [], "measurements": {},
                         "not_judged_reason": None, "owner": row.get("owner")})
    return {"schema_version": 1, "kind": "critic-round", "round": f"round{manifest['round']}", "critic": "<your name or model>",
            "builder": manifest["builder"], "candidate": {"candidate_id": f"round{manifest['round']}", "content_digest": manifest["content_digest"]},
            "manifest_checked": False, "concept_reference_id": "concept", "verdicts": rows,
            "defects": [{"defect_id": f"D{manifest['next_defect_number']}", "criterion_id": "<id>", "subject": "<subject>",
                         "observed_defect": "what is wrong and where, in plain words", "requested_outcome": "what it should look like instead",
                         "evidence": ["sheets/<file>.jpg"]}],
            "rechecks": [{"defect_id": d["defect_id"], "observer": "<your name or model>", "status": "performed", "verdict": "not_met",
                          "environment": "native",
                          "candidate_id": f"round{manifest['round']}", "content_digest": manifest["content_digest"],
                          "evidence": ["sheets/<file>.jpg"], "inspected_scope": _recheck_views(manifest, d), "unknowns": [], "observation": ""}
                         for d in manifest["open_defects_in"]],
            "notes_for_owner": [], "could_not_judge": [], "overall": "continue"}


def brief(manifest):
    """The whole of what an independent critic needs, as one Markdown file."""
    number = manifest["round"]
    out = [f"# Character critique, round {number}", "",
           "You are the independent critic for a set of game characters. Someone else built them and is not in this "
           "conversation. The game's owner looks only at characters that clear this review, so the owner's time is what "
           "your verdict protects: a defect you wave through is one the owner finds in play, and a defect you invent "
           "sends the builder to fix something that was fine. Judge only what the images show.", "",
           "## What you have", "",
           f"Everything is in this folder (`round{number}/`). Open the images; do not judge from file names.", ""]
    for entry in manifest["sheets"]:
        out.append(f"- `{entry['path']}`: {entry['shows']}")
    out += ["- `raw/<character>__<view>.png`: each still at full size. The sheets shrink them, so settle any doubt on the full-size still.",
            "- `references/`: each character's concept image, as given to the builder.", "",
            "View names say where the camera is: `front` faces the character, `q` is a three-quarter view, `side`, `back_q` and "
            "`back` go round, `top` looks down on the hair, `low` looks up under the jaw. `_shadow` has the light behind the "
            "far shoulder. `_flat` is the paint with no light at all, and `play_*` is the game's own camera at game pixels. "
            "`far_*` is the head seen from that same play distance through a long lens: it shows at close-up size what the "
            "game draws from far (its outline is as wide on screen at every distance, so it is far heavier on the model there).", ""]
    if manifest.get("lighting_note"):
        out += [manifest["lighting_note"], ""]
    out += [f"Build under review: {manifest['build']}. Manifest digest: `{manifest['content_digest']}`.", "",
            "## The characters", ""]
    for name, record in manifest["subjects"].items():
        out += [f"### {name}", "", record["intent"] or "(no written intent given: a row judged against the intent is not_judged; say so)", "",
                "References: " + (", ".join(f"`{e['path']}` ({ref_id})" for ref_id, e in record["references"].items()) or "none"), ""]
    out += ["## The rows", "",
            "Give every row a verdict for every character. A row fails only when you can point at the defect: name the image "
            "and where in it. If the listed views are missing or cannot show the row, answer `not_judged` and say what view "
            "would settle it. Do not pass a row because nothing jumped out in one view; look at each view the row names.", ""]
    for row in manifest["criteria"]:
        refs = f" Judge against: {', '.join(row['reference_ids'])}." if row.get("reference_ids") else ""
        out += [f"**{row['id']}. {row['title']}**{' (structural)' if row.get('structural') else ''}", "",
                f"{row['pass_rule']}{refs}", "", f"Views: {', '.join(row['views'])}.", ""]
    out += ["## How to judge", "",
            "- Judge against the references and the written intent, not against the last round. A character can improve "
            "every round and still not be the one that was asked for.",
            "- Only the rows above can fail. Anything else you notice goes in `notes_for_owner`.",
            "- The game's look is deliberate (flat tones, ink lines, hard-edged shapes if the references show them). Style is "
            "not a defect; a break in the style is.",
            "- `_flat` stills and other lab renders can show you where a defect comes from, but a row is closed or failed on "
            "the lit, in-engine views.",
            "- Structural rows (hair shape and cover, seams, head and neck sitting together) fail in the round they appear. "
            "Do not soften them to a note because the rest improved.",
            "- Say what you could not judge and why. An honest `not_judged` is worth more than a guessed pass.", ""]
    if manifest["open_defects_in"]:
        out += ["## Defects open from the last round", "",
                "Recheck each one on this round's images (the `_recheck` sheets put last round beside this one). "
                "`met` closes it, `partly` and `not_met` keep it open, and the row it belongs to is then a `fail`.", ""]
        for d in manifest["open_defects_in"]:
            out.append(f"- `{d['defect_id']}` ({d['criterion_id']}, {d['subject']}): {d['observed_defect']} Wanted: {d['requested_outcome']}")
        out.append("")
    out += ["## Your answer", "",
            "Write `critic.json` in this folder, shaped like `critic.template.json` (one verdict per row per character, already "
            "listed there). Rules the checker enforces:", "",
            f"- `candidate.content_digest` is `{manifest['content_digest']}` and `manifest_checked` is true once you have "
            "confirmed the sheets match this round.",
            "- `verdict` is `pass`, `fail`, `not_judged` or `not_applicable`. `not_applicable` is only for a row that names "
            "another `owner` (keep that owner in the verdict); a row this round could not show is `not_judged`. "
            "A `pass` or `fail` lists the images you used "
            "(`evidence`: the path of a sheet, a still in `raw/` or a reference of this round, plus where to look) and the "
            "views you inspected (`inspected_scope`).",
            "- A `pass` inspects every view its row names. One view can show a defect; only all of them can show there is "
            "none. If this round has no still of one of them, the row is `not_judged`.",
            "- A row that names a reference (`Judge against: concept, intent`) can pass only for a character that has it. "
            "Where the concept image or the written intent is missing, the row is `not_judged`.",
            f"- Every `fail` has at least one entry in `defects` with what you saw and what it should be instead. New defect "
            f"ids start at `D{manifest['next_defect_number']}`; never reuse an id.",
            "- Every open defect listed above has an entry in `rechecks`, with this round's `candidate_id` and "
            "`content_digest` as the template gives them: a recheck closes a defect only for the candidate it looked at. "
            "`met` inspects every view the defect's row names (`inspected_scope`); if this round has no still of one of "
            "them, or lacks a reference that row is judged against, the defect stays `partly` or `not_met`.",
            "- `environment` says what your evidence is: `native` for these in-engine stills. A row closed by the engine "
            "cannot pass on `lab` evidence.",
            "- `overall`: `show_owner` when every row passes for every character, otherwise `continue`.", ""]
    return "\n".join(out)


def _fail(errors, text):
    errors.append(text)


def check(loop, number, round_cap=10, stall_rounds=None):
    """Validate round<number>/critic.json against its manifest; write verdict.json. Returns (verdict, errors).
    A check that finds the round invalid, or cannot run, removes any verdict.json an earlier check wrote: `status` and
    the next `prepare` trust that file, and a round that no longer checks must not be one they build on."""
    saved = round_dir(loop, number) / "verdict.json"
    try:
        verdict, errors = _check(loop, number, round_cap, stall_rounds)
    except Exception:
        saved.unlink(missing_ok=True)
        raise
    if errors:
        saved.unlink(missing_ok=True)
    return verdict, errors


def _list_of_records(critic, key, errors):
    """critic[key] as a list of objects; anything else is reported and left out."""
    value = critic.get(key, [])
    if not isinstance(value, list):
        _fail(errors, f"critic.json: {key} must be a list")
        return []
    if not all(isinstance(item, dict) for item in value):
        _fail(errors, f"critic.json: every entry of {key} must be an object")
    return [item for item in value if isinstance(item, dict)]


def _check(loop, number, round_cap, stall_rounds):
    root = round_dir(loop, number)
    manifest = read_json(root / "manifest.json")
    errors = []
    if _manifest_digest(manifest) != manifest["content_digest"]:
        _fail(errors, "manifest.json was edited after the round was prepared")
    files = [e for s in manifest["subjects"].values() for e in [*s["candidate"], *s["references"].values(), *s["raw"].values()]] + manifest["sheets"]
    for entry in files:
        path = root / entry["path"]
        if not path.is_file() or sha256(path) != entry["sha256"]:
            _fail(errors, f"{entry['path']} is missing or changed since the round was prepared (stale round)")
    if not (root / "critic.json").is_file():
        raise StudioError(f"{root.name} has no critic.json yet")
    critic = read_json(root / "critic.json")
    if not isinstance(critic, dict) or critic.get("kind") != "critic-round":
        raise StudioError("critic.json is not a critic-round record")
    who = str(critic.get("critic", "")).strip()
    if not who or who.startswith("<") or who == manifest["builder"]:
        _fail(errors, "critic must be named and must not be the builder")
    candidate = critic.get("candidate")
    if not isinstance(candidate, dict) or candidate.get("content_digest") != manifest["content_digest"] or critic.get("manifest_checked") is not True:
        _fail(errors, "critic.json does not confirm this round's manifest digest (manifest_checked true, candidate.content_digest)")
    rows = {row["id"]: row for row in manifest["criteria"]}
    planned = {(row_id, name) for name in manifest["subjects"] for row_id in rows}

    # Evidence is an image of this round as the manifest lists it (a still, a sheet, a reference): a file that merely
    # exists, here or anywhere else, is not something the critic was shown.
    shown = {e["path"] for e in files if not e["path"].startswith("candidate/")}

    def evidence_ok(items):
        if not isinstance(items, list) or not items:
            return False
        paths = [i.get("path") if isinstance(i, dict) else i for i in items]
        return all(isinstance(p, str) and p in shown for p in paths)

    verdicts = {}
    for v in _list_of_records(critic, "verdicts", errors):
        key = (v.get("criterion_id"), v.get("subject"))
        if not all(isinstance(k, str) for k in key):
            _fail(errors, "a verdict needs criterion_id and subject as text")
            continue
        if key not in planned:
            _fail(errors, f"verdict for {key[0]} / {key[1]} is not a planned row (only declared criteria can be judged)")
            continue
        if key in verdicts:
            _fail(errors, f"{key[0]} / {key[1]} has two verdicts")
        if not isinstance(v.get("verdict"), str) or v["verdict"] not in VERDICTS:
            _fail(errors, f"{key[0]} / {key[1]}: verdict must be one of {', '.join(VERDICTS)}")
            continue
        if v["verdict"] in ("pass", "fail"):
            if not evidence_ok(v.get("evidence")) or not all(isinstance(e, dict) and str(e.get("location", "")).strip() for e in v["evidence"]):
                _fail(errors, f"{key[0]} / {key[1]}: a {v['verdict']} names images in this round and where to look in each")
            if v.get("inspection") != "performed" or v.get("capability") != "supported":
                # a critic that says it did not look, or could not, has judged nothing
                _fail(errors, f"{key[0]} / {key[1]}: a {v['verdict']} is on an inspection that was performed, with a capability that "
                              f"supports it (inspection: performed, capability: supported); otherwise answer not_judged")
            scope = v.get("inspected_scope")
            captured = manifest["subjects"][key[1]]["raw"]
            if not isinstance(scope, list) or not scope or not all(isinstance(x, str) for x in scope) or not set(scope) <= set(captured):
                _fail(errors, f"{key[0]} / {key[1]}: a {v['verdict']} lists the views inspected, each one a still of this round")
            elif v["verdict"] == "pass" and v.get("environment") not in ENVIRONMENTS[rows[key[0]].get("authoritative", "either")]:
                # evidence from another renderer can open a defect, never close a row
                wanted = " or ".join(ENVIRONMENTS[rows[key[0]].get("authoritative", "either")])
                _fail(errors, f"{key[0]} / {key[1]} cannot pass on {v.get('environment')!r} evidence: the row is closed by {wanted} (environment)")
            elif v["verdict"] == "pass" and _no_reference(rows[key[0]], manifest["subjects"][key[1]]):
                # a row judged against the concept or the intent cannot be passed for a character that has none
                _fail(errors, f"{key[0]} / {key[1]} cannot pass: this round gives {key[1]} no "
                              f"{' or '.join(_no_reference(rows[key[0]], manifest['subjects'][key[1]]))} to judge against (answer not_judged)")
            elif v["verdict"] == "pass":
                # one view can show a defect, but only every view the row names can show there is none
                lacking = [x for x in rows[key[0]]["views"] if x not in captured]
                unseen = [x for x in rows[key[0]]["views"] if x in captured and x not in scope]
                if lacking:
                    _fail(errors, f"{key[0]} / {key[1]} cannot pass: this round has no still of {', '.join(lacking)} (answer not_judged)")
                elif unseen:
                    _fail(errors, f"{key[0]} / {key[1]}: a pass inspects every view the row names (not listed: {', '.join(unseen)})")
        elif v["verdict"] == "not_judged" and not str(v.get("not_judged_reason") or "").strip():
            _fail(errors, f"{key[0]} / {key[1]}: not_judged needs a reason")
        elif v["verdict"] == "not_applicable":
            # only a row that names another owner can step aside; anything else the round could not show is not_judged
            owner = rows[key[0]].get("owner")
            if not isinstance(owner, str) or not owner.strip():
                _fail(errors, f"{key[0]} / {key[1]} cannot be not_applicable: the row names no other owner (answer not_judged)")
            elif v.get("owner") != owner:
                _fail(errors, f"{key[0]} / {key[1]}: not_applicable names the row's owner ({owner})")
        verdicts[key] = v
    for key in sorted(planned - set(verdicts)):
        _fail(errors, f"{key[0]} / {key[1]} has no verdict")
    carried = {d["defect_id"]: d for d in manifest["open_defects_in"]}
    open_defects, closed = [], []
    rechecks = {}
    for r in _list_of_records(critic, "rechecks", errors):
        if not isinstance(r.get("defect_id"), str):
            _fail(errors, "a recheck needs its defect_id as text")
        else:
            rechecks[r["defect_id"]] = r
    def _why_open(d, r):
        # a recheck that names no environment was made in the one its row was judged in
        environment = r.get("environment", verdicts.get((d["criterion_id"], d["subject"]), {}).get("environment"))
        return _unseen(rows.get(d["criterion_id"]), manifest["subjects"].get(d["subject"]), r.get("inspected_scope"), environment)

    for defect_id, d in carried.items():
        r = rechecks.get(defect_id)
        if not r or r.get("verdict") not in RECHECKS or r.get("status") != "performed" or not evidence_ok(r.get("evidence")):
            _fail(errors, f"open defect {defect_id} needs a performed recheck (met, partly or not_met) with this round's images")
            open_defects.append(d)
        elif r["verdict"] == "met" and (r.get("candidate_id") != f"round{manifest['round']}" or r.get("content_digest") != manifest["content_digest"]):
            # a closure carried over from another candidate says nothing about this one
            _fail(errors, f"recheck of {defect_id} is not of this round's candidate (candidate_id round{manifest['round']}, this round's content_digest)")
            open_defects.append(d)
        elif r["verdict"] == "met" and _why_open(d, r):
            # as for a pass: one view can show the defect, only every view of its row can show it is gone
            _fail(errors, f"recheck of {defect_id} cannot be met: {_why_open(d, r)}")
            open_defects.append(d)
        elif r["verdict"] == "met":
            closed.append(defect_id)
        else:
            open_defects.append({**d, "last_recheck": r["verdict"], "observation": r.get("observation", "")})
            row_verdict = verdicts.get((d["criterion_id"], d["subject"]), {}).get("verdict")
            if row_verdict in ("pass", "not_applicable"):     # either would let the character through with the defect open
                _fail(errors, f"{d['criterion_id']} / {d['subject']} cannot be {row_verdict} while {defect_id} is {r['verdict']}")
    for defect_id in set(rechecks) - set(carried):
        _fail(errors, f"recheck names {defect_id}, which was not open")
    highest = manifest["next_defect_number"] - 1
    with_defect = set()
    for d in _list_of_records(critic, "defects", errors):
        key = (d.get("criterion_id"), d.get("subject"))
        found = re.fullmatch(r"D(\d+)", d["defect_id"]) if isinstance(d.get("defect_id"), str) else None
        if not all(isinstance(k, str) for k in key) or key not in planned or not found:
            _fail(errors, f"defect {d.get('defect_id')}: needs an id D<number> and a planned row")
            continue
        if int(found.group(1)) < manifest["next_defect_number"] or d["defect_id"] in {x["defect_id"] for x in open_defects}:
            _fail(errors, f"defect id {d['defect_id']} was used before; new ids start at D{manifest['next_defect_number']}")
            continue
        if not str(d.get("observed_defect", "")).strip() or not str(d.get("requested_outcome", "")).strip() or not evidence_ok(d.get("evidence")):
            _fail(errors, f"defect {d['defect_id']}: say what was seen, what is wanted, and name this round's images")
        if verdicts.get(key, {}).get("verdict") != "fail":
            _fail(errors, f"defect {d['defect_id']} belongs to {key[0]} / {key[1]}, which is not marked fail")
        highest = max(highest, int(found.group(1)))
        with_defect.add(key)
        open_defects.append({"defect_id": d["defect_id"], "criterion_id": key[0], "subject": key[1], "observed_defect": d.get("observed_defect", ""),
                             "requested_outcome": d.get("requested_outcome", ""), "evidence": d.get("evidence", []), "first_round": number})
    still_open = with_defect | {(d["criterion_id"], d["subject"]) for d in open_defects}
    for key, v in verdicts.items():
        if v["verdict"] == "fail" and key not in still_open:
            _fail(errors, f"{key[0]} / {key[1]} fails without a defect that says what to fix")
    subjects = {}
    for name in manifest["subjects"]:
        mine = {row_id: verdicts.get((row_id, name), {}).get("verdict", "missing") for row_id in rows}
        has_open = any(d["subject"] == name for d in open_defects)
        subjects[name] = {"result": "pass" if not has_open and all(x in ("pass", "not_applicable") for x in mine.values()) else "open",
                          "failing": sorted(k for k, x in mine.items() if x == "fail"),
                          "not_judged": sorted(k for k, x in mine.items() if x in ("not_judged", "missing")),
                          "structural_open": sorted(k for k, x in mine.items() if x == "fail" and rows[k].get("structural"))}
    failing = sorted({(k, n) for n, s in subjects.items() for k in s["failing"]})
    history = []
    for earlier in range(1, number):
        path = round_dir(loop, earlier) / "verdict.json"
        if path.is_file():
            history.append(read_json(path).get("failing_rows", []))
    stalled = 0
    if stall_rounds is not None and len(failing) == 1:      # unset is no limit; 0 is no further round for the last row
        stalled = 1
        for past in reversed(history):
            if past == [list(failing[0])]:
                stalled += 1
            else:
                break
    result = "invalid" if errors else "pass" if all(s["result"] == "pass" for s in subjects.values()) else "open"
    stop = None
    if result == "open" and number >= round_cap:
        stop = f"round cap {round_cap} reached: show the owner the best round with the failing rows named"
    elif result == "open" and stall_rounds is not None and stalled > stall_rounds:
        stop = f"one row has failed for {stalled} rounds (stall limit {stall_rounds}): show the owner the best round"
    verdict = {"schema_version": 1, "kind": "character-critique-verdict", "round": number, "critic": who, "result": result, "errors": errors,
               "subjects": subjects, "failing_rows": [list(k) for k in failing], "open_defects": open_defects, "closed_defects": closed,
               "next_defect_number": highest + 1, "stop": stop, "content_digest": manifest["content_digest"],
               "notes_for_owner": critic.get("notes_for_owner", []), "could_not_judge": critic.get("could_not_judge", [])}
    if not errors:
        write_json(root / "verdict.json", verdict)
    return verdict, errors


def status(loop):
    """Every checked round of a loop, and which one is best so far (fewest failing rows, then fewest not judged)."""
    rounds = []
    for path in sorted(Path(loop).glob("round*/verdict.json"), key=lambda p: int(p.parent.name[5:])):
        v = read_json(path)
        rounds.append({"round": v["round"], "result": v["result"], "failing": len(v["failing_rows"]),
                       "not_judged": sum(len(s["not_judged"]) for s in v["subjects"].values()),
                       "open_defects": len(v["open_defects"]), "stop": v["stop"],
                       "subjects": {n: s["result"] for n, s in v["subjects"].items()}})
    best = min(rounds, key=lambda r: (r["failing"], r["not_judged"], -r["round"]))["round"] if rounds else None
    return {"rounds": rounds, "best_round": best}
