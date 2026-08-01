# MCP-Tools-extension
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

MCP 研究專案開發，封裝部分功能給無 AGENT-MCP 環境使用者的 pyRevit 自動化工具集。

## ⚙️ 測試與運行環境設定 (pyRevit Environment Status)

本專案工具集已針對下列 pyRevit 實體運行環境完成整合與測試：

| 設定項目 (Setting) | 狀態 / 設定值 (Status) | 開發與運作注意事項 |
| :--- | :--- | :--- |
| **活動引擎 (Active Engine)** | **IronPython 3 (342 Engine)** | 採用 Python 3 語法規範。Revit API 中以數字開頭的 Enum 需加底線（如 `DatumExtentType._2D`） |
| **CPython 引擎** | **CPython (3123 Engine)** | 支援使用 Python 3 原生與第三方數據庫 |
| **火箭模式 (Rocket Mode)** | 關閉 (Disabled) | 每次點擊按鈕均會重新讀取並執行最新腳本 |
| **自動檢查更新** | 關閉 (Disabled) | 適合客製化擴展包開發 |
| **控制台視窗** | 最小化當前命令控制台 | 減少腳本執行時彈出的視窗數量 |
| **緩存機制 (Cache)** | 二進制緩存 (Binary Cache) | 提供預設最佳化執行速度 |

> [!IMPORTANT]
> **IronPython 3 開發規範說明**：
> 本專案環境使用 **IronPython 3** 引擎，語法嚴格遵循 Python 3。呼叫 Revit API 列舉 (Enum) 時，若成員名稱以數字開頭（如 `2D`、`3D`），必須加底線寫為 `._2D`、`._3D`，否則會產生 `SyntaxError: invalid decimal literal`。

## 📺 功能展示
- **樣板樓層線管理工具**：[觀看操作影片](docs/assets/REVIT-視圖配置擴充功能_樓層線管理.mp4)
- **多視圖樣板比較器 (ViewTemplateComparator)**：支援多樣板矩陣比對、彩色列印級 Excel 報告 (.xls/.csv) 導出與 Revit Drafting View 圖面說明（[參閱詳細說明文件](MCP_Tools.extension/MCP_Schedules.tab/Views.panel/Views.stack/ViewTemplateComparator.pushbutton/README.md)）
- **快速明細表匯出器 (QuickScheduleExporter)**：支援當前視圖自動辨識高亮、常用類別一鍵快速選擇與 UTF-8 BOM 修正（[參閱詳細說明文件](MCP_Tools.extension/MCP_Schedules.tab/Standard.panel/QuickExportSchedule.pushbutton/README.md) 或 [Domain 業務規範](domain/quick-schedule-exporter.md)）

## 📜 授權協議 (License)
本專案採用 **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)** 授權釋出。
- **傳承授權 (Copyleft)**：任何對本工具集進行修改、衍生並發布（散佈）的作品，也必須以相同條款（GPL-3.0）開源釋出。
- **自由分享與修改**：你可以自由使用、修改及散佈此專案。
