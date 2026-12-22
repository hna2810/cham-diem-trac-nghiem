"""Chấm cả thư mục ảnh bài thi: ghi điểm lên ảnh + xuất Excel.

Thư mục gốc (cha của app/):
  dap_an/        ảnh phiếu đáp án và/hoặc dap_an.xlsx (nhập tay, ưu tiên hơn ảnh)
  bai_thi/       ảnh bài làm
  danh_sach.xlsx (tuỳ chọn) cột SBD, Họ tên
  cau_hinh.json  điểm từng phần
  ket_qua/       đầu ra
"""
import json
import re
import sys
import traceback
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import omr

ROOT = Path(__file__).resolve().parent.parent
IMG_EXT = {'.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tif', '.tiff', '.heic'}
DEFAULT_CFG = {
    "_ghi_chu": "Điểm môn Toán theo quy chế 2025. Câu bỏ trống trong đáp án = đề không có câu đó.",
    "diem_phan_I_moi_cau": 0.25,
    "diem_phan_II_theo_so_y_dung": [0, 0.1, 0.25, 0.5, 1.0],
    "diem_phan_III_moi_cau": 0.5,
    "quy_ve_thang": 10,
    "so_chu_so_thap_phan": 2
}


# ================================================================ cấu hình & danh sách
def load_cfg(root=ROOT):
    p = root / 'cau_hinh.json'
    if not p.exists():
        p.write_text(json.dumps(DEFAULT_CFG, ensure_ascii=False, indent=2), encoding='utf-8')
    cfg = dict(DEFAULT_CFG)
    cfg.update(json.loads(p.read_text(encoding='utf-8')))
    return cfg


def load_names(root=ROOT):
    p = root / 'danh_sach.xlsx'
    names = {}
    if not p.exists():
        return names
    ws = load_workbook(p, data_only=True).active
    for row in ws.iter_rows(min_row=1, values_only=True):
        if not row or row[0] is None or len(row) < 2:
            continue
        sbd = str(row[0]).strip()
        if sbd.endswith('.0'):
            sbd = sbd[:-2]
        if sbd.isdigit():
            names[sbd.zfill(6)] = str(row[1] or '').strip()
    return names


def fmt(x):
    """Số kiểu Việt: 8,33 / 10."""
    s = f'{x:.2f}'.rstrip('0').rstrip('.')
    return s.replace('.', ',')


# ================================================================ đáp án
# Đáp án = {'p1': [40 x 'A'..'D'|''], 'p2': [8 x [4 x 'Đ'|'S'|'']], 'p3': [6 x 4-ký-tự | '']}
def key_from_sheet(r):
    return {'p1': [a if a in 'ABCD' and a else '' for a in r['p1']],
            'p2': [[v if v in ('Đ', 'S') else '' for v in row] for row in r['p2']],
            'p3': ['' if not s.strip() else s for s in r['p3']]}


def parse_p3(text):
    """'5,13' -> '5,13' ; '-2' -> '-2  ' ; trả None nếu không hợp lệ."""
    t = str(text).strip().replace('.', ',').replace(' ', '')
    if not t:
        return ''
    if len(t) > 4 or not re.fullmatch(r'-?[0-9,]+', t):
        return None
    return t.ljust(4)


def _yn(v):
    v = str(v or '').strip().upper()
    if v in ('Đ', 'D', 'ĐÚNG', 'DUNG', 'T', 'TRUE', '1', 'X'):
        return 'Đ'
    if v in ('S', 'SAI', 'F', 'FALSE', '0'):
        return 'S'
    return ''


def _cell_text(v):
    if v is None:
        return ''
    if isinstance(v, float):
        v = f'{v:.6f}'.rstrip('0').rstrip('.')
    return str(v).strip()


