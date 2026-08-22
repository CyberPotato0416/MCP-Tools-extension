# 🛠️ MCP-Tools 私人研發室索引 (Repository Index)

本倉庫存放由 Jerry / Antigravity 開發的私人機電自動化工具集 (pyRevit Extension)。這些工具旨在優化 BIM 建模與交付效率，並嚴格遵循 MCP 專案協議。

> 🎯 **目的導向開發矩陣與檢查表**：
> - 詳見工作區全域矩陣：[DEVELOPMENT_MATRIX.md](file:///h:/0_REVIT MCP/DEVELOPMENT_MATRIX.md)

---

## 📺 1. Views (視圖管理)
| 工具名稱 | 版本 | 圖示 | 功能簡介 |
| :--- | :--- | :--- | :--- |
| **TemplateLevelManager** | v1.1 | 🔍| **樣板樓層管理員**。跨樣板批量控制樓層線隱藏，支援領域/類型篩選與狀態記憶。 |
| **DependentSplit** | v1.1 | 🍕| **視圖矩陣分割器**。鋼彈光束軍刀切披薩！精準矩陣裁切從屬視圖並自動放圖排版。 |

---

## 🏷️ 2. Marking (標記系統)
| 工具名稱 | 版本 | 功能簡介 |
| :--- | :--- | :--- |
| **Pick Mark** | v1.0 | 元素手動標註。透過點選元件快速寫入遞增序列號。 |
| **Mark Settings** | v1.0 | 標註參數配置。設定標記前綴、補位長度與起始序號。 |
| **Wizard Pick** | v1.0 | 標註精靈。依照高級協議自動生成複雜結構化編碼。 |
| **Wizard Settings** | v1.0 | 精靈標註配置。設定精靈編碼協議的各項細節內容。 |

---

## 🏗️ 3. TEST & Sandbox (實驗性工具與沙盒)
*此區域工具已移至專屬 `TEST` 目錄進行持續驗證。*

| 工具名稱 | 狀態 | 功能簡介 |
| :--- | :--- | :--- |
| **SplitPipe** | WIP | 🏗️ | **切管大師**。精準 5m 模組化切割，並在間隙中自動預留背對背法蘭位置。 |
| **Quick Pipe (1-5)** | v1.1 | ⚡ | **五路快速管材**。已進化為 5 個實體小按鈕，支援一鍵切換預設的水管/風管系統模型。 |
| **Quick Pipe Settings** | v1.0 | 🛠️ | **管材按鈕配置**。自訂 5 個小按鈕對應的管類型與系統，實現極速建模切換。 |
| **Flange Diagnosis** | Tool | **法蘭診斷箱**。檢驗向量旋轉與拓樸連接，為 AI 分析提供基礎數據。 |
| **Common Utilities** | Tools | 包含 CropBox 擴張、DumpInfo 數據導出等開發者輔助工具。 |

---

## ⚡ 4. Standard / Schedules (工程標準化)
| 工具名稱 | 版本 | 功能簡介 |
| :--- | :--- | :--- |
| **ExportFamilyTypes** | v2.0 | **族群與類型匯出器** (100% C# API 對齊)。3 大品類頁籤 (模型/標註/系統)、3 欄排序、勾選記憶、.txt 類型目錄與 .xlsx 多 Sheet 匯出。 |
| **ExcelBatchImporter** | v2.0 | **Excel 雙向導寫預檢** (100% C# API 對齊)。讀取 Excel 進行 DryRun 異動預檢，提供紅綠對比、參數寫回與類型新建。 |
| **Create Schedules**| v1.0 | 建立標準明細表。一鍵生成 MCP V1.1 採購明細表。 |
| **Quick Pipe Set** | v1.0 | 常用管材設定。配置頂部功能區的 5 個常用管材快選按鈕。 |
| **BeamPenetrationScanner** | v1.0 | **梁穿孔套管掃描器**。掃描當前視圖機電管線穿透結構梁之位置，計算 d/H 比率與合規判定。 |
| **DWGStructureImporter** | v1.0 | **DWG 結構轉換器**。解析 DWG 連結檔之 S-COL / S-BEAM 圖層並自動批次建置 Revit 原生梁柱。 |

---

## 🛠️ 5. Development & Utilities (視圖剖面與系統維護)
| 工具名稱 | 版本 | 功能簡介 |
| :--- | :--- | :--- |
| **SectionIsolator** | v2.0 | **剖面隔離檢視器** (100% C# API 對齊)。選取圖元自動建立剖面視圖、緊束 CropBox 與獨佔隔離。 |
| **PDFPrintSettingsComparator** | v2.0 | **PDF/列印設定比對器** (100% C# API 對齊)。掃描與比對專案內所有 PDF 匯出設定與列印設定檔，產出 QA/QC 差異對照表。 |
| **ProjectTransfer** | v2.0 | **專案標準跨檔轉移** (100% C# API 對齊)。支援跨開啟 Revit 專案檔案複製/轉移視圖樣板與專案標準。 |
| **ReadmeLog** | v2.0 | **使用說明與開發 Log** (100% C# API 對齊)。Ribbon 最右側圖形化 Changelog 與對齊憲章彈出視窗。 |

---

## 🚀 核心競爭力分析 (Strategic Analysis)
*相對於全球開源庫 (pyRevitMEP, EF-Tools) 的獨特優勢：*

1.  **矩陣式分圖邏輯 (Grid-Matrix Focus)**：
    專攻大型廠房的矩陣式分割，解決了大規模專案的裁切精度與批量放圖問題。
2.  **動態過濾與配置持久化 (Filtering & Persistence)**：
    `TemplateLevelManager` 展現了標準工具的 UI 交互，具備領域、類型篩選與跨工作階段的狀態記憶 (JSON Based)。
3.  **深度協定標註 (Protocol-Driven Tagging)**：
    `WizardPick` 內建的結構化編碼邏輯，是專為複雜機電系統 (LOD 350+) 交付標準量身打造。


---
## 📚 5. Research & Learning (文獻與研究)
| 文獻名稱 | 類型 | 摘要 |
| :--- | :--- | :--- |
| **[BIM to EDA Report](docs/research/bim-eda-literature-search.md)** | 研究報告 | 營建自動化與電子設計自動化 (EDA) 的範式轉移深度研究。 |
| **[BIM ↔︎ EDA Literature Index](docs/research/bim-eda-literature-index.md)** | 文獻索引 | 篩選 15 篇近三年（2022-2024）關於 BIM ↔︎ EDA 與 MEP 數據控管的熱門學術與產業文獻。 |
| **[EDA Concept Handscript](docs/research/eda-concept-handscript.md)** | 數位手稿 | 關於設計流走向、約束驅動設計與同步工程於 AEC 產業之應用的核心思維。 |
| **[Fab DRC & Precision Alignment](docs/research/fab-drc-precision-alignment.md)** | 專題報告 | 針對電子廠（Mega-Fab）營建設計初期（0%-20%）DRC 與製造精度銜接的實務檢討與技術路徑。 |
| **[MEP Ecosystem Review](docs/research/mep-ecosystem-review.md)** | 生態系研究 | 剖析全球頂尖開發者（如 Cyril Waechter, Gui Talarico）在幾何計算、標註與出圖的技術邏輯。 |
| **[Release-as-Knowledge (R2K)](docs/research/r2k-software-release-knowledge.md)** | 文獻回顧 | 借鑒 iThome 鐵人賽研究，探討軟體發布如何作為「知識傳遞」的媒介，解決隱性知識流失問題。 |

---

## 🧩 6. Domain (業務領域定義)
| 領域文件名稱 | 類型 | 摘要 |
| :--- | :--- | :--- |
| **[MEP LEF Mapping Dictionary](domain/mep-lef-mapping-dictionary.md)** | 領域定義 | 借鑒 EDA LEF 概念，定義 BIM Mapping Dictionary 的物理接口與介面匹配規則（如法蘭、Swagelok 與杜邦接頭對照）。 |
| **[BIM LVS Concept](domain/bim-eda-lvs-concept.md)** | 概念與架構 | 結合 P&ID/PDM、對譯字典與 Revit Family 實現佈局與原理圖對照檢查 (LVS) 驗證的運作邏輯。 |
| **[AutoCAD Dynamic Block Extraction](domain/autocad-dynamic-block-extraction.md)** | 領域定義 | AutoCAD 動態圖塊與屬性增強編輯器資料提取指南，含與 pyRevit 整合連續技。 |
| **[Scope Box Level Bubble Lock](domain/scope-box-level-bubble-lock.md)** | 領域定義 / 問題紀錄 | Revit 樓層/網格標頭氣泡被範圍框 (Scope Box) 強制保護鎖定之運作機制與 API 開發規範。 |
| **[Frontmatter Standard](domain/frontmatter-standard.md)** | 規範定義 | Revit MCP 專案的 domain/*.md frontmatter 規範，使 domain 與 skill 結構相容。 |

---
**最新維護日期**：2026-07-31
**發布知識台帳**：請參閱 [RELEASE_KNOWLEDGE.md](RELEASE_KNOWLEDGE.md) 以瞭解各版本的研發背景與設計思維。
**開發指南**：請參閱內部的 [AGENTS.md](AGENTS.md) 以進行 AI 協作開發。

