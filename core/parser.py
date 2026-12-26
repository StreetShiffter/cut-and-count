import re
from typing import List
from .models import RawRow, CutPiece, Report


def extract_markers(name: str) -> List[str]:
    """Извлекает маркеры (ш20, ш30). Игнорирует 'фл', 'нип'."""
    return re.findall(r'(ш\d+)', str(name).lower())


def is_round_size(size: str) -> bool:
    """Проверяет, является ли размер круглым (Ф/Φ)."""
    return bool(re.match(r'^[фφ]\d+', size.lower()))


def is_single_side(name: str) -> bool:
    """Изделия с одной стенкой: заглушки и врезки. Считаем кол-во ×1."""
    n = str(name).lower()
    return 'заглушк' in n or 'врезк' in n


def process_row(row: RawRow) -> List[CutPiece]:
    """Обрабатывает одну строку по бизнес-логике."""
    markers = extract_markers(row.name)
    if not markers:
        return []

    pieces = []
    qty = row.quantity
    is_single_side_item = is_single_side(row.name)  # ← новое имя

    # ===== 1 МАРКЕР =====
    if len(markers) == 1:
        marker = markers[0]
        if row.size_d and not is_round_size(row.size_d):
            pieces.append(CutPiece(marker, row.size_c, qty))
            pieces.append(CutPiece(marker, row.size_d, qty))
        else:
            if is_single_side_item:  # ← ИСПРАВЛЕНО: было is_cap_item
                pieces.append(CutPiece(marker, row.size_c, qty))
            else:
                pieces.append(CutPiece(marker, row.size_c, qty * 2))

    # ===== 2 МАРКЕРА =====
    elif len(markers) == 2:
        m1, m2 = markers[0], markers[1]
        if row.size_d and not is_round_size(row.size_d):
            pieces.append(CutPiece(m1, row.size_c, qty))
            pieces.append(CutPiece(m2, row.size_d, qty))
        else:
            if m1 == m2:
                pieces.append(CutPiece(m1, row.size_c, qty * 2))
            else:
                pieces.append(CutPiece(m1, row.size_c, qty))

    # ===== 3 МАРКЕРА (тройник) =====
    elif len(markers) >= 3:
        m1, m2, m3 = markers[0], markers[1], markers[2]

        if not row.size_d or is_round_size(row.size_d):
            if m1 == m2 == m3:
                pieces.append(CutPiece(m1, row.size_c, qty * 3))
            else:
                pieces.append(CutPiece(m1, row.size_c, qty))
                pieces.append(CutPiece(m2, row.size_c, qty))
                pieces.append(CutPiece(m3, row.size_c, qty))
        else:
            pieces.append(CutPiece(m1, row.size_c, qty))
            pieces.append(CutPiece(m2, row.size_d, qty))
            pieces.append(CutPiece(m3, row.size_c, qty))

    return pieces


def calculate(rows: List[RawRow]) -> Report:
    report = Report()
    for row in rows:
        report.pieces.extend(process_row(row))
    return report