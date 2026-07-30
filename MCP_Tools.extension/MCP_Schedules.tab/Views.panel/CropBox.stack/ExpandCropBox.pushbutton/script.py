# -*- coding: utf-8 -*-
"""Expand Crop Box – pyRevit pushbutton

狀態雙向循環 (Toggle Loop) 運作邏輯：
【狀態 A (有範圍框)】：
1. 讀取當前視圖的範圍框 (Scope Box)。
2. 將範圍框的 ElementId 儲存到視圖的 Extensible Storage (擴展儲存) 或是專案名稱快取中，以便狀態 B 可以讀取。
3. 解除範圍框關聯，並將裁剪框 (Crop Box) 外擴 1000mm 露出範圍框供使用者手動調整。

【狀態 B (無範圍框，但在狀態 A 的快取存在時)】：
1. 從視圖快取中讀取狀態 A 所紀錄的範圍框 ID。
2. 重新將該範圍框指派回此視圖，回復為狀態 A（裁剪框與範圍框對齊並鎖定）。
3. 清除快取。

支援 Ctrl+Z。
"""

import clr
clr.AddReference('RevitAPI')
from Autodesk.Revit.DB import (
    Transaction,
    XYZ,
    ElementId,
    BuiltInParameter,
    BoundingBoxXYZ
)
from Autodesk.Revit.DB.ExtensibleStorage import (
    Schema,
    SchemaBuilder,
    AccessLevel,
    Entity
)
import System
from pyrevit import revit, DB
from pyrevit import forms

# ------------------------------------------------------------
# Extensible Storage (擴展儲存) 宣告與定義
# 用於將「被解除關聯的範圍框 ID」安全地綁在當前 View 元件上
# ------------------------------------------------------------
SCHEMA_GUID_STR = "4b2e652a-9e90-4c74-88db-b00350352ef1"
SCHEMA_GUID = System.Guid(SCHEMA_GUID_STR)

def get_or_create_schema():
    try:
        schema = Schema.Lookup(SCHEMA_GUID)
        if schema is not None:
            return schema
        
        # 建立新 Schema
        builder = SchemaBuilder(SCHEMA_GUID)
        builder.SetReadAccessLevel(AccessLevel.Public)
        builder.SetWriteAccessLevel(AccessLevel.Public)
        builder.SetSchemaName("ScopeBoxToggleStorage")
        builder.SetDocumentation("Stores the last detached scope box ElementId on a view.")
        
        # 加入儲存範圍框 ElementId 的欄位 (儲存為字串，避免指標跑掉)
        builder.AddSimpleField("LastScopeBoxId", str)
        return builder.Finish()
    except Exception as ex:
        forms.alert("初始化 Extensible Storage 失敗 (get_or_create_schema)：\n{}".format(str(ex)), title="技術錯誤")
        raise

def save_last_scope_box_id(view, scope_box_id):
    """將範圍框 ID 寫入 View 的 Extensible Storage"""
    try:
        schema = get_or_create_schema()
        entity = Entity(schema)
        entity.Set[str]("LastScopeBoxId", str(scope_box_id.IntegerValue))
        view.SetEntity(entity)
    except Exception as ex:
        forms.alert("儲存範圍框 ID 到 Extensible Storage 失敗 (save_last_scope_box_id)：\n{}".format(str(ex)), title="技術錯誤")
        raise

def get_last_scope_box_id(view):
    """從 View 的 Extensible Storage 讀取先前儲存的範圍框 ID"""
    try:
        schema = get_or_create_schema()
        entity = view.GetEntity(schema)
        if not entity.IsValid():
            return ElementId.InvalidElementId
        id_str = entity.Get[str]("LastScopeBoxId")
        if id_str == "" or id_str == "-1":
            return ElementId.InvalidElementId
        return ElementId(int(id_str))
    except Exception as ex:
        # 不在這裡阻斷，回傳 Invalid 即可，避免無限彈窗
        return ElementId.InvalidElementId

def clear_last_scope_box_id(view):
    """清除 View 的 Extensible Storage 紀錄"""
    try:
        schema = get_or_create_schema()
        entity = view.GetEntity(schema)
        if entity.IsValid():
            entity.Set[str]("LastScopeBoxId", "-1")
            view.SetEntity(entity)
    except Exception as ex:
        forms.alert("清除 Extensible Storage 快取失敗 (clear_last_scope_box_id)：\n{}".format(str(ex)), title="技術錯誤")
        raise

# ------------------------------------------------------------
# 主程式
# ------------------------------------------------------------

