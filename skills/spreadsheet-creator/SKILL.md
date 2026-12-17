---
name: spreadsheet-creator
description: "Create and update spreadsheets shown as Spreadsheet tabs, one .xlsx file each. Use when the user wants a spreadsheet, a budget, a table of figures or formulas."
metadata:
  author: alive-engine
  version: "2.1"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Spreadsheet Creator

A spreadsheet is one Excel file in the thread workspace. The room shows a
**Spreadsheet tab** per file, where people edit cells and formulas; the same
file opens as is in Excel or Google Sheets.

```
spreadsheets/
  Budget 2027.xlsx     # the file name is the tab title
```

- One workbook per file. Related tables are **sheets** of the same workbook,
  not separate files.
- Only `.xlsx` files directly in `spreadsheets/` become tabs. Do not write
  CSV or JSON for a spreadsheet.

## When NOT to Use

- Cards moving through stages → **kanban-keeper**
- Charts and live metrics → **dashboard-creator**

## Write it with openpyxl

Use Python and `openpyxl` (`pip install openpyxl` if it is missing).

```python
from openpyxl import Workbook
from openpyxl.styles import Font

wb = Workbook()
ws = wb.active
ws.title = "Budget"
ws.append(["Item", "Qty", "Unit price", "Total"])
ws.append(["Laptops", 4, 1200, "=B2*C2"])
ws.append(["Licences", 10, 90, "=B3*C3"])
ws.append(["Total", None, None, "=SUM(D2:D3)"])

for cell in ws[1]:
    cell.font = Font(bold=True)
for row in ws.iter_rows(min_row=2, min_col=3, max_col=4):
    for cell in row:
        cell.number_format = '#,##0.00 "€"'
ws.column_dimensions["A"].width = 24
ws.freeze_panes = "A2"

wb.save("spreadsheets/Budget 2027.xlsx")
```

## Formulas

- Write a formula as a string starting with `=`. Never type a computed
  number where a formula belongs: totals, ratios and lookups stay formulas so
  they follow later edits.
- Addresses are standard Excel: row 1 is the first row, usually the
  headers, so data starts at row 2.
- Another sheet: `='Sheet name'!B2`, `=SUM(Detail!D2:D40)`.
- Classic functions all work (`SUM`, `IF`, `IFS`, `VLOOKUP`, `INDEX`/`MATCH`,
  `SUMIFS`, `COUNTIFS`, `ROUND`, `TEXT`, dates, `PMT`, `NPV`…). These do not
  compute in the tab: `XLOOKUP`, `XMATCH`, `LET`, `LAMBDA`, `INDIRECT`,
  `OFFSET`, and the functions that spill an array (`FILTER`, `SORT`,
  `UNIQUE`, `SEQUENCE`…). Use `INDEX`/`MATCH` instead of `XLOOKUP`.
- Defined names (`wb.defined_names`) are fine for a dropdown list, but a
  formula that uses one does not compute in the tab: write the range,
  `=SUM(Catalog!$D$4:$D$11)`, not `=SUM(Prices)`.
- openpyxl does not compute formulas. The tab computes them on screen; Excel
  and Google Sheets compute them when they open the file.

## Check it before you say it is done

You cannot see the tab, so check the file with `scripts/check.py`, next to
this SKILL.md. Name the cells your summary quotes to print their values:

```bash
pip install formulas    # once; it computes the formulas
python3 <this skill>/scripts/check.py "spreadsheets/Budget 2027.xlsx" Budget!D4
```

It lists what the tab cannot compute, then every formula that ends in an
error (`#VALUE!`, `#REF!`, `#DIV/0!`…). Fix them and run it again until it
prints `OK`. A `#NAME?` on a function the tab computes is a gap in the
`formulas` package, not in the workbook. Quote figures from this output, never
from arithmetic done on the side.

## Update an existing workbook

Edit the file in place so the user's own edits and formatting stay:

```python
from openpyxl import load_workbook

path = "spreadsheets/Budget 2027.xlsx"
wb = load_workbook(path)            # formulas as written
ws = wb["Budget"]
ws.insert_rows(4)                   # openpyxl does not rewrite formulas: fix the ones that move
ws["A4"], ws["B4"], ws["C4"], ws["D4"] = "Screens", 4, 250, "=B4*C4"
ws["D5"] = "=SUM(D2:D4)"
wb.save(path)
```

`load_workbook(path, data_only=True)` reads the last stored results instead
of the formulas. A formula never computed since it was written reads `None`.

To rename the spreadsheet, rename the file.

## Formatting

Bold, italic, font color and size, fills, alignment, wrapping, number
formats, column widths, row heights and merged cells all show in the tab.
Charts (`openpyxl.chart`), data validations and conditional formats stay in
the file when people edit it in the tab, and show in Excel and Sheets.
Keep it plain: a bold header row, number formats on figures, widths that fit
the text.