def keys_from_excel(path):
    """Mỗi sheet = 1 mã đề (tên sheet = mã đề, hoặc 'chung')."""
    keys, warns = {}, []
    wb = load_workbook(path, data_only=True)
    for ws in wb.worksheets:
        name = ws.title.strip()
        if name.lower().startswith('hướng dẫn') or name.lower().startswith('huong dan'):
            continue
        made = name.zfill(3) if name.isdigit() else 'chung'
        k = {'p1': [''] * 40, 'p2': [[''] * 4 for _ in range(8)], 'p3': [''] * 6}
        for row in ws.iter_rows(min_row=3, values_only=True):
            row = list(row) + [None] * 12
            # A:Câu B:Đáp án | D:Câu E-H: a b c d | J:Câu K:Đáp án
            if isinstance(row[0], (int, float)) and 1 <= int(row[0]) <= 40:
                a = _cell_text(row[1]).upper()
                if a in ('A', 'B', 'C', 'D'):
                    k['p1'][int(row[0]) - 1] = a
                elif a:
                    warns.append(f'[{name}] P.I câu {int(row[0])}: "{a}" không hợp lệ')
            if isinstance(row[3], (int, float)) and 1 <= int(row[3]) <= 8:
                k['p2'][int(row[3]) - 1] = [_yn(row[4 + i]) for i in range(4)]
            if isinstance(row[9], (int, float)) and 1 <= int(row[9]) <= 6:
                t = _cell_text(row[10])
                v = parse_p3(t)
                if v is None:
                    warns.append(f'[{name}] P.III câu {int(row[9])}: "{t}" không hợp lệ (tối đa 4 ký tự gồm - , số)')
                else:
                    k['p3'][int(row[9]) - 1] = v
        if any(k['p1']) or any(any(x) for x in k['p2']) or any(k['p3']):
            keys[made] = k
    return keys, warns


def write_key_excel(path, keys, sample=False):
    """Ghi đáp án ra Excel cùng định dạng nhập tay (dùng cho file mẫu & file đọc từ ảnh)."""
    wb = Workbook()
    wb.remove(wb.active)
    hd = wb.create_sheet('Hướng dẫn')
    for line in [
        'CÁCH NHẬP ĐÁP ÁN BẰNG TAY',
        '• Mỗi mã đề 1 sheet, đặt tên sheet đúng mã đề (vd 001, 009). Chỉ 1 đề cho tất cả thì đặt tên "chung".',
        '• Phần I: cột B ghi A/B/C/D.',
        '• Phần II: cột E–H ghi Đ hoặc S cho ý a, b, c, d.',
        '• Phần III: cột K ghi đáp án đúng như cách tô (tối đa 4 ký tự: dấu -, dấu phẩy, chữ số), vd 5,13 hoặc -2 hoặc 200.',
        '  Cột K đã để dạng Text; nếu dán số vào, hãy kiểm tra Excel không tự đổi 5,10 thành 5,1.',
        '• Câu nào để trống = đề không có câu đó, phần mềm không chấm câu đó.',
        '• Lưu tên file là dap_an.xlsx trong thư mục dap_an. Nếu cùng mã đề có cả ảnh và Excel thì dùng Excel.',
    ]:
        hd.append([line])
    hd.column_dimensions['A'].width = 120
    hd['A1'].font = Font(bold=True, size=14)
    bold = Font(bold=True)
    head_fill = PatternFill('solid', fgColor='D9EAD3')
    for made, k in keys.items():
        ws = wb.create_sheet(made)
        ws['A1'], ws['D1'], ws['J1'] = 'PHẦN I', 'PHẦN II', 'PHẦN III'
        for c, t in zip('ABDEFGHJK', ['Câu', 'Đáp án', 'Câu', 'a', 'b', 'c', 'd', 'Câu', 'Đáp án']):
            ws[f'{c}2'] = t
        for c in 'ABDEFGHJK':
            ws[f'{c}2'].font = bold
            ws[f'{c}2'].fill = head_fill
            ws[f'{c}1'].font = Font(bold=True, color='1F6F43')
        for i in range(40):
            ws.cell(3 + i, 1, i + 1)
            ws.cell(3 + i, 2, k['p1'][i] or None)
        for i in range(8):
            ws.cell(3 + i, 4, i + 1)
            for j in range(4):
                ws.cell(3 + i, 5 + j, k['p2'][i][j] or None)
        for i in range(6):
            ws.cell(3 + i, 10, i + 1)
            c = ws.cell(3 + i, 11, k['p3'][i].strip() or None)
        for i in range(3, 9):
            ws.cell(i, 11).number_format = '@'
        for c, w in zip('ABCDEFGHIJK', [6, 9, 3, 6, 5, 5, 5, 5, 3, 6, 10]):
            ws.column_dimensions[c].width = w
        for row in ws.iter_rows(min_row=2, max_row=42):
            for c in row:
                c.alignment = Alignment(horizontal='center')
    if sample:
        wb.move_sheet('Hướng dẫn', offset=0)
    wb.save(path)


