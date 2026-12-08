"""跑联合拟合（look_joint），与链式贪心（params/）逐卷对比，按内层留出集取优，写 params_best/。"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import em102_looks as E          # noqa: E402
import look_joint as J           # noqa: E402

OUT = E.OUT
BEST = os.path.join(OUT, "params_best")


def to_model(m):
    return {"matrix": np.asarray(m["M"], float),
            "tone": np.asarray(m["tone"], float),
            "cb_x": np.asarray(m["cbx"], float), "cb_g": np.asarray(m["cbg"], float),
            "cr_x": np.asarray(m["crx"], float), "cr_g": np.asarray(m["crg"], float),
            "six_g": np.asarray(m["six_g"], float), "six_d": np.asarray(m["six_d"], float)}


def score(model, src, tgt):
    return float(np.mean([np.mean(E.de00(E.apply_look(model, s)[::2, ::2], t[::2, ::2]))
                          for s, t in zip(src, tgt)]))


def main():
    os.makedirs(BEST, exist_ok=True)
    fs = E.scenes()
    val_idx = set(range(len(fs))[2::3])
    train = [f for i, f in enumerate(fs) if i not in val_idx]
    valid = [f for i, f in enumerate(fs) if i in val_idx]
    inner = [i for i in range(len(train)) if i % 3 == 1]
    outer = [i for i in range(len(train)) if i % 3 != 1]

    src_tr = [E.load_img(f, E.FIT_EDGE)[1] for f in train]
    src_va = [E.load_img(f, E.FIT_EDGE)[1] for f in valid]
    s_out = [src_tr[i] for i in outer]
    s_in = [src_tr[i] for i in inner]

    rows = []
    for fam, name, slug, (kind, path) in E.looks():
        fn = E.make_lut_fn(kind, path)
        t_out = [fn(s) for s in s_out]
        t_in = [fn(s) for s in s_in]
        t_va = [fn(s) for s in src_va]

        t0 = time.time()
        m, _ = J.fit_joint(s_out, t_out, s_in, t_in, rounds=4)
        jm = to_model(m)
        j_in, j_va = score(jm, s_in, t_in), score(jm, src_va, t_va)

        zp = os.path.join(OUT, "params", slug + ".npz")
        z = np.load(zp)
        gm = {k: z[k] for k in z.files}
        for k in ("six_g", "six_d"):
            if k not in gm:
                gm[k] = np.zeros(6)
        g_in, g_va = score(gm, s_in, t_in), score(gm, src_va, t_va)

        use_joint = j_in < g_in - 1e-3
        rows.append({"slug": slug, "brand": fam, "name": name,
                     "greedy_in": round(g_in, 3), "joint_in": round(j_in, 3),
                     "greedy_val": round(g_va, 3), "joint_val": round(j_va, 3),
                     "chosen": "joint" if use_joint else "greedy"})
        print("%-28s greedy in %.2f val %.2f | joint in %.2f val %.2f -> %s (%.0fs)"
              % (slug, g_in, g_va, j_in, j_va, "joint" if use_joint else "greedy",
                 time.time() - t0), flush=True)

        pick = jm if use_joint else gm
        np.savez(os.path.join(BEST, slug + ".npz"), **pick)
        meta = {"family": fam, "name": name, "slug": slug, "lut": path, "kind": kind,
                "fit": "joint" if use_joint else "greedy",
                "eval_val": round(j_va if use_joint else g_va, 3),
                "six_on": bool(np.any(np.asarray(pick["six_g"]) != 0))}
        json.dump(meta, open(os.path.join(BEST, slug + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)

    json.dump(rows, open(os.path.join(OUT, "joint_compare.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("done ->", BEST)


if __name__ == "__main__":
    main()
