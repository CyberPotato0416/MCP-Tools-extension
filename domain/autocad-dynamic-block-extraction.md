---
name: autocad-dynamic-block-extraction
description: "AutoCAD 動態圖塊（Dynamic Block）與屬性增強編輯器資料提取指南，評估內建 DATAEXTRACTION 與自訂增益集/腳本之優缺點，並說明如何與 pyRevit 連續技整合。"
metadata:
  version: "1.0"
  updated: "2026-07-29"
  created: "2026-07-29"
  references:
    - "AutoCAD 2024 Developer Help: Dynamic Block Properties"
    - "AutoCAD ActiveX / COM API & .NET SDK Reference"
  related:
    - bim-eda-lvs-concept.md
  referenced_by: []
  tags: [autocad, dynamic-block, data-extraction, python, pyrevit, workflow]
---

# AutoCAD 動態圖塊萃取與 pyRevit 連續技工作流

## 1. 概述與應用情境

在 CAD / BIM 整合與舊圖面數位化流程中，AutoCAD 的**動態圖塊（Dynamic Block）**與**屬性增強編輯器（Enhanced Attribute Editor, `EATTEDIT`）**存放了大量的元件規格與幾何參數（如設備型號、房間編號、門窗寬高、動態可見性狀態等）。

> [!NOTE]
> **連續技定位**：本文件主要說明 **AutoCAD 端**的資料提取技術，但其產出的結構化資料（如 JSON/CSV）可直接作為 **pyRevit / Revit MCP** 工具鏈的輸入來源，實現「**CAD 動態圖塊 ➔ 自動生成/更新 Revit 相關元件與共享參數**」的跨軟體連續技工作流。

---

## 2. 動態圖塊可抽出的資料種類

使用自動化腳本或萃取工具時，可完整提取以下三層級資料：

### ① 一般屬性標籤 (Block Attributes)
* 屬性標籤 (Tag) 與屬性值 (TextString / Value)，即在屬性增強編輯器 (EATTEDIT) 中看到的對話框欄位。
* 範例：`ROOM_NO` (房間號碼), `EQUIP_TYPE` (設備型號), `FIRE_RATING` (防火時效), `MANUFACTURER` (廠商)。

### ② 動態圖塊參數 (Dynamic Block Properties / Custom Parameters)
* 透過夾點控制或性質面板 (Properties Palette) 調整的自訂幾何與邏輯參數。
* 範例：
  * **距離 / 長寬**: `Distance1` (拉伸長度), `Width`, `Height`
  * **旋轉 / 角度**: `Angle1`
  * **可見性狀態**: `Visibility1` (例如：單開門/雙開門切換)
  * **翻轉狀態**: `FlipState1`
  * **查表欄位**: `Lookup1` (規範好的標準尺寸規格組合)

### ③ 幾何與圖塊中繼資料 (Geometry & Metadata)
* **真實圖塊名稱 (Effective Block Name)**：解決動態圖塊變形後在 AutoCAD 內部轉為 `*U...` 匿名圖塊 (Anonymous Block) 的問題。
* **空間幾何**: 插入點座標 (X, Y, Z)、旋轉角度、XYZ 縮放比例 (Scale Factors)、圖層 (Layer)、空間 (ModelSpace/PaperSpace)。

---

## 3. 「資料萃取精靈 (DATAEXTRACTION)」vs. 「自訂增益集 / 腳本」比較 (以 AutoCAD 2024 為例)

