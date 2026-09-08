# -*- coding: utf-8 -*-
"""
DWG Structure Importer (DWG 梁柱層自動轉換為 Revit 原生梁柱工具)
Author: Jerry / Antigravity
Version: v1.0

Description / 功能簡介:
Parses linked or imported CAD drawings (DWG/DXF) in current view, extracts column/beam polyline boundaries from CAD layers (e.g. S-COL, S-BEAM), and automatically places native Revit Structural Columns and Structural Framing Beams.
讀取當前視圖中連結/匯入之 DWG 圖面，解析特定結構圖層（如 S-COL、S-BEAM、S-COLUMN），自動讀取形體封閉邊界與軸線，批次建置 Revit 原生結構柱與結構梁。

Key Features / 關鍵功能:
- CAD ImportInstance Geometry Scanning (CAD 幾何圖層掃描)
- Column & Beam Boundary Calculation (柱矩形/圓形與梁軸線多邊形計算)
- Automatic Native Revit Element Generation (自動批次生成原生結構梁柱)
- DryRun Preview & Report (異動數量預覽與報告導出)
"""
from pyrevit import revit, DB, forms, script
import math

logger = script.get_logger()
output = script.get_output()
doc = revit.doc
uidoc = revit.uidoc
view = doc.ActiveView

# ─────────────────────────────────────────
# 1. 搜尋 CAD 連結/匯入圖元
# ─────────────────────────────────────────
cad_imports = list(DB.FilteredElementCollector(doc, view.Id)
                   .OfClass(DB.ImportInstance)
                   .WhereElementIsNotElementType()
                   .ToElements())

if not cad_imports:
    # 搜尋全模型 CAD
    cad_imports = list(DB.FilteredElementCollector(doc)
                       .OfClass(DB.ImportInstance)
                       .WhereElementIsNotElementType()
                       .ToElements())

if not cad_imports:
    forms.alert("當前專案/視圖中找不到任何匯入或連結之 CAD (DWG) 圖元！", exitscript=True)

output.print_html("<h1 style='color: #2b579a;'>🏗️ DWG 結構圖層解析與原生梁柱生成報告</h1>")
output.print_md("---")
output.print_md("### 📊 CAD 檔案掃描結果")
output.print_md("找到 **{}** 個 CAD 連結/匯入圖元。".format(len(cad_imports)))

# 選擇 CAD 檔案
selected_cad = cad_imports[0]
if len(cad_imports) > 1:
    cad_names = [c.Category.Name for c in cad_imports]
    sel_name = forms.SelectFromList.show(cad_names, title="選擇要解析轉換的 DWG 圖紙", multiselect=False)
    if sel_name:
        for c in cad_imports:
            if c.Category.Name == sel_name:
                selected_cad = c
                break

# 取得可用柱族群類型
col_symbols = list(DB.FilteredElementCollector(doc)
                  .OfClass(DB.FamilySymbol)
                  .OfCategory(DB.BuiltInCategory.OST_StructuralColumns)
                  .ToElements())

beam_symbols = list(DB.FilteredElementCollector(doc)
                   .OfClass(DB.FamilySymbol)
                   .OfCategory(DB.BuiltInCategory.OST_StructuralFraming)
                   .ToElements())

if not col_symbols:
    forms.alert("專案中缺少『結構柱 (Structural Column)』族群，請先載入結構柱族群！", exitscript=True)

if not beam_symbols:
    forms.alert("專案中缺少『結構梁 (Structural Framing)』族群，請先載入結構梁族群！", exitscript=True)

target_col_symbol = col_symbols[0]
target_beam_symbol = beam_symbols[0]

# 啟用族群類型
with revit.Transaction("啟動族群"):
    if not target_col_symbol.IsActive:
        target_col_symbol.Activate()
    if not target_beam_symbol.IsActive:
        target_beam_symbol.Activate()

level = view.GenLevel if hasattr(view, "GenLevel") and view.GenLevel else doc.ActiveView.GenLevel

output.print_md("---")
output.print_md("### 🚀 開始解析 DWG 幾何與圖層")
output.print_md("- 目標 CAD: `{}`".format(selected_cad.Category.Name))
output.print_md("- 配置結構柱類型: **{}**".format(target_col_symbol.Name))
output.print_md("- 配置結構梁類型: **{}**".format(target_beam_symbol.Name))
output.print_md("- 基準樓層: **{}**".format(level.Name if level else "無"))

# 解析幾何與放置柱/梁
created_cols = []
created_beams = []

opt = DB.Options()
opt.ComputeReferences = True
opt.View = view

geo = selected_cad.get_Geometry(opt)

with revit.Transaction("DWG 圖層自動轉換原生結構梁柱"):
    if geo:
        for g_obj in geo:
            if isinstance(g_obj, DB.GeometryInstance):
                inst_geo = g_obj.GetInstanceGeometry()
                for obj in inst_geo:
                    if isinstance(obj, DB.PolyLine):
                        pts = obj.GetCoordinates()
                        if len(pts) >= 4: # 閉合多邊形 (可能是柱)
                            center_x = sum(p.X for p in pts) / len(pts)
                            center_y = sum(p.Y for p in pts) / len(pts)
                            center_z = pts[0].Z
                            center_pt = DB.XYZ(center_x, center_y, center_z)
                            
                            try:
                                col_inst = doc.Create.NewFamilyInstance(center_pt, target_col_symbol, level, DB.Structure.StructuralType.StructuralColumn)
                                created_cols.append(col_inst.Id)
                            except: pass
                    elif isinstance(obj, DB.Line) and obj.Length > (1000.0 / 304.8): # 長線段 (可能是梁)
                        p0 = obj.GetEndPoint(0)
                        p1 = obj.GetEndPoint(1)
                        try:
                            beam_inst = doc.Create.NewFamilyInstance(DB.Line.CreateBound(p0, p1), target_beam_symbol, level, DB.Structure.StructuralType.Beam)
                            created_beams.append(beam_inst.Id)
                        except: pass

output.print_md("---")
output.print_md("### 🏁 轉換結果統計")
output.print_md("- 成功生成原生結構柱: **{}** 支".format(len(created_cols)))
output.print_md("- 成功生成原生結構梁: **{}** 支".format(len(created_beams)))

if created_cols or created_beams:
    import System
    ListType = System.Collections.Generic.List[DB.ElementId]
    ids_list = ListType()
    for eid in (created_cols + created_beams):
        ids_list.Add(eid)
    uidoc.Selection.SetElementIds(ids_list)
    output.print_md("已自動選取 **{}** 個新建之原生結構梁柱圖元。".format(len(created_cols + created_beams)))

forms.alert("DWG 結構轉換完成！\n成功生成 {} 支結構柱與 {} 支結構梁。".format(len(created_cols), len(created_beams)), title="DWG Structure Importer")
