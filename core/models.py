import re
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class RawRow:
    """Сырая строка из таблицы."""
    name: str
    size_c: str
    size_d: str
    quantity: int


@dataclass
class CutPiece:
    """Одна заготовка в результате."""
    profile: str
    size: str
    quantity: int


class Report:
    """Итоговый отчёт."""
    def __init__(self):
        self.pieces: List[CutPiece] = []

    @property
    def grouped(self) -> Dict[str, Dict[str, int]]:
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