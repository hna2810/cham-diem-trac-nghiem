"""Đọc phiếu trả lời trắc nghiệm mẫu THPT 2025 (SBD 6, mã đề 3, P.I 40, P.II 8x4, P.III 6x4).

Ảnh -> tìm 4 ô vuông góc -> nắn thẳng về khung chuẩn 1080x1590 -> căn từng khối
-> đo độ "mực" từng ô theo khoảng cách màu so với giấy (bắt được bút chì, bi xanh, bút đỏ).
"""
import cv2
import numpy as np

CW, CH, PAD = 1000, 1510, 40          # khoảng cách giữa tâm 4 ô góc, lề
OUT_W, OUT_H = CW + 2 * PAD, CH + 2 * PAD
R_RING = 8.7                           # bán kính viền ô tròn (px khung chuẩn)
R_INNER = 6.0                          # vùng lõi để đo mực

# ---------------------------------------------------------------- khuôn mẫu
def _p1():
    xs = [[134.7, 181.4, 227.7, 273.3], [366.2, 412.6, 458.6, 504.1],
          [596.8, 643.3, 689.6, 735.5], [829.5, 876.8, 923.6, 970.0]]
    ys = [605.3, 629.8, 654.0, 678.4, 702.5, 728.0, 752.3, 776.7, 800.8, 825.9]
    blocks = []
    for b, bx in enumerate(xs):
        pts = {}
        for r, y in enumerate(ys):
            for c, x in enumerate(bx):
                pts[(b * 10 + r, 'ABCD'[c])] = (x, y)
        blocks.append(pts)
    return blocks


def _p2():
    xs = [[134.0, 181.0, 228.2, 273.5], [367.0, 413.0, 459.3, 505.0],
          [596.9, 643.4, 690.9, 737.1], [830.1, 877.4, 924.4, 971.5]]
    ys = [959.4, 983.8, 1007.9, 1032.1]
    blocks = []
    for b, bx in enumerate(xs):
        pts = {}
        for r, y in enumerate(ys):
            for c, x in enumerate(bx):
                q = b * 2 + c // 2               # câu 0..7
                pts[(q, r, 'DS'[c % 2])] = (x, y)  # ý a..d = 0..3, D=Đúng S=Sai
        blocks.append(pts)
    return blocks


def _p3():
    xs = [[123.5, 155.4, 187.9, 219.6], [272.6, 304.4, 336.7, 368.6],
          [421.4, 453.2, 485.5, 517.6], [570.4, 603.4, 635.9, 668.2],
          [721.0, 753.0, 785.7, 818.2], [871.1, 903.3, 936.2, 969.0]]
    y_minus, y_comma = 1177.1, 1201.5
    ys = [1229.1, 1253.4, 1279.5, 1305.8, 1330.6, 1355.4, 1381.9, 1406.8, 1432.9, 1459.1]
    blocks = []
    for b, bx in enumerate(xs):
        pts = {(b, 0, '-'): (bx[0], y_minus),
               (b, 1, ','): (bx[1], y_comma), (b, 2, ','): (bx[2], y_comma)}
        for d, y in enumerate(ys):
            for c, x in enumerate(bx):
                pts[(b, c, str(d))] = (x, y)
        blocks.append(pts)
    return blocks


def _digits(x0, pitch_x, ncol, y0=159.3, pitch_y=31.56):
    pts = {}
    for c in range(ncol):
        for d in range(10):
            pts[(c, str(d))] = (x0 + c * pitch_x, y0 + d * pitch_y)
    return pts


TEMPLATE = {
    'sbd': [_digits(804.3, 21.8, 6)],
    'made': [_digits(968.3, 21.7, 3)],
    'p1': _p1(),
    'p2': _p2(),
    'p3': _p3(),
}

# ---------------------------------------------------------------- tiện ích ảnh
def imread(path):
    data = np.fromfile(str(path), dtype=np.uint8)
    im = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if im is None:
        raise ValueError('Không mở được ảnh')
    return im


def imread_bytes(data):
    im = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        raise ValueError('Không mở được ảnh (định dạng không hỗ trợ)')
    return im


