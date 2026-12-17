#!/usr/bin/env python3
"""Check a workbook before saying it is done.

    python3 check.py "spreadsheets/Budget 2027.xlsx" [Budget!D5 ...]

First what the Spreadsheet tab cannot compute: functions it lacks, defined
names in formulas, sheets that do not exist. Then, with the ``formulas``
package (``pip install formulas``), every formula is computed: the cells that
end in an error are listed, and the cells named after the path are printed.
Exits with 1 when something is wrong.
"""

from __future__ import annotations

import re
import sys
import warnings

from openpyxl import load_workbook

#: Functions the tab does not compute: dynamic arrays, names and references built at run time.
NOT_IN_TAB = {
    'XLOOKUP', 'XMATCH', 'FILTER', 'SORT', 'SORTBY', 'UNIQUE', 'SEQUENCE', 'RANDARRAY',
    'TEXTSPLIT', 'CHOOSECOLS', 'CHOOSEROWS', 'HSTACK', 'VSTACK', 'TOCOL', 'TOROW',
    'TAKE', 'DROP', 'EXPAND', 'WRAPROWS', 'WRAPCOLS', 'LET', 'LAMBDA', 'INDIRECT', 'OFFSET', 'HYPERLINK',
}  # fmt: skip
STRING = re.compile(r'"(?:[^"]|"")*"')
FUNCTION = re.compile(r'(?<![\w.])(?:_xlfn\.|_xlws\.)?([A-Za-z][\w.]*)\s*\(')
SHEET = re.compile(r"(?:'((?:[^']|'')+)'|([A-Za-z_][\w.]*))!")
KEY = re.compile(r"^'?\[[^\]]*\](.+?)'?!([A-Z]+\d+)$")


def formula_cells(wb) -> dict[tuple[str, str], str]:
    """Formulas by (sheet, cell), string literals blanked."""
    return {
        (ws.title, cell.coordinate): STRING.sub('""', cell.value[1:])
        for ws in wb.worksheets
        for row in ws.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith('=')
    }


def tab_problems(wb, cells: dict[tuple[str, str], str]) -> list[str]:
    sheets = {ws.title.upper() for ws in wb.worksheets}
    names = set(wb.defined_names) | {name for ws in wb.worksheets for name in ws.defined_names}
    problems = []
    for (sheet, cell), formula in cells.items():
        at = f'{sheet}!{cell}'
        for fn in sorted({name.upper() for name in FUNCTION.findall(formula)} & NOT_IN_TAB):
            problems.append(f'{at}: {fn} does not compute in the tab')
        for quoted, bare in SHEET.findall(formula):
            if (quoted.replace("''", "'") or bare).upper() not in sheets:
                problems.append(f'{at}: no sheet named {quoted or bare}')
        for name in names:
            if re.search(rf'(?<![\w.!$]){re.escape(name)}(?![\w(!])', formula, re.I):
                problems.append(f'{at}: the defined name {name} does not compute in the tab, write its range')
    return problems


def computed(path: str) -> dict[tuple[str, str], object] | None:
    """Computed values by (upper-case sheet, cell); ``None`` without the formulas package."""
    try:
        import formulas
    except ImportError:
        return None
    warnings.simplefilter('ignore')
    solution = formulas.ExcelModel().loads(path).finish().calculate()
    values = {}
    for key, ranges in solution.items():
        match = KEY.match(key)
        if match:
            value = ranges.value[0, 0]
            values[(match[1].upper(), match[2])] = value.item() if hasattr(value, 'item') else value
    return values


def main(path: str, show: list[str]) -> int:
    wb = load_workbook(path)
    cells = formula_cells(wb)
    print(f'{path}: {len(wb.worksheets)} sheets, {len(cells)} formulas')
    problems = tab_problems(wb, cells)
    values = computed(path)
    if values is None:
        print('Not computed: pip install formulas, then run this again.')
    else:
        from formulas.tokens.operand import XlError

        for (sheet, cell), formula in cells.items():
            value = values.get((sheet.upper(), cell))
            if isinstance(value, XlError):
                problems.append(f'{sheet}!{cell}: {value} from ={formula}')
        for ref in show:
            sheet, _, cell = ref.replace("'", '').rpartition('!')
            print(f'{ref} = {values.get((sheet.upper(), cell.upper()))!r}')
    for problem in problems:
        print(problem)
    print('OK' if not problems else f'{len(problems)} problems')
    return 1 if problems else 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2:]))
