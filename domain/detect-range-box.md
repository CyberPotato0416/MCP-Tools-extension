# 🌿 範圍框無痛調整工具 — 操作說明與設計邏輯
(`ExpandCropBox.pushbutton`)

本文件記錄了為解決大型 Revit 專案中，調整「範圍框（Scope Box）」尺寸時因為取消範圍框導致 Revit 重新載入整張大圖、大量工作集所引起的嚴重卡頓問題。

---

## 🚀 核心工作流 (Workflow)

為確保大型專案中**視圖標註不遺失**、**其他套用同範圍框的視圖不損壞**，且**完全避免 Revit 卡頓**，我們設計了「**手動拉動範圍框 ➔ 程式自動收合貼齊**」的雙狀態循環（Toggle Loop）操作流程。

請在 Revit 中配合使用本工具按鈕，依序執行以下三步驟：

```mermaid
graph TD
    A[狀態 A: 視圖套用範圍框 <br> 裁剪框被鎖定] -->|1. 點擊「擴大裁剪框」按鈕| B[狀態 B: 範圍框被解鎖 <br> 裁剪框外擴 1000mm 露出範圍框]
    B -->|2. 手動微調| C[滑鼠選取「範圍框」的控制點 <br> 手動拉大或縮小範圍框]
    C -->|3. 再次點擊按鈕| A2[狀態 A: 重新指派範圍框 <br> 裁剪框自動收合並貼緊新尺寸]
```

### 📍 第一步：程式外擴裁剪框
*   **動作**：在已套用範圍框的視圖上，點擊 **「擴大裁剪框」** 按鈕。
*   **程式行為**：
    1. 自動在背景記憶當前視圖所套用的範圍框 ID（透過 Revit 專利的 `Extensible Storage` 安全儲存於視圖中）。
    2. 解除視圖與範圍框的關聯（將範圍框設為 `<無>`）。
    3. 自動將視圖裁剪框的四邊**向外擴大 1000mm**，並啟用裁剪框可見。
*   **效果**：**完全不會卡頓**，且裁剪框被推開後，原本重疊隱藏在底下的「範圍框」會完整顯露出來。

### 📍 第二步：手動調整範圍框
*   **動作**：此時因為裁剪框已經被程式推開 1000mm，您可以在視圖上**用滑鼠直接選取「範圍框」**。
*   **手動操作**：點選範圍框，利用範圍框四周的藍色三角形控制點，手動拉大或縮小（例如從 20x20 拉大到 50x50）。

### 📍 第三步：程式自動收合對齊
*   **動作**：當您手動將範圍框尺寸拉好後，**再次點擊同一顆「擴大裁剪框」按鈕**。
*   **程式行為**：
    1. 讀取視圖元數據中記憶的範圍框 ID。
    2. 將該範圍框重新指派回此視圖的「範圍框」參數。
*   **效果**：視圖一旦重新套用該範圍框，Revit 原生機制會**自動將裁剪框「啪」一聲收合，精確貼齊並鎖定**到您剛才拉好的新範圍框尺寸（例如 50x50）。快取隨之清除，完成一個完美的循環！

---

## 🛠️ 技術設計亮點

1.  **無破壞性 (Non-destructive)**：
    由於 Revit API 不開放直接透過程式碼修改 `VolumeOfInterest` (範圍框) 幾何邊界的限制，本工具採取「暫時解除 ➔ 指派還原」的做法。不採取「刪除舊框、重建新框」的手段，因此**絕對不會造成其他套用此範圍框的視圖標註失效或關聯遺失**。
2.  **極速響應 (Zero Lag)**：
    避免了在大型平面圖上直接將範圍框設為 `<無>` 時，Revit 載入大範圍幾何所引起的嚴重凍結卡頓。
3.  **無感狀態記憶 (State Persistence)**：
    利用 Revit 的 `Extensible Storage` 儲存快取，即使使用者在第一步與第三步之間關閉檔案或重開 Revit，狀態記憶依然安全綁定在視圖上，不會造成程式崩潰或錯亂。
4.  **支援復原 (Ctrl+Z Undo)**：
    第一步（`Expand Crop Box by 1000mm`）與第三步（`Re-associate Scope Box`）分別包裝在獨立且命名清晰的 Revit Transaction 中，使用者可以隨時透過 `Ctrl+Z` 復原任何一步。

---

