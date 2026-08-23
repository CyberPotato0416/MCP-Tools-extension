# -*- coding: utf-8 -*-
"""
Export Section Snapshot – 匯出剖面快照工具 (下拉選單版)
參考 SOP: domain/cross-project-section-cloning.md
將選擇或全圖的剖面視圖 CropBox 幾何、方向向量、相對 A1 柱心座標與 GL 樓層高程匯出為 JSON 快照。
"""

import os
import json
import datetime
import io
import clr

clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')

from Autodesk.Revit.DB import (
    FilteredElementCollector,
    View,
    ViewSection,
    ViewType,
    Grid,
    Level,
    XYZ,
    SetComparisonResult,
    IntersectionResultArray
)
from pyrevit import revit, forms

MM2FT = 1.0 / 304.8
FT2MM = 304.8


def find_a1_base_point(doc):
    """
    檢索 A1 柱心基準點 (feet)。
    優先尋找 Grid 'A' 與 Grid '1' 的交點；若無則退避尋找座標原點。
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

    return XYZ(0, 0, 0), "專案原點 (0,0,0) [未找到 A1 軸線]"


def find_gl_level(doc):
    """
    檢索 GL 樓層線。
    優先尋找名稱包含 'GL' 的樓層；若無則退避使用最高程或最低程樓層。
    """
    levels = FilteredElementCollector(doc).OfClass(Level).ToElements()
    if not levels:
        return 0.0, "預設高程 (0.0)"

    for lvl in levels:
        if "GL" in lvl.Name.upper():
            return lvl.Elevation, "GL 標高 ({})".format(lvl.Name)

    sorted_lvls = sorted(levels, key=lambda l: l.Elevation)
    lowest = sorted_lvls[0]
    return lowest.Elevation, "最低標高 ({}) [未找到 GL 標高]".format(lowest.Name)


def collect_target_sections(doc, uidoc):
    """
    取得要匯出的剖面視圖。
    選取項目優先；若未選取則取得所有非範本的剖面視圖。
    """
    sel_ids = uidoc.Selection.GetElementIds()
    selected_sections = []

    if sel_ids:
        for eid in sel_ids:
            elem = doc.GetElement(eid)
            if isinstance(elem, View) and not elem.IsTemplate:
                if elem.ViewType in [ViewType.Section, ViewType.Detail]:
                    selected_sections.append(elem)

    if selected_sections:
        return selected_sections, "目前選取的 {} 個視圖".format(len(selected_sections))

    all_views = FilteredElementCollector(doc).OfClass(View).ToElements()
    sections = [v for v in all_views if not v.IsTemplate and v.ViewType in [ViewType.Section, ViewType.Detail]]
    sections.sort(key=lambda v: v.Name)
    return sections, "全專案搜尋的 {} 個剖面視圖".format(len(sections))


def export_snapshot():
    doc = revit.doc
    uidoc = revit.uidoc

    a1_pt, a1_desc = find_a1_base_point(doc)
    gl_z, gl_desc = find_gl_level(doc)

    sections, source_desc = collect_target_sections(doc, uidoc)
    if not sections:
        forms.alert("專案中沒有找到任何剖面視圖 (Section / Detail)。", title="匯出失敗")
        return

    export_items = []
    skipped = []

    for v in sections:
        try:
            cb = v.CropBox
            if cb is None:
                skipped.append(v.Name + " (無 CropBox)")
                continue

            tr = cb.Transform
            orig = tr.Origin

            rel_x = (orig.X - a1_pt.X) * FT2MM
            rel_y = (orig.Y - a1_pt.Y) * FT2MM
            rel_z = (orig.Z - a1_pt.Z) * FT2MM

            offset_gl_z = (orig.Z - gl_z) * FT2MM

            vt_name = None
            if v.ViewTemplateId and v.ViewTemplateId != ElementId.InvalidElementId:
                vt_elem = doc.GetElement(v.ViewTemplateId)
                if vt_elem:
                    vt_name = vt_elem.Name

            item = {
                "viewName": v.Name,
                "viewFamilyType": str(v.ViewType),
                "scale": v.Scale,
                "viewTemplateName": vt_name,
                "offsetToGLMmZ": round(offset_gl_z, 2),
                "originRelativeToA1Mm": {
                    "x": round(rel_x, 2),
                    "y": round(rel_y, 2),
                    "z": round(rel_z, 2)
                },
                "worldOriginMm": {
                    "x": round(orig.X * FT2MM, 2),
                    "y": round(orig.Y * FT2MM, 2),
                    "z": round(orig.Z * FT2MM, 2)
                },
                "basisX": {
                    "x": round(tr.BasisX.X, 6),
                    "y": round(tr.BasisX.Y, 6),
                    "z": round(tr.BasisX.Z, 6)
                },
                "basisY": {
                    "x": round(tr.BasisY.X, 6),
                    "y": round(tr.BasisY.Y, 6),
                    "z": round(tr.BasisY.Z, 6)
                },
                "basisZ": {
                    "x": round(tr.BasisZ.X, 6),
                    "y": round(tr.BasisZ.Y, 6),
                    "z": round(tr.BasisZ.Z, 6)
                },
                "cropBoxMinMm": {
                    "x": round(cb.Min.X * FT2MM, 2),
                    "y": round(cb.Min.Y * FT2MM, 2),
                    "z": round(cb.Min.Z * FT2MM, 2)
                },
                "cropBoxMaxMm": {
                    "x": round(cb.Max.X * FT2MM, 2),
                    "y": round(cb.Max.Y * FT2MM, 2),
                    "z": round(cb.Max.Z * FT2MM, 2)
                }
            }
            export_items.append(item)
        except Exception as ex:
            skipped.append("{} ({})".format(v.Name, str(ex)))

    snapshot = {
        "metadata": {
            "projectName": doc.Title,
            "exportTime": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "basePointA1Description": a1_desc,
            "basePointA1WorldMm": {
                "x": round(a1_pt.X * FT2MM, 2),
                "y": round(a1_pt.Y * FT2MM, 2),
                "z": round(a1_pt.Z * FT2MM, 2)
            },
            "glLevelDescription": gl_desc,
            "glLevelElevationMm": round(gl_z * FT2MM, 2),
            "sectionCount": len(export_items)
        },
        "sections": export_items
    }

    save_path = forms.save_file(
        file_ext="json",
        default_name="SectionSnapshot.json",
        title="請選擇快照檔案儲存位置"
    )

    if not save_path:
        return

    with io.open(save_path, 'w', encoding='utf-8') as f:
        f.write(unicode(json.dumps(snapshot, ensure_ascii=False, indent=2)))

    msg = "成功匯出 {} 個剖面視圖快照！\n\n路徑：{}\n\n基準點：{}\n樓層基準：{}".format(
        len(export_items), save_path, a1_desc, gl_desc
    )
    if skipped:
        msg += "\n\n跳過項目 ({} 個):\n".format(len(skipped)) + "\n".join(skipped[:5])

    forms.alert(msg, title="匯出剖面快照成功")


if __name__ == '__main__':
    export_snapshot()
