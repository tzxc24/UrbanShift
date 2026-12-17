"""Set explicit headers, font and provenance in the native charts' embedded workbooks."""
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO
from pathlib import Path
import sys
from openpyxl import load_workbook
from openpyxl.styles import Font
p=Path(sys.argv[1])
draft=p.with_name('with-citations.pptx')
with ZipFile(p) as old, ZipFile(draft,'w',ZIP_DEFLATED) as new:
    for key in old.namelist():
        content=old.read(key)
        if key.endswith('.xlsx'):
            book=load_workbook(BytesIO(content))
            sheet=book.active
            first=key.endswith('package.xlsx')
            sheet['A1']='月份（2025 年）' if first else '带宽（米）'
            row=sheet.max_row+2
            sheet.cell(row,1,'来源')
            sheet.cell(row,2,('City of Chicago, Traffic Crashes - Crashes 2025, data/metadata/data_source.json, monthly.' if first else '第32组，output/metrics/bandwidth.csv 中的 bandwidth 和 clusters 列。'))
            sheet.column_dimensions['A'].width=22
            sheet.column_dimensions['B'].width=85
            for line in sheet:
                for cell in line: cell.font=Font(name='Microsoft YaHei',size=11,bold=cell.row==1)
            stream=BytesIO()
            book.save(stream)
            content=stream.getvalue()
        new.writestr(key,content)
draft.replace(p)

