# pyRevit MCP Tools 開發環境配置與 Agent 指引手冊

> **適用對象**：未來要參與此 pyRevit 擴充套件開發的開發者與 AI 代理（Agents）  
> **專案倉庫**：`pyRevit-MCP-Tools`  
> **最後更新**：2026-05-22  
> **相容性**：Revit 2022–2026 / pyRevit v4.8.12+ / IronPython 3 (342)

---

## 📋 目錄

1. [快速索引](#快速索引)
2. [Part 1: 核心開發環境配置](#part-1-核心開發環境配置)
3. [Part 2: pyRevit 核心目錄命名與載入機制](#part-2-pyrevit-核心目錄命名與載入機制)
4. [Part 3: 專案 Git 防護與沙盒規範](#part-3-專案-git-防護與沙盒規範)
5. [Part 4: pyRevit 核心程式碼開發範本](#part-4-pyrevit-核心程式碼開發範本)
6. [除錯與常見問題](#除錯與常見問題)

---

## 快速索引

| 開發者/Agent 需求 | 跳轉章節 | 關鍵指令 / 注意事項 |
|:---|:---|:---|
| **我要將此套件掛載到 Revit 中** | [Part 1.1](#11-套件掛載連結-ui-extension) | `pyrevit extend ui MCP_Tools ...` |
| **我的修改 Reload 後沒有生效** | [Part 1.2](#12-pyrevit-開發推薦設定-重要) | **必須關閉「火箭模式 (Rocket Mode)」** |
| **我的按鈕在功能區上沒有跑出來** | [Part 2.2](#22-命名雷區特別提醒-agent-必讀) | 資料夾名稱必須以 `.panel` 結尾 |
| **我要新增暫存或測試用的工具** | [Part 3](#part-3-專案-git-防護與沙盒規範) | 於 `.gitignore` 排除，避免污染 main 分支 |
| **我需要 CPython 來載入第三方庫** | [Part 1.2](#12-pyrevit-開發推薦設定-重要) | CPython 第一行加 `#! python3` 註記 |

---

# Part 1: 核心開發環境配置

## 1.1 套件掛載連結 (UI Extension)

為了讓 Revit 能夠自動探索並載入此專案中的工具按鈕，必須透過 `pyrevit` 命令列工具，將本機的 `MCP_Tools.extension` 目錄以軟連結（Symlink）方式註冊到 pyRevit 的 UI 搜尋路徑中。

請在終端機（PowerShell / CMD）中執行以下指令：

```powershell
# 語法：pyrevit extend ui [套件名稱] [擴充套件資料夾之絕對路徑]
pyrevit extend ui MCP_Tools "H:\0_REVIT MCP\pyRevit-MCP-Tools\MCP_Tools.extension"
```

> 💡 **驗證掛載**：
> 執行 `pyrevit extensions`，確認 `MCP_Tools` 出現在已載入的 UI 擴充套件清單中。

---

## 1.2 pyRevit 開發推薦設定 (重要！)

為了確保 AI 代理與開發者在修改 `.py` 檔案後，在 Revit 中點選 **「Reload (重載)」** 能立即且 100% 更新，**請務必進入 Revit 的 「pyRevit」頁籤 →「Settings (設定)」**，並依下表進行配置：

### 🛠️ pyRevit 開發設定對照表

| 設定項目 | 推薦配置 | 邏輯與原因說明 (Why?) |
|:---|:---:|:---|
| **火箭模式<br>(Rocket Mode)** | 🔴 **關閉 (OFF)** | **開發期最關鍵設定！** 啟用火箭模式會使 pyRevit 使用共用 Python 引擎快取模組級變數（如 `doc`, `uidoc`）。這會導致您修改 `.py` 後，Reload 無法徹底清空舊狀態，造成代碼不更新或變數污染。 |
| **活動引擎<br>(Active Engine)** | **IronPython 3 (342)** | 支援現代 Python 3 語法特徵（如 `f-string` 等），相較於舊版 IronPython 2.7 具備更好的 API 相容性與代碼可讀性。 |
| **活動 CPython 引擎** | CPython (3123) | 若您的腳本需要引用科學計算庫（如 `numpy`、`scipy`）或執行進階的機器學習推論，此引擎可透過本機 CPython 3.12 執行環境支援。 |
| **最小化打開控制台** | 🟢 **開啟 (ON)** | 執行新腳本時，會自動關閉/重置先前的輸出控制台（Consoles），避免大量偵錯視窗堆疊在 Revit 畫面上。 |
| **啟動時檢查更新** | 🔴 **關閉 (OFF)** | 避免每次開啟 Revit 時連網檢查 pyRevit 本身更新，以極大化縮短 Revit 啟動載入時間。 |

---

# Part 2: pyRevit 核心目錄命名與載入機制

## 2.1 pyRevit 功能區目錄地圖

pyRevit 採用**嚴格的目錄命名規範**來決定 Revit Ribbon（功能區）上的標籤、面板與按鈕排列。AI 代理在建立新工具時，必須嚴格遵守以下層級：

```
pyRevit-MCP-Tools\MCP_Tools.extension\
├── MCP_Schedules.tab\               ← 功能區標籤 (Tab Folder，必須以 .tab 結尾)
│   ├── QuickAccess.panel\           ← 面板區塊 (Panel Folder，必須以 .panel 結尾)
│   │   ├── Pipes_A.stack\           ← 堆疊按鈕組 (Stack Folder，以 .stack 結尾)
│   │   │   ├── Pipe1.pushbutton\    ← 單一按鈕 (Pushbutton Folder，以 .pushbutton 結尾)
│   │   │   │   ├── script.py        ← 按鈕主程式 (不可改名)
│   │   │   │   └── bundle.yaml      ← 按鈕語系與圖示設定 (選用)
│   │   ├── DuplicatePipeTypes.pushbutton\  ← 獨立大型按鈕 (不堆疊)
│   │   │   ├── script.py
│   │   │   └── bundle.yaml
│   └── Views.panel\
│       └── DependentSplit.pushbutton\
│           └── script.py
└── extension.yaml                   ← 擴充套件描述檔 (定義套件名稱、作者、相容版本)
```

---

## 2.2 命名雷區特別提醒 (Agent 必讀)

> [!IMPORTANT]
> **「非 `.panel` 結尾的資料夾將會被 pyRevit 完全無視！」**
> 
> 在開發過程中，如果您隨意建立了一個名為 `TEST` 或 `Sandbox` 的資料夾來存放按鈕，**pyRevit 在載入與 Reload 時會完全忽略此資料夾內的所有內容**。
> 所有按鈕必須直接放置於以 **`.panel`** 結尾的資料夾中（例如 `Development.panel\` 或 `QuickAccess.panel\`），Revit 的 Ribbon 才能正確將其顯示出來。

---

# Part 3: 專案 Git 防護與沙盒規範

為了防止開發時建立的「臨時性測試工具」或「Sandbox 沙盒按鈕」被意外提交並推送至 GitHub 遠端倉庫，我們在專案中實施了嚴格的 **Git 忽略防護策略**：

## 3.1 沙盒按鈕防護配置
在專案根目錄的 [`.gitignore`](file:///h:/0_REVIT%20MCP/pyRevit-MCP-Tools/.gitignore) 中，已寫入通配符排除規則：

```
# 排除所有 DuplicatePipeTypes pushbutton (包含在 TEST 或 panel 下的臨時實體)
*DuplicatePipeTypes.pushbutton/
```

## 3.2 開發新測試按鈕的 SOP
1.  **建立與命名**：在對應的 `.panel` 資料夾下建立測試按鈕，如 `MyTestTool.pushbutton`。
2.  **加入 `.gitignore`**：立即將 `*MyTestTool.pushbutton/` 加入 `.gitignore`。
3.  **驗證狀態**：在終端機中執行 `git status`，確保該測試資料夾為 **Untracked / Ignored** 狀態，方可開始編寫測試代碼。

---

# Part 4: pyRevit 核心程式碼開發範本

AI 代理在為此套件編寫新按鈕的 `script.py` 時，應遵循以下標準結構，以確保相容性與使用者體驗：

## 4.1 script.py 標準 Boilerplate (樣板)

```python
# -*- coding: utf-8 -*-
__title__ = "工具顯示名稱"
__author__ = "Jerry / AI Agent"
__doc__ = """這裡寫工具的詳細描述與操作說明，使用者在 Revit 中將滑鼠懸停於按鈕上時會顯示此段內容。

業務場景：
1. 步驟一描述...
2. 步驟二描述...
"""

# 1. 載入 Revit API 與 pyRevit 輔助庫
from pyrevit import revit, DB, forms, script

# 2. 取得當前活動文件 (Active Document) 與介面對象
doc = revit.doc
uidoc = revit.uidoc

# 3. 定義主程式邏輯
def main():
    # 範例：收集專案中的管材類型
    collector = DB.FilteredElementCollector(doc)\
                  .OfClass(DB.Plumbing.PipeType)\
                  .WhereElementIsElementType()
    
    pipe_types = list(collector)
    
    if not pipe_types:
        forms.alert("❌ 專案中找不到任何管類型！", title="錯誤", exitscript=True)
        
    # 4. 使用 pyRevit 內建的 UI 選擇器 (降低使用者認知負擔)
    type_dict = {pt.Name: pt for pt in pipe_types if pt.Name}
    selected_name = forms.SelectFromList.show(
        sorted(type_dict.keys()),
        title="請選擇管類型",
        button_name="確認選擇",
        width=400,
        height=300
    )
    
    if not selected_name:
        script.exit() # 安全結束腳本
        
    selected_type = type_dict[selected_name]
    
    # 5. 使用 Transaction 封裝寫入操作 (pyRevit 語法糖)
    with revit.Transaction("修改預設管類型"):
        # 您的修改邏輯寫在這裡...
        # doc.SetDefaultElementTypeId(...)
        pass
        
    # 6. 成功反饋
    forms.alert("🎉 執行成功！", title="完成")

if __name__ == "__main__":
    main()
```

---

# 除錯與常見問題

### Q1: 修改了 `script.py`，但在 Revit 中點擊按鈕仍然執行舊程式碼？
*   **A**：請確認您是否不小心開啟了 **「火箭模式 (Rocket Mode)」**。如果開啟了，請將其**關閉**，然後在功能區點擊 **Reload** 即可解決。

### Q2: 建立的新資料夾在功能區（Ribbon）上完全沒有跑出來？
*   **A**：請檢查您的資料夾層級命名。最常見的錯誤是**漏掉了 `.panel`**（例如建立了一個名為 `TEST` 的資料夾，應修改為 `TEST.panel`）。

### Q3: 點擊按鈕時出現 `CPython Engine` 或 `IronPython Engine` 引擎缺失錯誤？
*   **A**：請在 [Settings] 中檢查您的「活動引擎」設定。通常建議開發期均統一使用 **`IronPython 3`**。若程式碼第一行聲明了 `#! python3`，pyRevit 會強制尋找 CPython 引擎，如果本機未配置 CPython，請移除此聲明以回歸 IronPython 執行。
