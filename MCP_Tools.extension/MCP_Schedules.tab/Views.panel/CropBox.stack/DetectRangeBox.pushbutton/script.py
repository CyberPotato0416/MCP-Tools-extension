# -*- coding: utf-8 -*-
"""Detect Range Box – pyRevit pushbutton

從目前活躍視圖讀取範圍框，回報：
  A) 哪些視圖「套用」了此範圍框（裁剪）
  B) 哪些視圖「可見/可編輯」此範圍框（剖切面在框的高度範圍內）
讓使用者選擇要跳轉的視圖以便調整範圍框大小。
"""

import clr
clr.AddReference('RevitAPI')

from Autodesk.Revit.DB import (
    FilteredElementCollector,
    View,
    ViewPlan,
    ElementId,
    BuiltInParameter,
    BoundingBoxXYZ,
    Transform,
)
from Autodesk.Revit.UI import (
    TaskDialog,
    TaskDialogCommonButtons,
    TaskDialogCommandLinkId,
    TaskDialogResult,
)
from pyrevit import revit

# ------------------------------------------------------------
# Helper: 讀取目前視圖的範圍框
# ------------------------------------------------------------

def get_scope_box_from_active_view(doc, active_view):
    """回傳 (scope_box_id, scope_box_elem) 或 (None, None)。"""
    param = active_view.get_Parameter(BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP)
    if param is None:
        return None, None
    sb_id = param.AsElementId()
    if sb_id is None or sb_id == ElementId.InvalidElementId:
        return None, None
    elem = doc.GetElement(sb_id)
    if elem is None:
        return None, None
    return sb_id, elem


# ------------------------------------------------------------
# Helper: 取得範圍框的 Z 高度範圍
# ------------------------------------------------------------

def get_scope_box_z_range(scope_box_elem):
    """回傳 (z_min, z_max)，單位 feet。"""
    try:
        bb = scope_box_elem.get_BoundingBox(None)
        if bb is None:
            return None, None
        return bb.Min.Z, bb.Max.Z
    except Exception:
        return None, None


# ------------------------------------------------------------
# Helper: 取得平面圖的剖切高度
# ------------------------------------------------------------

def get_plan_cut_elevation(view_plan):
    """回傳平面圖剖切面的絕對 Z 高度（feet），失敗回傳 None。"""
    try:
        # ViewPlan.CutPlane (Revit 2020+)
        cut_plane = view_plan.CutPlane
        if cut_plane is not None:
            return cut_plane.Elevation
    except Exception:
        pass

    try:
        # 舊版 API：從 GenLevel + VIEWER_CUT_OFFSET 計算
        level = view_plan.GenLevel
        if level is not None:
            cut_offset_param = view_plan.get_Parameter(BuiltInParameter.VIEWER_CUT_OFFSET_FROM_LEVEL)
            if cut_offset_param is not None:
                return level.Elevation + cut_offset_param.AsDouble()
    except Exception:
        pass

    return None


# ------------------------------------------------------------
# Main scan
# ------------------------------------------------------------

def scan_views(doc, scope_box_id, scope_box_elem, current_view_id):
    """
    回傳 (applied_views, editable_views)
      applied_views : 套用此範圍框的視圖清單
      editable_views: 可見/可編輯此範圍框的平面圖清單（剖切面在框高度範圍內）
    清單格式：[ (name, view_type_str, view_id, is_current), ... ]
    """
    z_min, z_max = get_scope_box_z_range(scope_box_elem)

    applied   = []
    editable  = []

    all_views = FilteredElementCollector(doc).OfClass(View).ToElements()

    for v in all_views:
        if v.IsTemplate:
            continue
        is_current = (v.Id == current_view_id)
        vtype = str(v.ViewType)

        # A) 套用範圍框的視圖
        param = v.get_Parameter(BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP)
        if param is not None and param.AsElementId() == scope_box_id:
            applied.append((v.Name, vtype, v.Id, is_current))

        # B) 可見/可編輯的平面圖（非套用視圖也要列）
        if isinstance(v, ViewPlan) and z_min is not None:
            cut_z = get_plan_cut_elevation(v)
            if cut_z is not None and z_min <= cut_z <= z_max:
                editable.append((v.Name, vtype, v.Id, is_current))

    # 排序：目前視圖排最前，其餘按名稱
    key_fn = lambda x: (not x[3], x[0])
    applied.sort(key=key_fn)
    editable.sort(key=key_fn)

    return applied, editable


