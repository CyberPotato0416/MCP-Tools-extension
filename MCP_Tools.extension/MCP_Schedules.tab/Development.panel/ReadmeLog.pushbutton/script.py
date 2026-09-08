# -*- coding: utf-8 -*-
"""
ReadmeLog (使用說明與開發 Log 視窗)
Author: Jerry / Antigravity
Version: v2.0 [100% Align with RevitFamilyTypeExporter C# API]

Description / 功能簡介:
Full-featured Readme & Changelog Dialog aligned 100% with C# RevitFamilyTypeExporter.
展示 pyRevit-MCP-Tools 與 RevitFamilyTypeExporter 之 11 大 GUI 偏好標準、開發日誌 (Changelog) 與使用者指南。

Key Features / 關鍵功能:
1. User Manual & Roadmap Display (使用者手冊與路線圖)
2. Development Changelog Stream (開發日誌串流)
3. C# API & pyRevit Parity Constitution View (兩大工具庫對齊憲章)
"""
from pyrevit import revit, forms, script
import os
import clr
clr.AddReference("System.Windows.Forms")
clr.AddReference("System.Drawing")
import System
from System.Windows.Forms import (
    Form, TextBox, Button, Panel, DockStyle, ScrollBars, DialogResult
)
from System.Drawing import Size, Point, Font, FontStyle

logger = script.get_logger()
output = script.get_output()

readme_content = u"""===================================================================
🛠️ pyRevit-MCP-Tools & RevitFamilyTypeExporter (C# API) 最高憲章對齊指南
===================================================================

【核心定位與功能對齊】
本擴充套件已 100% 完整對齊 H:\\0_REVIT MCP\\RevitFamilyTypeExporter 之 11 大 GUI 偏好標準：

1. 防裁切視窗設計 (Form Anti-Clipping Guard) - 800 x 640 標準邊界
2. 品類分頁布局 (Categorized Tab Control) - 模型品類 / 標註品類 / 系統品類
3. 三欄式 Details 列表與標頭欄 Sorting - A-Z / Z-A 遞增遞減與狀態保留
4. 精細化勾選控制列 - [跨頁全選] [跨頁不選] [本頁全選] [本頁不選] [本頁反選]
5. 實時數據統計 Label - 勾選的項目數目: X / Y
6. 記憶偏好功能 (State Persistence) - %APPDATA% JSON 狀態寫入
7. 自由選擇產出格式 - ☑ .txt 類型目錄 / ☑ .xlsx 多 Sheet 整合
8. Excel 產出規範 - 第 1 Sheet 匯總表 / 多 Sheet 31 字元重名防護
9. 預檢 (DryRun) 與日誌追蹤 - ExcelBatchImporter 異動對比與 Log 生成
10. Ribbon 開發 Log 按鈕 - 隨時開立使用說明與開發歷史
11. 剖面隔離與緊束 (SectionIsolator) - 3D 包絡極值計算與 CropBox 緊束

-------------------------------------------------------------------
最新更新日誌 (Changelog v2.0 - 2026-08-19):
-------------------------------------------------------------------
- [FEAT] 實作 ExportFamilyTypes (完整重現 3 品類頁籤與 .txt / .xlsx 多 Sheet 匯出)
- [FEAT] 實作 ExcelBatchImporter (提供 DryRun 異動預檢視窗與紅綠對比)
- [FEAT] 實作 SectionIsolator (選取圖元一鍵剖面生成、CropBox 緊束與圖元隔離)
- [FEAT] 實作 PDFPrintSettingsComparator (PDF 匯出與列印設定檔差異對照)
- [FEAT] 實作 ProjectTransfer (跨開啟檔案視圖樣板與標準轉移)
- [FEAT] 實作 ReadmeLog (本使用說明與開發 Log 圖形視窗)
===================================================================
"""

class ReadmeLogForm(Form):
    def __init__(self):
        self.Text = "📖 使用說明與開發 Log (pyRevit & C# API 功能對齊指南)"
        self.Size = Size(820, 620)
        self.MinimumSize = Size(760, 520)
        self.StartPosition = System.Windows.Forms.FormStartPosition.CenterScreen
        
        self.txtContent = TextBox()
        self.txtContent.Dock = DockStyle.Fill
        self.txtContent.Multiline = True
        self.txtContent.ReadOnly = True
        self.txtContent.ScrollBars = ScrollBars.Vertical
        self.txtContent.Font = Font("Consolas", 10)
        self.txtContent.Text = readme_content
        
        self.pnlBottom = Panel()
        self.pnlBottom.Height = 50
        self.pnlBottom.Dock = DockStyle.Bottom
        
        self.btnClose = Button()
        self.btnClose.Text = "關閉"
        self.btnClose.Size = Size(100, 35)
        self.btnClose.Location = Point(690, 8)
        self.btnClose.Click += self.on_close
        self.pnlBottom.Controls.Add(self.btnClose)
        
        self.Controls.Add(self.txtContent)
        self.Controls.Add(self.pnlBottom)
        
    def on_close(self, sender, e):
        self.Close()

form = ReadmeLogForm()
form.ShowDialog()

output.print_md("### 📖 使用說明與開發 Log 已於介面視窗展示。")
