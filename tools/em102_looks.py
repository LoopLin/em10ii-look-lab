"""EM102 样本 → 胶片 look 拟合 + 对比图。

取样：photos/EM102/vivid/*.jpg（相机 Vivid 直出，sRGB/Rec709 显示编码）。
目标：官方/第三方 LUT 作用在同一张图上的结果。
  - Fuji .cube：输入域是**线性光**（lut_fit.py 已验证），所以 sRGB→线性→查表→线性→sRGB。
  - Kodak Hald PNG：sRGB 进 sRGB 出，直接查表（先降采样到 64³）。

拟合只用机内能写的参数：3×3 矩阵 + 256 点亮度曲线 + Cb/Cr 两条 16 点折线。
不用 HSL / 12 区 / 六轴。

用法：
    python tools/em102_looks.py fit            # 拟合全部 look，写 params/*.json
    python tools/em102_looks.py render         # 出对比图
    python tools/em102_looks.py all
"""
from __future__ import annotations
import json, math, os, sys, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lut_analyze import parse_cube, apply_lut

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "photos", "EM102", "vivid")
OUT = os.path.join(ROOT, "build", "em102_looks")
# Point these at your own copies of the cube/Hald LUTs; nothing is shipped with this repo.
FUJI = os.environ.get("FUJI_LUT_DIR") or os.path.join(ROOT, ".tmp", "fujilut", "cube lut")
KODAK = os.environ.get("KODAK_LUT_DIR") or os.path.join(ROOT, ".tmp", "kodaklut")

FIT_EDGE = 480
VIEW_EDGE = 760


# ---------------------------------------------------------------- colour helpers
def eotf(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def oetf(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def rgb2ycc(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (0.299 * r + 0.587 * g + 0.114 * b,
            -0.168736 * r - 0.331264 * g + 0.5 * b,
            0.5 * r - 0.418688 * g - 0.081312 * b)


def ycc2rgb(y, cb, cr):
    r = y + 1.402 * cr
    g = y - 0.344136 * cb - 0.714136 * cr
    b = y + 1.772 * cb
    return np.clip(np.stack([r, g, b], -1), 0.0, 1.0)


def lab(rgb):
    c = np.clip(rgb, 0, 1)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16,
                     500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], -1)


def de00(a, b):
    la, lb_ = lab(a), lab(b)
    L1, a1, b1 = la[..., 0], la[..., 1], la[..., 2]
    L2, a2, b2 = lb_[..., 0], lb_[..., 1], lb_[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cm = 0.5 * (C1 + C2)
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25.0 ** 7)))
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1 = np.degrees(np.arctan2(b1, a1p)) % 360
    h2 = np.degrees(np.arctan2(b2, a2p)) % 360
    dLp = L2 - L1
    dCp = C2p - C1p
    dhp = np.where(np.abs(h2 - h1) <= 180, h2 - h1,
                   np.where(h2 - h1 > 180, h2 - h1 - 360, h2 - h1 + 360))
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dhp / 2))
    Lpm, Cpm = 0.5 * (L1 + L2), 0.5 * (C1p + C2p)
    hpm = np.where(np.abs(h1 - h2) <= 180, 0.5 * (h1 + h2),
                   np.where(h1 + h2 < 360, 0.5 * (h1 + h2 + 360), 0.5 * (h1 + h2 - 360)))
    T = (1 - 0.17 * np.cos(np.radians(hpm - 30)) + 0.24 * np.cos(np.radians(2 * hpm))
         + 0.32 * np.cos(np.radians(3 * hpm + 6)) - 0.20 * np.cos(np.radians(4 * hpm - 63)))
    SL = 1 + 0.015 * (Lpm - 50) ** 2 / np.sqrt(20 + (Lpm - 50) ** 2)
    SC = 1 + 0.045 * Cpm
    SH = 1 + 0.015 * Cpm * T
    RT = (-2 * np.sqrt(Cpm ** 7 / (Cpm ** 7 + 25.0 ** 7))
          * np.sin(np.radians(60 * np.exp(-(((hpm - 275) / 25) ** 2)))))
    return np.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2
                   + RT * (dCp / SC) * (dHp / SH))


