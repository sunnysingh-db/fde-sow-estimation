"""Workbook compact-layout regression checks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'render'))
from io import BytesIO
import openpyxl as xl
from openpyxl.styles import Alignment
from adaptive import compact

def test_spacing()->None:
    """Check simple and hard line breaks, with a hidden row."""
    wb=xl.Workbook(); sh=wb.active;sh.column_dimensions['A'].width=34
    for i,t in enumerate(['short','first\nsecond','word '*30,'hidden'],1):
        c=sh.cell(i,1,t);c.alignment=Alignment(wrap_text=True);sh.row_dimensions[i].height=100
    sh.row_dimensions[4].hidden=True;compact(wb)
    assert sh.row_dimensions[1].height<=18<sh.row_dimensions[2].height<sh.row_dimensions[3].height
    assert sh.row_dimensions[4].height==100

def test_merge_and_metadata()->None:
    """Check merged rows, direct references and hidden metadata."""
    wb=xl.Workbook();sh=wb.active;sh.title='Labels';sh['A1']='one two three four five six seven eight';sh['A1'].alignment=Alignment(wrap_text=True);sh.merge_cells('A1:G1')
    sh['A2']='=Labels!A1';sh['A2'].alignment=Alignment(wrap_text=True)
    m=wb.create_sheet('_meta');m['A1']='preserve';m.sheet_state='hidden';m.row_dimensions[1].height=72
    compact(wb);assert sh.row_dimensions[1].height<sh.row_dimensions[2].height and m.row_dimensions[1].height==72

def test_repeatable()->None:
    """Do not overwrite populated totals or keep padding across repeated passes."""
    wb=xl.Workbook();sh=wb.active;sh.title='Estimation';sh['A4']='Programme effort (roles)';sh['B4']=42;sh['A5']='Databricks total (roles)';compact(wb)
    original=[d.height for d in sh.row_dimensions.values()];compact(wb)
    assert original==[d.height for d in sh.row_dimensions.values()] and sh['B4'].value==42 and str(sh.merged_cells)=='A5:B5'


def test_consistent_body_height() -> None:
    """Single-line body rows must not jump when bold labels appear."""
    from openpyxl.styles import Font
    w = xl.Workbook()
    for name in ('Overview','Assumptions & OOS','Estimation','Gantt Chart','Volumetric','Pricing','RFP capability map'):
        s = w.create_sheet(name)
        s.column_dimensions['B'].width = 34
        for i in range(6,10):
            c = s.cell(i,2,'Short' if i < 9 else 'One\nTwo')
            c.font = Font(sz=10 if i==6 else 11,bold=i==7)
            c.alignment = Alignment(wrap_text=True)
        s.row_dimensions[5].height=95
    compact(w)
    for s in w.worksheets[1:]:
        assert [s.row_dimensions[i].height for i in range(5,10)] == [6,17,17,17,31]


def test_overflow_safety() -> None:
    """Refuse unreadable text instead of capping it."""
    import pytest
    w=xl.Workbook(); c=w.active['A1']; c.value='Line\n'*40
    c.alignment=Alignment(wrap_text=True)
    with pytest.raises(ValueError,match='refit'): compact(w)
