"""联合拟合：矩阵 / tone / 色度折线 / 六轴 一起调（交替最小化 + 早停）。

之前是链式贪心：矩阵按线性域最小二乘定死 → tone 补亮度 → 色度补饱和 → 六轴最后补色相。
每一步都在"别人的残差"上拟合，所以后一步一改，前面就白调；六轴尤其容易和色度打架。

这里换成一个统一的预测函数 + 一个统一目标（Lab 均方误差，色度加权），
每一轮把四个模块依次重拟合，每轮结束在**内层留出集**上打分，只保留最好的那一轮。
"指挥家"就是那个打分与早停。

模型（与相机侧一致）：
    lin = M @ eotf(src)            # 3x3，行和为 1
    d   = oetf(lin)
    Y'  = tone(Y(d))               # tone 只动 Y，Y 经色度/六轴重组后不变
    Cb',Cr' = chroma 折线(Cb,Cr)
    (h,c) = 六轴(h,c)              # 6 带三角权重
"""
from __future__ import annotations
import numpy as np

TONE_N = 256
CH_N = 16
SIX_CENTERS = (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)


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
    return np.clip(np.stack([y + 1.402 * cr,
                             y - 0.344136 * cb - 0.714136 * cr,
                             y + 1.772 * cb], -1), 0.0, 1.0)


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


# ------------------------------------------------------------------ model
def new_model():
    return {"M": np.eye(3),
            "tone": np.linspace(0, 1, TONE_N),
            "cbx": np.linspace(-0.5, 0.5, CH_N), "cbg": np.ones(CH_N),
            "crx": np.linspace(-0.5, 0.5, CH_N), "crg": np.ones(CH_N),
            "six_g": np.zeros(6), "six_d": np.zeros(6)}


def six_basis(hue):
    d = np.abs((hue[..., None] - np.array(SIX_CENTERS) + 180.0) % 360.0 - 180.0)
    return np.clip(1.0 - d / 60.0, 0.0, 1.0)


def predict(m, src_disp):
    lin = np.clip(eotf(src_disp) @ m["M"].T, 0.0, 1.0)
    y, cb, cr = rgb2ycc(oetf(lin))
    xs = np.linspace(0, 1, len(m["tone"]))
    y = np.interp(y, xs, m["tone"])
    cb = cb * np.interp(cb, m["cbx"], m["cbg"])
    cr = cr * np.interp(cr, m["crx"], m["crg"])
    hue = np.degrees(np.arctan2(cr, cb))
    w = six_basis(hue)
    hue = hue + w @ m["six_d"]
    chroma = np.maximum(np.hypot(cb, cr) * (1.0 + w @ m["six_g"]), 0.0)
    rad = np.radians(hue)
    return ycc2rgb(y, chroma * np.cos(rad), chroma * np.sin(rad))


# ------------------------------------------------------------------ stages
def fit_matrix(m, lin_src, tgt_disp, w=None):
    """线性域最小二乘（行和归一到 1），tone 会把亮度重新拉回去。"""
    lt = eotf(tgt_disp)
    A = lin_src if w is None else lin_src * w[:, None]
    b = lt if w is None else lt * w[:, None]
    M = np.empty((3, 3))
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A, b[:, c], rcond=None)
        M[c] = coef
    s = M.sum(axis=1, keepdims=True)
    M /= np.where(np.abs(s) < 1e-6, 1.0, s)
    return M


def fit_tone(m, y_pre, y_tgt, knots=TONE_N):
    y_pre = y_pre.ravel()
    y_tgt = y_tgt.ravel()
    order = np.argsort(y_pre)
    y_pre, y_tgt = y_pre[order], y_tgt[order]
    edges = np.linspace(0, 1, knots + 1)
    xs = (edges[:-1] + edges[1:]) * 0.5
    ys = np.full(knots, np.nan)
    idx = np.searchsorted(y_pre, edges)
    for i in range(knots):
        a, b = idx[i], idx[i + 1]
        if b - a >= 8:
            ys[i] = np.median(y_tgt[a:b])
    ok = ~np.isnan(ys)
    if ok.sum() < 4:
        return np.linspace(0, 1, knots)
    ys = np.interp(xs, xs[ok], ys[ok])
    return np.maximum.accumulate(ys)


def fit_gain_median(val, tgt, knots=CH_N):
    """与旧管线一致的稳健做法：按 val 分箱取 ratio 的中位数（比加权比值稳）。"""
    xs = np.linspace(-0.5, 0.5, knots) if val.min() < 0 else np.linspace(0, 1, knots)
    gs = np.full(knots, np.nan)
    half = (xs[1] - xs[0]) * 0.75
    for i, x in enumerate(xs):
        sel = np.abs(val - x) <= half
        if sel.sum() >= 50:
            gs[i] = np.median(tgt[sel] / np.where(np.abs(val[sel]) > 1e-4, val[sel], 1.0))
    ok = ~np.isnan(gs)
    gs = np.interp(xs, xs[ok], gs[ok]) if ok.sum() >= 2 else np.ones(knots)
    return xs, np.clip(gs, 0.2, 3.0)