# ---------------------------------------------------------------- LUT loaders
def load_cube(path):
    """Fuji .cube → (lut in linear light, size). lut indexed [r,g,b]."""
    lut, size = parse_cube(path)
    return lut.astype(np.float64), size


def hald_to_cube(path, size=64):
    """.png Hald CLUT（sRGB 进/出）→ 降采样成 size³ 表，索引 [r,g,b]。"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    lvl = int(round(w ** (2.0 / 3.0)))
    flat = np.asarray(im, dtype=np.float32).reshape(-1, 3) / 255.0
    assert flat.shape[0] == lvl ** 3, (path, w, flat.shape)
    # 实测：沿首行 255 步 R 就到最大 → R 变化最快，即 index = b*L² + g*L + r。
    # reshape 后轴序是 (b,g,r)，转成 apply_lut 要的 (r,g,b)。
    lut = flat.reshape(lvl, lvl, lvl, 3).transpose(2, 1, 0, 3)
    if lvl == size:
        return lut.astype(np.float64), size

    g = (np.arange(size, dtype=np.float64) / (size - 1)).astype(np.float32)
    gr, gg, gb = np.meshgrid(g, g, g, indexing="ij")
    grid = np.stack([gr, gg, gb], -1).reshape(-1, 3)
    out = np.empty((grid.shape[0], 3), dtype=np.float32)
    step = 1 << 20
    for i in range(0, grid.shape[0], step):
        out[i:i + step] = apply_lut(lut, lvl, grid[i:i + step])
    return out.reshape(size, size, size, 3).astype(np.float64), size


def apply_linear_cube(lut, size, disp):
    """线性光域的 cube：sRGB 解码 → 查表 → sRGB 编码。"""
    return oetf(apply_lut(lut, size, eotf(disp)))


def apply_display_cube(lut, size, disp):
    return np.clip(apply_lut(lut, size, np.clip(disp, 0, 1)), 0, 1)




# ---------------------------------------------------------------- six-axis
# 六轴（标准档 A 组，真机验证是活的）：6 个色相带 R/Y/G/C/B/M，
# 每带一个饱和度增益 + 一个色相旋转，三角权重（±60°，权重和为 1）。
SIX_CENTERS = (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)


def six_basis(hue):
    """hue: degrees → (N,6) 三角权重。"""
    d = np.abs((hue[..., None] - np.array(SIX_CENTERS) + 180.0) % 360.0 - 180.0)
    return np.clip(1.0 - d / 60.0, 0.0, 1.0)


def fit_six(hue, chroma, hue_t, chroma_t, ridge=1.0):
    """拟合 6 个增益与 6 个旋转（度）。

    只用中高饱和像素、并按色度加权——近中性像素的 C_t/C_s 会爆掉，等权最小二乘会被它们拖死
    （这正是第一版"14 款六轴无效"的原因）。
    """
    m = chroma > 0.03
    if m.sum() < 2000:
        return np.zeros(6), np.zeros(6)
    B = six_basis(hue[m])
    w = np.clip(chroma[m], 0.0, None)
    gain = (chroma_t[m] - chroma[m]) / np.maximum(chroma[m], 1e-3)
    dhue = (hue_t[m] - hue[m] + 180.0) % 360.0 - 180.0
    A = (B * w[:, None]).T @ B + ridge * np.eye(6)
    g = np.linalg.solve(A, (B * w[:, None]).T @ gain)
    d = np.linalg.solve(A, (B * w[:, None]).T @ dhue)
    return np.clip(g, -1.0, 3.0), np.clip(d, -45.0, 45.0)


def apply_six(hue, chroma, g, d):
    w = six_basis(hue)
    return hue + w @ d, np.maximum(chroma * (1.0 + w @ g), 0.0)

# ---------------------------------------------------------------- model
def fit_tone(x, y, knots=256):
    """单调曲线 y=f(x)，x/y 都是 0..1。分箱中位数 + 累积取大。"""
    order = np.argsort(x)
    x, y = x[order], y[order]
    edges = np.linspace(0, 1, knots + 1)
    xs = (edges[:-1] + edges[1:]) * 0.5
    ys = np.empty(knots)
    for i in range(knots):
        lo, hi = edges[i], edges[i + 1]
        m = (x >= lo) & (x < hi)
        if m.sum() >= 8:
            ys[i] = np.median(y[m])
        else:
            ys[i] = np.nan
    ok = ~np.isnan(ys)
    if ok.sum() < 4:
        return np.linspace(0, 1, knots)
    ys = np.interp(xs, xs[ok], ys[ok])
    return np.maximum.accumulate(ys)


def apply_tone(curve, x):
    xs = np.linspace(0, 1, len(curve))
    return np.interp(np.clip(x, 0, 1), xs, curve)


def fit_gain(val, gain, knots=16):
    """折线：gain 作为 val 的函数（相机 Cb/Cr 折线就是这种形状）。"""
    xs = np.linspace(-0.5, 0.5, knots) if val.min() < 0 else np.linspace(0, 1, knots)
    gs = np.empty(knots)
    for i, x in enumerate(xs):
        half = (xs[1] - xs[0]) * 0.75
        m = np.abs(val - x) <= half
        gs[i] = np.median(gain[m]) if m.sum() >= 50 else np.nan
    ok = ~np.isnan(gs)
    gs = np.interp(xs, xs[ok], gs[ok]) if ok.sum() >= 2 else np.ones(knots)
    return xs, gs


def apply_gain(xs, gs, val):
    return np.interp(val, xs, gs)


def fit_look(src_list, tgt_list, rounds=2, use_six=True):
    """返回 dict：matrix(3x3 行和 1) / tone(256) / cb(16x2) / cr(16x2)。"""
    ss = np.concatenate([s.reshape(-1, 3) for s in src_list], 0)
    tt = np.concatenate([t.reshape(-1, 3) for t in tgt_list], 0)

    M = np.eye(3)
    tone = np.linspace(0, 1, 256)
    for _ in range(rounds):
        lin_s = eotf(ss) @ M.T
        d1 = oetf(np.clip(lin_s, 0, 1))
        y1, cb1, cr1 = rgb2ycc(d1)
        yt, cbt, crt = rgb2ycc(tt)
        tone = fit_tone(y1, yt)
        y2 = apply_tone(tone, y1)
        d2 = ycc2rgb(y2, cb1, cr1)
        # 矩阵：线性域最小二乘，按行归一到 1（保持白点）
        ls, lt = eotf(ss), eotf(tt)
        M = np.empty((3, 3))
        for c in range(3):
            coef, *_ = np.linalg.lstsq(ls, lt[:, c], rcond=None)
            M[c] = coef
        M /= M.sum(axis=1, keepdims=True)

    # 色度增益（在 tone 之后）
    lin_s = eotf(ss) @ M.T
    d1 = oetf(np.clip(lin_s, 0, 1))
    y1, cb1, cr1 = rgb2ycc(d1)
    yt, cbt, crt = rgb2ycc(tt)
    y2 = apply_tone(tone, y1)
    d2 = ycc2rgb(y2, cb1, cr1)
    _, cb2, cr2 = rgb2ycc(d2)
    gb = np.where(np.abs(cb2) > 1e-4, cbt / np.where(np.abs(cb2) > 1e-4, cb2, 1), 1.0)
    gr = np.where(np.abs(cr2) > 1e-4, crt / np.where(np.abs(cr2) > 1e-4, cr2, 1), 1.0)
    cbx, cbg = fit_gain(cb2, np.clip(gb, 0.2, 3.0))
    crx, crg = fit_gain(cr2, np.clip(gr, 0.2, 3.0))
    model = {"matrix": M, "tone": tone,
             "cb_x": cbx, "cb_g": cbg, "cr_x": crx, "cr_g": crg}

    if not use_six:
        return model
    # 六轴：在 chroma 之后拟合残差
    sub = slice(None, None, 2)
    h2 = np.degrees(np.arctan2(cr2, cb2))[sub]
    c2 = np.hypot(cb2, cr2)[sub]
    ht = np.degrees(np.arctan2(crt, cbt))[sub]
    ct = np.hypot(cbt, crt)[sub]
    g6, d6 = fit_six(h2, c2, ht, ct)
    model["six_g"], model["six_d"] = g6, d6

    return model


def apply_look(model, disp):
    lin = eotf(disp) @ model["matrix"].T
    d1 = oetf(np.clip(lin, 0, 1))
    y, cb, cr = rgb2ycc(d1)
    y = apply_tone(model["tone"], y)
    cb = cb * apply_gain(model["cb_x"], model["cb_g"], cb)
    cr = cr * apply_gain(model["cr_x"], model["cr_g"], cr)
    if "six_g" in model:
        hue = np.degrees(np.arctan2(cr, cb))
        chroma = np.hypot(cb, cr)
        hue, chroma = apply_six(hue, chroma, model["six_g"], model["six_d"])
        rad = np.radians(hue)
        cb = chroma * np.cos(rad)
        cr = chroma * np.sin(rad)
    return ycc2rgb(y, cb, cr)


# ---------------------------------------------------------------- io
def load_img(path, edge):
    im = Image.open(path).convert("RGB")
    im.thumbnail((edge, edge), Image.LANCZOS)
    return im, np.asarray(im, dtype=np.float64) / 255.0


def scenes():
    files = sorted(glob.glob(os.path.join(SRC, "*.jpg")))
    files = [f for f in files if not os.path.basename(f).upper().startswith("PB24")]
    return files


def looks():
    out = []
    for p in sorted(glob.glob(os.path.join(FUJI, "*_sRGB.cube"))):
        name = os.path.basename(p).replace("_sRGB.cube", "")
        slug = "fuji_" + name.replace(" ", "_")
        out.append(("fuji", name, slug, ("cube", p)))
    for p in sorted(glob.glob(os.path.join(KODAK, "*.png"))):
        name = os.path.basename(p).replace(".png", "")
        slug = "kodak_" + name.replace(" ", "_")
        out.append(("kodak", name, slug, ("hald", p)))
    return out


def make_lut_fn(kind, path):
    if kind == "cube":
        lut, size = load_cube(path)
        return lambda d: apply_linear_cube(lut, size, d)
    lut, size = hald_to_cube(path)
    return lambda d: apply_display_cube(lut, size, d)


def font(sz):
    for p in ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def cmd_fit():
    os.makedirs(os.path.join(OUT, "params"), exist_ok=True)
    fs = scenes()
    val_idx = set(range(len(fs))[2::3])
    train = [f for i, f in enumerate(fs) if i not in val_idx]
    valid = [f for i, f in enumerate(fs) if i in val_idx]
    print(f"scenes {len(fs)} train {len(train)} valid {len(valid)}")

    src_tr = [load_img(f, FIT_EDGE)[1] for f in train]
    src_va = [load_img(f, FIT_EDGE)[1] for f in valid]

    rows = []
    for fam, name, slug, (kind, path) in looks():
        fn = make_lut_fn(kind, path)
        tgt_tr = [fn(s) for s in src_tr]
        inner = [i for i in range(len(src_tr)) if i % 3 == 1]
        outer = [i for i in range(len(src_tr)) if i % 3 != 1]
        m0 = fit_look([src_tr[i] for i in outer], [tgt_tr[i] for i in outer], use_six=False)
        m1 = fit_look([src_tr[i] for i in outer], [tgt_tr[i] for i in outer], use_six=True)
        e0 = np.mean([np.mean(de00(apply_look(m0, src_tr[i])[::2, ::2], tgt_tr[i][::2, ::2]))
                      for i in inner])
        e1 = np.mean([np.mean(de00(apply_look(m1, src_tr[i])[::2, ::2], tgt_tr[i][::2, ::2]))
                      for i in inner])
        use_six = bool(e1 < e0 - 0.02)
        model = fit_look(src_tr, tgt_tr, use_six=use_six)
        errs = []
        for s in src_va:
            t = fn(s)
            p = apply_look(model, s)
            e = de00(p[::2, ::2], t[::2, ::2])
            errs.append(float(np.mean(e)))
        # 训练集误差也记一笔
        tr_err = []
        for s, t in zip(src_tr, tgt_tr):
            p = apply_look(model, s)
            tr_err.append(float(np.mean(de00(p[::2, ::2], t[::2, ::2]))))
        row = dict(family=fam, name=name, slug=slug, six=bool(use_six),
                   inner_no_six=float(e0), inner_six=float(e1),
                   train_mean=float(np.mean(tr_err)),
                   val_mean=float(np.mean(errs)),
                   val_p90=float(np.percentile(errs, 90)))
        rows.append(row)
        extra = {}
        if "six_g" in model:
            extra = dict(six_g=model["six_g"], six_d=model["six_d"])
        np.savez(os.path.join(OUT, "params", slug + ".npz"),
                 matrix=model["matrix"], tone=model["tone"],
                 cb_x=model["cb_x"], cb_g=model["cb_g"],
                 cr_x=model["cr_x"], cr_g=model["cr_g"], **extra)
        with open(os.path.join(OUT, "params", slug + ".json"), "w", encoding="utf-8") as fh:
            json.dump(dict(family=fam, name=name,
                           matrix_q8=np.round(model["matrix"] * 256).astype(int).tolist(),
                           tone256=np.round(model["tone"] * 1023).astype(int).tolist(),
                           cb=[[round(float(x), 4), round(float(g), 4)]
                               for x, g in zip(model["cb_x"], model["cb_g"])],
                           cr=[[round(float(x), 4), round(float(g), 4)]
                               for x, g in zip(model["cr_x"], model["cr_g"])]), fh)
        print(f"  {fam:5s} {name:28s} train {row['train_mean']:5.2f}  val {row['val_mean']:5.2f}")
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)
    print("wrote", os.path.join(OUT, "summary.json"))


def cmd_render():
    fs = scenes()
    val = [f for i, f in enumerate(fs) if i % 3 == 2][:6]
    print("render scenes:", [os.path.basename(f) for f in val])
    pdir = os.environ.get("PARAMS_DIR") or os.path.join(OUT, "params")
    for fam, name, slug, (kind, path) in looks():
        d = os.path.join(OUT, fam, slug)
        os.makedirs(d, exist_ok=True)
        fn = make_lut_fn(kind, path)
        z = np.load(os.path.join(pdir, slug + ".npz"))
        model = {k: z[k] for k in z.files}
        for f in val:
            im, src = load_img(f, VIEW_EDGE)
            tgt = fn(src)
            sim = apply_look(model, src)
            err = float(np.mean(de00(sim[::2, ::2], tgt[::2, ::2])))
            w, h = im.size
            sheet = Image.new("RGB", (w * 2 + 10, h + 26), (18, 18, 18))
            sheet.paste(Image.fromarray(np.clip(tgt * 255, 0, 255).astype(np.uint8)), (0, 26))
            sheet.paste(Image.fromarray(np.clip(sim * 255, 0, 255).astype(np.uint8)), (w + 10, 26))
            dr = ImageDraw.Draw(sheet)
            fnt = font(15)
            dr.text((6, 5), f"{fam.upper()} {name}  |  left: LUT  right: simulated look  "
                             f"dE00 {err:.2f}", fill=(235, 235, 235), font=fnt)
            out = os.path.join(d, os.path.basename(f).replace(".jpg", "") + "_cmp.jpg")
            sheet.save(out, quality=90)
        print("  ", fam, name, "->", d)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("fit", "all"):
        cmd_fit()
    if cmd in ("render", "all"):
        cmd_render()
