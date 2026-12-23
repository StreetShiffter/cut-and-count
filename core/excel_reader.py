import pandas as pd
from typing import List, Optional
from .models import RawRow


def find_column_fuzzy(df_columns: list, keywords: list) -> Optional[str]:
    """
    Ищет колонку, которая содержит ВСЕ ключевые слова (без учета регистра).
    """
    for col in df_columns:
        col_lower = str(col).lower()
        if all(kw.lower() in col_lower for kw in keywords):
            return col
    return None


def read_excel(file_path: str) -> List[RawRow]:
    """Читает Excel и возвращает список RawRow."""
    df = pd.read_excel(file_path)

    # Ищем колонки по ключевым словам
    col_name = find_column_fuzzy(df.columns, ['наименование'])
    col_size_c = find_column_fuzzy(df.columns, ['d1'])
    col_size_d = find_column_fuzzy(df.columns, ['d2'])
    col_qty = find_column_fuzzy(df.columns, ['кол', 'шт'])

    # Проверка на критические ошибки
    missing = []
    if not col_name: missing.append('Наименование')
    if not col_size_c: missing.append('Размер C (D1...)')
    if not col_qty: missing.append('Количество (Кол,шт)')

    if missing:
        raise ValueError(
            f"Не удалось найти важные колонки: {', '.join(missing)}\n\n"
            f"Список колонок в файле:\n{list(df.columns)}"
        )

    rows = []
    for _, row in df.iterrows():
        try:
            qty_val = row[col_qty]
            qty = int(float(qty_val)) if pd.notna(qty_val) else 0
        except (ValueError, TypeError):
            qty = 0

        size_c_val = row.get(col_size_c)
        size_d_val = row.get(col_size_d)

        rows.append(RawRow(
            name=str(row[col_name]) if pd.notna(row[col_name]) else '',
            size_c=str(size_c_val).strip() if pd.notna(size_c_val) else '',
            size_d=str(size_d_val).strip() if pd.notna(size_d_val) else '',
            quantity=qty,
        ))

    return rows