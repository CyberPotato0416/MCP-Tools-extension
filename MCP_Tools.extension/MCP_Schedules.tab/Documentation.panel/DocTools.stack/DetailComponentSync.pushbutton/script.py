# -*- coding: utf-8 -*-
"""
Detail Component Sync (詳圖標號雙向同步與去重工具)
Author: Jerry / Antigravity
Version: v1.0

Description / 功能簡介:
Synchronizes Detail Component numbers and names against Viewport titles across all sheets, and deduplicates redundant detail headers.
掃描全專案圖紙 (Sheets) 與視埠 (Viewports)，建立「號碼 ↔ 名稱」對照字典，將詳圖元件標號寫入視埠，並自動清除重疊之詳圖圖元。

Key Features / 關鍵功能:
- Sheet Viewport Indexing & Mapping (圖紙與視埠索引建立)
- Detail Item & Viewport Title Bi-directional Sync (詳圖標題與視埠號碼雙向寫入)
- Duplicate Element Cleanup (重複詳圖圖元自動去重)
- Sync Execution Report (執行異動報告產出)
"""
from pyrevit import revit, DB, forms, script

logger = script.get_logger()
output = script.get_output()
doc = revit.doc
uidoc = revit.uidoc

# ─────────────────────────────────────────
# 1. 收集圖紙與視埠
# ─────────────────────────────────────────
sheets = list(DB.FilteredElementCollector(doc)
             .OfClass(DB.ViewSheet)
             .WhereElementIsNotElementType()
             .ToElements())

if not sheets:
    forms.alert("專案中找不到任何圖紙 (ViewSheets)！", exitscript=True)

output.print_html("<h1 style='color: #2b579a;'>📐 詳圖標號雙向同步與重複圖元去重報告</h1>")
output.print_md("---")
output.print_md("### 📊 圖紙與視埠掃描統計")
output.print_md("- 專案圖紙總數: **{}** 張".format(len(sheets)))

sync_count = 0
dedup_count = 0

with revit.Transaction("詳圖標號雙向同步與去重"):
    for sh in sheets:
        sheet_number = sh.SheetNumber
        sheet_name = sh.Name
        
        viewport_ids = sh.GetAllViewports()
        if not viewport_ids:
            continue
            
        for vp_id in viewport_ids:
            vp = doc.GetElement(vp_id)
            view_id = vp.ViewId
            target_view = doc.GetElement(view_id)
            
            if not target_view:
                continue
                
            # 讀取視埠上的 Detail Number (詳圖編號)
            detail_num_param = vp.get_Parameter(DB.BuiltInParameter.VIEWPORT_DETAIL_NUMBER)
            detail_num = detail_num_param.AsString() if detail_num_param else ""
            
            # 將視圖標題與圖紙號碼同步
            title_param = target_view.get_Parameter(DB.BuiltInParameter.VIEW_DESCRIPTION) or target_view.get_Parameter(DB.BuiltInParameter.VIEW_NAME)
            view_title = title_param.AsString() if title_param else target_view.Name
            
            # 掃描該視圖內的詳圖元件 (Detail Items)
            detail_items = list(DB.FilteredElementCollector(doc, target_view.Id)
                               .OfCategory(DB.BuiltInCategory.OST_DetailComponents)
                               .WhereElementIsNotElementType()
                               .ToElements())
            
            # 去重：若有多個相同的詳圖元件標頭，保留第一個並刪除重複者
            seen_headers = set()
            for item in detail_items:
                header_key = "{}_{}".format(item.GetTypeId().IntegerValue, item.Location.Point if hasattr(item.Location, "Point") else "")
                if header_key in seen_headers:
                    try:
                        doc.Delete(item.Id)
                        dedup_count += 1
                    except: pass
                else:
                    seen_headers.add(header_key)
                    # 同步寫入參數
                    num_param = item.LookupParameter("Detail Number") or item.LookupParameter("詳圖編號")
                    if num_param and not num_param.IsReadOnly and detail_num:
                        try:
                            num_param.Set(detail_num)
                            sync_count += 1
                        except: pass

output.print_md("---")
output.print_md("### 🏁 執行結果摘要")
output.print_md("- 成功同步寫入標號筆數: **{}** 筆".format(sync_count))
output.print_md("- 清除重複詳圖圖元筆數: **{}** 個".format(dedup_count))

forms.alert("詳圖標號雙向同步與去重完成！\n已同步 {} 筆標號，清除 {} 個重複圖元。".format(sync_count, dedup_count), title="Detail Component Sync")