# ------------------------------------------------------------
# UI
# ------------------------------------------------------------

def fmt_view_list(view_list, label):
    """格式化視圖清單為文字。"""
    if not view_list:
        return '  （無）\n'
    lines = []
    for i, (name, vtype, vid, is_current) in enumerate(view_list, start=1):
        marker = ' ★目前' if is_current else ''
        lines.append('  {}. [{}] {}{}'.format(i, vtype, name, marker))
    return '\n'.join(lines)


def show_ui(doc, uidoc, scope_box_name, applied, editable):
    """顯示結果對話框，可選擇跳轉至任一列出的視圖。"""

    # ---- 第一個對話框：顯示兩組清單 ----
    content = (
        '【A】套用此範圍框（裁剪）的視圖：\n'
        + fmt_view_list(applied, 'A')
        + '\n\n'
        '【B】可見/可編輯此範圍框的視圖（剖切面在框高度範圍內）：\n'
        + fmt_view_list(editable, 'B')
        + '\n\n'
        '★ = 目前視圖'
    )

    td = TaskDialog('Detect Range Box – 「{}」'.format(scope_box_name))
    td.MainInstruction = '範圍框「{}」相關視圖'.format(scope_box_name)
    td.MainContent = content
    td.AddCommandLink(TaskDialogCommandLinkId(1), '選擇要跳轉的視圖（可前往調整範圍框）')
    td.AddCommandLink(TaskDialogCommandLinkId(2), '只看清單，不跳轉')
    td.CommonButtons = TaskDialogCommonButtons.Close
    result = td.Show()

    if result != TaskDialogResult.CommandLink1:
        return

    # ---- 第二個對話框：選擇目標視圖 ----
    # 合併兩組視圖（去除重複）
    all_candidates = list(applied)
    applied_ids = {vid for _, _, vid, _ in applied}
    for item in editable:
        if item[2] not in applied_ids:
            all_candidates.append(item)
    all_candidates.sort(key=lambda x: (not x[3], x[0]))

    if not all_candidates:
        TaskDialog.Show('Detect Range Box', '沒有可跳轉的視圖。')
        return

    td2 = TaskDialog('選擇目標視圖')
    td2.MainInstruction = '請選擇要跳轉的視圖\n（建議選擇 [B] 中較輕量的視圖來調整範圍框）：'

    for i, (name, vtype, vid, is_current) in enumerate(all_candidates, start=1):
        marker = '【目前視圖】' if is_current else ''
        in_applied  = '套用' if vid in applied_ids else ''
        in_editable = '可編輯' if any(v[2] == vid for v in editable) else ''
        tags = '/'.join(filter(None, [in_applied, in_editable]))
        td2.AddCommandLink(
            TaskDialogCommandLinkId(i),
            '[{}] {}  {}  {}'.format(vtype, name, tags, marker).strip()
        )

    td2.CommonButtons = TaskDialogCommonButtons.Cancel
    result2 = td2.Show()

    if result2 == TaskDialogResult.Cancel:
        return

    try:
        idx = int(result2) - int(TaskDialogCommandLinkId(1))
        target_name, _, target_id, _ = all_candidates[idx]
        target_view = doc.GetElement(target_id)
        if target_view:
            uidoc.ActiveView = target_view
            TaskDialog.Show('Detect Range Box', '已跳轉至視圖：{}'.format(target_name))
    except Exception as ex:
        TaskDialog.Show('Detect Range Box', '跳轉失敗：{}'.format(str(ex)))


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main():
    doc        = revit.doc
    uidoc      = revit.uidoc
    active_view = uidoc.ActiveView

    scope_box_id, scope_box_elem = get_scope_box_from_active_view(doc, active_view)
    if scope_box_id is None:
        TaskDialog.Show(
            'Detect Range Box',
            '目前視圖「{}」沒有設定範圍框 (Scope Box)。\n\n'
            '請先在視圖屬性中指派範圍框，再執行此工具。'.format(active_view.Name)
        )
        return

    applied, editable = scan_views(doc, scope_box_id, scope_box_elem, active_view.Id)
    show_ui(doc, uidoc, scope_box_elem.Name, applied, editable)


if __name__ == '__main__':
    main()
