---
name: scope-box-level-bubble-lock
description: "Revit 樓層/網格標頭氣泡被範圍框 (Scope Box) 強制保護鎖定之領域知識與 API 行為剖析。"
metadata:
  version: "1.0"
  updated: "2026-07-31"
  created: "2026-07-31"
  references:
    - "Autodesk.Revit.DB.Level.HideBubbleInView API Documentation"
    - "Autodesk.Revit.DB.BuiltInParameter.DATUM_VOLUME_OF_INTEREST"
  related:
    - detect-range-box.md
  referenced_by:
    - level-bubble-toggle
  tags: [revit, level, scope-box, bubble, api, pyrevit, datum]
---

# Revit 樓層標頭受範圍框 (Scope Box) 強制保護之運作機制

## 1. 案例背景 (Context)
在 pyRevit 視圖自動化工具（如 `LevelBubbleToggle` 三切標頭工具）執行時，發現部分樓層線（如 `L1 - Block 43`、`L2`、`L3` 等）無視 `HideBubbleInView` 指令，標頭氣泡始終殘留無法關閉。

經 MCP (Model Context Protocol) 調閱圖元實體資料後確認：
* 凡是 **`範圍框 (Scope Box)`** 屬性設定為 **`"無" (None)`** 的樓層，皆能 100% 順利切換氣泡。
* 凡是 **`範圍框 (Scope Box)`** 屬性設定為具體範圍框名稱（如 **`"Levels"`**）的樓層，呼叫 `HideBubbleInView` 會引發：
  `Autodesk.Revit.Exceptions.InvalidOperationException: The level extent is controlled by scope box`

---

## 2. 核心機制剖析 (Technical Mechanics)

### (A) 為什麼受 Scope Box 控制的樓層無法獨立關閉標頭？
1. **Revit 的專案一致性保護 (Project Consistency)**：
   範圍框 (Scope Box) 的設計目的是為了在大型 BIM 專案中，統一管理多張圖紙/剖面圖的基準邊界與樓層線範圍。
2. **全權託管原則 (Total Delegation)**：
   當一個 `Level` 的 `BuiltInParameter.DATUM_VOLUME_OF_INTEREST` (範圍框) 指派了實體 Scope Box 時，該樓層的 2D/3D 延伸範圍與氣泡可見性將**完全交由 Scope Box 統一託管**。
3. **API 強制防禦**：
   Revit API 為防止手動或自動化腳本破壞團隊統一建立的 Scope Box 邊界規範，會在 API 層級直接封鎖 `HideBubbleInView` 與 `ShowBubbleInView` 的個別視圖覆寫操作。

---

## 3. 開發者與 Agent 自動化開發規範 (Guidelines for Developers & Agents)

1. **嚴禁破壞性修改模型參數 (Non-Destructive Rule)**：
   * **禁止手段**：切勿為了讓 API 順利執行，強行將 `lvl.get_Parameter(BuiltInParameter.DATUM_VOLUME_OF_INTEREST)` 設為 `InvalidElementId`（即清空 Scope Box）。
   * **風險**：清空 Scope Box 會破壞專案模型架構，可能導致樓層在其他視圖中出界、跑位或消失。

2. **智慧分辨與優雅降級 (Graceful Degradation)**：
   * 在編寫樓層/網格開關工具時，應先檢查 `DATUM_VOLUME_OF_INTEREST` 是否綁定 Scope Box。
   * **未綁定** ➔ 正常轉 2D Extent 並開關氣泡。
   * **已綁定** ➔ 安全跳過該圖元，並在控制台提醒使用者：「*該樓層受範圍框 XX 統一管控，建議直接由該範圍框或屬性進行控制*」。

---

## 4. 實務操作解決路徑 (User Workaround)

若使用者極度需要關閉該樓層在特定視圖中的標頭，合格的工作流為：
1. **手動解除**：在 Revit 屬性面板中，將該特定樓層的 `範圍框 (Scope Box)` 從 `Levels` 暫時切換為 `無`。
2. **再次執行工具**：此時腳本即可成功開啟/關閉標頭。
3. **視圖範圍框統一管理**：或者不修改樓層屬性，改為直接調整視圖本身的 Scope Box 可見性控制。
