"""The starter view plan and criteria for a human character. A game adopts both and rewords them."""

# Azimuth turns the camera round the character: 0 looks at the face, +90 at the character's left
# side, 180 at the back. Elevation raises the camera. "frame" is what the still must hold: the head
# and neck, the whole figure, the game's own usual camera ("play", at 1:1 game pixels), or the head
# from that same play distance through a long lens ("far"): whatever the game changes with distance
# (an outline of fixed width on screen, level of detail, mip levels) is then seen at close-up size,
# where a play still only shows it as a few pixels of noise.
# "light": key = the game's light from the camera's side, shadow = the same light from behind the
# far shoulder (the face mostly in shade), flat = the paint alone, unlit (lab evidence only).


def _view(view_id, frame, azimuth, elevation=0.0, light="key"):
    return {"id": view_id, "frame": frame, "azimuth_deg": azimuth, "elevation_deg": elevation, "light": light}


HUMAN_VIEWS = [
    _view("head_front", "head", 0),
    _view("head_q_left", "head", 40),
    _view("head_q_right", "head", -40),
    _view("head_side_left", "head", 90),
    _view("head_side_right", "head", -90),
    _view("head_back_q_left", "head", 140),
    _view("head_back_q_right", "head", -140),
    _view("head_back", "head", 180),
    _view("head_top", "head", 0, 60),
    _view("head_low", "head", 20, -30),
    _view("head_q_left_shadow", "head", 40, 0, "shadow"),
    _view("head_front_flat", "head", 0, 0, "flat"),
    _view("head_back_flat", "head", 180, 0, "flat"),
    _view("body_front", "body", 0),
    _view("body_q_left", "body", 40),
    _view("body_side_left", "body", 90),
    _view("body_back", "body", 180),
    _view("play_front", "play", 0),
    _view("play_back", "play", 180),
    _view("far_front", "far", 0, -8),
    _view("far_q_left", "far", 40, 10),
    _view("far_back", "far", 180, 12),
]

HEAD_ROUND = ["head_front", "head_q_left", "head_q_right", "head_side_left", "head_side_right",
              "head_back_q_left", "head_back_q_right", "head_back", "head_top"]
HEAD_FACE = ["head_front", "head_q_left", "head_q_right", "head_side_left", "head_side_right", "head_low"]
BODY = ["body_front", "body_q_left", "body_side_left", "body_back"]


def _row(row_id, title, pass_rule, views, references=(), structural=False, authoritative="engine", evidence=("still",)):
    return {"id": row_id, "title": title, "pass_rule": pass_rule, "reference_ids": list(references),
            "evidence": list(evidence), "authoritative": authoritative, "views": list(views), "structural": structural}


