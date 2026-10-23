# -*- coding: utf-8 -*-
__title__  = "免洗雙切\n關閉圖資"
__author__ = "Jerry / Antigravity"
__doc__    = "一鍵關閉/復原指定柱線與指定樓層的圖元顯示，支援外部 JSON 配置檔動態同步。"

import os
import json
from Autodesk.Revit.DB import *
from pyrevit import revit, forms
from System.Collections.Generic import List

def load_quick_hide_rules():
    """
    從 %APPDATA%/RevitFamilyTypeExporter/quick_hide_datums_rules.json 讀取與 C# 端同步之設定
    """
    default_grids = ["2-1", "3-1", "4-1", "5-1", "6-1", "7-1", "8-1"]
    default_levels = [u"CCD機房", u"3F連接FAB(頂)", u"R1F-2(樓板最高點)", u"R1FL-1", u"2MFL"]
    contains_match = True

    try:
        appdata = os.environ.get("APPDATA", "")
        cfg_path = os.path.join(appdata, "RevitFamilyTypeExporter", "quick_hide_datums_rules.json")
        if os.path.exists(cfg_path):
            with open(cfg_path, "r") as f:
                data = json.load(f)
                target_grids = data.get("target_grids", default_grids)
                target_levels = data.get("target_levels", default_levels)
                contains_match = data.get("enable_contains_matching", True)
                return [unicode(g) for g in target_grids], [unicode(l) for l in target_levels], contains_match
    except Exception:
        pass

    return default_grids, default_levels, contains_match

def is_grid_match(grid_name, target_names, contains_match):
    if not grid_name:
        return False
    g_lower = grid_name.lower()
    for t in target_names:
        t_lower = t.lower()
        if contains_match:
            if g_lower == t_lower or t_lower in g_lower:
                return True
        else:
            if g_lower == t_lower:
                return True
    return False

def is_level_match(level_name, target_names, contains_match):
    if not level_name:
        return False
    l_lower = level_name.lower()
    for t in target_names:
        t_lower = t.lower()
        if contains_match:
            if l_lower == t_lower or t_lower in l_lower:
                return True
        else:
            if l_lower == t_lower:
                return True
    return False

def main():
    doc = revit.doc
    view = revit.active_view

    if view is None or view.IsTemplate:
        forms.alert("請在非樣板的啟動模型視圖中執行。", title="免洗雙切關閉圖資")
        return

    if isinstance(view, ViewSchedule):
        forms.alert("明細表不適用柱線與樓層隱藏功能。", title="免洗雙切關閉圖資")
        return

    target_grids, target_levels, contains_match = load_quick_hide_rules()

    all_grids = [g for g in FilteredElementCollector(doc).OfClass(Grid) if is_grid_match(g.Name, target_grids, contains_match)]
    all_levels = [l for l in FilteredElementCollector(doc).OfClass(Level) if is_level_match(l.Name, target_levels, contains_match)]

    if not all_grids and not all_levels:
        forms.alert("當前專案中未找到符合過濾規則之柱線或指定樓層。\n規則柱線: {}\n規則樓層: {}".format(
            ", ".join(target_grids), ", ".join(target_levels)), title="免洗雙切關閉圖資")
        return

    visible_grid_ids = set([g.Id for g in FilteredElementCollector(doc, view.Id).OfClass(Grid)])
    visible_level_ids = set([l.Id for l in FilteredElementCollector(doc, view.Id).OfClass(Level)])

    visible_target_grids = [g for g in all_grids if g.Id in visible_grid_ids]
    visible_target_levels = [l for l in all_levels if l.Id in visible_level_ids]

    will_hide = bool(visible_target_grids or visible_target_levels)

    target_ids = List[ElementId]()
    processed_grids = []
    processed_levels = []

    if will_hide:
        for g in visible_target_grids:
            if g.CanBeHidden(view):
                target_ids.Add(g.Id)
                processed_grids.append(g.Name)
        for l in visible_target_levels:
            if l.CanBeHidden(view):
                target_ids.Add(l.Id)
                processed_levels.append(l.Name)

        if target_ids.Count == 0:
            forms.alert("目標圖元無法在當前視圖中隱藏（可能受到視圖樣板或可見性限制）。", title="免洗雙切關閉圖資")
            return

        with revit.Transaction("免洗關閉特定柱線與樓層"):
            view.HideElements(target_ids)

        msg = "已成功關閉指定圖資標註！\n• 柱線 ({0} 條): {1}\n• 樓層 ({2} 個): {3}".format(
            len(processed_grids), ", ".join(processed_grids) if processed_grids else "無",
            len(processed_levels), ", ".join(processed_levels) if processed_levels else "無"
        )
        forms.toast(msg, title="[免洗圖資] 隱藏成功")
    else:
        for g in all_grids:
            target_ids.Add(g.Id)
            processed_grids.append(g.Name)
        for l in all_levels:
            target_ids.Add(l.Id)
            processed_levels.append(l.Name)

        with revit.Transaction("復原特定柱線與樓層顯示"):
            view.UnhideElements(target_ids)

        msg = "已全數恢復特定圖資標註顯示！\n• 柱線 ({0} 條): {1}\n• 樓層 ({2} 個): {3}".format(
            len(processed_grids), ", ".join(processed_grids) if processed_grids else "無",
            len(processed_levels), ", ".join(processed_levels) if processed_levels else "無"
        )
        forms.toast(msg, title="[免洗圖資] 復原顯示成功")

if __name__ == "__main__":
    main()
