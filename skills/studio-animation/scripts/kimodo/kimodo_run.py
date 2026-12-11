"""Text-to-motion takes with NVIDIA Kimodo (github.com/nv-tlabs/kimodo), CPU or GPU.

python -I kimodo_run.py <takes.json> <out dir> [--steps 100] [--only name,name]

takes.json: [{"name": "idle_relaxed", "prompt": "a person stands ...", "duration": 4,
              "samples": 4, "seed": 1}, ...]
"prompt" may be a list (a timeline: one segment per sentence) with "duration" a list too.

Two stages so a 16 GB-RAM box (plus swap) can run it: every prompt is first encoded by the
Llama-3-8B text model (LLM2Vec, gated on Hugging Face; download it once with the owner's read-only
token, then run with HF_HUB_OFFLINE=1), cached in <out>/text_cache.pt, and that model is freed;
then the Kimodo-SOMA-RP model makes the takes. Output: <out>/<name>_<take>.npz (Kimodo's own NPZ:
local_rot_mats, root_positions, posed_joints ...) plus fps, prompt and model name.

Model: Kimodo-SOMA-RP-v1.2 only (NVIDIA Open Model License: commercial use allowed, NVIDIA claims no
ownership of outputs). Never the SMPL-X variant (R&D license, not for commercial use).
See ../../references/human/kimodo.md.
"""
import argparse, gc, json, os, re, sys, time

MODEL = "Kimodo-SOMA-RP-v1.2"
NAME = re.compile(r"^[A-Za-z0-9_-]+$")


def check_spec(spec):
    """Problems with a takes file, as a list of strings (empty when it is usable)."""
    errors, seen = [], set()
    if not isinstance(spec, list) or not spec:
        return ["the takes file must be a non-empty JSON list"]
    for i, e in enumerate(spec):
        where = f"entry {i}"
        if not isinstance(e, dict):
            errors.append(f"{where}: not an object"); continue
        name = e.get("name")
        if not isinstance(name, str) or not NAME.match(name):
            errors.append(f"{where}: name must be letters, digits, _ or -")
        elif name in seen:
            errors.append(f"{where}: duplicate name {name}")
        else:
            seen.add(name); where = name
        prompt = e.get("prompt")
        prompts = prompt if isinstance(prompt, list) else [prompt]
        if not prompts or not all(isinstance(t, str) and t.strip() for t in prompts):
            errors.append(f"{where}: prompt must be a sentence or a list of sentences")
        dur = e.get("duration", 4)
        durs = dur if isinstance(dur, list) else [dur] * len(prompts)
        if len(durs) != len(prompts):
            errors.append(f"{where}: {len(prompts)} sentences but {len(durs)} durations")
        elif not all(isinstance(d, (int, float)) and not isinstance(d, bool) and 0 < d <= 10 for d in durs):
            errors.append(f"{where}: each duration must be a number of seconds in (0, 10]")
        samples = e.get("samples", 4)
        if not isinstance(samples, int) or isinstance(samples, bool) or samples < 1:
            errors.append(f"{where}: samples must be a positive whole number")
        seed = e.get("seed", 1)
        if not isinstance(seed, int) or isinstance(seed, bool):
            errors.append(f"{where}: seed must be a whole number")
    return errors


def texts_of(e):
    """The prompt(s) as the model will see them (it sanitizes before asking the text model)."""
    from kimodo.sanitize import sanitize_text
    return [sanitize_text(t) for t in (e["prompt"] if isinstance(e["prompt"], list) else [e["prompt"]])]


def encoder_settings():
    from kimodo.model.load_model import TEXT_ENCODER_PRESETS
    kw = dict(TEXT_ENCODER_PRESETS["llm2vec"]["kwargs"])
    kw["device"] = os.environ.get("TEXT_ENCODER_DEVICE", "cpu")
    # The cache is only valid for the text model that filled it.
    key = f"{kw['base_model_name_or_path']}|{kw['peft_model_name_or_path']}|{kw['dtype']}"
    return kw, key


def encode(texts, cache_path):
    import torch
    kw, key = encoder_settings()
    cache = torch.load(cache_path) if os.path.exists(cache_path) else {}
    if cache.get("__encoder__") != key:
        cache = {"__encoder__": key}
    todo = [t for t in dict.fromkeys(texts) if t not in cache]
    if todo:
        from kimodo.model.llm2vec.llm2vec_wrapper import LLM2VecEncoder
        t0 = time.time(); enc = LLM2VecEncoder(**kw); print(f"text model loaded in {time.time()-t0:.0f} s", flush=True)
        for t in todo:
            t0 = time.time(); emb, _ = enc(t); cache[t] = emb.float().cpu()
            print(f"encoded in {time.time()-t0:.0f} s: {t}", flush=True)
            torch.save(cache, cache_path)
        del enc; gc.collect()
    return cache


class CachedEncoder:
    """Stands in for the text model: hands back the embeddings computed in stage one."""
    def __init__(self, cache): self.cache = cache
    def __call__(self, texts):
        import torch
        from kimodo.sanitize import sanitize_text
        one = isinstance(texts, str); texts = [texts] if one else texts
        embs = [self.cache[t] if t in self.cache else self.cache[sanitize_text(t)] for t in texts]
        out = torch.stack(embs)[:, None] if embs[0].dim() == 1 else torch.stack(embs)
        out = out.reshape(len(texts), 1, -1)
        return (out[0], 1) if one else (out, [1] * len(texts))
    def to(self, *a, **k): return self
    def eval(self): return self


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("out")
    ap.add_argument("--steps", type=int, default=100)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    errors = check_spec(spec)
    if a.steps < 1:
        errors.append("--steps must be positive")
    if a.only:
        keep = set(a.only.split(","))
        missing = keep - {e.get("name") for e in spec if isinstance(e, dict)}
        if missing:
            errors.append("--only names not in the takes file: " + ", ".join(sorted(missing)))
        spec = [e for e in spec if isinstance(e, dict) and e.get("name") in keep]
    if errors:
        print("takes file problems:\n  " + "\n  ".join(errors), file=sys.stderr)
        return 2
    import numpy as np
    import torch
    os.makedirs(a.out, exist_ok=True)
    cache = encode([t for e in spec for t in texts_of(e)], os.path.join(a.out, "text_cache.pt"))
    from kimodo.model.load_model import load_model
    from kimodo.tools import seed_everything
    torch.set_num_threads(os.cpu_count())
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_model(MODEL, device=device, text_encoder=CachedEncoder(cache))
    for e in spec:
        texts = texts_of(e)
        dur = e.get("duration", 4); dur = dur if isinstance(dur, list) else [dur] * len(texts)
        frames = [max(1, int(float(d) * model.fps)) for d in dur]
        seed_everything(e.get("seed", 1))
        t0 = time.time()
        out = model(texts, frames, constraint_lst=[], num_denoising_steps=a.steps,
                    num_samples=e.get("samples", 4), multi_prompt=True, post_processing=True, return_numpy=True)
        n = out["posed_joints"].shape[0]
        for i in range(n):
            one = {k: (v[i] if hasattr(v, "shape") and v.ndim > 0 and v.shape[0] == n else v) for k, v in out.items()}
            np.savez(os.path.join(a.out, f"{e['name']}_{i}.npz"), fps=model.fps, prompt=json.dumps(texts),
                     model=MODEL, seed=e.get("seed", 1), steps=a.steps, **one)
        print(f"{e['name']}: {n} takes, {sum(frames)} frames, {time.time()-t0:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
