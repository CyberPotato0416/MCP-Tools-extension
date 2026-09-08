# -*- coding: utf-8 -*-
"""
Import Section Snapshot – 跨專案復刻剖面工具 (下拉選單版)
參考 SOP: domain/cross-project-section-cloning.md
讀取 SectionSnapshot.json 快照檔，自動定址目標專案之 A1 柱心與 GL 樓層，將剖面線、CropBox 範圍與視圖樣板 100% 精準復刻重建。
"""

import os
import json
import io
import clr

clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')

from Autodesk.Revit.DB import (
    FilteredElementCollector,
    View,
    ViewSection,
    ViewFamilyType,
    ViewFamily,
    Grid,
    Level,
    XYZ,
    Transform,
    BoundingBoxXYZ,
    SetComparisonResult,
    IntersectionResultArray
)
from pyrevit import revit, forms

MM2FT = 1.0 / 304.8
FT2MM = 304.8


def find_a1_base_point(doc):
    """
    檢索目標專案的 A1 柱心基準點 (feet)。
    """
    grids = FilteredElementCollector(doc).OfClass(Grid).ToElements()
    grid_a = None
    grid_1 = None

    for g in grids:
        name = g.Name.strip().upper()
        if name == "A":
            grid_a = g
        elif name == "1":
            grid_1 = g

    if grid_a and grid_1:
        try:
            curve_a = grid_a.Curve
            curve_1 = grid_1.Curve
            results = clr.Reference[IntersectionResultArray]()
            comparison = curve_a.Intersect(curve_1, results)
            if comparison == SetComparisonResult.Overlap and results.Value and not results.Value.IsEmpty:
                pt = results.Value.Item[0].XYZPoint
                return pt, "A1 軸網交點 (Grid A x 1)"
        except Exception:
            pass

    return XYZ(0, 0, 0), "專案原點 (0,0,0) [目標檔未找到 A1 軸線]"


def find_gl_level(doc):
    """
    檢索目標專案的 GL 樓層高程 (feet)。
    回傳 (Elevation, Description, GL_Found)
    """
    levels = FilteredElementCollector(doc).OfClass(Level).ToElements()
    if not levels:
        return 0.0, "未找到任何標高", False

    for lvl in levels:
        if "GL" in lvl.Name.upper():
            return lvl.Elevation, "GL 標高 ({})".format(lvl.Name), True

    return 0.0, "[未找到 GL 標高]", False


def get_unique_view_name(existing_names, proposed_name):
    """確保視圖名稱唯一。"""
    if proposed_name not in existing_names:
        return proposed_name

    idx = 1
    new_name = "{}_Cloned".format(proposed_name)
    while new_name in existing_names:
        new_name = "{}_Cloned_{}".format(proposed_name, idx)
        idx += 1
    return new_name


