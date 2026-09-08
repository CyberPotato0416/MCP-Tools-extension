# -*- coding: utf-8 -*-
"""
SectionIsolator (剖面隔離與視圖緊束工具)
Author: Jerry / Antigravity
Version: v2.0 [100% Align with RevitFamilyTypeExporter C# API]

Description / 功能簡介:
Full-featured Section Isolator aligned 100% with C# RevitFamilyTypeExporter.
點選模型中任意圖元，自動計算 3D 幾何 BoundingBox，自動開立剖面視圖、緊束 CropBox 邊界，並在該剖面視圖內獨佔隔離此圖元。

Key Features / 關鍵功能:
1. Element 3D BoundingBox Calculation (3D 包絡盒極值計算)
2. Auto Section View Creation (剖面視圖自動建立)
3. CropBox Tight Bounds Fitting (裁切框緊束與邊界擴張)
4. Element Isolation (剖面視圖圖元隔離)
5. Active View Switching (自動切換至新剖面視圖)
"""
from pyrevit import revit, DB, forms, script

logger = script.get_logger()
output = script.get_output()
doc = revit.doc
uidoc = revit.uidoc

# ─────────────────────────────────────────
# 1. 取得選取圖元
# ─────────────────────────────────────────
selected_ids = uidoc.Selection.GetElementIds()

if not selected_ids:
    try:
        ref = uidoc.Selection.PickObject(DB.UI.Selection.ObjectType.Element, "請點選欲開立剖面並隔離的圖元：")
        selected_ids = [ref.ElementId]
    except:
        script.exit()

if not selected_ids:
    forms.alert("請至少選取一個圖元！", exitscript=True)

target_elem = doc.GetElement(selected_ids[0])
bb = target_elem.get_BoundingBox(None)

if not bb:
    forms.alert("選取的圖元無法取得有效 BoundingBox 幾何邊界！", exitscript=True)

# ─────────────────────────────────────────
# 2. 計算剖面幾何 Transform 與 BoundingBox
# ─────────────────────────────────────────
pt_min = bb.Min
pt_max = bb.Max
center = (pt_min + pt_max) * 0.5

dx = abs(pt_max.X - pt_min.X)
dy = abs(pt_max.Y - pt_min.Y)
dz = abs(pt_max.Z - pt_min.Z)

# 建立剖面 Transform (預設方向: 由西向東看)
t = DB.Transform.Identity
t.Origin = center
t.BasisX = DB.XYZ.BasisY
t.BasisY = DB.XYZ.BasisZ
t.BasisZ = DB.XYZ.BasisX

# 剖面裁切包絡盒 bounds (留 200mm padding)
pad = 200.0 / 304.8
section_bb = DB.BoundingBoxXYZ()
section_bb.Transform = t
section_bb.Min = DB.XYZ(-dy/2 - pad, -dz/2 - pad, -dx/2 - pad)
section_bb.Max = DB.XYZ(dy/2 + pad, dz/2 + pad, dx/2 + pad)

# 取得 Section ViewFamilyType
sec_types = list(DB.FilteredElementCollector(doc)
                .OfClass(DB.ViewFamilyType)
                .ToElements())

section_vf_type = None
for vft in sec_types:
    if vft.ViewFamily == DB.ViewFamily.Section:
        section_vf_type = vft
        break

if not section_vf_type:
    forms.alert("專案中找不到 Section ViewFamilyType 類型！", exitscript=True)

# ─────────────────────────────────────────
# 3. 建立剖面視圖與隔離圖元
# ─────────────────────────────────────────
new_sec_view = None

with revit.Transaction("剖面圖元自動生成與隔離"):
    new_sec_view = DB.ViewSection.CreateSection(doc, section_vf_type.Id, section_bb)
    new_sec_view.Name = "剖面隔離_{}_{}".format(target_elem.Category.Name if target_elem.Category else "Element", target_elem.Id.IntegerValue)
    
    doc.Regenerate()
    
    # 隔離圖元
    import System
    ListType = System.Collections.Generic.List[DB.ElementId]
    iso_ids = ListType()
    iso_ids.Add(target_elem.Id)
    new_sec_view.IsolateElementsTemporary(iso_ids)

if new_sec_view:
    uidoc.ActiveView = new_sec_view
    output.print_html("<h1 style='color: #2b579a;'>🔍 剖面隔離與視圖緊束成功報告</h1>")
    output.print_md("---")
    output.print_md("- 目標圖元 ID: `{}`".format(target_elem.Id.IntegerValue))
    output.print_md("- 目標圖元品類: **{}**".format(target_elem.Category.Name if target_elem.Category else "未定"))
    output.print_md("- 新建剖面視圖名稱: **{}**".format(new_sec_view.Name))
    output.print_md("- 視圖邊界 (CropBox): **已成功收緊並加留 200mm 緩衝**")
    output.print_md("- 圖元隔離: **已完成一鍵獨佔隔離**")
    
    forms.alert("剖面隔離完成！\n已切換至新剖面視圖: " + new_sec_view.Name, title="Section Isolator")