def load_keys(root=ROOT, log=print):
    """Đọc mọi đáp án trong dap_an/. Trả {made: key}, {made: nguồn}."""
    d = root / 'dap_an'
    d.mkdir(exist_ok=True)
    keys, src = {}, {}
    img_keys = {}
    # cũ -> mới: cùng mã đề thì ảnh mới nhất thắng
    for p in sorted(d.iterdir(), key=lambda p: p.stat().st_mtime):
        if p.suffix.lower() not in IMG_EXT:
            continue
        try:
            r = omr.read_image(p)
        except Exception as e:
            log(f'  ! Ảnh đáp án {p.name}: {e}')
            continue
        made = r['made'] if r['made'].isdigit() else None
        if not made:
            m = re.search(r'(?<!\d)(\d{3})(?!\d)', p.stem)
            made = m.group(1) if m and 'chung' not in p.stem else 'chung'
        k = key_from_sheet(r)
        if made in img_keys:
            log(f'  Mã đề {made} có nhiều ảnh đáp án → dùng ảnh mới nhất {p.name}')
        img_keys[made] = k
        keys[made], src[made] = k, f'ảnh {p.name}'
        n = sum(1 for a in k['p1'] if a) + sum(1 for q in k['p2'] if any(q)) + sum(1 for s in k['p3'] if s)
        log(f'  Đáp án từ ảnh {p.name} → mã đề {made} ({n} câu)')
        for f in r['flags']:
            if 'báo danh' not in f and not f.startswith('SBD') and not f.startswith('Mã đề'):
                log(f'    ⚠ {f}')
    xl = d / 'dap_an.xlsx'
    if xl.exists():
        try:
            xk, warns = keys_from_excel(xl)
            for w in warns:
                log(f'  ⚠ {w}')
            for made, k in xk.items():
                if made in keys:
                    log(f'  Mã đề {made}: dùng Excel nhập tay (bỏ qua {src[made]})')
                keys[made], src[made] = k, 'Excel nhập tay'
                log(f'  Đáp án nhập tay sheet {made}')
        except Exception as e:
            log(f'  ! Không đọc được dap_an.xlsx: {e}')
    else:
        write_key_excel(d / 'dap_an_mau.xlsx', {'chung': {'p1': [''] * 40, 'p2': [[''] * 4] * 8, 'p3': [''] * 6}},
                        sample=True)
    if img_keys:
        (root / 'ket_qua').mkdir(exist_ok=True)
        try:
            write_key_excel(root / 'ket_qua' / 'dap_an_doc_tu_anh.xlsx', img_keys)
        except PermissionError:
            log('  ! dap_an_doc_tu_anh.xlsx đang mở trong Excel, không ghi đè được')
    return keys, src


def pick_key(made, keys):
    if made in keys:
        return made, None
    if len(keys) == 1:
        m = next(iter(keys))
        note = None if m == 'chung' else f'Mã đề "{made}" không có đáp án, dùng đáp án mã {m}'
        return m, note
    if 'chung' in keys:
        return 'chung', f'Mã đề "{made}" không có đáp án riêng, dùng đáp án chung'
    return None, f'Không có đáp án cho mã đề "{made}"'


