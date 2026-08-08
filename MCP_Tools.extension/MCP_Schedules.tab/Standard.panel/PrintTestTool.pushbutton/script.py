# -*- coding: utf-8 -*-
"""
Revit 字型大小、框線與線型顏色列印 Torture Test 測試工具 (pyRevit Python Edition)
自動尋找圖框建立 TEST-01 圖紙與 1:1 詳圖視圖 (Drafting View)，並支援一鍵清理還原。
"""

import sys
import clr
from System import DateTime
from pyrevit import revit, DB, UI, forms

doc = revit.doc
uidoc = revit.uidoc

SHEET_NUMBER = "TEST-01"
SHEET_NAME = "字型與線型列印測試圖紙"
VIEW_NAME = "字型與線型列印測試視圖"
FONT_NAME = "微軟正黑體"

def clean_up():
    """一鍵清理測試圖紙、詳圖視圖與臨時建立的文字類型"""
    t = DB.Transaction(doc, "一鍵清理列印測試圖紙與視圖 (pyRevit)")
    t.Start()
    deleted_count = 0
    
    # 刪除 TEST-01 圖紙
    sheets = DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet).ToElements()
    for s in sheets:
        if s.SheetNumber.Equals(SHEET_NUMBER, System.StringComparison.OrdinalIgnoreCase):
            doc.Delete(s.Id)
            deleted_count += 1

    # 刪除詳圖視圖
    views = DB.FilteredElementCollector(doc).OfClass(DB.ViewDrafting).ToElements()
    for v in views:
        if "字型與線型列印測試視圖" in v.Name:
            doc.Delete(v.Id)
            deleted_count += 1

    # 刪除臨時建立的 TextNoteType
    text_types = DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType).ToElements()
    for tt in text_types:
        if tt.Name.StartsWith("TestFont_"):
            try:
                doc.Delete(tt.Id)
                deleted_count += 1
            except:
                pass
                
    t.Commit()
    forms.alert("✅ 已成功刪除測試圖紙、詳圖視圖與臨時文字類型（共刪除 %d 個元件），專案已還原為乾淨狀態！" % deleted_count, title="清理完成")

def get_or_create_font_type(name, height_feet, width_factor, show_border):
    existing = DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType).ToElements()
    for t in existing:
        if t.Name.Equals(name, System.StringComparison.OrdinalIgnoreCase):
            return t
            
    default_id = doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)
    default_type = doc.GetElement(default_id)
    if not default_type:
        return None
        
    try:
        new_type = default_type.Duplicate(name)
        p_font = new_type.get_Parameter(DB.BuiltInParameter.TEXT_FONT)
        if p_font and not p_font.IsReadOnly:
            p_font.Set(FONT_NAME)
            
        p_size = new_type.get_Parameter(DB.BuiltInParameter.TEXT_SIZE)
        if p_size and not p_size.IsReadOnly:
            p_size.Set(height_feet)
            
        p_width = new_type.get_Parameter(DB.BuiltInParameter.TEXT_WIDTH_SCALE)
        if p_width and not p_width.IsReadOnly:
            p_width.Set(width_factor)
            
        p_border = new_type.get_Parameter(DB.BuiltInParameter.TEXT_BOX_VISIBILITY)
        if p_border and not p_border.IsReadOnly:
            p_border.Set(1 if show_border else 0)
            
        return new_type
    except Exception as e:
        return default_type