def import_snapshot():
    doc = revit.doc

    json_path = forms.pick_file(
        file_ext="json",
        title="請選擇要匯入的剖面快照檔 (SectionSnapshot.json)"
    )

    if not json_path or not os.path.exists(json_path):
        return

    try:
        with io.open(json_path, 'r', encoding='utf-8') as f:
            snapshot = json.load(f)
    except Exception as ex:
        forms.alert("無法讀取 JSON 快照檔：\n" + str(ex), title="格式錯誤")
        return

    sections_data = snapshot.get("sections", [])
    if not sections_data:
        forms.alert("快照檔中不包含任何剖面視圖資料。", title="快照無資料")
        return

    a1_tgt, a1_desc = find_a1_base_point(doc)
    gl_tgt, gl_desc, gl_found = find_gl_level(doc)

    use_absolute_z = False
    if not gl_found:
        opt = forms.alert(
            "目標專案中未找到名稱包含 'GL' 的標高！\n\n"
            "請選擇復刻剖面的高程處理方式：\n"
            "• 1. 依照絕對 Z 高建立：採用快照中的相對 A1 Z 高高程直接繪製。\n"
            "• 2. 放棄建立：中斷流程，待您手動創立 GL 標高後再執行。",
            title="未尋獲 GL 標高",
            options=["1. 依照絕對 Z 高建立", "2. 放棄建立 (取消)"]
        )
        if opt == "1. 依照絕對 Z 高建立":
            use_absolute_z = True
            gl_desc = "依相對 A1 絕對 Z 高建立 [未找到 GL 標高]"
        else:
            return

    vft_list = FilteredElementCollector(doc).OfClass(ViewFamilyType).ToElements()
    section_vft = None
    for vft in vft_list:
        if vft.ViewFamily == ViewFamily.Section:
            section_vft = vft
            break

    if not section_vft:
        forms.alert("目標專案中找不到剖面視圖類型 (ViewFamily.Section)。", title="建立失敗")
        return

    all_views = FilteredElementCollector(doc).OfClass(View).ToElements()
    view_templates_by_name = {v.Name: v for v in all_views if v.IsTemplate}
    existing_view_names = set(v.Name for v in all_views if not v.IsTemplate)

    created_views = []
    skipped_templates = []

    with revit.Transaction("跨專案復刻剖面"):
        for item in sections_data:
            orig_name = item.get("viewName", "復刻剖面")
            unique_name = get_unique_view_name(existing_view_names, orig_name)

            rel_a1 = item.get("originRelativeToA1Mm")
            offset_gl_z = item.get("offsetToGLMmZ")

            if rel_a1:
                target_x = a1_tgt.X + (rel_a1["x"] * MM2FT)
                target_y = a1_tgt.Y + (rel_a1["y"] * MM2FT)
                if offset_gl_z is not None and gl_found and not use_absolute_z:
                    target_z = gl_tgt + (offset_gl_z * MM2FT)
                else:
                    target_z = a1_tgt.Z + (rel_a1["z"] * MM2FT)
            else:
                world_mm = item.get("worldOriginMm", {"x": 0, "y": 0, "z": 0})
                target_x = world_mm["x"] * MM2FT
                target_y = world_mm["y"] * MM2FT
                target_z = world_mm["z"] * MM2FT

            bx_data = item.get("basisX", {"x": 1, "y": 0, "z": 0})
            by_data = item.get("basisY", {"x": 0, "y": 0, "z": 1})
            bz_data = item.get("basisZ", {"x": 0, "y": -1, "z": 0})

            bx = XYZ(bx_data["x"], bx_data["y"], bx_data["z"]).Normalize()
            by = XYZ(by_data["x"], by_data["y"], by_data["z"]).Normalize()
            bz = bx.CrossProduct(by).Normalize()

            tr = Transform.Identity
            tr.Origin = XYZ(target_x, target_y, target_z)
            tr.BasisX = bx
            tr.BasisY = by
            tr.BasisZ = bz

            cmin_mm = item.get("cropBoxMinMm", {"x": -5000, "y": -2000, "z": -6000})
            cmax_mm = item.get("cropBoxMaxMm", {"x": 5000, "y": 2000, "z": 500})

            cmin = XYZ(cmin_mm["x"] * MM2FT, cmin_mm["y"] * MM2FT, cmin_mm["z"] * MM2FT)
            cmax = XYZ(cmax_mm["x"] * MM2FT, cmax_mm["y"] * MM2FT, cmax_mm["z"] * MM2FT)

            sbox = BoundingBoxXYZ()
            sbox.Transform = tr
            sbox.Min = cmin
            sbox.Max = cmax

            try:
                new_view = ViewSection.CreateSection(doc, section_vft.Id, sbox)
                new_view.Name = unique_name

                scale = item.get("scale", 50)
                if scale > 0:
                    new_view.Scale = scale

                vt_name = item.get("viewTemplateName")
                if vt_name:
                    if vt_name in view_templates_by_name:
                        new_view.ViewTemplateId = view_templates_by_name[vt_name].Id
                    else:
                        skipped_templates.append("{} (缺少樣板: {})".format(unique_name, vt_name))

                existing_view_names.add(unique_name)
                created_views.append(unique_name)
            except Exception as ex:
                skipped_templates.append("{} (建立失敗: {})".format(orig_name, str(ex)))

    msg = "【跨專案剖面復刻完成】\n\n成功建立剖面 ({} 個):\n".format(len(created_views))
    msg += "\n".join(["- " + name for name in created_views[:10]])

    msg += "\n\n對齊基準點：{}\n樓層基準：{}".format(a1_desc, gl_desc)

    if skipped_templates:
        msg += "\n\n樣板/建立警告 ({} 項):\n".format(len(skipped_templates))
        msg += "\n".join(["• " + w for w in skipped_templates[:5]])

    forms.alert(msg, title="復刻完成")


if __name__ == '__main__':
    import_snapshot()
