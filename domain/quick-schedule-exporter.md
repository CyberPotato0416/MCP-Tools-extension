---
name: quick-schedule-exporter
description: "快速明細表匯出器 SOP：自動辨識當前開啟視圖、一鍵/批次匯出 Revit ViewSchedule 外部檔案、UTF-8 BOM 編碼自動補全機制。"
metadata:
  version: "1.0"
  updated: "2026-08-01"
  created: "2026-08-01"
  references:
    - "Revit API ViewSchedule.Export Method"
    - "pyRevit WPFWindow Form Guide"
  related:
    - frontmatter-standard.md
  referenced_by:
    - QuickExportSchedule
  tags: [schedule, export, pyrevit, excel, utf8-bom, view-schedule]
---

# 快速明細表匯出器 (QuickScheduleExporter)

## Purpose & Overview

在 Revit 專案管理與 BIM 資料核對中，將明細表 (ViewSchedule) 匯出至外部 Excel 或 CSV 是最頻繁發生的操作之一。原生 Revit 操作需要點擊：`檔案` > `匯出` > `報告` > `明細表` > 選擇檔案格式與儲存路徑 > 選項對話框，步驟極為繁瑣。

本工具提供「一鍵/批次明細表匯出器 (QuickScheduleExporter)」，具備以下核心能力：
1. **自動辨識啟動頁面**：若當前開啟的視圖為明細表 (`ViewSchedule`)，啟動 UI 時會自動定位並高亮預選。
2. **批次/快速匯出**：提供「一鍵匯出當前明細表」與「勾選批次匯出」雙模式。
3. **分類預選與搜尋**：提供門窗表、房間表、設備表、管路表、結構表等快速篩選標籤。
4. **Excel 無亂碼 UTF-8 BOM 補全**：Revit 原生導出 CSV 檔容易導致 Excel 直接開啟時出現中文亂碼。本工具自動為導出之 CSV 補全 UTF-8 BOM Header (`\xef\xbb\xbf`)。
5. **偏好設定與預設路徑**：預設匯出目錄改為使用者「下載 (Downloads)」資料夾，並記憶上次匯出路徑與選項，可設定匯出後自動開啟檔案或資料夾。

---

## UI Interface & Layout

![快速明細表匯出器介面](../docs/assets/quick_schedule_exporter_ui.png)

### 介面區域說明：
1. **頂部狀態橫幅 (Status Banner)**：動態顯示當前開啟視圖。若當前頁面為明細表，顯示藍色底亮白字「`⚡ 當前開啟頁面：[明細表名稱] (已自動高亮標定與預勾選)`」。
2. **常用明細表快速選取 (Preset Filters)**：
   - `📍 僅當前頁面` / `🚪 門窗明細表` / `🏢 房間明細表` / `⚙️ 設備/配件表` / `🔧 管線明細表` 快捷按鈕。
   - `☑️ 全選` / `🔲 清除` 控制按鈕。
3. **搜尋與選取列表 (Search & List View)**：
   - 即時關鍵字搜尋過濾列與選取計數器（如 `已選擇 1 / 共 36 份明細表`）。
   - 當前開啟頁面置頂並標註 `★ [當前頁面]`。
4. **匯出設定與路徑 (Export Path & Settings)**：
   - 指定資料夾路徑輸入框與「瀏覽...」按鈕。
   - 格式選項：● CSV (.csv, Excel相容) / ○ TXT (.txt, Tab分隔)。
   - 「☑ 匯出後開啟資料夾」自動定位選項。
5. **底部操作按鈕 (Action Buttons)**：
   - 綠色 `⚡ 一鍵匯出當前頁面` 按鈕：瞬時匯出當前頁面。
   - 藍色 `📦 批次匯出選取項目` 按鈕：執行多個勾選明細表批次匯出。
   - 灰色 `關閉` 按鈕：取消並關閉視窗。

---

## Technical Workflow

### 1. ViewSchedule 收集與當前頁面比對
- 使用 `FilteredElementCollector(doc).OfClass(ViewSchedule)` 檢索模型中所有明細表。
- 排除 `IsTemplate == True` 的視圖樣板（**原因說明**：在 Revit API 中，明細表視圖樣板在資料庫中同樣繼承自 `ViewSchedule` 類別，但樣板僅屬於視圖設定檔，並不包含實際專案構件的數據列；若嘗試導出樣板或列於匯出清單中會引發 API 異常或導出空檔，故必須予以排除）。
- 檢查 `doc.ActiveView` 的類型與 ID：
  - 若 `doc.ActiveView` 為 `ViewSchedule`，將其設定為 `ActiveSchedule`，並在列表與 UI 頂部高亮標示。

### 2. Revit API 導出邏輯
- 調用 `ViewSchedule.Export(folderPath, fileName, exportOptions)`。
- 配置 `ViewScheduleExportOptions`：
  - `FieldDelimiter`: `,` (Comma) 或 `\t` (Tab)。
  - `TextQualifier`: `ExportTextQualifier.DoubleQuote`。
  - `Title`: `True` / `False`。
  - `ColumnHeaders`: `ExportColumnHeaders.OneRow`。

### 3. UTF-8 BOM 修正處理
- 由於 Revit API 匯出檔案可能缺乏 Byte Order Mark (BOM)，以 UTF-8 格式讀取並加上 BOM 寫回：
  ```python
  with io.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
      content = f.read()
  with io.open(file_path, 'w', encoding='utf-8-sig') as f:
      f.write(content)
  ```

---

## File Structure

- `domain/quick-schedule-exporter.md`: 本業務規範說明檔。
- `MCP_Tools.extension/MCP_Schedules.tab/Standard.panel/QuickExportSchedule.pushbutton/`:
  - `bundle.yaml`: pyRevit 按鈕元資料。
  - `ui.xaml`: WPF 介面。
  - `script.py`: 核心執行邏輯。