## 💻 核心實作代碼 (Core Code Snippet)

以下為本工具在 pyRevit 中的核心 Python 實作，包含 `Extensible Storage` 的元數據讀寫以及雙狀態邏輯判斷：

```python
# -*- coding: utf-8 -*-
from Autodesk.Revit.DB import Transaction, XYZ, ElementId, BuiltInParameter, BoundingBoxXYZ
from Autodesk.Revit.DB.ExtensibleStorage import Schema, SchemaBuilder, AccessLevel, Entity
import System
from pyrevit import revit, DB, forms

# Extensible Storage 宣告，將被解除的範圍框 ID 綁在當前 View 元件上
SCHEMA_GUID = System.Guid("4b2e652a-9e90-4c74-88db-b00350352ef1")

def get_or_create_schema():
    schema = Schema.Lookup(SCHEMA_GUID)
    if schema is not None:
        return schema
    builder = SchemaBuilder(SCHEMA_GUID)
    builder.SetReadAccessLevel(AccessLevel.Public)
    builder.SetWriteAccessLevel(AccessLevel.Public)
    builder.SetSchemaName("ScopeBoxToggleStorage")
    builder.AddSimpleField("LastScopeBoxId", str)
    return builder.Finish()

def save_last_scope_box_id(view, scope_box_id):
    schema = get_or_create_schema()
    entity = Entity(schema)
    entity.Set[str]("LastScopeBoxId", str(scope_box_id.IntegerValue))
    view.SetEntity(entity)

def get_last_scope_box_id(view):
    schema = get_or_create_schema()
    entity = view.GetEntity(schema)
    if not entity.IsValid():
        return ElementId.InvalidElementId
    return ElementId(int(entity.Get[str]("LastScopeBoxId")))

def clear_last_scope_box_id(view):
    schema = get_or_create_schema()
    entity = view.GetEntity(schema)
    if entity.IsValid():
        entity.Set[str]("LastScopeBoxId", "-1")
        view.SetEntity(entity)

def main():
    doc = revit.doc
    active_view = revit.uidoc.ActiveView
    sb_param = active_view.get_Parameter(BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP)
    sb_id = sb_param.AsElementId()
    cached_sb_id = get_last_scope_box_id(active_view)

    # 【狀態 B：收合貼齊並指派回去】
    if sb_id == ElementId.InvalidElementId and cached_sb_id != ElementId.InvalidElementId and cached_sb_id.IntegerValue != -1:
        sb_elem = doc.GetElement(cached_sb_id)
        t = Transaction(doc, "Re-associate Scope Box")
        t.Start()
        try:
            # 重新套用範圍框，Revit 原生機制會自動將裁剪框貼合範圍框
            sb_param.Set(cached_sb_id)
            clear_last_scope_box_id(active_view)
            t.Commit()
            forms.toast("【收合成功】已重新指派範圍框，裁剪框已自動貼合鎖定！")
        except Exception as ex:
            t.RollBack()
            forms.alert("指派範圍框失敗：\n{}".format(str(ex)))

    # 【狀態 A：解除範圍框，裁剪框外擴 1000mm】
    elif sb_id != ElementId.InvalidElementId:
        sb_elem = doc.GetElement(sb_id)
        t = Transaction(doc, "Expand Crop Box by 1000mm")
        t.Start()
        try:
            sb_bb = sb_elem.get_BoundingBox(active_view)
            save_last_scope_box_id(active_view, sb_id)
            sb_param.Set(ElementId.InvalidElementId) # 解除範圍框
            
            # 外擴 1000mm
            offset = 1000.0 / 304.8
            new_crop = BoundingBoxXYZ()
            new_crop.Min = XYZ(sb_bb.Min.X - offset, sb_bb.Min.Y - offset, sb_bb.Min.Z)
            new_crop.Max = XYZ(sb_bb.Max.X + offset, sb_bb.Max.Y + offset, sb_bb.Max.Z)
            
            active_view.CropBox = new_crop
            active_view.CropBoxActive = True
            active_view.CropBoxVisible = True
            t.Commit()
            forms.toast("【外擴成功】已解除範圍框，裁剪框外擴 1000mm！")
        except Exception as ex:
            t.RollBack()
            forms.alert("執行外擴失敗：\n{}".format(str(ex)))
```

---
**文件維護者**：CYBERPOTATO0416 / Antigravity
**更新日期**：2026-06-20

