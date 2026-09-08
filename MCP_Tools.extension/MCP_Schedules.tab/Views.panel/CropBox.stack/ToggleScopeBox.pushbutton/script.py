# -*- coding: utf-8 -*-
"""Toggle Scope Box Visibility – pyRevit pushbutton

雙切開關：快速切換當前視圖中「範圍框 (Scope Box)」之顯示/隱藏狀態。
跳過打開 VV/VG 視圖可見性對話視窗步驟，無 MSGBOX 彈窗對話框。
若受視圖樣板鎖定，將自動跳出非阻塞式 Toast 警告提示。
"""

import clr
clr.AddReference('RevitAPI')

from Autodesk.Revit.DB import BuiltInCategory, Category, Transaction, ElementId
from pyrevit import revit, forms

def toggle_scope_box_visibility():
    doc = revit.doc
    active_view = revit.active_view

    if not active_view:
        return

    scope_box_cat = Category.GetCategory(doc, BuiltInCategory.OST_VolumeOfInterest)
    if not scope_box_cat:
        return

    cat_id = scope_box_cat.Id

    if not active_view.CanCategoryBeHidden(cat_id):
        if active_view.ViewTemplateId and active_view.ViewTemplateId != ElementId.InvalidElementId:
            tpl_elem = doc.GetElement(active_view.ViewTemplateId)
            tpl_name = tpl_elem.Name if tpl_elem else '視圖樣板'
            forms.toast(
                "⚠️ 當前視圖已套用視圖樣板「{}」，範圍框可見性已被鎖定！".format(tpl_name),
                title="雙切範圍框"
            )
        else:
            forms.toast(
                "⚠️ 當前視圖「{}」不支援切換範圍框可見性。".format(active_view.Name),
                title="雙切範圍框"
            )
        return

    try:
        with Transaction(doc, '雙切範圍框顯示'):
            is_hidden = active_view.GetCategoryHidden(cat_id)
            active_view.SetCategoryHidden(cat_id, not is_hidden)
    except Exception as ex:
        if active_view.ViewTemplateId and active_view.ViewTemplateId != ElementId.InvalidElementId:
            tpl_elem = doc.GetElement(active_view.ViewTemplateId)
            tpl_name = tpl_elem.Name if tpl_elem else '視圖樣板'
            forms.toast(
                "⚠️ 當前視圖已套用視圖樣板「{}」，範圍框可見性已被鎖定！".format(tpl_name),
                title="雙切範圍框"
            )
        else:
            forms.toast(
                "⚠️ 切換失敗：{}".format(str(ex)),
                title="雙切範圍框"
            )

if __name__ == '__main__':
    toggle_scope_box_visibility()