HUMAN_CRITERIA = [
    _row("H1", "Hair holds its shape from every side",
         "Seen from the front, both sides, both back quarters, the back and above, the hair is a set of deliberate "
         "shapes in the character's style. No view shows hair that is warped, stretched, shredded into slivers, "
         "collapsed flat or folded through itself, and the back and sides are as finished as the front.",
         HEAD_ROUND, structural=True),
    _row("H2", "Hair covers what it should",
         "No skin or scalp shows through holes or gaps in the hair, no bald patch sits where the style has hair, "
         "and the hairline is a clean edge, not a scatter of dots or a hard painted block.",
         HEAD_ROUND + ["head_front_flat", "head_back_flat"], structural=True),
    _row("H3", "No stray marks on the skin",
         "Skin carries only what belongs there. No blob of hair colour, shadow or ink sits on the neck, cheek, "
         "forehead or ear away from any feature, and no hair strand is painted across an eye or the mouth unless "
         "the concept shows it.",
         HEAD_FACE + ["head_back", "head_front_flat", "head_back_flat"], references=["concept"]),
    _row("H4", "No seams",
         "No line, tone step or mismatched strip runs where the texture or the mesh joins: down the back of the "
         "neck, across the scalp, under the jaw, or where the neck meets the body.",
         ["head_back", "head_back_q_left", "head_back_q_right", "head_low", "head_back_flat", "body_back"], structural=True),
    _row("H5", "The face is built, not pasted on",
         "Eyes are level, the same size and evenly placed about the centre line; nose and mouth sit on it. Brow, "
         "nose, lips and chin are shapes in the side view. Eyes, brows and mouth follow the surface as the head "
         "turns; they do not read as stickers on a flat mask, slide off their place, or smear along the jaw.",
         HEAD_FACE),
    _row("H6", "Proportions",
         "Head to body, neck width, eye line (about half the head's height), eye spacing (about one eye apart), "
         "ears between brow and nose base, and jaw width are believable for the character, or depart from that "
         "only where the concept does.",
         ["head_front", "head_side_left", "body_front", "body_side_left"], references=["concept"]),
    _row("H7", "Reads in light and in shade",
         "With the face turned from the light, the features stay readable and the head keeps its form; the shaded "
         "side is not one flat dark shape. Nothing painted into the skin fights the scene's light: no baked "
         "shadows, dark smudges under the eyes, or highlights that stay put as the light moves.",
         ["head_q_left", "head_q_left_shadow", "head_front", "head_front_flat"]),
    _row("H8", "Clean paint",
         "Skin and hair are free of scratch lines, smears, blotches, speckle and stepped colour patches that are "
         "not part of the game's style.",
         HEAD_FACE + ["head_front_flat"]),
    _row("H9", "Eyes",
         "Iris, white and lids line up on each eye, both eyes look the same way, and no eye paint sits off the "
         "eye. The gaze reads as the character's, not crossed, wall-eyed or blank.",
         ["head_front", "head_q_left", "head_q_right"]),
    _row("H10", "Head, neck and headwear sit together",
         "The neck meets the body with no gap and no tone jump. Hats, hoods, bands and jewellery sit on the head: "
         "they neither float off it nor cut through the face or swallow the hair in a way the concept does not show.",
         ["head_front", "head_side_left", "head_back", "body_front", "body_back"], references=["concept"], structural=True),
    _row("H11", "It is the character that was asked for",
         "Beside the concept and the written intent, this is plainly the same person: apparent age and gender "
         "presentation, skin tone, hair style and colour, build, signature items and attitude. Name each drift "
         "from the concept; a drift the intent text asks for is not a defect.",
         ["head_front", "head_q_left", "body_front"], references=["concept", "intent"], authoritative="either"),
    _row("H12", "Reads at play distance",
         "From the game's usual camera, at game pixels, the head and hair are a clear shape, the character can be "
         "told from the others in its roster, and no defect from the rows above is visible. Through a long lens "
         "from that same distance (far_*), the face is still a face: the outline and the far level of detail do "
         "not swallow the eyes, nose or mouth, draw wedges or scribbles over the skin, or break the hair into noise.",
         ["play_front", "play_back", "far_front", "far_q_left", "far_back"]),
    _row("H14", "Joined parts are drawn as one",
         "Where two parts of one thing meet, the drawing carries across the join: a hair cap or shell and the locks "
         "that hang from it, the fringe and the crown, hair under headwear and hair below it, painted detail beside "
         "modelled detail of the same material. Either side of the join the shapes have the same scale and the same "
         "direction of flow, the same tones and the same outline. It fails where broad flat patches turn into fine "
         "strands along a band, where highlights or streaks stop short at a join, where one part carries an outline "
         "and its neighbour none, or where the texture's grain changes size. Name the join and what changes across it.",
         HEAD_ROUND + ["head_back_flat", "body_back", "far_back"], structural=True),
    _row("H15", "Hair reads as hair of its kind",
         "Close up, the hair's surface is drawn as hair of the kind the concept shows. Straight hair is locks and "
         "strands that run from the crown or parting to the tips; wavy hair is locks that bend; curls and coils are "
         "clumps of turns with shade between the clumps and light on each turn. Tone changes follow the flow or the "
         "clumps, and the light tones sit where the scene's light would catch the form. It fails where the surface "
         "reads as another material: flat spots or camouflage patches on a dark mass, a painted helmet, blobs that "
         "belong to no lock or curl, highlights scattered evenly whatever the form, or one tone with no structure. "
         "Name the kind of hair the concept shows and what the surface reads as instead.",
         HEAD_ROUND + ["head_q_left_shadow", "head_front_flat", "head_back_flat", "far_back"], references=["concept"],
         structural=True),
]

# H14 and H15 are numbered after the baseline row (H13) because they were added after it; ids are never reused.
# A loop can clear its rows by making a character worse: smears cured by repainting the face flat, holes in the hair
# cured by swapping it for simpler shapes. Each row above is then cleaner and the character is gone, and no row above
# asks. When the character existed before the loop and its owner likes it, each subject carries a "baseline" reference
# (the model as it stood before the loop) and this row holds every round to it.
HUMAN_BASELINE = _row(
    "H13", "Nothing lost against the baseline",
    "Beside the baseline, the candidate is at least as human, as expressive and as much the same person. The face "
    "keeps its shading and form, the features their drawing and the expression its force; the hair keeps its shapes "
    "and character. A face that has become flatter, blander, more generic or less like the baseline fails, and so "
    "does hair swapped for simpler shapes, even where the change cures a defect in another row. A flaw the baseline "
    "already has is judged in its own row, not here. Name each thing that was lost.",
    ["head_front", "head_q_left", "head_side_left", "head_back", "far_front"], references=["baseline"], structural=True)

KINDS = {"human": (HUMAN_VIEWS, HUMAN_CRITERIA, HUMAN_BASELINE)}


def views(kind):
    return {"schema_version": 1, "kind": kind, "views": [dict(v) for v in KINDS[kind][0]]}


def criteria(kind, baseline=False):
    """The starter rows; with `baseline`, also the row that holds each round to the model the loop started from."""
    rows = [*KINDS[kind][1], *([KINDS[kind][2]] if baseline else [])]
    return {"schema_version": 1, "kind": kind, "criteria": [dict(r) for r in rows]}