# ================================================================ chấm
def grade(r, key, cfg):
    """Trả dict điểm + chi tiết từng câu (chỉ những câu có trong đáp án)."""
    det = []                      # (phần, nhãn, bài làm, đáp án, điểm, tối đa)
    p1s = p1m = 0.0
    for i, a in enumerate(key['p1']):
        if not a:
            continue
        s = r['p1'][i]
        pt = cfg['diem_phan_I_moi_cau'] if s == a else 0
        p1s += pt
        p1m += cfg['diem_phan_I_moi_cau']
        det.append(('I', f'{i + 1}', s, a, pt, cfg['diem_phan_I_moi_cau']))
    ladder = cfg['diem_phan_II_theo_so_y_dung']
    p2s = p2m = 0.0
    for i, row in enumerate(key['p2']):
        keyed = [j for j in range(4) if row[j]]
        if not keyed:
            continue
        ok = sum(1 for j in keyed if r['p2'][i][j] == row[j])
        pt = ladder[-1] if ok == len(keyed) else ladder[ok]
        p2s += pt
        p2m += ladder[-1]
        det.append(('II', f'{i + 1}', ''.join(r['p2'][i][j] or '_' for j in range(4)),
                    ''.join(row[j] or '_' for j in range(4)), pt, ladder[-1]))
    p3s = p3m = 0.0
    for i, a in enumerate(key['p3']):
        if not a:
            continue
        s = r['p3'][i]
        # tô lệch cột (vd chỉ tô cột 2) vẫn tính nếu dãy ký tự giống đáp án
        pt = cfg['diem_phan_III_moi_cau'] if s.strip() == a.strip() else 0
        p3s += pt
        p3m += cfg['diem_phan_III_moi_cau']
        det.append(('III', f'{i + 1}', s.strip(), a.strip(), pt, cfg['diem_phan_III_moi_cau']))
    raw, mx = p1s + p2s + p3s, p1m + p2m + p3m
    final = round(raw / mx * cfg['quy_ve_thang'], cfg['so_chu_so_thap_phan']) if mx else 0
    return {'p1': p1s, 'p1max': p1m, 'p2': p2s, 'p2max': p2m, 'p3': p3s, 'p3max': p3m,
            'raw': round(raw, 4), 'max': round(mx, 4), 'diem': final, 'detail': det}


# ================================================================ vẽ lên ảnh
GREEN, RED, YELLOW, BLUE = (22, 163, 74), (220, 38, 38), (245, 180, 0), (37, 99, 235)
FONT_DIR = Path('C:/Windows/Fonts')


def _font(size, bold=False):
    for n in (['arialbd.ttf', 'segoeuib.ttf'] if bold else ['arial.ttf', 'segoeui.ttf']):
        try:
            return ImageFont.truetype(str(FONT_DIR / n), size)
        except OSError:
            continue
    return ImageFont.load_default()