def fit_gain_curve(val, target, knots=CH_N, lo=-0.5, hi=0.5):
    """目标/实测 的比值，按 val 分箱取中位；用色度本身加权。"""
    xs = np.linspace(lo, hi, knots)
    gs = np.ones(knots)
    w = np.abs(val)
    half = (xs[1] - xs[0]) * 0.8
    for i, x in enumerate(xs):
        sel = np.abs(val - x) <= half
        if sel.sum() > 200:
            num = np.sum((w[sel] * target[sel]))
            den = np.sum((w[sel] * val[sel]))
            gs[i] = num / den if abs(den) > 1e-6 else 1.0
    gs = np.clip(gs, 0.2, 3.0)
    return xs, np.convolve(np.concatenate([gs[:1], gs, gs[-1:]]), np.ones(3) / 3, "valid")


def fit_six(hue, chroma, hue_t, chroma_t, ridge=1.0):
    sel = chroma > 0.03
    if sel.sum() < 2000:
        return np.zeros(6), np.zeros(6)
    B = six_basis(hue[sel])
    w = np.clip(chroma[sel], 0.0, None)
    gain = (chroma_t[sel] - chroma[sel]) / np.maximum(chroma[sel], 1e-3)
    dhue = (hue_t[sel] - hue[sel] + 180.0) % 360.0 - 180.0
    A = (B * w[:, None]).T @ B + ridge * np.eye(6)
    g = np.linalg.solve(A, (B * w[:, None]).T @ gain)
    d = np.linalg.solve(A, (B * w[:, None]).T @ dhue)
    return np.clip(g, -1.0, 3.0), np.clip(d, -45.0, 45.0)


# ------------------------------------------------------------------ conductor
def _de00(a, b):
    """CIEDE2000（与 em102_looks 同实现，避免拿 ΔE76 和 ΔE00 混着比）。"""
    from em102_looks import de00
    return de00(a, b)


def mean_dE(m, src, tgt, metric="de00"):
    out = []
    for s, t in zip(src, tgt):
        p = predict(m, s)[::2, ::2]
        tt = t[::2, ::2]
        if metric == "de00":
            out.append(float(np.mean(_de00(p, tt))))
        else:
            out.append(float(np.mean(np.sqrt(((lab(p) - lab(tt)) ** 2).sum(-1)))))
    return float(np.mean(out))


def fit_joint(src_tr, tgt_tr, src_in, tgt_in, rounds=8, verbose=False):
    """交替最小化，每轮在内层留出集上打分，返回最优检查点。"""
    lin_tr = [eotf(s).reshape(-1, 3) for s in src_tr]
    tgt_flat = [t.reshape(-1, 3) for t in tgt_tr]

    m = new_model()
    # 初值：只有矩阵 + 恒等 tone
    ls = np.concatenate(lin_tr, 0)
    ts = np.concatenate(tgt_flat, 0)
    m["M"] = fit_matrix(m, ls, ts)

    best, best_score = None, 1e9
    for r in range(rounds):
        # 1) 矩阵
        m["M"] = fit_matrix(m, ls, ts)
        # 2) tone：Y_pre → Y_target（下游色度/六轴不改 Y）
        y_pre, y_tgt = [], []
        for s, t in zip(src_tr, tgt_tr):
            lin = np.clip(eotf(s) @ m["M"].T, 0, 1)
            y, _, _ = rgb2ycc(oetf(lin))
            y_pre.append(y.reshape(-1))
            y_tgt.append(rgb2ycc(t)[0].reshape(-1))
        m["tone"] = fit_tone(m, np.concatenate(y_pre), np.concatenate(y_tgt))
        # 3) 色度折线：以当前 tone 后的 cb/cr 为自变量
        cbv, cb_t, crv, cr_t = [], [], [], []
        for s, t in zip(src_tr, tgt_tr):
            lin = np.clip(eotf(s) @ m["M"].T, 0, 1)
            y, cb, cr = rgb2ycc(oetf(lin))
            xs = np.linspace(0, 1, len(m["tone"]))
            y = np.interp(y, xs, m["tone"])
            yt, cbt, crt = rgb2ycc(t)
            cbv.append(cb.reshape(-1)); crv.append(cr.reshape(-1))
            cb_t.append(cbt.reshape(-1)); cr_t.append(crt.reshape(-1))
        m["cbx"], m["cbg"] = fit_gain_curve(np.concatenate(cbv), np.concatenate(cb_t))
        m["crx"], m["crg"] = fit_gain_curve(np.concatenate(crv), np.concatenate(cr_t))
        # 4) 六轴
        hue, chroma, hue_t, chroma_t = [], [], [], []
        for s, t in zip(src_tr, tgt_tr):
            p = predict({**m, "six_g": np.zeros(6), "six_d": np.zeros(6)}, s)
            yp, cbp, crp = rgb2ycc(p)
            yt, cbt, crt = rgb2ycc(t)
            hue.append(np.degrees(np.arctan2(crp, cbp)).reshape(-1))
            chroma.append(np.hypot(cbp, crp).reshape(-1))
            hue_t.append(np.degrees(np.arctan2(crt, cbt)).reshape(-1))
            chroma_t.append(np.hypot(cbt, crt).reshape(-1))
        m["six_g"], m["six_d"] = fit_six(
            np.concatenate(hue), np.concatenate(chroma),
            np.concatenate(hue_t), np.concatenate(chroma_t))

        score = mean_dE(m, src_in, tgt_in)
        if verbose:
            print("   round %d  inner dE %.3f" % (r, score))
        if score < best_score - 0.005:
            best_score, best = score, {k: (v.copy() if hasattr(v, "copy") else v)
                                       for k, v in m.items()}
    return best if best is not None else m, best_score


def apply(m, src):
    return predict(m, src)