| 評比維度 | **內建「資料萃取精靈」 (`DATAEXTRACTION` / `DXE`)** | **自訂增益集 / 腳本 (C# .NET / Python / LISP)** |
| :--- | :--- | :--- |
| **進入門檻** | **極低**（完全 GUI 精靈介面，無需編程基礎）。 | **中~高**（需熟悉 AutoCAD API、ActiveX COM 或 .NET SDK）。 |
| **資料流向** | **單向唯讀 (Extract Only)**（僅能從 CAD 輸出至 Excel/CSV/Table）。 | **雙向同步 (Bi-directional / Write-back)**（可提取資料，亦可將外部變更反向寫回 DWG 圖塊）。 |
| **欄位與計算** | 僅能萃取圖塊現有欄位，計算功能侷限於 GUI 的簡單求和/計數。 | **100% 自由控制**，可進行複雜公式運算、正規表達式清洗、座標轉換。 |
| **批次處理能力** | 需手動勾選 DWG 檔案或資料夾；大量圖紙開啟耗時較長。 | **極高**（可配合 Console 無介面背景掃描，成百上千張 DWG 數秒內完成）。 |
| **模板與復用性** | 支援儲存 `.dxe` 範本檔，標準圖面可重複載入更新。 | 可封裝為 CLI 命令、Python 套件或自訂 UI 按鈕。 |
| **BIM/Web 整合度** | 難以自動觸發，無法直連 Web API 或 BIM 資料庫。 | **完美整合**（可輸出 JSON 直接對接 pyRevit、Revit MCP 或 SQL 資料庫）。 |

---

## 4. 程式碼實作範例 (AutoCAD 2024)

### 範例 A：Python (ActiveX COM) 提取動態圖塊與屬性

```python
import win32com.client

def extract_autocad_dynamic_blocks():
    # 連接目前開啟的 AutoCAD 2024
    acad = win32com.client.GetActiveObject("AutoCAD.Application")
    doc = acad.ActiveDocument
    model_space = doc.ModelSpace
    
    extracted_records = []

    for entity in model_space:
        if entity.EntityName == "AcDbBlockReference":
            # 取得真實圖塊名稱 (自動解析匿名圖塊 *U...)
            block_name = entity.EffectiveName
            
            # 1. 提取屬性增強編輯器 (Attributes)
            attributes = {}
            if entity.HasAttributes:
                for att in entity.GetAttributes():
                    attributes[att.TagString] = att.TextString
            
            # 2. 提取動態圖塊自訂參數 (Dynamic Properties)
            dyn_properties = {}
            if entity.IsDynamicBlock:
                for dyn_prop in entity.GetDynamicBlockProperties():
                    dyn_properties[dyn_prop.PropertyName] = dyn_prop.Value

            extracted_records.append({
                "EffectiveName": block_name,
                "Handle": entity.Handle,
                "Layer": entity.Layer,
                "InsertionPoint": list(entity.InsertionPoint),
                "Attributes": attributes,
                "DynamicProperties": dyn_properties
            })

    return extracted_records
```

### 範例 B：C# .NET API 提取邏輯

```csharp
using Autodesk.AutoCAD.Runtime;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;

public class DynamicBlockExtractor
{
    [CommandMethod("ExtractDynamicBlockData")]
    public void ExtractData()
    {
        Document doc = Application.DocumentManager.MdiActiveDocument;
        Database db = doc.Database;

        using (Transaction tr = db.TransactionManager.StartTransaction())
        {
            BlockTableRecord btr = (BlockTableRecord)tr.GetObject(SymbolUtilityServices.GetBlockModelSpaceId(db), OpenMode.ForRead);

            foreach (ObjectId id in btr)
            {
                BlockReference br = tr.GetObject(id, OpenMode.ForRead) as BlockReference;
                if (br == null) continue;

                // 解析 Effective Name
                string effectiveName = br.IsDynamicBlock 
                    ? ((BlockTableRecord)tr.GetObject(br.DynamicBlockTableRecord, OpenMode.ForRead)).Name 
                    : br.Name;

                // 提取動態屬性
                if (br.IsDynamicBlock)
                {
                    foreach (DynamicBlockReferenceProperty prop in br.DynamicBlockReferencePropertyCollection)
                    {
                        doc.Editor.WriteMessage($"\n[動態屬性] {prop.PropertyName} = {prop.Value}");
                    }
                }

                // 提取增強屬性 (Attributes)
                foreach (ObjectId attId in br.AttributeCollection)
                {
                    AttributeReference attRef = tr.GetObject(attId, OpenMode.ForRead) as AttributeReference;
                    if (attRef != null)
                    {
                        doc.Editor.WriteMessage($"\n[標籤屬性] {attRef.Tag} = {attRef.TextString}");
                    }
                }
            }
            tr.Commit();
        }
    }
}
```

---

## 5. CAD + pyRevit 連續技工作流 (Continuous Workflow)

```mermaid
flowchart LR
    A[AutoCAD 2024 DWG 圖面] -->|Python / C# 腳本| B(抽出動態圖塊 & 屬性 JSON)
    B -->|欄位對映 & 清洗| C[中間層對映資料檔]
    C -->|pyRevit 擴充套件 / MCP| D[Revit 模型/共享參數]
    D -->|自動生成| E[Revit Rooms / Doors / Windows / 明細表]
```

### 招式解析：
1. **第一招 (CAD 萃取門):** 呼叫 Python 腳本或增益集，掃描 DWG 並連同「屬性增強編輯器內容 (`ROOM_NO`, `AREA`, `FINISH`)」與「動態幾何參數 (`Width`, `Height`, `Visibility1`)」導出為標準 `cad_export.json`。
2. **第二招 (中間層對映):** 比對 CAD 圖塊標籤與 Revit Family Parameter / Shared Parameter 名稱。
3. **第三招 (pyRevit 招架與寫入):** 使用 `pyRevit-MCP-Tools` 內的客製腳本或 Revit MCP Tool API 讀入 `cad_export.json`：
   - 根據 CAD 插入點與屬性自動創建對應 Level 的 Revit 房間 (Room)。
   - 將 CAD 動態長寬自動填入 Revit 門窗/設備的對應共享參數中。
   - 實現從二維 CAD 動態圖塊資產直接升級轉化為三維 Revit BIM 資訊模型。

---

## 6. 實務執行成果案例 (Case Study & Output Verification)

### ① CAD 標籤繪製 ➔ Python 終端萃取 ➔ Excel 寫出（全流程實拍截圖）
左側為 AutoCAD 實體粉刷標籤、右上為 Python 實時屬性萃取終端視窗、右下為自動產出並寫入的 `房間粉刷計畫_CAD萃取資料.xlsx` 報表：

![AutoCAD 粉刷標籤至 Python 萃取及 Excel 自動寫出完整流程驗證](assets/cad_to_excel_continuous_workflow.png)

### ② 細部產出核對
* **AutoCAD 標籤畫面**：`主臥室 (101)`、`次臥室 (102)`、`客廳 (103)`，天花板粉刷更新為 `22`。
* **Python Console 輸出**：連線 `Drawing1.dwg` 成功掃描 3 個 `ROOM_FINISH_TAG` 圖塊並無印轉化。
* **Excel 最終表格**：資料精準呈現 5 欄標準位（房間名稱, 房間編號, 樓層粉刷代號, 牆面粉刷代號, 天花板粉刷代號）。

---

## 7. 隨附工具與腳本清單 (Tools & Scripts Toolkit)

本實作案例所使用到的所有 AutoLISP、Python、Batch 與共享參數腳本均已收錄於 repository 內部目錄 [tools/cad_room_finish_extractor/](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/tools/cad_room_finish_extractor/)：

| 檔名 / 工具 | 類型 | 說明 |
| :--- | :--- | :--- |
| [make_room_finish_block.lsp](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/tools/cad_room_finish_extractor/make_room_finish_block.lsp) | AutoLISP | 一鍵在 AutoCAD 圖塊資料庫內定義 `ROOM_FINISH_TAG` 標籤圖塊。 |
| [extract_cad_to_excel.py](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/tools/cad_room_finish_extractor/extract_cad_to_excel.py) | Python | 自動連線 AutoCAD 掃描標籤屬性並美化寫入 Excel 的核心工具。 |
| [雙擊執行CAD萃取.bat](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/tools/cad_room_finish_extractor/%E9%9B%99%E6%93%8A%E5%9F%B7%E8%A1%8CCAD%E8%90%83%E5%8F%96.bat) | Batch | 雙擊防閃退啟動檔，便於日常維護操作。 |
| [batch_add_room_params.py](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/tools/cad_room_finish_extractor/batch_add_room_params.py) | pyRevit | 於 Revit 中批次建立「樓層粉刷代號、牆面粉刷代號、天花板粉刷代號」共享參數。 |
| [import_excel_to_rooms.py](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/tools/cad_room_finish_extractor/import_excel_to_rooms.py) | pyRevit | 讀取萃取後的 Excel 並將粉刷代號寫回 Revit Room Element 的連續技終點。 |
| [房間粉刷計畫_共享參數.txt](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/tools/cad_room_finish_extractor/%E6%88%BF%E9%96%93%E7%B2%89%E5%88%B7%E8%A8%88%E7%95%AB_%E5%85%B1%E4%BA%AB%E5%8F%83%E6%95%B8.txt) | Shared Param | Revit 共享參數文字檔定義。 |



