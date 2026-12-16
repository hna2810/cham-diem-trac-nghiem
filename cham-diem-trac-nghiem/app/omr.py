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
    k = max(15, int(max(im.shape[:2]) / 60)) | 1
    bg = cv2.GaussianBlur(cv2.dilate(g, np.ones((k, k))), (0, 0), k / 2)
    ratio = g / np.maximum(bg, 1)
    th = ((ratio < 0.55) * 255).astype(np.uint8)
    cs, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_side = max(im.shape[:2]) / 200
    out = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        if w < min_side or h < min_side or not (0.6 < w / h < 1.6):
            continue
        a = cv2.contourArea(c)
        if a / (w * h) < 0.75:
            continue
        # xung quanh phải là giấy sáng
        m = int(max(w, h) * 0.6)
        y0, y1, x0, x1 = max(0, y - m), min(im.shape[0], y + h + m), max(0, x - m), min(im.shape[1], x + w + m)
        ring = ratio[y0:y1, x0:x1].copy()
        ring[y - y0:y - y0 + h, x - x0:x - x0 + w] = np.nan
        if np.nanmean(ring) < 0.8:
            continue
        out.append((x + w / 2, y + h / 2, (w + h) / 2))
    return out


def _pick_corners(sq):
    if len(sq) < 4:
        return None
    big = max(s[2] for s in sq)
    cand = np.array([s[:2] for s in sq if s[2] > big * 0.6])
    if len(cand) < 4:
        return None
    s, d = cand.sum(1), cand[:, 0] - cand[:, 1]
    tl, br = cand[s.argmin()], cand[s.argmax()]
    tr, bl = cand[d.argmax()], cand[d.argmin()]
    q = np.float32([tl, tr, br, bl])
    if len({tuple(p) for p in q.tolist()}) < 4:
        return None
    return q


def _warp(im, q):
    dst = np.float32([(PAD, PAD), (PAD + CW, PAD), (PAD + CW, PAD + CH), (PAD, PAD + CH)])
    M = cv2.getPerspectiveTransform(q, dst)
    return cv2.warpPerspective(im, M, (OUT_W, OUT_H), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)


def _dark_at(im, x, y, r=8):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    patch = g[int(y - r):int(y + r), int(x - r):int(x + r)]
    return float(patch.mean()) if patch.size else 255.0


def straighten(im):
    """Trả về ảnh phiếu đã nắn thẳng (OUT_W x OUT_H) hoặc raise ValueError."""
    im = _limit(im)
    for attempt in range(2):
        q = _pick_corners(_find_squares(im))
        if q is None:
            raise ValueError('Không tìm thấy 4 ô vuông đen ở góc phiếu (chụp đủ cả 4 góc)')
        w = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
        h = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
        if w > h and attempt == 0:          # ảnh chụp ngang
            im = cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE)
            continue
        break
    ratio = h / w
    if not (1.25 < ratio < 1.8):
        raise ValueError('Khung 4 góc không đúng tỉ lệ phiếu (kiểm tra lại ảnh)')
    out = _warp(im, q)
    # phiếu lộn ngược? ô vuông giữa trên (≈780,40) phải tối, điểm đối xứng phải sáng
    if _dark_at(out, 780, 40) > _dark_at(out, OUT_W - 780, OUT_H - 40):
        out = cv2.rotate(out, cv2.ROTATE_180)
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
    dL = np.clip(paper_L - L, 0, None)
    # sắc độ: L*a*b của OpenCV dải 0..255; nhân 1.4 để đỏ/xanh nhạt vẫn nổi
    dC = np.sqrt((lab[..., 1] - a) ** 2 + (lab[..., 2] - b) ** 2) * 1.4
    return np.maximum(dL, dC)


def _disk_offsets(r0, r1):
    rr = int(np.ceil(r1))
    ys, xs = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    d = np.sqrt(xs ** 2 + ys ** 2)
    m = (d >= r0) & (d <= r1)
    return ys[m], xs[m]


_RING = _disk_offsets(R_RING - 1.3, R_RING + 1.3)
_CORE = _disk_offsets(0, R_INNER)


def _sample(ink, pts, offs, dx=0, dy=0):
    ys, xs = offs
    P = np.array(pts)
    X = np.clip(np.rint(P[:, 0:1] + dx + xs[None]).astype(int), 0, ink.shape[1] - 1)
    Y = np.clip(np.rint(P[:, 1:2] + dy + ys[None]).astype(int), 0, ink.shape[0] - 1)
    return ink[Y, X].mean(1)


def _ring_score(ink, pts, dx, dy):
    return _sample(ink, pts, _RING, dx, dy).mean() - 0.5 * _sample(ink, pts, _CORE, dx, dy).mean()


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


def measure(warped):
    """{section: {key: (x, y, score)}} — score = độ mực trung bình trong lõi ô.

    Căn 2 tầng: cả phần (±16px, tránh trượt nửa hàng) rồi từng khối (±6px)."""
    ink = ink_map(warped)
    res = {}
    for sec, blocks in TEMPLATE.items():
        res[sec] = {}
        allpts = [p for blk in blocks for p in blk.values()]
        gx, gy = _align(ink, allpts, search=16)
        for blk in blocks:
            keys = list(blk)
            pts = [blk[k] for k in keys]
            dx, dy = _align(ink, pts, gx, gy, search=6, step=1)
            sc = _sample(ink, pts, _CORE, dx, dy)
            for k, (x, y), s in zip(keys, pts, sc):
                res[sec][k] = (x + dx, y + dy, float(s))
    return res, ink


# ---------------------------------------------------------------- phân loại tô / không tô
FILL_GAP = 18      # ô tô phải đậm hơn nền phiếu ít nhất chừng này
SURE_GAP = 32      # đậm hơn nền chừng này = chắc chắn tô
EMPTY_GAP = 7      # dưới nền + chừng này = chắc chắn trống


def _thresholds(scores):
    """Ngưỡng theo nền từng phần của phiếu (ảnh mờ/tối thì nền cao hơn)."""
    base = float(np.percentile(scores, 40))
    return max(26.0, base + FILL_GAP), base + SURE_GAP, base + EMPTY_GAP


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
    th = {sec: _thresholds([v[2] for v in meas[sec].values()]) for sec in meas}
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
    warped = straighten(im)
    res = read_sheet(warped)
    res['warped'] = warped
    return res
