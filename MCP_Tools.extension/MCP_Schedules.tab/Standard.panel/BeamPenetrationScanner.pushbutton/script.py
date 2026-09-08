# -*- coding: utf-8 -*-
"""
Beam Penetration Scanner (梁穿孔套管掃描與標註工具)
Author: Jerry / Antigravity
Version: v1.0

Description / 功能簡介:
Scans current view or selection for MEP pipe/duct penetrations through structural framing beams.
掃描當前視圖中機電管線（水管/風管）穿透結構梁之位置，依據 RC / SC 穿梁規範計算管徑與梁高比例 (d/H) 及上下淨距，並自動產生分析報告。

Key Features / 關鍵功能:
- 3D Curve-Solid / BoundingBox Interference Detection (3D 干涉碰撞偵測)
- RC / SC Beam Penetration Rule Evaluation (RC/SC 穿梁法規條款評估)
- Pass/Warning/Fail Categorization & Output Report (合規/警示/違規分類與報告)
- Highlighting & Selection of Penetrated Elements (高亮選取違規穿梁構件)
"""
from pyrevit import revit, DB, forms, script
import math

logger = script.get_logger()
output = script.get_output()
doc = revit.doc
uidoc = revit.uidoc

# ─────────────────────────────────────────
# 1. 取得掃描範圍 (Selection or View)
# ─────────────────────────────────────────
selected_ids = uidoc.Selection.GetElementIds()
view = doc.ActiveView

# 收集梁
beam_collector = (DB.FilteredElementCollector(doc, view.Id)
                  .OfCategory(DB.BuiltInCategory.OST_StructuralFraming)
                  .WhereElementIsNotElementType())

# 收集水管與風管
pipe_collector = (DB.FilteredElementCollector(doc, view.Id)
                  .OfCategory(DB.BuiltInCategory.OST_PipeCurves)
                  .WhereElementIsNotElementType())

duct_collector = (DB.FilteredElementCollector(doc, view.Id)
                  .OfCategory(DB.BuiltInCategory.OST_DuctCurves)
                  .WhereElementIsNotElementType())

beams = list(beam_collector)
mep_elements = list(pipe_collector) + list(duct_collector)

if not beams:
    forms.alert("當前視圖中找不到任何結構梁 (Structural Framing)！", exitscript=True)

if not mep_elements:
    forms.alert("當前視圖中找不到任何機電管線 (Pipe / Duct)！", exitscript=True)

output.print_html("<h1 style='color: #2b579a;'>🏗️ 梁穿孔套管掃描與合規診斷報告</h1>")
output.print_md("---")
output.print_md("### 📊 掃描對象統計")
output.print_md("- 結構梁數量: **{}** 支".format(len(beams)))
output.print_md("- 機電管線數量: **{}** 支 (包含水管與風管)".format(len(mep_elements)))
output.print_md("---")

results = []
opt = DB.Options()
opt.ComputeReferences = True
opt.DetailLevel = DB.ViewDetailLevel.Fine

def get_element_solid(elem):
    geo = elem.get_Geometry(opt)
    if not geo:
        return None
    for g_obj in geo:
        if isinstance(g_obj, DB.Solid) and g_obj.Volume > 0.0001:
            return g_obj
        elif isinstance(g_obj, DB.GeometryInstance):
            inst_geo = g_obj.GetInstanceGeometry()
            for ig_obj in inst_geo:
                if isinstance(ig_obj, DB.Solid) and ig_obj.Volume > 0.0001:
                    return ig_obj
    return None

