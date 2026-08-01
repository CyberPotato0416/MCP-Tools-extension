# ⚡ 快速明細表匯出器 (QuickScheduleExporter)

`QuickScheduleExporter` 是一款專為 Autodesk Revit pyRevit 打造的明細表匯出工具。能夠自動辨識當前開啟的明細表視圖、提供常用類別一鍵快速選取、支援 CSV/TXT 雙格式批次導出，並內建 **UTF-8 BOM 自動補全機制**，徹底解決 Excel 直接雙擊開啟明細表時中文亂碼的問題。

---

## 🖼️ 介面預覽 (UI Preview)

![快速明細表匯出器介面](../../../../../docs/assets/quick_schedule_exporter_ui.png)

---

## ✨ 核心功能與特色

### 1. ⚡ 自動辨識並高亮當前視圖 (Active View Auto-Detection)
- 啟動工具時，系統自動檢測當前工作區開啟的頁面是否為明細表 (`ViewSchedule`)。
- 若為明細表，頂部藍色狀態欄會顯示：`⚡ 當前開啟頁面：[明細表名稱] (已自動高亮標定與預勾選)`，並將該項目**置頂顯示、加上 `★ [當前頁面]` 標籤與自動預先勾選**。
- 一鍵點擊綠色 `⚡ 一鍵匯出當前頁面` 按鈕即可瞬時完成匯出，無需手動尋找視圖。

### 2. 📍 常用明細表快速選取標籤 (Preset Selection Filters)
介面提供常用類別的快捷選取按鈕，點擊即可依關鍵字自動勾選對應明細表：
- **`📍 僅當前頁面`**：僅勾選當前開啟的明細表視圖。
- **`🚪 門窗明細表`**：快速勾選名稱包含「門」、「窗」、「Door」、「Window」之明細表。
- **`🏢 房間明細表`**：快速勾選名稱包含「房間」、「空間」、「Room」、「Space」之明細表。
- **`⚙️ 設備/配件表`**：快速勾選名稱包含「設備」、「配件」、「附件」、「Equipment」等之明細表。
- **`🔧 管線明細表`**：快速勾選名稱包含「管」、「Pipe」、「Duct」、「Conduit」等 MEPF 明細表。
- **`☑️ 全選` / `🔲 清除`**：支援對目前清單進行一鍵全選或全清。

### 3. 🔍 即時關鍵字搜尋與計數 (Real-time Search & Filter)
- 提供關鍵字搜尋框，可輸入任意關鍵字即時篩選明細表名稱。
- 顯示即時計數器（例如：`已選擇 1 / 共 36 份明細表`），隨時掌控選取數量。

### 4. 🛡️ UTF-8 BOM 修正 (Excel 中文無亂碼)
- Revit 原生導出的 CSV 檔案預設不帶 BOM (Byte Order Mark)，直接雙擊用繁體中文 Excel 開啟時常出現中文亂碼。
- 本工具在導出後會自動進行後處理補全 **UTF-8 BOM Header (`\xef\xbb\xbf`)**，確保 Excel 開啟時能正確呈現中文內容。

### 5. 📂 偏好設定與自動開啟 (Persistence & Workflow)
- **預設路徑**：預設指向使用者的「下載 (`Downloads`)」資料夾。
- **設定記憶**：會自動儲存上次使用的「匯出資料夾路徑」、「格式偏好 (CSV/TXT)」與「匯出後是否開啟資料夾」。
- **一鍵完成開啟**：勾選 `☑ 匯出後開啟資料夾`，匯出完畢後自動彈出檔案總管並定位至匯出的明細表。

---

## 📖 操作步驟說明 (Usage Guide)

1. 在 Revit 中點擊 **`MCP_Schedules` 頁籤 > `Standard` 面板 > `QuickExportSchedule` 按鈕**。
2. **單張明細表快速匯出**：
   - 在 Revit 中直接開啟目標明細表視圖。
   - 點擊按鈕開啟工具，直接點選下方綠色的 **`⚡ 一鍵匯出當前頁面`**。
3. **多張明細表批次匯出**：
   - 利用頂部的「常用明細表快速選取」按鈕或關鍵字搜尋列勾選多份明細表。
   - 確認「匯出設定與路徑」及「格式 (CSV/TXT)」。
   - 點選右下角藍色的 **`📦 批次匯出選取項目`**。
4. 匯出完成後，系統會跳出通知視窗並摘要列出成功的檔案清單，自動開啟目標資料夾。

---

## 🛠️ 技術規格 (Technical Overview)

- **檔案類型處理**：自動過濾視圖樣板 (`IsTemplate == True`) 與標籤修訂表 (`IsTitleblockRevisionSchedule`)。
- **Revit API 方法**：`ViewSchedule.Export(folderPath, fileName, exportOptions)`
- **主要檔案結構**：
  - [script.py](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/MCP_Tools.extension/MCP_Schedules.tab/Standard.panel/QuickExportSchedule.pushbutton/script.py)
  - [ui.xaml](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/MCP_Tools.extension/MCP_Schedules.tab/Standard.panel/QuickExportSchedule.pushbutton/ui.xaml)
  - [bundle.yaml](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/MCP_Tools.extension/MCP_Schedules.tab/Standard.panel/QuickExportSchedule.pushbutton/bundle.yaml)
  - [schedule_export_config.json](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/MCP_Tools.extension/MCP_Schedules.tab/Standard.panel/QuickExportSchedule.pushbutton/schedule_export_config.json)
