# 🧠 MCP-Tools Release Knowledge Ledger (R2K)

本文件紀錄 `MCP_Tools` 每次發布背後的「知識脈絡」。不同於傳統的 CHANGELOG，這裡更專注於：
1. **Why**: 解決了什麼具體的 BIM/MEP 建模困境？
2. **Context**: 當時的工程背景與法規考量。
3. **Implicit Knowledge**: 開發者在實作時的關鍵假設與限制。

## [v1.2] - 2026-07-31
### 樓層標頭幾何判定與 Scope Box 保護機制 (LevelBubbleToggle & Scope Box Lock)

#### 📝 工程痛點 (Pain Points)
在剖面/立面視圖中使用三切標頭工具時，部分樓層線因反向繪製（起點在右、終點在左）導致隱藏錯邊；同時，部分樓層因套用範圍框 (Scope Box) 導致標頭氣泡關閉失敗。

#### 💡 知識擷取 (Knowledge Captured)
- **畫面右向幾何投影 (`RightDirection`)**: 不再使用預設 `End0/End1`，而是將樓層線端點投影至視圖 `RightDirection` 單位向量，確保 100% 依據螢幕實質左右位置切換。
- **Scope Box 權限防禦**: 受 `Scope Box` (如 `Levels`) 綁定的樓層，Revit API 嚴格禁止個別視圖隱藏氣泡。工具秉持非破壞原則，不抹除模型的 Scope Box 屬性，改為優雅跳過並向使用者進行知識提示。
- **領域文件**: 詳見 [domain/scope-box-level-bubble-lock.md](domain/scope-box-level-bubble-lock.md)。

---

## [v1.1] - 2026-04-24
### 視圖矩陣裁切與自動放圖 (DependentSplit & TemplateLevelManager)

#### 📝 工程痛點 (Pain Points)
在大型廠房專案中，平面圖往往需要裁切成數十張從屬視圖 (Dependent Views)。手動裁切邊界框 (Crop Box) 並對齊網格線 (Grid) 極度耗時且容易產生拼貼縫隙。此外，跨樣板控制樓層線顯示狀態的繁瑣過程常導致出圖一致性問題。

#### 💡 知識擷取 (Knowledge Captured)
- **矩陣分割邏輯**: 採用「鋼彈光束軍刀」概念。不再是單一裁切，而是計算網格線交點，生成精確的 BoundingBox 矩陣，確保從屬視圖邊緣 100% 重合。
- **樣板狀態記憶**: 使用 JSON 格式持久化儲存各領域的樓層線顯示偏好。這是一種「狀態機」思維，解決了 Revit 視圖樣版無法彈性處理「特定樓層隱藏」的局限。
- **自動放圖協議**: 裁切後的視圖自動匹配對應的圖紙編號。這基於一種預定義的命名協議 (Naming Convention)，將命名規則轉化為自動化索引。

#### ⚠️ 關鍵限制 (Constraints)
- 目前僅支援矩形裁切，不支援非規則形狀分割。
- 樣板管理員需搭配特定的視圖命名篩選器方能達到最佳效果。

---

## [v1.0] - 2026-03-15
### 標記精靈與核心管材按鈕 (WizardPick & QuickPipe)

#### 📝 工程痛點
機電管線標註 (Tagging) 需要寫入大量的結構化資訊 (例如：系統別-流水號-樓層)。手動輸入容易出錯且無法保證唯一性。

#### 💡 知識擷取
- **結構化編碼協議**: `WizardPick` 實作了專為 LOD 350+ 交付設計的標籤協議。這不僅是字串拼接，而是具備補位邏輯與前綴偵測的序列生成器。
- **建模切換成本**: `QuickPipe` 的五路切換按鈕是為了降低建模時在「屬性面板」尋找類型的人類認知負荷。這是一種「快選 (Hotkeys)」邏輯，將常用的 5 種管材定義為一鍵存取的「實體按鈕」。

---

> [!TIP]
> 參考文獻：[Release-as-Knowledge (R2K)](docs/research/r2k-software-release-knowledge.md)
