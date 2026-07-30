# -*- coding: utf-8 -*-
__title__  = "基準偏離檢查"
__doc__    = "柱線、樓高與原點基準紀錄與偏離檢查工具 (點擊第1次快照，點擊第2次比對偏離)"

import json
import os
from Autodesk.Revit.DB import (
    FilteredElementCollector, Grid, Level, BuiltInCategory, BuiltInParameter
)
from pyrevit import revit, script, forms

doc = revit.doc
config_dir = script.get_document_data_file("grid_level_baseline", "json")

def get_base_point_data():
    bp_col = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_ProjectBasePoint).ToElements()
    sp_col = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_SharedBasePoint).ToElements()
    
    data = {}
    if bp_col:
        bp = bp_col[0]
        p_ew = bp.get_Parameter(BuiltInParameter.BASEPOINT_EASTWEEK_PARAM).AsDouble() * 304.8
        p_ns = bp.get_Parameter(BuiltInParameter.BASEPOINT_NORTHSOUTH_PARAM).AsDouble() * 304.8
        p_elev = bp.get_Parameter(BuiltInParameter.BASEPOINT_ELEVATION_PARAM).AsDouble() * 304.8
        data["ProjectBasePoint"] = {"E": round(p_ew, 2), "N": round(p_ns, 2), "Elev": round(p_elev, 2)}
        
    if sp_col:
        sp = sp_col[0]
        s_ew = sp.get_Parameter(BuiltInParameter.BASEPOINT_EASTWEEK_PARAM).AsDouble() * 304.8
        s_ns = sp.get_Parameter(BuiltInParameter.BASEPOINT_NORTHSOUTH_PARAM).AsDouble() * 304.8
        s_elev = sp.get_Parameter(BuiltInParameter.BASEPOINT_ELEVATION_PARAM).AsDouble() * 304.8
        data["SurveyPoint"] = {"E": round(s_ew, 2), "N": round(s_ns, 2), "Elev": round(s_elev, 2)}
    return data

def get_levels_data():
    levels = FilteredElementCollector(doc).OfClass(Level).ToElements()
    levels_sorted = sorted(levels, key=lambda l: l.Elevation)
    
    lvl_dict = {}
    prev_elev = None
    for l in levels_sorted:
        elev_mm = l.Elevation * 304.8
        spacing = (elev_mm - prev_elev) if prev_elev is not None else 0.0
        lvl_dict[l.Name] = {
            "Elevation_mm": round(elev_mm, 2),
            "Spacing_mm": round(spacing, 2)
        }
        prev_elev = elev_mm
    return lvl_dict

def get_grids_data():
    grids = FilteredElementCollector(doc).OfClass(Grid).ToElements()
    grid_dict = {}
    for g in grids:
        curve = g.Curve
        p0 = curve.GetEndPoint(0)
        p1 = curve.GetEndPoint(1)
        grid_dict[g.Name] = {
            "Start_X": round(p0.X * 304.8, 2),
            "Start_Y": round(p0.Y * 304.8, 2),
            "End_X": round(p1.X * 304.8, 2),
            "End_Y": round(p1.Y * 304.8, 2)
        }
    return grid_dict

def record_baseline():
    baseline = {
        "BasePoint": get_base_point_data(),
        "Levels": get_levels_data(),
        "Grids": get_grids_data()
    }
    with open(config_dir, "w") as f:
        json.dump(baseline, f, indent=2, ensure_ascii=False)
    forms.alert("✅ 基準紀錄完成！已記錄原點坐標、{} 個樓層與 {} 條柱線快照。".format(
        len(baseline["Levels"]), len(baseline["Grids"])
    ), title="柱線樓高原點基準鎖定")

def main():
    if not os.path.exists(config_dir):
        record_baseline()
    else:
        res = forms.alert("請選擇欲執行的動作：", options=["🔍 檢查偏離 (Check Drift)", "📸 重新錄製基準 (Reset Baseline)"])
        if res == "📸 重新錄製基準 (Reset Baseline)":
            record_baseline()
            return
        elif not res:
            return

        with open(config_dir, "r") as f:
            baseline = json.load(f)
            
        curr_bp = get_base_point_data()
        curr_levels = get_levels_data()
        curr_grids = get_grids_data()
        
        output = script.get_output()
        output.print_md("# 🔍 柱線、樓高與原點偏離檢查報告")
        
        diff_count = 0
        
        output.print_md("### 📍 1. 原點 (Base Points) 比對")
        bp_base = baseline.get("BasePoint", {})
        for p_name in ["ProjectBasePoint", "SurveyPoint"]:
            if p_name in bp_base and p_name in curr_bp:
                b_val = bp_base[p_name]
                c_val = curr_bp[p_name]
                dE = c_val["E"] - b_val["E"]
                dN = c_val["N"] - b_val["N"]
                dElev = c_val["Elev"] - b_val["Elev"]
                if abs(dE) > 0.1 or abs(dN) > 0.1 or abs(dElev) > 0.1:
                    diff_count += 1
                    output.print_md("- ❌ **{} 發生偏離！** ΔE: {:.1f} mm, ΔN: {:.1f} mm, ΔElev: {:.1f} mm".format(
                        p_name, dE, dN, dElev
                    ))
                else:
                    output.print_md("- ✅ **{}** 坐標正常無偏離。".format(p_name))

        output.print_md("### 📏 2. 樓高 (Levels) 比對")
        lvl_base = baseline.get("Levels", {})
        for lvl_name, b_val in lvl_base.items():
            if lvl_name not in curr_levels:
                diff_count += 1
                output.print_md("- ⚠️ **樓層被刪除或更名：** `{}`".format(lvl_name))
            else:
                c_val = curr_levels[lvl_name]
                d_elev = c_val["Elevation_mm"] - b_val["Elevation_mm"]
                if abs(d_elev) > 0.5:
                    diff_count += 1
                    output.print_md("- ❌ **樓層 `{}` 高程變更：** 基準 {} mm -> 目前 {} mm (偏離: **{:+.1f} mm**)".format(
                        lvl_name, b_val["Elevation_mm"], c_val["Elevation_mm"], d_elev
                    ))

        output.print_md("### 📐 3. 柱線 (Grids) 比對")
        grid_base = baseline.get("Grids", {})
        for g_name, b_val in grid_base.items():
            if g_name not in curr_grids:
                diff_count += 1
                output.print_md("- ⚠️ **柱線被刪除或更名：** `{}`".format(g_name))
            else:
                c_val = curr_grids[g_name]
                dS_X = c_val["Start_X"] - b_val["Start_X"]
                dS_Y = c_val["Start_Y"] - b_val["Start_Y"]
                dE_X = c_val["End_X"] - b_val["End_X"]
                dE_Y = c_val["End_Y"] - b_val["End_Y"]
                if max(abs(dS_X), abs(dS_Y), abs(dE_X), abs(dE_Y)) > 0.5:
                    diff_count += 1
                    output.print_md("- ❌ **柱線 `{}` 位置變更！** 起點 Δ({:.1f}, {:.1f}) mm, 終點 Δ({:.1f}, {:.1f}) mm".format(
                        g_name, dS_X, dS_Y, dE_X, dE_Y
                    ))

        if diff_count == 0:
            output.print_md("## 🎉 所有柱線、樓高與原點均與基準快照完全吻合，無任何偏離！")

if __name__ == "__main__":
    main()