def imwrite(path, im, quality=88):
    ext = '.jpg' if str(path).lower().endswith(('.jpg', '.jpeg')) else '.png'
    ok, buf = cv2.imencode(ext, im, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if ok:
        buf.tofile(str(path))


def _limit(im, side=2000):
    """Đưa cạnh dài về ~2000px (ảnh nhỏ phóng lên để ô mốc đủ lớn)."""
    s = side / max(im.shape[:2])
    if 0.9 < s < 1.2:
        return im
    return cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)


def _find_squares(im):
    """Các ô vuông đen đặc (mốc) trong ảnh."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    H, W = g.shape
    k = max(15, int(max(H, W) / 60)) | 1
    bg = cv2.GaussianBlur(cv2.dilate(g, np.ones((k, k))), (0, 0), k / 2)
    ratio = g / np.maximum(bg, 1)
    th = ((ratio < 0.55) * 255).astype(np.uint8)
    cs, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_side, max_side = max(H, W) / 200, max(H, W) / 30
    out = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        if max(w, h) > max_side:
            continue
        touch_l, touch_r = x <= 2, x + w >= W - 2
        touch_t, touch_b = y <= 2, y + h >= H - 2
        if not (touch_l or touch_r or touch_t or touch_b):
            (cx, cy), (rw, rh), _ = cv2.minAreaRect(c)
            # chụp xiên làm ô vuông dẹt đi -> cho tỉ lệ cạnh rộng hơn
            if min(rw, rh) < min_side * 0.7 or not (0.45 < rw / max(rh, 1e-6) < 2.2):
                continue
            a = cv2.contourArea(c)
            # hình vuông lấp đầy khung ~0.9+, ô tròn đã tô chỉ ~0.78 -> loại ô tròn
            if a / max(rw * rh, 1e-6) < 0.84:
                continue
            # phải là ô vuông đen đặc, loại khung viền rỗng ruột
            mk = np.zeros((h, w), np.uint8)
            cv2.drawContours(mk, [c - [x, y]], -1, 255, -1)
            if np.count_nonzero(th[y:y + h, x:x + w] & mk) / max(a, 1) < 0.65:
                continue
            sz = (rw + rh) / 2
        else:
            # cho phép ô góc bị cắt một phần sát mép ảnh
            if (touch_l and touch_r) or (touch_t and touch_b):
                continue
            sz = max(w, h)
            if sz < min_side * 1.5 or min(w, h) < sz * 0.25:
                continue
            if np.count_nonzero(th[y:y + h, x:x + w]) / (w * h) < 0.70:
                continue
            if touch_r and not (touch_t or touch_b):
                cx, cy = x + sz / 2, y + h / 2
            elif touch_l and not (touch_t or touch_b):
                cx, cy = x + w - sz / 2, y + h / 2
            elif touch_b and not (touch_l or touch_r):
                cx, cy = x + w / 2, y + sz / 2
            elif touch_t and not (touch_l or touch_r):
                cx, cy = x + w / 2, y + h - sz / 2
            else:
                continue
        # xung quanh phải là giấy sáng
        m = int(sz * 0.6)
        y0, y1, x0, x1 = max(0, y - m), min(H, y + h + m), max(0, x - m), min(W, x + w + m)
        ring = ratio[y0:y1, x0:x1].copy()
        ring[y - y0:y - y0 + h, x - x0:x - x0 + w] = np.nan
        if np.nanmean(ring) < 0.8:
            continue
        out.append((cx, cy, sz))
    return out


def _quad_score(q, all_pts):
    tl, tr, br, bl = q
    if len({tuple(p) for p in q.tolist()}) < 4:
        return -1e9
    wt, wb = np.linalg.norm(tr - tl), np.linalg.norm(br - bl)
    hl, hr = np.linalg.norm(bl - tl), np.linalg.norm(br - tr)
    w, h = (wt + wb) / 2, (hl + hr) / 2
    if w < 50 or h < 50 or not (1.25 < max(h / w, w / h) < 1.8):
        return -1e9
    skew = abs(wt - wb) / max(wt, wb) + abs(hl - hr) / max(hl, hr)
    cos_tl = abs(np.dot(tr - tl, bl - tl) / (wt * hl + 1e-6))
    cos_br = abs(np.dot(bl - br, tr - br) / (wb * hr + 1e-6))
    if skew > 0.25 or cos_tl > 0.25 or cos_br > 0.25:
        return -1e9
    bonus = 0.0
    for px, py in all_pts:
        pt = np.array([px, py])
        for a, b in ((tl, tr), (bl, br)):
            ab = b - a
            t = np.dot(pt - a, ab) / (np.dot(ab, ab) + 1e-6)
            if 0.15 < t < 0.85 and np.linalg.norm(pt - (a + t * ab)) < max(w, h) * 0.025:
                bonus += 1.0
    v1, v2 = br - tl, tr - bl
    area = 0.5 * abs(float(v1[0] * v2[1] - v1[1] * v2[0]))
    return bonus * 1e6 + area * (1.0 - 2.0 * skew - (cos_tl + cos_br))


def _pick_corners(sq):
    if len(sq) < 4:
        return None
    ref = float(np.median(sorted((s[2] for s in sq), reverse=True)[:8]))
    big = [s for s in sq if s[2] >= ref * 0.72]
    if len(big) < 4:
        big = sq
    cand = np.array([s[:2] for s in big], dtype=np.float32)
    s, d = cand.sum(1), cand[:, 0] - cand[:, 1]
    best_q = np.float32([cand[s.argmin()], cand[d.argmax()], cand[s.argmax()], cand[d.argmin()]])
    best_sc = _quad_score(best_q, cand)
    if len(cand) > 4:
        for p_tl in cand[np.argsort(s)[:3]]:
            for p_tr in cand[np.argsort(-d)[:3]]:
                for p_br in cand[np.argsort(-s)[:3]]:
                    for p_bl in cand[np.argsort(d)[:3]]:
                        q = np.float32([p_tl, p_tr, p_br, p_bl])
                        sc = _quad_score(q, cand)
                        if sc > best_sc:
                            best_sc, best_q = sc, q
    return best_q if best_sc > -1e8 else None


def _warp(im, q):
    dst = np.float32([(PAD, PAD), (PAD + CW, PAD), (PAD + CW, PAD + CH), (PAD, PAD + CH)])
    M = cv2.getPerspectiveTransform(q, dst)
    return cv2.warpPerspective(im, M, (OUT_W, OUT_H), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)


def _dark_at(im, x, y, r=8):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    patch = g[int(y - r):int(y + r), int(x - r):int(x + r)]
    return float(patch.mean()) if patch.size else 255.0


# Tâm các ô vuông đen in sẵn trên phiếu (khung chuẩn), cờ True = ô lớn
MARKS = [(40, 40, 1), (776, 40, 1), (1040, 40, 1), (932, 311, 0), (930, 470, 0),
         (42, 504, 1), (774, 498, 1), (1022, 502, 1),
         (306, 562, 0), (538, 566, 0), (768, 570, 0),
         (306, 844, 0), (540, 846, 0), (770, 848, 0),
         (306, 886, 0), (540, 887, 0), (772, 889, 0),
         (305, 1056, 0), (542, 1056, 0), (774, 1056, 0),
         (236, 1076, 0), (390, 1076, 0), (691, 1078, 0), (841, 1079, 0),
         (238, 1516, 0), (392, 1518, 0), (543, 1518, 0), (694, 1516, 0), (844, 1516, 0),
         (40, 1550, 1), (1040, 1550, 1)]
_MK = np.float32([m[:2] for m in MARKS])
_CORNER_IDX = [0, 2, 30, 29]          # TL TR BR BL


def _match(H, pts, tol):
    """Chiếu ô mốc (khung chuẩn -> ảnh) bằng H, ghép với ô vuông tìm được gần nhất."""
    proj = cv2.perspectiveTransform(_MK[None], H)[0]
    d = np.linalg.norm(proj[:, None, :] - pts[None, :, :], axis=2)
    j = d.argmin(1)
    ok = d[np.arange(len(_MK)), j] < tol
    # một ô vuông chỉ ghép 1 mốc
    used = {}
    for i in np.where(ok)[0]:
        if j[i] in used and d[used[j[i]], j[i]] <= d[i, j[i]]:
            ok[i] = False
            continue
        if j[i] in used:
            ok[used[j[i]]] = False
        used[j[i]] = i
    return ok, j


def _register(sq, side):
    """Tìm phép chiếu khung chuẩn -> ảnh khớp nhiều ô mốc nhất.

    Không cần đủ 4 góc: thử mọi bộ 3 ô vuông lớn làm 3 góc, giữ phương án
    trùng nhiều ô mốc nhất rồi tinh chỉnh bằng toàn bộ ô mốc ghép được.
    Nhờ vậy góc bị che / phiếu dưới lộ ra / ảnh xoay đều không làm chọn nhầm."""
    if len(sq) < 3:
        return None, 0
    pts = np.float32([s[:2] for s in sq])
    sizes = np.float32([s[2] for s in sq])
    ref = float(np.median(np.sort(sizes)[::-1][:6]))
    big = [i for i in range(len(sq)) if sizes[i] >= ref * 0.6]
    big = sorted(big, key=lambda i: -sizes[i])[:12]
    tol = side * 0.025
    cands = []
    src_sets = [[_CORNER_IDX[a] for a in t] for t in
                ((0, 1, 3), (0, 1, 2), (1, 2, 3), (0, 2, 3))]
    for t in src_sets:
        src = _MK[t]
        for a in big:
            for b in big:
                if b == a:
                    continue
                for c in big:
                    if c in (a, b):
                        continue
                    dst = pts[[a, b, c]]
                    A = cv2.getAffineTransform(src, dst)
                    if np.linalg.det(A[:, :2]) <= 0:      # ảnh gương: loại
                        continue
                    sc = np.sqrt(np.linalg.det(A[:, :2]))
                    if not (side * 0.25 / 1000 < sc < side * 1.2 / 1000 * 1.5):
                        continue
                    H = np.vstack([A, [0, 0, 1]])
                    ok, _ = _match(H, pts, tol * 2)     # ảnh xiên: 3 điểm chỉ xấp xỉ, nới rộng
                    n = int(ok.sum())
                    if n >= 5:
                        cands.append((n, H))
    if not cands:
        return None, 0
    cands.sort(key=lambda c: -c[0])
    best, best_n = None, 0
    seen = []
    for _n, H in cands[:40]:                     # tinh chỉnh vài phương án tốt nhất
        for t in (2.0, 1.6, 1.3, 1.0, 1.0):      # phối cảnh, siết dần
            ok, j = _match(H, pts, tol * t)
            if ok.sum() < 4:
                break
            H2, _m = cv2.findHomography(_MK[ok], pts[j[ok]], cv2.RANSAC, tol * 0.6)
            if H2 is None:
                break
            H = H2
        ok, _ = _match(H, pts, tol * 0.8)
        if ok.sum() > best_n:
            best, best_n = H, int(ok.sum())
        if best_n >= len(MARKS) - 2:
            break
    return best, best_n


def _mark_visible(warped):
    """Ô mốc nào không còn đen trong ảnh đã nắn (bị che / nằm ngoài ảnh / lệch)."""
    g = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY).astype(np.float32)
    bad = []
    for i, (x, y, b) in enumerate(MARKS):
        r = 9 if b else 4
        inner = g[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]
        R = r + 14
        outer = g[max(0, y - R):y + R + 1, max(0, x - R):x + R + 1]
        if inner.size == 0 or outer.size == 0 or inner.mean() > 0.6 * np.percentile(outer, 90):
            bad.append(i)
    return bad


def straighten(im, info=None):
    """Trả về ảnh phiếu đã nắn thẳng (OUT_W x OUT_H) hoặc raise ValueError."""
    im = _limit(im)
    side = max(im.shape[:2])
    H, n = _register(_find_squares(im), side)
    if H is None or n < 8:
        raise ValueError('Không nhận ra khung phiếu (ảnh mờ, bị che nhiều hoặc thiếu góc) — chụp lại')
    out = cv2.warpPerspective(im, np.linalg.inv(H), (OUT_W, OUT_H), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    bad = _mark_visible(out)
    if len(bad) > len(MARKS) // 2:
        raise ValueError('Khung phiếu khớp không chắc chắn — chụp lại thẳng, đủ sáng, đủ 4 góc')
    if info is not None:
        info['missing_marks'] = bad
    return out


# ---------------------------------------------------------------- đo mực
def ink_map(warped):
    """Mỗi px: khoảng cách màu (Lab) tới màu giấy xung quanh. Giấy ~0, mực lớn."""
    lab = cv2.cvtColor(warped, cv2.COLOR_BGR2LAB).astype(np.float32)
    # màu giấy cục bộ: lấy vùng sáng nhất quanh mỗi điểm (đóng hình thái) rồi làm mượt
    L = lab[..., 0]
    paper_L = cv2.GaussianBlur(cv2.dilate(L, np.ones((31, 31))), (0, 0), 12)
    a = cv2.GaussianBlur(cv2.medianBlur(lab[..., 1].astype(np.uint8), 31).astype(np.float32), (0, 0), 12)
    b = cv2.GaussianBlur(cv2.medianBlur(lab[..., 2].astype(np.uint8), 31).astype(np.float32), (0, 0), 12)
    # đo theo TỈ LỆ so với giấy xung quanh: vùng bị bóng tay/bóng đổ tối đi
    # thì cả giấy lẫn mực cùng tối, tỉ lệ giữ nguyên (hiệu số thì bị co lại)
    gain = 200.0 / np.maximum(paper_L, 40)
    dL = np.clip(paper_L - L, 0, None) * gain
    # sắc độ: L*a*b của OpenCV dải 0..255; nhân 1.4 để đỏ/xanh nhạt vẫn nổi
    dC = np.sqrt((lab[..., 1] - a) ** 2 + (lab[..., 2] - b) ** 2) * 1.4 * np.sqrt(gain)
    return np.maximum(dL, dC)


def _disk_offsets(r0, r1):
    rr = int(np.ceil(r1))
    ys, xs = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    d = np.sqrt(xs ** 2 + ys ** 2)
    m = (d >= r0) & (d <= r1)
    return ys[m], xs[m]


def _arc_offsets(r0, r1):
    rr = int(np.ceil(r1))
    ys, xs = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    d = np.sqrt(xs ** 2 + ys ** 2)
    m = (d >= r0) & (d <= r1)
    return [
        (ys[m & (ys <= -np.abs(xs) * 0.4)], xs[m & (ys <= -np.abs(xs) * 0.4)]),
        (ys[m & (ys >= np.abs(xs) * 0.4)], xs[m & (ys >= np.abs(xs) * 0.4)]),
        (ys[m & (xs <= -np.abs(ys) * 0.4)], xs[m & (xs <= -np.abs(ys) * 0.4)]),
        (ys[m & (xs >= np.abs(ys) * 0.4)], xs[m & (xs >= np.abs(ys) * 0.4)]),
    ]


_ARCS = _arc_offsets(R_RING - 1.3, R_RING + 1.3)
_CORE = _disk_offsets(0, R_INNER)


def _sample(ink, pts, offs, dx=0, dy=0):
    ys, xs = offs
    P = np.array(pts)
    X = np.clip(np.rint(P[:, 0:1] + dx + xs[None]).astype(int), 0, ink.shape[1] - 1)
    Y = np.clip(np.rint(P[:, 1:2] + dy + ys[None]).astype(int), 0, ink.shape[0] - 1)
    return ink[Y, X].mean(1)


def _ring_score(ink, pts, dx, dy):
    # lấy min 4 cung viền để tránh bắt nhầm đường kẻ ngang/dọc của bảng
    arcs = np.stack([_sample(ink, pts, a, dx, dy) for a in _ARCS], axis=0)
    core = _sample(ink, pts, _CORE, dx, dy)
    return float(np.percentile(arcs.min(axis=0) - 0.5 * core, 75))


def _align(ink, pts, cx=0, cy=0, search=14, step=2):
    """Tìm độ lệch (dx,dy) quanh (cx,cy) để viền ô tròn khớp nhất."""
    best, bd = -1e9, (cx, cy)
    for dy in range(cy - search, cy + search + 1, step):
        for dx in range(cx - search, cx + search + 1, step):
            s = _ring_score(ink, pts, dx, dy)
            if s > best:
                best, bd = s, (dx, dy)
    if step > 1:
        x0, y0 = bd
        for dy in range(y0 - 1, y0 + 2):
            for dx in range(x0 - 1, x0 + 2):
                s = _ring_score(ink, pts, dx, dy)
                if s > best:
                    best, bd = s, (dx, dy)
    return bd


def _measure_split(ink, blk, cx, cy, top_keys, bot_keys, y_t, y_b, search=5):
    """Căn tách nửa trên / nửa dưới cho khối cao để bám theo độ cong giấy."""
    dx_t, dy_t = _align(ink, [blk[k] for k in top_keys], cx, cy, search=search, step=1)
    dx_b, dy_b = _align(ink, [blk[k] for k in bot_keys], cx, cy, search=search, step=1)
    out = {}
    for k, (x, y) in blk.items():
        t = (y - y_t) / (y_b - y_t)
        ox, oy = dx_t + t * (dx_b - dx_t), dy_t + t * (dy_b - dy_t)
        out[k] = (x + ox, y + oy, float(_sample(ink, [(x, y)], _CORE, ox, oy)[0]))
    return out


def _walk_blocks(ink, blocks, order, search_mid=8, search_step=7, start=(0, 0), search_all=16):
    """Căn từ khối giữa lan ra hai bên để tránh nhảy nhầm sang cột bên cạnh."""
    allpts = [p for blk in blocks for p in blk.values()]
    gx, gy = _align(ink, allpts, start[0], start[1], search=search_all, step=2)
    offs = {}
    for idx, parent in order:
        cx, cy = offs[parent] if parent is not None else (gx, gy)
        sr = search_step if parent is not None else search_mid
        offs[idx] = _align(ink, list(blocks[idx].values()), cx, cy, search=sr, step=2)
    return offs


def measure(warped):
    """{section: {key: (x, y, score)}} — score = độ mực trung bình trong lõi ô.

    Căn SBD & Mã đề mượt theo hàng; các khối P.I–P.III căn từ giữa lan ra hai bên."""
    ink = ink_map(warped)
    res = {}

    sbd_blk = TEMPLATE['sbd'][0]
    sbd_offs = {}
    cx, cy = _align(ink, [sbd_blk[(c, str(r))] for r in range(2) for c in range(6)], search=12, step=2)
    for r in range(10):
        pts = [sbd_blk[(c, str(i))] for i in range(max(0, r - 1), min(10, r + 2)) for c in range(6)]
        cx, cy = _align(ink, pts, cx, cy, search=4, step=1)
        sbd_offs[r] = (cx, cy)
    res['sbd'] = {}
    for k, (x, y) in sbd_blk.items():
        dx, dy = sbd_offs[int(k[1])]
        res['sbd'][k] = (x + dx, y + dy, float(_sample(ink, [(x, y)], _CORE, dx, dy)[0]))

    made_blk = TEMPLATE['made'][0]
    res['made'] = {}
    for r in range(10):
        pts = [made_blk[(c, str(i))] for i in range(max(0, r - 1), min(10, r + 2)) for c in range(3)]
        sx, sy = sbd_offs[r]
        mx, my = _align(ink, pts, sx, sy, search=6, step=1)
        for c in range(3):
            k = (c, str(r))
            x, y = made_blk[k]
            res['made'][k] = (x + mx, y + my, float(_sample(ink, [(x, y)], _CORE, mx, my)[0]))

    p1_blks = TEMPLATE['p1']
    p1_offs = _walk_blocks(ink, p1_blks, [(1, None), (0, 1), (2, None), (3, 2)], search_mid=8, search_step=8)
    res['p1'] = {}
    for bi, blk in enumerate(p1_blks):
        top_k = [k for k in blk if k[0] % 10 < 5]
        bot_k = [k for k in blk if k[0] % 10 >= 5]
        y_t = float(np.mean([blk[k][1] for k in top_k]))
        y_b = float(np.mean([blk[k][1] for k in bot_k]))
        res['p1'].update(_measure_split(ink, blk, *p1_offs[bi], top_k, bot_k, y_t, y_b, search=4))

    p2_blks = TEMPLATE['p2']
    p2_offs = _walk_blocks(ink, p2_blks, [(1, None), (0, 1), (2, None), (3, 2)], search_mid=8, search_step=10)
    res['p2'] = {}
    for bi, blk in enumerate(p2_blks):
        keys = list(blk)
        pts = [blk[k] for k in keys]
        dx, dy = p2_offs[bi]
        sc = _sample(ink, pts, _CORE, dx, dy)
        for k, (x, y), s in zip(keys, pts, sc):
            res['p2'][k] = (x + dx, y + dy, float(s))

    p3_blks = TEMPLATE['p3']
    # P.III các hàng giống hệt nhau, tìm rộng dễ trượt cả lưới 1 hàng (~25px):
    # lấy độ lệch P.II làm mốc và chỉ tìm quanh đó
    p2x = float(np.mean([o[0] for o in p2_offs.values()]))
    p2y = float(np.mean([o[1] for o in p2_offs.values()]))
    p3_offs = _walk_blocks(ink, p3_blks, [(2, None), (1, 2), (0, 1), (3, None), (4, 3), (5, 4)],
                           search_mid=6, search_step=6, start=(int(round(p2x)), int(round(p2y + 6))), search_all=10)
    res['p3'] = {}
    top_syms, bot_syms = {'-', ',', '0', '1', '2', '3', '4'}, {'4', '5', '6', '7', '8', '9'}
    for bi, blk in enumerate(p3_blks):
        top_k = [k for k in blk if k[2] in top_syms]
        bot_k = [k for k in blk if k[2] in bot_syms]
        y_t = float(np.mean([blk[k][1] for k in top_k]))
        y_b = float(np.mean([blk[k][1] for k in bot_k]))
        res['p3'].update(_measure_split(ink, blk, *p3_offs[bi], top_k, bot_k, y_t, y_b, search=6))

    return res, ink


# ---------------------------------------------------------------- phân loại tô / không tô
FILL_GAP = 18      # ô tô phải đậm hơn nền phiếu ít nhất chừng này
SURE_GAP = 32      # đậm hơn nền chừng này = chắc chắn tô
EMPTY_GAP = 7      # dưới nền + chừng này = chắc chắn trống


def _ink_level(meas):
    """Độ mực điển hình của ô đã tô trên cả phiếu (trung vị các ô đậm rõ)."""
    s = np.array([v[2] for sec in meas.values() for v in sec.values()])
    base = float(np.percentile(s, 40))
    hi = s[s > base + 40]
    return float(np.median(hi)) if len(hi) >= 5 else None


def _thresholds(scores, level=None):
    """Ngưỡng theo nền từng phần + theo độ mực thật của phiếu.

    Ô trống dính bóng tay/viền ô chỉ ~25-35 còn ô tô ~70-150, nên ngưỡng tô
    lấy ~45% mức mực điển hình thay vì chỉ cao hơn nền một chút."""
    base = float(np.percentile(scores, 40))
    fill_min, fill_sure, empty_max = max(26.0, base + FILL_GAP), base + SURE_GAP, base + EMPTY_GAP
    if level:
        fill_min = max(fill_min, 0.45 * level)
        fill_sure = max(fill_sure, 0.62 * level)
        empty_max = max(empty_max, 0.3 * level)
    return fill_min, fill_sure, empty_max


def _classify(scores, th):
    """scores: độ mực trong 1 nhóm chọn-1. Trả (các chỉ số tô, cờ nghi vấn)."""
    fill_min, fill_sure, empty_max = th
    s = np.array(scores)
    filled = [i for i, v in enumerate(s) if v >= fill_min]
    # tô 2 ô nhưng một ô đậm hẳn (tẩy chưa sạch / lem) -> lấy ô đậm
    if len(filled) > 1:
        top = sorted(filled, key=lambda i: -s[i])
        if s[top[0]] >= fill_sure and s[top[1]] < s[top[0]] * 0.55:
            return [top[0]], s[top[1]] > s[top[0]] * 0.35
    # nghi vấn: có ô nằm sát ngưỡng (tô quá mờ)
    flag = any(fill_min - 3 <= v < fill_sure for v in s) or len(filled) > 1
    return filled, flag


def read_sheet(warped):
    """Đọc toàn phiếu. Ô tô nhiều -> '*', không tô -> '' (P.III: ' ' cho cột trống)."""
    meas, ink = measure(warped)
    level = _ink_level(meas)
    th = {sec: _thresholds([v[2] for v in meas[sec].values()], level) for sec in meas}
    r = {'flags': [], 'flag_pts': [], 'cells': meas, 'th': th}

    def group(sec, keys, msg):
        """Chọn-1 trong nhóm keys. Trả key được tô | None | '*'."""
        sc = [meas[sec][k][2] for k in keys]
        f, fl = _classify(sc, th[sec])
        if fl:
            r['flags'].append(msg)
            r['flag_pts'] += [meas[sec][k][:2] for k, v in zip(keys, sc) if v > th[sec][2]]
        return keys[f[0]] if len(f) == 1 else (None if not f else '*')

    def digits(sec, ncol, name):
        out = ''
        for c in range(ncol):
            k = group(sec, [(c, str(d)) for d in range(10)], f'{name} cột {c + 1}: tô mờ/tô nhiều ô')
            out += '_' if k is None else ('?' if k == '*' else k[1])
        return out

    r['sbd'] = digits('sbd', 6, 'SBD')
    r['made'] = digits('made', 3, 'Mã đề')
    if r['sbd'] == '______':
        r['flags'].append('Chưa tô số báo danh')
    elif not r['sbd'].isdigit():
        r['flags'].append('SBD đọc không đủ')

    # P.I: 40 câu -> 'A'..'D' | '' | '*'
    r['p1'] = []
    for q in range(40):
        k = group('p1', [(q, L) for L in 'ABCD'], f'P.I câu {q + 1}: tô mờ/tô nhiều ô')
        r['p1'].append('' if k is None else ('*' if k == '*' else k[1]))

    # P.II: 8 câu x 4 ý -> 'Đ' | 'S' | '' | '*'
    r['p2'] = []
    for q in range(8):
        row = []
        for y in range(4):
            k = group('p2', [(q, y, 'D'), (q, y, 'S')],
                      f'P.II câu {q + 1}{"abcd"[y]}: tô mờ/tô cả Đúng và Sai')
            row.append('' if k is None else ('*' if k == '*' else {'D': 'Đ', 'S': 'S'}[k[2]]))
        r['p2'].append(row)

    # P.III: 6 câu x 4 cột -> chuỗi 4 ký tự, ' ' = cột trống, '*' = tô nhiều
    r['p3'] = []
    for q in range(6):
        s = ''
        for c in range(4):
            k = group('p3', [k for k in meas['p3'] if k[0] == q and k[1] == c],
                      f'P.III câu {q + 1} cột {c + 1}: tô mờ/tô nhiều ô')
            s += ' ' if k is None else ('*' if k == '*' else k[2])
        r['p3'].append(s)
    return r


def read_image(path_or_img):
    im = imread(path_or_img) if not isinstance(path_or_img, np.ndarray) else path_or_img
    info = {}
    warped = straighten(im, info)
    res = read_sheet(warped)
    res['warped'] = warped
    # bóng đậm: nền giấy một phần tối hơn hẳn phần sáng nhất -> đọc kém tin cậy
    g = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
    paper = cv2.dilate(g, np.ones((25, 25), np.uint8))
    zones_y = {'SBD/Mã đề': (150, 470), 'Phần I': (590, 835), 'Phần II': (945, 1045), 'Phần III': (1165, 1475)}
    lv = {z: float(np.percentile(paper[a:b, 70:1010], 10)) for z, (a, b) in zones_y.items()}
    top = max(float(np.percentile(paper[150:1475, 70:1010], 95)), 1)
    dark = [z for z, v in lv.items() if v < 0.55 * top]
    if dark:
        res['flags'].insert(0, 'Ảnh có bóng đậm ở: ' + ', '.join(dark) + ' — kiểm tra lại hoặc chụp lại')
    # lóa đèn/flash: mảng giấy cháy trắng làm ô tô bị nhạt đi
    sat = (cv2.GaussianBlur(g, (0, 0), 3) >= 245).astype(np.uint8)
    glare = [z for z, (a, b) in zones_y.items() if sat[a:b, 70:1010].mean() > 0.03]
    if glare:
        res['flags'].insert(0, 'Ảnh bị lóa sáng ở: ' + ', '.join(glare) + ' — kiểm tra lại hoặc chụp lại')
    bad = info.get('missing_marks', [])
    if bad:
        zones = []
        for i in bad:
            y = MARKS[i][1]
            z = ('SBD/Mã đề' if y < 540 else 'Phần I' if y < 870 else 'Phần II' if y < 1070 else 'Phần III')
            if z not in zones:
                zones.append(z)
        res['flags'].insert(0, 'Ảnh bị che/khuất/bóng đậm gần: ' + ', '.join(zones) + ' — kiểm tra lại')
    return res