def annotate(r, key, g, info):
    warped = r['warped']
    img = Image.fromarray(cv2.cvtColor(warped, cv2.COLOR_BGR2RGB)).convert('RGBA')
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cells = r['cells']
    rad = 12

    def ring(xy, col, w=3, rr=rad):
        x, y = xy
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=col + (255,), width=w)

    def dot(xy, col, rr=4):
        x, y = xy
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col + (255,))

    if key:
        for i, a in enumerate(key['p1']):
            if not a:
                continue
            s = r['p1'][i]
            for L in 'ABCD':
                xy = cells['p1'][(i, L)][:2]
                chosen = s == L or (s == '*' and cells['p1'][(i, L)][2] > r['th']['p1'][0])
                if L == a:
                    ring(xy, GREEN, 3 if chosen else 2)
                    if not chosen:
                        dot(xy, GREEN)
                elif chosen:
                    ring(xy, RED, 3)
        for i, row in enumerate(key['p2']):
            if not any(row):
                continue
            for j in range(4):
                if not row[j]:
                    continue
                s = r['p2'][i][j]
                for v, code in (('Đ', 'D'), ('S', 'S')):
                    xy = cells['p2'][(i, j, code)][:2]
                    chosen = s == v or (s == '*' and cells['p2'][(i, j, code)][2] > r['th']['p2'][0])
                    if v == row[j]:
                        ring(xy, GREEN, 3 if chosen else 2)
                        if not chosen:
                            dot(xy, GREEN)
                    elif chosen:
                        ring(xy, RED, 3)
            pt = next(x[4] for x in g['detail'] if x[0] == 'II' and x[1] == f'{i + 1}')
            cxq = (cells['p2'][(i, 0, 'D')][0] + cells['p2'][(i, 0, 'S')][0]) / 2
            col = GREEN if pt >= g['_p2full'] else (RED if pt == 0 else (234, 88, 12))
            _tag(d, (cxq, cells['p2'][(i, 0, 'D')][1] - 74), f'{fmt(pt)}đ', col)
        for i, a in enumerate(key['p3']):
            if not a:
                continue
            s = r['p3'][i]
            okq = s.strip() == a.strip()
            if okq:
                a = s  # Respect equivalent numeric answers shifted within the four columns.
            for c in range(4):
                for k, (x, y, sc) in cells['p3'].items():
                    if k[0] != i or k[1] != c:
                        continue
                    chosen = s[c] == k[2] or (s[c] == '*' and sc > r['th']['p3'][0])
                    if a[c] == k[2]:
                        ring((x, y), GREEN, 3 if chosen else 2)
                        if not chosen:
                            dot((x, y), GREEN)
                    elif chosen:
                        ring((x, y), RED, 3)
            pt = cfg_p3 = next(x[4] for x in g['detail'] if x[0] == 'III' and x[1] == f'{i + 1}')
            _tag(d, (cells['p3'][(i, 3, '0')][0] - 18, cells['p3'][(i, 0, '-')][1] - 60),
                 f'{fmt(pt)}đ', GREEN if okq else RED)
    for (x, y) in r['flag_pts']:
        d.ellipse([x - 15, y - 15, x + 15, y + 15], outline=YELLOW + (255,), width=4)

    # ---- tem điểm ở ô "cán bộ coi thi" (góc trên trái)
    bx0, by0, bx1, by1 = 42, 142, 282, 462
    d.rounded_rectangle([bx0, by0, bx1, by1], 14, fill=(255, 255, 255, 235),
                        outline=RED + (255,), width=4)
    cx = (bx0 + bx1) / 2
    d.text((cx, by0 + 22), 'ĐIỂM', font=_font(24, True), fill=RED + (255,), anchor='mm')
    big = fmt(g['diem']) if g else '—'
    d.text((cx, by0 + 88), big, font=_font(84 if len(big) <= 4 else 66, True), fill=RED + (255,), anchor='mm')
    y = by0 + 150
    lines = []
    if g:
        if g['p1max']:
            lines.append(f'P.I: {fmt(g["p1"])}/{fmt(g["p1max"])}')
        if g['p2max']:
            lines.append(f'P.II: {fmt(g["p2"])}/{fmt(g["p2max"])}')
        if g['p3max']:
            lines.append(f'P.III: {fmt(g["p3"])}/{fmt(g["p3max"])}')
        if abs(g['max'] - 10) > 1e-6:
            lines.append(f'Thô {fmt(g["raw"])}/{fmt(g["max"])} → thang 10')
    lines.append(f'Mã đề {info["made"]} · SBD {info["sbd"]}')
    if info.get('name'):
        lines.append(info['name'])
    f17 = _font(17, True)
    for ln in lines:
        d.text((cx, y), ln, font=f17, fill=(30, 30, 30, 255), anchor='mm')
        y += 25
    if info['flags'] or info.get('note'):
        d.rounded_rectangle([bx0 + 10, by1 - 36, bx1 - 10, by1 - 8], 8, fill=YELLOW + (255,))
        d.text((cx, by1 - 22), 'CẦN XEM LẠI', font=_font(17, True), fill=(60, 40, 0, 255), anchor='mm')
    out = Image.alpha_composite(img, ov).convert('RGB')
    return cv2.cvtColor(np.array(out), cv2.COLOR_RGB2BGR)


