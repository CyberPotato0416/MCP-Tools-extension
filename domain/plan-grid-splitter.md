# 📐 平面圖分區切圖工具 — 設計邏輯與使用指南
(`PlanGridSplitter.pushbutton`)

本文件記錄了將原本專用於特定廠房硬座標的 `F2切細部圖` 重構升級為通用型 **「平面圖分區切圖 (Plan Grid Splitter)」** 工具的業務場景、切圖幾何演算法與 WPF UI 設計。

---

## 🚀 業務場景與需求背景 (Background & Objectives)

在大型建築、廠房或複雜 MEP 專案中，主平面圖（例如 1F 全區平面圖）往往需要切割為數十個區域細部圖（從屬視圖/Dependent Views）進行放樣、出圖與細部標註。

### 舊版工具痛點 (`F2切細部圖`):
1. **硬編碼座標 (Hardcoded Coordinates)**：舊版腳本硬編碼了 29 組 X 座標與 7 組 Y 座標（來自特定的 F2 廠房專案），換至其他專案時無法直接使用。
2. **缺乏 UI 控制**：無法調整分區數量、重疊外擴邊界或自訂複製類型（從屬複製/帶細節複製）。

### 重構後目標 (`PlanGridSplitter`):
1. **名稱與定位通用化**：重命名為 **「平面圖分區切圖 (Plan Grid Splitter)」**。
2. **多模式分區引擎**：支援「矩陣等分模式 (N x M)」、「Revit 軸網模式 (By Grids)」與「自訂/F2預設座標模式」。
3. **視窗化互動 (pyRevit WPF)**：直覺控制外擴重疊 mm 數、從屬視圖複製類型與視圖命名格式。

---

## 🛠️ 三大分區演算法 (Partition Algorithms)

```mermaid
graph TD
    A[使用者啟動 平面圖分區切圖] --> B{選擇分區模式}
    B -->|模式 1: 矩陣等分| C[抓取視圖 CropBox/BoundingBox <br> 自動算 N欄 x M列 均分邊界]
    B -->|模式 2: Revit 軸網| D[掃描視圖內垂直與水平軸線 <br> 按跨度 Step 計算軸線框]
    B -->|模式 3: 自訂/預設座標| E[載入 F2 歷史座標或自訂序列 <br> 按步長產生邊界陣列]
    C --> F[加上重疊外擴邊界 Offset Margin]
    D --> F
    E --> F
    F --> G[Revit 交易 Transaction: <br> 批次 Duplicate 視圖 + 指派 CropBox]
```

### 1. 矩陣等分模式 (Equal Matrix Split)
*   **幾何原理**：取得當前視圖的 `CropBox` 或 `BoundingBoxXYZ` 邊界：
    $$\Delta X = \frac{X_{\max} - X_{\min}}{\text{Cols}}, \quad \Delta Y = \frac{Y_{\max} - Y_{\min}}{\text{Rows}}$$
*   每一分區的內部邊界為 $[X_{\min} + c \cdot \Delta X, X_{\min} + (c+1) \cdot \Delta X] \times [Y_{\min} + r \cdot \Delta Y, Y_{\min} + (r+1) \cdot \Delta Y]$。
*   自動疊加外擴邊界 $\text{Offset (ft)} = \frac{\text{Margin (mm)}}{304.8}$。

### 2. Revit 軸網模式 (By Revit Grids)
*   **幾何原理**：自動使用 `FilteredElementCollector` 檢索視圖內可見之 `DB.Grid` 元素。
*   依軸線向量傾角劃分為垂直軸線（X向）與水平軸線（Y向）並依座標排序。
*   按使用者輸入的跨度 `Step`（例如每 2 條軸線）組成相鄰區間並產生對應邊界框。

### 3. 自訂與預設座標模式 (Custom & Preset Coords)
*   完整相容舊版 `F2 廠房` 的 29 組 X 座標與 7 組 Y 座標序列。
*   提供彈性介面供使用者動態輸入/貼上逗號分隔的座標陣列。

---

## 💻 WPF 介面與參數對照 (UI & Parameters)

| UI 參數項目 | 說明與預設值 | API / 代碼處理 |
| :--- | :--- | :--- |
| **X向分區數 (欄)** | 矩陣模式欄數 (預設: `3`) | `cols = int(MatrixColsTxt.Text)` |
| **Y向分區數 (列)** | 矩陣模式列數 (預設: `2`) | `rows = int(MatrixRowsTxt.Text)` |
| **邊界重疊外擴 (mm)** | 避免切割邊界落於牆心/管路 (預設: `1000`) | `offset_ft = float(OffsetMarginTxt.Text) / 304.8` |
| **複製視圖類型** | `AsDependent` [預設] / `WithDetailing` / `Duplicate` | `view.Duplicate(ViewDuplicateOption.AsDependent)` |
| **視圖命名格式** | `{ActiveView}-分區{Index}` (支援變數替換) | `.replace("{ActiveView}", v.Name).replace("{Index}", idx)` |

---

## 🔐 異常處理與防護機制

1. **非平面視圖阻斷**：執行前驗證 `isinstance(view, ViewPlan)`，若在立面或 3D 視圖中執行會彈出警告阻斷。
2. **視圖命名重名自動修正**：若專案中已存在相同名稱視圖，自動附加 `_1`, `_2` 遞增序號，避免 Revit API 丟出 `ArgumentException` 崩潰。
3. **交易原子性**：全切圖流程封裝於單一 `Transaction("Plan Grid Partition Split")`，支援一鍵 `Ctrl+Z` 復原。

---
**維護者**：CYBERPOTATO0416 / Antigravity  
**最後更新**：2026-08-01  
