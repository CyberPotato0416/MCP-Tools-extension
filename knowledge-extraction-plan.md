# 🚀 pyRevit-MCP-Tools 知識萃取與回送計畫 (Review & Plan)

## 🔍 1. 現狀落差分析 (Gap Analysis)

本計畫基於對代碼實作庫 (`H:\0_REVIT MCP\pyRevit-MCP-Tools`) 與知識庫 (`H:\0_REVIT MCP\REVIT_MCP_study-main`) 的雙向 Review。

| 功能模組 (來自 pyRevit 工具) | 代碼狀態 | 知識庫對應狀態 (`domain/` 或 `skills/`) | 評估建議 |
| :--- | :--- | :--- | :--- |
| **DependentSplit** (矩陣分割) | ✅ 已實作 | ✅ 已有 `dependent-view-crop-workflow.md` | 良好，持續維護。 |
| **Potato Print** (PDF 導出) | ✅ 已實作 | ✅ 已有 `pdf-export-comparison.md` | 良好，持續維護。 |
| **TemplateLevelManager** | ✅ 已實作 | ❌ **空白** | **具高價值**。涉及「視圖樣板」批次控制與「JSON 狀態記憶」。 |
| **Marking System** (Pick / Wizard) | ✅ 已實作 | ❌ **空白** | **極高價值**。涉及 ISelectionFilter 互動與複雜編碼規則寫入。 |
| **SplitPipe / Flange Diagnosis** | 🚧 WIP | ❌ **空白** | **極高價值**。涉及高階 MEP 幾何運算（切管、向量、拓樸法蘭）。 |
| **Create Schedules** | ✅ 已實作 | ❌ **空白** | 中等價值。快速產生符合 MCP 規範的表單邏輯。 |

---

## 🛠️ 2. 搬運與升級計畫 (Action Plan)

將上述「空白」的模組，依據其特性轉換為 `REVIT_MCP_study` 內的 **Domain 文獻** 或是 **Agent Skill**。

### 📌 階段一：提煉高階 AI 技能 (建立 `.agent/skills/`)

這些工具具有極強的實作邏輯，非常適合寫成 SKILL 讓未來的 Agent 學習：

1.  **SKILL: `mep-auto-tagging` (機電自動化標記與精靈編碼)**
    *   **對應代碼**：`Marking.panel` (`Pick Mark`, `Wizard Pick`)
    *   **萃取重點**：教導 Agent 如何在 Revit 呼叫連續點選 API (`ISelectionFilter`)；如何解析「精靈編碼協議 (Wizard Protocol)」，並將結構化流水號準確寫入 Shared Parameters。
    *   **應用場景**：未來如果使用者說「幫我依照這個規則，自動標註圖面上所有的閥門」，Agent 就能調用此技能的代碼邏輯。

2.  **SKILL: `mep-pipe-splitting` (管路模組化切割與法蘭接合)**
    *   **對應代碼**：`TEST` 區的 `SplitPipe`, `Flange Diagnosis`
    *   **萃取重點**：教導 Agent 最難的空間向量運算。如何切斷 5m 管段？如何取得斷點座標？如何在極小間隙中「背對背」放置並對齊法蘭實體？
    *   **應用場景**：這是邁向完全「BIM 加工自動化 (CAM)」的殺手級技能。

### 📌 階段二：沉澱領域知識 (補充 `domain/` 文件)

這些工具偏向架構管理與狀態控制，適合寫成架構說明檔供人類與 Agent 查閱：

1.  **DOC: `template-state-persistence.md` (樣板視圖與狀態持久化研究)**
    *   **對應代碼**：`Views.panel` (`TemplateLevelManager`)
    *   **撰寫方向**：探討如何在 pyRevit 腳本中實作狀態記憶（例如寫入 `appdata` 下的 JSON）。並記錄如何透過 API 遍歷專案內所有 ViewTemplates，強制覆蓋樓層線的顯示狀態。

2.  **DOC: `mep-schedule-automation.md` (機電採購明細表自動化生成)**
    *   **對應代碼**：`Standard.panel` (`Create Schedules`)
    *   **撰寫方向**：記錄 MCP V1.1 標準明細表所需的欄位 (Fields) 與排序規則 (Sort/Filter)，為未來一鍵出包表單鋪路。

---

## 🎯 3. 下一步行動方針
1. 確認優先順序（建議優先處理 `mep-auto-tagging`）。
2. 解析實體代碼，提煉邏輯寫入 `.agent/skills`。
3. 補齊 `domain/` 文檔。
4. 最終進行 Commit 與 PR 操作。