def _tag(d, center, text, col):
    """Nhãn điểm nhỏ dạng viên thuốc."""
    f = _font(16, True)
    x, y = center
    w = d.textlength(text, font=f) + 14
    d.rounded_rectangle([x - w / 2, y - 11, x + w / 2, y + 11], 10, fill=col + (255,))
    d.text((x, y), text, font=f, fill=(255, 255, 255, 255), anchor='mm')


# ================================================================ chấm 1 ảnh
def process(path_or_img, name, keys, src, cfg, names, out_dir, selected=None):
    r = omr.read_image(path_or_img)
    made = r['made']
    if selected and selected not in keys:
        raise ValueError('Đề đã chọn không còn trong danh sách')
    if selected and selected != 'chung' and made != selected:
        raise ValueError(f'Mã trên phiếu {made} khác mã đã chọn {selected}. Kiểm tra hoặc đổi đề.')
    mk, note = (selected, None) if selected else pick_key(made, keys)
    key = keys.get(mk) if mk else None
    g = grade(r, key, cfg) if key else None
    if g:
        g['_p2full'] = cfg['diem_phan_II_theo_so_y_dung'][-1]
    sbd = r['sbd']
    info = {'file': name, 'sbd': sbd, 'made': made, 'key': mk, 'key_src': src.get(mk, ''),
            'name': names.get(sbd, ''), 'flags': list(r['flags']), 'note': note, 'read': r}
    if note:
        info['flags'].insert(0, note)
    im = annotate(r, key, g, info)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(name).stem
    out_path = out_dir / f'{stem}_cham.jpg'
    omr.imwrite(out_path, im)
    info['out'] = out_path
    info['g'] = g
    return info


# ================================================================ Excel
THIN = Side(style='thin', color='BBBBBB')
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
F_OK = PatternFill('solid', fgColor='D1FADF')
F_BAD = PatternFill('solid', fgColor='FEE4E2')
F_WARN = PatternFill('solid', fgColor='FEF0C7')
F_HEAD = PatternFill('solid', fgColor='1F6F43')


def _head(ws, row, titles, widths=None):
    for i, t in enumerate(titles, 1):
        c = ws.cell(row, i, t)
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = F_HEAD
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        c.border = BOX
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = f'A{row + 1}'


def mistakes(g):
    if not g:
        return []
    errors = []
    for part, number, got, want, _, _ in g['detail']:
        pairs = zip(got, want) if part == 'II' else [(got, want)]
        for j, (s, a) in enumerate(pairs):
            if a == '_' or s == a:
                continue
            label = part + '.' + number + ('abcd'[j] if part == 'II' else '')
            text = 'Bỏ trống' if not s or s == '_' else 'Tô nhiều' if '*' in s else s
            errors.append(f'{label} · {text} → {a}')
    return errors