def run_test_build():
    # 尋找圖框與製圖視圖類型
    titleblock = DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_TitleBlocks).WhereElementIsElementType().FirstElement()
    if not titleblock:
        forms.alert("⚠️ 專案中未找到任何圖框族群！無法建立圖紙。", title="警告")
        return
        
    drafting_types = DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType).ToElements()
    drafting_type = None
    for vt in drafting_types:
        if vt.ViewFamily == DB.ViewFamily.Drafting:
            drafting_type = vt
            break
            
    if not drafting_type:
        forms.alert("⚠️ 專案中未找到製圖視圖類型！", title="警告")
        return

    t = DB.Transaction(doc, "建立字型與線型列印測試圖紙 (pyRevit)")
    t.Start()
    
    # 1. 建立 1:1 製圖視圖
    drafting_view = DB.ViewDrafting.Create(doc, drafting_type.Id)
    drafting_view.Name = "%s_%s" % (VIEW_NAME, DateTime.Now.ToString("HHmmss"))
    drafting_view.Scale = 1

    # 2. 字型 Torture Test
    start_x = 0.0
    start_y = 5.0
    
    DB.TextNote.Create(doc, drafting_view.Id, DB.XYZ(start_x, start_y, 0), "【一、 字型大小與字寬比例列印測試 (微軟正黑體)】", DB.TextNoteOptions(doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)))
    start_y -= 0.5
    
    # 1mm 至 20mm
    for h in range(1, 21):
        height_feet = (h / 1000.0) * 3.28084
        ftype = get_or_create_font_type("TestFont_%dmm" % h, height_feet, 1.0, False)
        if ftype:
            sample_text = "%dmm: 字體列印測試 變 (Height=%dmm)" % (h, h)
            DB.TextNote.Create(doc, drafting_view.Id, DB.XYZ(start_x, start_y, 0), sample_text, DB.TextNoteOptions(ftype.Id))
        start_y -= (height_feet * 1.8 + 0.05)

    # 字寬 0.5 ~ 1.0 加框測試 (3mm, 5mm, 10mm)
    start_y -= 0.5
    DB.TextNote.Create(doc, drafting_view.Id, DB.XYZ(start_x, start_y, 0), "【二、 關鍵字高 (3mm, 5mm, 10mm) 字寬比例 (0.5~1.0) 加框極限測試】", DB.TextNoteOptions(doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)))
    start_y -= 0.5

    for h in [3, 5, 10]:
        height_feet = (h / 1000.0) * 3.28084
        cur_x = start_x
        for wf in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
            ftype = get_or_create_font_type("TestFont_%dmm_W%.1f_Box" % (h, wf), height_feet, wf, True)
            if ftype:
                sample_text = "變 %dmm (W:%.1f)" % (h, wf)
                DB.TextNote.Create(doc, drafting_view.Id, DB.XYZ(cur_x, start_y, 0), sample_text, DB.TextNoteOptions(ftype.Id))
            cur_x += 0.8
        start_y -= (height_feet * 2.2 + 0.15)

    # 3. 線型與 10 色 Torture Test
    line_x = 6.0
    line_y = 5.0
    DB.TextNote.Create(doc, drafting_view.Id, DB.XYZ(line_x, line_y, 0), "【三、 線型、線粗與 10 種顏色列印測試】", DB.TextNoteOptions(doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)))
    line_y -= 0.5

    # 線粗 1 ~ 10
    for lw in range(1, 11):
        p1 = DB.XYZ(line_x, line_y, 0)
        p2 = DB.XYZ(line_x + 3.0, line_y, 0)
        line = DB.Line.CreateBound(p1, p2)
        dc = doc.Create.NewDetailCurve(drafting_view, line)
        DB.TextNote.Create(doc, drafting_view.Id, DB.XYZ(line_x + 3.2, line_y - 0.05, 0), "線粗 %d" % lw, DB.TextNoteOptions(doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)))
        line_y -= 0.15

    line_y -= 0.5
    DB.TextNote.Create(doc, drafting_view.Id, DB.XYZ(line_x, line_y, 0), "【四、 10 種基本顏色連續線測試 (線粗 1)】", DB.TextNoteOptions(doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)))
    line_y -= 0.5

    colors = [
        ("1. 紅色 (Red)", DB.Color(255, 0, 0)),
        ("2. 綠色 (Green)", DB.Color(0, 176, 80)),
        ("3. 藍色 (Blue)", DB.Color(0, 112, 192)),
        ("4. 黃色 (Yellow)", DB.Color(255, 192, 0)),
        ("5. 青色 (Cyan)", DB.Color(0, 176, 240)),
        ("6. 紫色 (Magenta)", DB.Color(112, 48, 160)),
        ("7. 黑色 (Black)", DB.Color(0, 0, 0)),
        ("8. 灰色 (Gray)", DB.Color(128, 128, 128)),
        ("9. 橘色 (Orange)", DB.Color(237, 125, 49)),
        ("10. 棕色 (Brown)", DB.Color(148, 54, 52))
    ]

    for name, col in colors:
        p1 = DB.XYZ(line_x, line_y, 0)
        p2 = DB.XYZ(line_x + 3.0, line_y, 0)
        line = DB.Line.CreateBound(p1, p2)
        dc = doc.Create.NewDetailCurve(drafting_view, line)
        try:
            ogs = DB.OverrideGraphicSettings()
            ogs.SetProjectionLineColor(col)
            drafting_view.SetElementOverrides(dc.Id, ogs)
        except:
            pass
        DB.TextNote.Create(doc, drafting_view.Id, DB.XYZ(line_x + 3.2, line_y - 0.05, 0), name, DB.TextNoteOptions(doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)))
        line_y -= 0.15

    # 4. 建立圖紙 TEST-01 並放置視圖
    sheet = DB.ViewSheet.Create(doc, titleblock.Id)
    sheet.SheetNumber = SHEET_NUMBER
    sheet.Name = SHEET_NAME

    center_pt = DB.XYZ(1.5, 1.0, 0)
    DB.Viewport.Create(doc, sheet.Id, drafting_view.Id, center_pt)

    t.Commit()
    uidoc.ActiveView = sheet
    forms.alert("✅ 已成功建立列印測試圖紙 [%s - %s]！" % (SHEET_NUMBER, SHEET_NAME), title="建立成功")

# 進入點邏輯
existing_sheets = DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet).ToElements()
has_sheet = any(s.SheetNumber.Equals(SHEET_NUMBER, System.StringComparison.OrdinalIgnoreCase) for s in existing_sheets)

if has_sheet:
    res = forms.alert("專案中已存在測試圖紙 [%s - %s]。" % (SHEET_NUMBER, SHEET_NAME),
                      options=["重新生成全新測試圖紙", "一鍵清理測試圖紙與視圖", "取消"])
    if res == "重新生成全新測試圖紙":
        clean_up()
        run_test_build()
    elif res == "一鍵清理測試圖紙與視圖":
        clean_up()
else:
    run_test_build()