def main():
    doc = revit.doc
    active_view = revit.uidoc.ActiveView

    # 1. 取得範圍框參數
    sb_param = active_view.get_Parameter(BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP)
    if sb_param is None:
        forms.alert("當前視圖不支援範圍框參數 (無法讀取 VIEWER_VOLUME_OF_INTEREST_CROP)。", title="錯誤")
        return
        
    sb_id = sb_param.AsElementId()

    # 2. 檢查是否有快取的範圍框 ID
    cached_sb_id = ElementId.InvalidElementId
    try:
        cached_sb_id = get_last_scope_box_id(active_view)
    except Exception as ex:
        forms.alert("讀取快取範圍框 ID 失敗：\n{}".format(str(ex)), title="錯誤")

    # 3. 狀態判斷與執行
    
    # 情況一：如果當前「無範圍框」且「有快取的範圍框 ID」，執行【狀態 B：收合貼齊並指派回去】
    if sb_id == ElementId.InvalidElementId and cached_sb_id != ElementId.InvalidElementId and cached_sb_id.IntegerValue != -1:
        
        sb_elem = doc.GetElement(cached_sb_id)
        if sb_elem is None:
            forms.alert("[第二步 - 收合失敗] 找不到先前記憶的範圍框 (ElementId: {})，該範圍框可能已被刪除。將清除暫存狀態。".format(cached_sb_id.IntegerValue), title="錯誤")
            t = Transaction(doc, "Clear Scope Box Cache")
            t.Start()
            clear_last_scope_box_id(active_view)
            t.Commit()
            return

        # 執行【狀態 B】Transaction (交易名稱明確，以支援 Ctrl+Z)
        t = Transaction(doc, "Re-associate Scope Box")
        t.Start()
        try:
            # 重新將範圍框套用回當前視圖 (Revit 會自動將裁剪框貼合範圍框的新邊界)
            sb_param.Set(cached_sb_id)
            
            # 清除快取狀態
            clear_last_scope_box_id(active_view)
            
            t.Commit()
            forms.toast("【第二步 - 收合成功】成功重新指派範圍框「{}」，裁剪框已自動貼合鎖定！".format(sb_elem.Name))
            
        except Exception as ex:
            t.RollBack()
            forms.alert("[第二步 - 收合錯誤] 指派範圍框「{}」失敗：\n{}".format(sb_elem.Name, str(ex)), title="錯誤")

    # 情況二：如果當前「有範圍框」，執行【狀態 A：解除範圍框，裁剪框外擴 1000mm】
    elif sb_id != ElementId.InvalidElementId:
        
        sb_elem = doc.GetElement(sb_id)
        sb_name = sb_elem.Name
        
        # 執行【狀態 A】Transaction
        t = Transaction(doc, "Expand Crop Box by 1000mm")
        t.Start()
        try:
            # A-1. 取得範圍框在當前視圖空間的幾何邊界
            sb_bb = sb_elem.get_BoundingBox(active_view)
            if sb_bb is None:
                raise Exception("無法取得範圍框「{}」在目前視圖空間的 BoundingBox 幾何。".format(sb_name))
            
            # A-2. 將範圍框 ID 紀錄到 Extensible Storage
            save_last_scope_box_id(active_view, sb_id)
            
            # A-3. 解除範圍框對視圖的控制
            sb_param.Set(ElementId.InvalidElementId)
            
            # A-4. 裁剪框向外擴大 1000mm (1000mm / 304.8 = 3.28084 feet)
            offset = 1000.0 / 304.8
            
            new_crop = BoundingBoxXYZ()
            new_crop.Min = XYZ(sb_bb.Min.X - offset, sb_bb.Min.Y - offset, sb_bb.Min.Z)
            new_crop.Max = XYZ(sb_bb.Max.X + offset, sb_bb.Max.Y + offset, sb_bb.Max.Z)
            
            active_view.CropBox = new_crop
            active_view.CropBoxActive = True
            active_view.CropBoxVisible = True
            
            t.Commit()
            forms.toast("【第一步 - 外擴成功】已解除「{}」範圍框，裁剪框外擴 1000mm！手動拉動「範圍框」後請再次點擊此按鈕進行收合。".format(sb_name))
            
        except Exception as ex:
            t.RollBack()
            forms.alert("[第一步 - 外擴錯誤] 執行外擴失敗：\n{}".format(str(ex)), title="錯誤")

    # 情況三：如果當前「無範圍框」且「無快取對齊紀錄」
    else:
        forms.alert("當前視圖未套用範圍框，且無先前執行的快取對齊紀錄。請先為視圖指定範圍框後再使用本工具。", title="提示")

if __name__ == '__main__':
    main()
