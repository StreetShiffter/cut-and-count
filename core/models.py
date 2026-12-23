from dataclasses import dataclass
from typing import Dict, List
import re



@dataclass
class RawRow:
    """Сырая строка из таблицы (после чтения Excel/OCR)."""
    name: str          # Наименование (колонка B)
    size_c: str        # D1,A,B мм (колонка C)
    size_d: str        # D2,C,D мм (колонка D)
    quantity: int      # Кол,шт (колонка G)


@dataclass
class CutPiece:
    """Одна заготовка в результате."""
    profile: str       # ш20, ш30 и т.д.
    size: str          # 350x500
    quantity: int      # количество


class Report:
    """Итоговый отчёт, сгруппированный по профилям."""
    def __init__(self):
        self.pieces: List[CutPiece] = []

    @property
    def grouped(self) -> Dict[str, Dict[str, int]]:
        """Группировка: {профиль: {размер: количество}}"""
        result = {}
        for p in self.pieces:
            result.setdefault(p.profile, {})
            result[p.profile][p.size] = result[p.profile].get(p.size, 0) + p.quantity
        return result

    @property
    def total(self) -> int:
        return sum(p.quantity for p in self.pieces)

def normalize_size(size: str) -> str:
    """Нормализует размер: меньшая сторона первая. 200x100 → 100x200"""
    if not size or 'x' not in size.lower():
        return size
    parts = re.split(r'[xх]', size, maxsplit=1)
    if len(parts) != 2:
        return size
    try:
        a, b = int(parts[0]), int(parts[1])
        return f"{min(a, b)}x{max(a, b)}"
    except ValueError:
        return size