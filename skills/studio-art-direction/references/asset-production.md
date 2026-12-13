# Asset families and handoff

Adapted from `create-game-assets/SKILL.md` in awesome-gamedev-agent-skills at revision `7110607ab816ece9669274bc84937857a8819796`. Copyright 2026 Abhishek Barali and contributors; Apache-2.0. See [license](../../../third_party/gamedev-skills/LICENSE) and [NOTICE](../../../third_party/gamedev-skills/NOTICE).

Write an asset brief before generating a family: gameplay role, theme, silhouette, dimensions, palette, material treatment, camera distance, expected animation/collision and export target. Prototype one representative asset and inspect it inside the game before expanding the set. Consistency needs an explicit family contract and a comparison at actual play scale.

Keep source files, runtime exports and a manifest together. Name each variant deliberately, retain provenance, and record dimensions/pivot/material/texture expectations. Check that the engine imported the file, uses the intended material treatment and presents a readable silhouette under scene lighting. An attractive generation is an input to that process.

Studio adaptation: broad tool/engine routers, image-generation command assumptions and external skill links have been removed. The local [art-direction entrypoint](../SKILL.md), [asset template](../../../templates/asset.json), [Blender route](../../studio-blender/SKILL.md) and [Godot route](../../studio-godot/SKILL.md) are the complete reference closure. No upstream script is required at runtime.

## The decision before expansion

Build one representative of each distinct family, not a collection of variants. Compare reference and candidate at both close and normal play scale using named camera/FOV, lighting and exact source/export identities. Record the visible difference, chosen correction, deliberate simplifications, and whether the remaining uncertainty permits replication. Include comparison capture hashes and the source owner in the existing asset/work record. A successful export or number of variants cannot substitute for this decision.

In an authorized unattended run, make a provisional choice and explain it; do not invent a required user gate. If the specimen still fails its intended silhouette/material reading, correct that specimen before expanding. Retain the chosen editable source, parameter ranges and authored overrides when multiplying it. A terrain change invalidates earlier contact evidence: use [complete support contact](../../../references/source-and-contact.md).

Worked original example: a porous sea plant reads as a solid paddle at the play camera. Compare one branched specimen with one perforated specimen in the same light; choose branching if its gaps survive that view, retain broad color bands, and defer tiny pores. Record that rationale and the two captures before producing size variants. This is an illustrative decision, not measured artistic acceptance.

Worked-decision method: [Kate Compton, So you want to build a generator](https://www.galaxykate.com/blog/generator.html). The sea-plant example is an original proposed application, not observed artistic validation.

## Collision fits the mesh, and destruction is planned with the asset (2026-12-13)

Every world asset a player can touch ships with collision built alongside its mesh, in the same change, and it fits **both ways**:

- **No air:** no solid surface sits more than a small gap (about 0.4 m at human scale) off a drawn surface. A grapple, tether or foot must never catch open air. One box round a shape that is not a box (trunk, stump, root flare, arch, cut notch, broken top, roof edge) is the usual cause: split it into parts, use convex hulls per part, or trim it.
- **No ghosts:** surfaces that look solid collide over nearly all of their area (95% is a good bar). Leaves, water, cloth, glass and far backdrops are drawn-only on purpose and are listed as such.
- **After every state change:** the same holds after the asset breaks, peels, topples, collapses and settles, and after rubble is carried and laid down.

Check it with an automated probe on every map or level the asset is placed on, not only the one it was made for: fire rays at each collision body and flag hits with nothing drawn nearby (air), and sample drawn surfaces for missing collision (ghosts). Keep a per-map baseline that only goes down. A level the probe does not cover cannot claim a pass.

If the game has destruction, plan it in the asset brief before the first build: what breaks, into what, how it falls (whole topple, collapse, peel), what it can knock over (domino chains), and how pieces are carried. Hold every new map to the destruction level of the best existing one, keep competitive maps symmetric, and put new destruction mechanics behind toggles that default on.