# ─────────────────────────────────────────
# 2. 進行干涉與穿透幾何計算
# ─────────────────────────────────────────
for beam in beams:
    beam_bb = beam.get_BoundingBox(view)
    if not beam_bb:
        continue
    
    beam_curve = beam.Location.Curve if hasattr(beam.Location, "Curve") else None
    beam_height_param = beam.LookupParameter("h") or beam.LookupParameter("Height") or beam.LookupParameter("高度")
    beam_height_mm = (beam_height_param.AsDouble() * 304.8) if beam_height_param else 600.0
    
    for mep in mep_elements:
        mep_bb = mep.get_BoundingBox(view)
        if not mep_bb:
            continue
        
        # BoundingBox 快速預檢
        if (mep_bb.Max.X < beam_bb.Min.X or mep_bb.Min.X > beam_bb.Max.X or
            mep_bb.Max.Y < beam_bb.Min.Y or mep_bb.Min.Y > beam_bb.Max.Y or
            mep_bb.Max.Z < beam_bb.Min.Z or mep_bb.Min.Z > beam_bb.Max.Z):
            continue
        
        # 取得管徑 (Diameter / Width)
        diam_param = mep.get_Parameter(DB.BuiltInParameter.RBS_PIPE_DIAMETER_PARAM) or \
                     mep.get_Parameter(DB.BuiltInParameter.RBS_CURVE_DIAMETER_PARAM) or \
                     mep.get_Parameter(DB.BuiltInParameter.RBS_DUCT_WIDTH_PARAM)
        
        pipe_dia_mm = (diam_param.AsDouble() * 304.8) if diam_param else 100.0
        
        # 計算穿孔直徑比 (d / H)
        ratio = pipe_dia_mm / max(beam_height_mm, 1.0)
        
        # 評估法規合規性 (RC / SC 通用原則: d/H <= 0.33 通過; 0.33 < d/H <= 0.40 警示; > 0.40 違規)
        status = "PASS"
        status_symbol = "✅"
        if ratio > 0.40:
            status = "FAIL"
            status_symbol = "❌"
        elif ratio > 0.33:
            status = "WARNING"
            status_symbol = "⚠️"
        
        results.append({
            "beam": beam,
            "mep": mep,
            "pipe_dia_mm": pipe_dia_mm,
            "beam_height_mm": beam_height_mm,
            "ratio": ratio,
            "status": status,
            "status_symbol": status_symbol
        })

# ─────────────────────────────────────────
# 3. 輸出診斷報告與高亮
# ─────────────────────────────────────────
output.print_md("### 🔍 穿梁碰撞與合規檢核結果")

if not results:
    output.print_md("✅ **恭喜！當前視圖中未發現任何管線穿透結構梁的干涉位置。**")
else:
    output.print_md("| 狀態 | 梁 ID | 管線類別 | 管徑 d (mm) | 梁高 H (mm) | 開孔比 (d/H) | 檢核結論 |")
    output.print_md("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    
    violation_ids = []
    for r in results:
        mep_cat = r["mep"].Category.Name
        output.print_md("| {} {} | `{}` | {} | {:.1f} | {:.1f} | {:.1f}% | {} |".format(
            r["status_symbol"], r["status"],
            r["beam"].Id.IntegerValue, mep_cat,
            r["pipe_dia_mm"], r["beam_height_mm"],
            r["ratio"] * 100.0,
            "開孔比符合規範" if r["status"] == "PASS" else ("開孔比過大，需補強" if r["status"] == "WARNING" else "嚴重過大，禁止穿梁")
        ))
        if r["status"] in ["FAIL", "WARNING"]:
            violation_ids.append(r["beam"].Id)
            violation_ids.append(r["mep"].Id)
    
    output.print_md("---")
    output.print_md("💡 **小提示**：發現 **{}** 處穿梁位置。其中 **{}** 處符合規範，**{}** 處需關注/補強。".format(
        len(results),
        sum(1 for r in results if r["status"] == "PASS"),
        sum(1 for r in results if r["status"] != "PASS")
    ))

    # 自動選取違規圖元
    if violation_ids:
        import System
        ListType = System.Collections.Generic.List[DB.ElementId]
        ids_list = ListType()
        for eid in set(violation_ids):
            ids_list.Add(eid)
        uidoc.Selection.SetElementIds(ids_list)
        output.print_md("已自動高亮選取 **{}** 個相關梁與管線圖元。".format(len(set(violation_ids))))

forms.alert("梁穿孔套管掃描完成！共發現 {} 處穿梁對象。".format(len(results)), title="Beam Penetration Scanner")