def write_excel(results, keys, src, path):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Bảng điểm'
    ws['A1'] = f'BẢNG ĐIỂM — chấm lúc {datetime.now():%H:%M %d/%m/%Y} — {len(results)} bài'
    ws['A1'].font = Font(bold=True, size=14)
    _head(ws, 3, ['STT', 'SBD', 'Họ tên', 'Mã đề', 'P.I', 'P.II', 'P.III', 'Điểm thô', 'Tối đa',
                  'ĐIỂM (thang 10)', 'Cần xem lại', 'Mở ảnh', 'File gốc', 'Ảnh đã chấm', 'Lỗi sai · Bài làm → Đáp án'],
          [5, 9, 24, 8, 7, 7, 7, 9, 8, 11, 60, 16, 24, 30, 65])
    ws.row_dimensions[3].height = 32
    for i, it in enumerate(results, 1):
        g = it.get('g')
        row = [i, it.get('sbd', ''), it.get('name', ''), it.get('made', ''),
               g and g['p1'], g and g['p2'], g and g['p3'], g and g['raw'], g and g['max'],
               g and g['diem'], '; '.join(it.get('flags', []) + ([it['error']] if it.get('error') else [])),
               'Mở ảnh' if it.get('out') else '', it['file'], '', ('   •   '.join(mistakes(g)) or 'Không có lỗi') if g else 'Chưa chấm']
        ws.append(row)
        rr = ws.max_row
        for c in ws[rr]:
            c.border = BOX
            c.alignment = Alignment(vertical='center', wrap_text=c.column in (11, 15))
        ws.cell(rr, 10).font = Font(bold=True, size=12, color='B42318')
        for col in (5, 6, 7, 8, 9, 10):
            ws.cell(rr, col).number_format = '0.##'
        if it.get('out'):
            image_path = Path(it['out'])
            if image_path.is_file():
                image = ExcelImage(str(image_path))
                factor = min(180 / image.width, 265 / image.height)
                image.width, image.height = round(image.width * factor), round(image.height * factor)
                ws.add_image(image, f'N{rr}')
                ws.row_dimensions[rr].height = 210
            else:
                ws.cell(rr, 14, 'Thiếu ảnh')
            c = ws.cell(rr, 12)
            c.hyperlink = str(Path('anh_da_cham') / Path(it['out']).name)
            c.font = Font(color='1D4ED8', underline='single')
        if it.get('flags') or it.get('error'):
            ws.cell(rr, 11).fill = F_WARN
            for col in (1, 2, 3):
                ws.cell(rr, col).fill = F_WARN

    # ---- Chi tiết
    wd = wb.create_sheet('Chi tiết')
    graded = [it for it in results if it.get('g')]
    for mk in sorted({it['key'] for it in graded}):
        group = [it for it in graded if it['key'] == mk]
        start = wd.max_row + 2 if wd.max_row > 1 else 1
        wd.cell(start, 1, f'Đáp án {mk} ({src.get(mk, "")}) — {len(group)} bài').font = Font(bold=True, size=13)
        det0 = group[0]['g']['detail']
        titles = ['SBD', 'Họ tên', 'Điểm'] + [f'{p}.{n}' for p, n, *_ in det0]
        for i, t in enumerate(titles, 1):
            c = wd.cell(start + 1, i, t)
            c.font = Font(bold=True, color='FFFFFF')
            c.fill = F_HEAD
            c.alignment = Alignment(horizontal='center')
        r0 = start + 2
        wd.cell(r0, 1, 'ĐÁP ÁN').font = Font(bold=True)
        for j, (_, _, _, a, _, _) in enumerate(det0, 4):
            c = wd.cell(r0, j, a)
            c.font = Font(bold=True, color='1F6F43')
            c.alignment = Alignment(horizontal='center')
        for k, it in enumerate(group, 1):
            rr = r0 + k
            wd.cell(rr, 1, it['sbd'])
            wd.cell(rr, 2, it['name'])
            wd.cell(rr, 3, it['g']['diem']).font = Font(bold=True)
            for j, (_, _, s, _, pt, mx) in enumerate(it['g']['detail'], 4):
                c = wd.cell(rr, j, s if s else '—')
                c.alignment = Alignment(horizontal='center')
                c.fill = F_OK if pt >= mx else (F_BAD if pt == 0 else F_WARN)
                c.border = BOX
    wd.column_dimensions['B'].width = 22
    for j in range(4, 80):
        wd.column_dimensions[get_column_letter(j)].width = 7

    # ---- Thống kê
    st = wb.create_sheet('Thống kê')
    _head(st, 1, ['Mã đề', 'Câu', 'Đáp án', 'Số bài', 'Đúng hoàn toàn', 'Tỉ lệ đúng', 'Câu trả lời sai hay gặp'],
          [9, 8, 10, 8, 14, 11, 40])
    for mk in sorted({it['key'] for it in graded}):
        group = [it for it in graded if it['key'] == mk]
        det0 = group[0]['g']['detail']
        for j, (p, n, _, a, _, mx) in enumerate(det0):
            answers = [it['g']['detail'][j] for it in group]
            ok = sum(1 for x in answers if x[4] >= x[5])
            wrong = {}
            for x in answers:
                if x[4] < x[5]:
                    wrong[x[2] or '(bỏ trống)'] = wrong.get(x[2] or '(bỏ trống)', 0) + 1
            top = ', '.join(f'{k}: {v}' for k, v in sorted(wrong.items(), key=lambda t: -t[1])[:3])
            st.append([mk, f'{p}.{n}', a.strip(), len(group), ok, ok / len(group), top])
            c = st.cell(st.max_row, 6)
            c.number_format = '0%'
            rate = ok / len(group)
            c.fill = F_OK if rate >= 0.7 else (F_BAD if rate < 0.4 else F_WARN)

    # ---- Đáp án đã dùng
    da = wb.create_sheet('Đáp án đã dùng')
    da.append(['Mã đề', 'Nguồn', 'Phần I', 'Phần II', 'Phần III'])
    for mk, k in keys.items():
        da.append([mk, src.get(mk, ''),
                   ' '.join(f'{i + 1}{a}' for i, a in enumerate(k['p1']) if a),
                   ' | '.join(f'{i + 1}:' + ''.join(v or '_' for v in row) for i, row in enumerate(k['p2']) if any(row)),
                   ' | '.join(f'{i + 1}: {s.strip()}' for i, s in enumerate(k['p3']) if s)])
    for c, w in zip('ABCDE', [8, 22, 60, 50, 40]):
        da.column_dimensions[c].width = w
    for row in da.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
    da['A1'].font = da['B1'].font = da['C1'].font = da['D1'].font = da['E1'].font = Font(bold=True)
    wb.save(path)


