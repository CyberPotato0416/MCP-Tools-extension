;; =========================================================================
;; 房間粉刷標籤圖塊自動建立腳本 (Visual LISP / ActiveX 版)
;; 優點：直接寫入 AutoCAD 圖塊資料庫 (Block Table)，完全不依賴螢幕縮放或 command 選取
;; =========================================================================

(vl-load-com)

(defun c:MakeRoomFinishBlock ()
  (setq oldecho (getvar "CMDECHO"))
  (setvar "CMDECHO" 0)
  
  (princ "\n正在透過 Visual LISP 建立 [ROOM_FINISH_TAG] 圖塊定義...")

  (setq acadObj (vlax-get-acad-object))
  (setq doc (vlax-get-property acadObj 'ActiveDocument))
  (setq blocks (vlax-get-property doc 'Blocks))
  
  (setq blockName "ROOM_FINISH_TAG")
  
  ;; 檢查圖塊是否已存在
  (setq existingBlock (vl-catch-all-apply 'vla-Item (list blocks blockName)))
  
  (if (not (vl-catch-all-error-p existingBlock))
    (progn
      (princ (strcat "\n[提示] 圖塊 [" blockName "] 已經存在於目前圖紙中！"))
      (princ "\n您可以直接輸入 INSERT (或 I) 插入該圖塊。若需重新建立，請先 PURGE 清除該圖塊。")
    )
    (progn
      ;; 建立新圖塊定義，基準插入點為 (0,0,0)
      (setq insPt (vlax-3d-point 0.0 0.0 0.0))
      (setq newBlock (vla-Add blocks insPt blockName))
      
      ;; 1. 繪製圓圈外框 (半徑 10.0)
      (vla-AddCircle newBlock insPt 10.0)
      
      ;; 2. 繪製橫向與縱向分隔線
      ;; 橫向中線 (-10, 0) -> (10, 0)
      (vla-AddLine newBlock (vlax-3d-point -10.0 0.0 0.0) (vlax-3d-point 10.0 0.0 0.0))
      ;; 下方縱向分割線 1 (-3.33, 0) -> (-3.33, -9.42)
      (vla-AddLine newBlock (vlax-3d-point -3.33 0.0 0.0) (vlax-3d-point -3.33 -9.42 0.0))
      ;; 下方縱向分割線 2 (3.33, 0) -> (3.33, -9.42)
      (vla-AddLine newBlock (vlax-3d-point 3.33 0.0 0.0) (vlax-3d-point 3.33 -9.42 0.0))
      
      ;; 3. 建立 5 個屬性定義 (Attribute Definitions)
      ;; 語法: (vla-AddAttribute Block Height Mode Prompt InsertionPoint Tag Value)
      ;; Mode: 0 = acAttributeModeNormal (可見且可編輯)
      
      ;; (1) 房間名稱 ROOM_NAME
      (setq p1 (vlax-3d-point 0.0 5.0 0.0))
      (setq att1 (vla-AddAttribute newBlock 2.5 0 "請輸入房間名稱" p1 "ROOM_NAME" "主臥室"))
      (vla-put-Alignment att1 10) ; 10 = acAlignmentMiddleCenter
      (vla-put-TextAlignmentPoint att1 p1)
      
      ;; (2) 房間編號 ROOM_NUM
      (setq p2 (vlax-3d-point 0.0 1.8 0.0))
      (setq att2 (vla-AddAttribute newBlock 2.5 0 "請輸入房間編號" p2 "ROOM_NUM" "101"))
      (vla-put-Alignment att2 10)
      (vla-put-TextAlignmentPoint att2 p2)
      
      ;; (3) 地板粉刷代號 FLOOR_CODE
      (setq p3 (vlax-3d-point -6.2 -5.0 0.0))
      (setq att3 (vla-AddAttribute newBlock 2.0 0 "樓層粉刷代號(數字)" p3 "FLOOR_CODE" "1"))
      (vla-put-Alignment att3 10)
      (vla-put-TextAlignmentPoint att3 p3)
      
      ;; (4) 牆面粉刷代號 WALL_CODE
      (setq p4 (vlax-3d-point 0.0 -5.0 0.0))
      (setq att4 (vla-AddAttribute newBlock 2.0 0 "牆面粉刷代號(數字)" p4 "WALL_CODE" "2"))
      (vla-put-Alignment att4 10)
      (vla-put-TextAlignmentPoint att4 p4)
      
      ;; (5) 天花板粉刷代號 CEIL_CODE
      (setq p5 (vlax-3d-point 6.2 -5.0 0.0))
      (setq att5 (vla-AddAttribute newBlock 2.0 0 "天花板粉刷代號(數字)" p5 "CEIL_CODE" "3"))
      (vla-put-Alignment att5 10)
      (vla-put-TextAlignmentPoint att5 p5)
      
      (princ (strcat "\n[成功] 房間粉刷標籤圖塊 [" blockName "] 已成功寫入圖塊資料庫！"))
      (princ "\n提示：請在 AutoCAD 中輸入 INSERT (或 I) 指令，直接插入 [ROOM_FINISH_TAG] 圖塊。")
    )
  )
  
  (setvar "CMDECHO" oldecho)
  (princ)
)

(princ "\n>>> 腳本已載入！請在 AutoCAD 輸入 MakeRoomFinishBlock 執行建立圖塊 <<<")
(princ)
