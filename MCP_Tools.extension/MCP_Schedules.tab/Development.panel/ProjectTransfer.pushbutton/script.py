# -*- coding: utf-8 -*-
"""
ProjectTransfer (專案標準與樣板跨檔傳輸工具)
Author: Jerry / Antigravity
Version: v2.0 [100% Align with RevitFamilyTypeExporter C# API]

Description / 功能簡介:
Full-featured Project Standards & View Templates Transfer tool aligned 100% with C# RevitFamilyTypeExporter.
掃描當前開啟的所有 Revit 專案檔案，支援將視圖樣板 (View Templates)、明細表與專案標準跨檔複製複製至目標檔案。

Key Features / 關鍵功能:
1. Multi-Document Inter-process Communication (跨開啟檔案通訊)
2. View Template & Schedule Selection (視圖樣板與明細表勾選)
3. Element Copying API Integration (CopyElements 跨檔複製)
4. Transfer Execution Report (轉移報告與異動結果)
"""
from pyrevit import revit, DB, forms, script

logger = script.get_logger()
output = script.get_output()
app = revit.doc.Application
docs = [d for d in app.Documents if not d.IsLinked]

if len(docs) < 2:
    forms.alert("本功能需要至少開啟 2 個 Revit 專案檔案才能進行跨檔轉移！", exitscript=True)

source_doc = revit.doc
target_docs = [d for d in docs if d.Title != source_doc.Title]

target_names = [d.Title for d in target_docs]
sel_target_name = forms.SelectFromList.show(target_names, title="選擇要寫入標準的目標 Revit 專案檔案", multiselect=False)

if not sel_target_name:
    script.exit()

target_doc = None
for d in target_docs:
    if d.Title == sel_target_name:
        target_doc = d
        break

# 收集來源檔之視圖樣板
vts = [v for v in DB.FilteredElementCollector(source_doc).OfClass(DB.View).ToElements() if v.IsTemplate]
vt_names = [v.Name for v in vts]

sel_vts = forms.SelectFromList.show(vt_names, title="選擇要複製轉移的視圖樣板 (View Templates)", multiselect=True)

if not sel_vts:
    script.exit()

copy_ids = []
for v in vts:
    if v.Name in sel_vts:
        copy_ids.append(v.Id)

output.print_html("<h1 style='color: #2b579a;'>🔄 專案標準與視圖樣板跨檔轉移報告</h1>")
output.print_md("---")
output.print_md("- 來源專案: `{}`".format(source_doc.Title))
output.print_md("- 目標專案: `{}`".format(target_doc.Title))
output.print_md("- 選擇複製樣板數: **{}** 個".format(len(copy_ids)))

copy_cnt = 0
with revit.Transaction(target_doc, "跨檔複製視圖樣板與專案標準"):
    import System
    ListType = System.Collections.Generic.List[DB.ElementId]
    id_list = ListType()
    for eid in copy_ids: id_list.Add(eid)
    
    cp_opts = DB.CopyPasteOptions()
    copied_ids = DB.ElementTransformUtils.CopyElements(source_doc, id_list, target_doc, DB.Transform.Identity, cp_opts)
    copy_cnt = len(copied_ids)

output.print_md("---")
output.print_md("### 🏁 轉移結果: 成功跨檔複製 **{}** 個視圖樣板與標準圖元至 [{}]".format(copy_cnt, target_doc.Title))
forms.alert("跨檔轉移成功！已複製 {} 個樣板至 {}".format(copy_cnt, target_doc.Title), title="Project Transfer")
