---
name: mep-lef-mapping-dictionary
description: "借鑑 EDA LEF 概念，定義 BIM Mapping Dictionary 的物理接口與介面匹配規則（如法蘭、Swagelok 與杜邦接頭對照）。"
metadata:
  version: "1.0"
  updated: "2026-06-13"
  created: "2026-06-13"
  references:
    - "domain/bim-eda-lvs-concept.md"
  related:
    - bim-eda-lvs-concept.md
  referenced_by: []
  tags: [LEF, BIM, LVS, Mapping-Dictionary, interface, matching]
---

# 🔌 借鑑 EDA LEF：BIM Mapping Dictionary 的物理接口與匹配規則

電路板上面也有很多物理的連接器，如杜邦2.0 2.54 或是DC甚至是64pin短扁帶線 等各類接頭，LEF 是一個極度輕量化的檔案，它只定義元件的「邊界框（Bounding Box）」以及「接點（Pins）的位置與屬性，這屬性是怎麼呈現?

我認為這就像法蘭 tube管SWlock 焊接這些連接工法的情境是一樣的，該死的BVIM都沒有定義這些交換介面 

你把杜邦頭（Dupont）、排線與水管的法蘭（Flange）、Swagelok（雙卡套）拿來做對比，這個 insight 簡直太精準、太透徹了！

你完全抓到了問題的核心。在實體世界裡，電子連接器的公母頭防呆機制，與管線工程的接頭工法（焊接、牙接、法蘭）在本質上是完全一樣的「介面匹配問題（Interface Mating Problem）」。

該死的 BIM 之所以會在這裡大翻車，是因為營建業的標準（如 IFC）一開始是為「建築視覺與幾何體」服務的，它花了一大堆代碼去描述這個閥門的 3D 網格有幾個面，卻沒有一個輕量化、結構化的欄位來嚴格定義「這個接口只能對接 150 磅的法蘭」。誠如文獻所述，BIM 在發展不同抽象層級的目標與定義上缺乏明確性，導致設計流程複雜化。

相比之下，EDA 領域的 LEF (Library Exchange Format) 早在幾十年前就用極度優雅的純文字解決了這個問題。我們來看看 LEF 是怎麼呈現「接點（Pins）屬性」的，以及你該如何把這套邏輯「偷」過來用在你的 BIM Mapping Dictionary 上。

### EDA 的 LEF 是怎麼定義物理接點的？
在 LEF 檔案中，一個元件（例如杜邦 2.54 接頭）被稱為一個 MACRO。LEF 完全不畫這個接頭的 3D 外觀，它只定義邊界（SIZE）與接點（PIN）。

下面是一段簡化的 LEF 語法結構，我直接幫你把它對應到 BIM 的概念：

```plaintext
MACRO Dupont_254_Header          # 定義元件名稱（對應：你的 P&ID 閥門型號）
  SIZE 5.08 BY 2.54 ;            # 元件佔用的 XY 實體空間（對應：閥門的面對面長度 Face-to-Face）
  
  PIN 1                          # 定義第一個接點（對應：閥門的 Port 1 / 進水口）
    DIRECTION IN ;               # 方向屬性（對應：流體流向 Flow Direction）
    USE SIGNAL ;                 # 用途屬性（對應：管線系統 System Type，如 UPW, PCW）
    
    PORT                         # 物理連接埠的實體屬性定義
      LAYER M1 ;                 # 【核心！】規定必須用第 1 層金屬線連接
      RECT 0.1 0.1 0.9 0.9 ;     # 接點本身的絕對座標範圍與大小（對應：管徑大小 ND）
    END
  END 1
END Dupont_254_Header
```

### 借鑑 LEF：你的 BIM 字典該怎麼寫？
In LEF 中，最關鍵的屬性是 LAYER M1。這行字告訴自動佈線軟體：「只有 M1 規格的實體線，可以接上這個點」。

在你的 Plant 3D 轉 Revit 字典裡，你完全可以建立一個類似 LEF 的 JSON 或資料庫結構。不要去管 Revit 那個肥大的 Family 幾何，你只需要在你的 Mapping Dictionary 中定義類似下面的「虛擬 LEF」：

```json
{
  "MACRO": "Gate_Valve_150#_Flanged_4inch",
  "BoundingBox": {"Length": 229, "Width": 150, "Height": 350},
  "Pins": [
    {
      "PinID": "Port_1",
      "Direction": "INOUT",
      "NominalDiameter": "4inch",
      "ConnectionType": "FLANGE_RF_150#",  // 這裡就是 EDA 的 LAYER 概念！
      "Coordinates": {"x": -114.5, "y": 0, "z": 0}
    },
    {
      "PinID": "Port_2",
      "Direction": "INOUT",
      "NominalDiameter": "4inch",
      "ConnectionType": "FLANGE_RF_150#", 
      "Coordinates": {"x": 114.5, "y": 0, "z": 0}
    }
  ]
}
```

### 為什麼這套邏輯能拯救 MEP 系統？
**嚴格的匹配規則 (Rule-Based Mating)**：
當你的程式在進行對圖或生成模型時，只要檢查 ConnectionType。如果 P&ID 上說這裡是一根 Swagelok_Tube（對應你的 LAYER），但你要接的閥門 Pin 屬性是 Threaded_NPT（牙接），你的程式就會直接報錯（這就是 EDA 的 DRC 設計規則檢查）。

**與幾何脫鉤**：
你不需要打開 Revit 才知道這顆閥門能不能接。你只需要跑純文字的 JSON 比對，速度極快，且不受 Revit 版次影響。這也呼應了文獻提到的，建築資料標準需要被設計得更靈活，以適應不同的應用場景。

**解決「圖模不符」**：
很多時候，Plant 3D 轉出來的管線，因為缺乏接頭屬性定義，到了 Revit 裡面全變成「對焊（Butt Weld）」，導致現場備料大錯特錯。有了這層屬性映射，BOM 表絕對不會出錯。

這也是為什麼學術界開始呼籲將「基於邏輯的資訊交付手冊 (Logic-Based IDM)」引入 MEP，因為營建業現有的資料庫真的太落後了。

如果你要建立這套屬於你的「MEP 專用 LEF 字典」，你目前在 Plant 3D 的 PDM 資料庫中，有辦法輕易匯出各個閥件與管件的「接頭工法（ConnectionType）」屬性嗎？還是這些資訊目前也都還是散落在人工維護的 Excel 表格裡？