# ================================================================ chạy cả thư mục
def run(root=ROOT, log=print):
    root = Path(root)
    cfg = load_cfg(root)
    names = load_names(root)
    (root / 'bai_thi').mkdir(exist_ok=True)
    out_root = root / 'ket_qua'
    out_img = out_root / 'anh_da_cham'
    log('== Đọc đáp án ==')
    keys, src = load_keys(root, log)
    if not keys:
        log('!! Chưa có đáp án. Bỏ ảnh phiếu đáp án hoặc dap_an.xlsx vào thư mục dap_an rồi chạy lại.')
        return None
    files = sorted(p for p in (root / 'bai_thi').rglob('*') if p.suffix.lower() in IMG_EXT)
    log(f'== Chấm {len(files)} bài ==')
    results = []
    for i, p in enumerate(files, 1):
        rel = str(p.relative_to(root / 'bai_thi'))
        try:
            it = process(p, rel.replace('\\', '_').replace('/', '_'), keys, src, cfg, names, out_img)
            it['file'] = rel
            g = it['g']
            log(f'  [{i}/{len(files)}] {rel}: SBD {it["sbd"]} · mã {it["made"]} → '
                f'{fmt(g["diem"]) if g else "không chấm được"}' + ('  ⚠' if it['flags'] else ''))
        except Exception as e:
            it = {'file': rel, 'sbd': '', 'made': '', 'error': f'Lỗi: {e}', 'flags': []}
            log(f'  [{i}/{len(files)}] {rel}: LỖI — {e}')
        results.append(it)
    results.sort(key=lambda it: (it.get('sbd') or 'zzz', it['file']))
    xl = out_root / 'bang_diem.xlsx'
    try:
        write_excel(results, keys, src, xl)
    except PermissionError:
        xl = out_root / f'bang_diem_{datetime.now():%H%M%S}.xlsx'
        write_excel(results, keys, src, xl)
        log('  (bang_diem.xlsx đang mở trong Excel nên lưu tên khác)')
    log(f'== Xong: {xl}')
    return xl, results


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
    try:
        run(root)
    except Exception:
        traceback.print_exc()
