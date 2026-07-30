# 📊 樣板比較器 (ViewTemplateComparator)

`ViewTemplateComparator` 是一款為 Autodesk Revit pyRevit 打造的高效視圖樣板分析與導出工具。支援同時勾選多個視圖樣板進行交叉矩陣比對，並可一鍵導出簡報級彩色列印 Excel 報告 (.xls/.csv) 或在 Revit 中建立 Drafting View 說明圖面。

---

## ✨ 核心功能與特色

### 1. 📑 多樣板矩陣比對 (Multi-Template Matrix)
- 支援一次選擇 **2 個或 2 個以上 (N 個)** 的視圖樣板進行比對。
- 選項自動標示 `[FloorPlan]`、`[Elevation]`、`[Section]`、`[ThreeD]` 等視圖類型標籤，避免誤選混淆。
- 全屬性包含 `try-except` 容錯保護，即使跨類型比對也能自動以 `N/A` 降級處理，**不會引發崩潰異常**。

### 2. 📊 簡報級精美 Excel 報告 (.xls / .csv)
導出的 Excel 檔案包含多個專業格式化 Worksheets（可參考範例檔：[視圖樣板比較表_20260731_003114.xls.xlsx](../../../../../docs/assets/視圖樣板比較表_20260731_003114.xls.xlsx)）：

- **`Tab 1: 樣板動態白名單總覽`**（參考 `TemplateLevelManager` 樓層白名單設計）
  - 欄位包含：樣板標籤 (`樣板 A` / `樣板 B`...)、視圖樣板名稱、領域 (Discipline)、視圖類型 (ViewType)、套用視圖張數、保留顯示樓層 (白名單)、隱藏樓層數、總樓層數。
- **`Tab 2~N: [樣板 X 明細]`**
  - 每個選定的樣板擁有獨立頁籤，詳細列出樓層與 `☑ 保留顯示 (白名單)` / `☐ 隱藏 (Off)` 狀態。
- **`Tab N+1: 樣板矩陣對照表`**
  - 深藍主題表頭、淡藍分類段落、**淡紅背景加粗高亮差異項 ⚠️**、**淡綠背景標示一致項 ✔️**。
- **`Tab N+2: 僅顯示差異項`**
  - 自動過濾一致項目，僅呈現跨樣板設定不一致的特徵，方便與業主/團隊開會快速檢討與除錯。

### 3. 🚀 一鍵開啟與檔案總管定位
- 報告自動導出至 **電腦桌面 (`Desktop`)**。
- 匯出後彈出選單，提供 **「🟢 1. 綠色按鈕：立即在 Excel 中開啟報告」**、**「📁 2. 開啟桌面資料夾」**、**「📄 3. 自動建立 Revit Drafting View」** 等便利選項。

---

## 🖼️ 功能展示與畫面截圖

### 1. 樣板動態白名單與樓層管理總覽 (Sheet 1)
![樣板動態白名單總覽](../../../../../docs/assets/view_template_comparator_excel_overview.png)

### 2. 多樣板對照矩陣表 (Full Matrix)
![樣板矩陣對照表](../../../../../docs/assets/view_template_comparator_excel_matrix.png)

### 3. 僅顯示差異項與警告標示 (Differences Only)
![僅顯示差異項](../../../../../docs/assets/view_template_comparator_excel_diffs.png)

### 4. Revit Drafting View 圖面說明
![Revit Drafting View 圖面](../../../../../docs/assets/view_template_comparator_drafting_view.png)
