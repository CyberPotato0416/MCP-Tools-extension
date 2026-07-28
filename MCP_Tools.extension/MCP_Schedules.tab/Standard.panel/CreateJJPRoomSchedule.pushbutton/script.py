# -*- coding: utf-8 -*-
"""
一鍵建立 JJP 房間粉刷計畫明細表 (含樓層欄位)
作者: Antigravity Assistant
說明: 一鍵建立名稱為『房間粉刷計畫明細表(JJP提取)』的房間明細表，
      並依序自動添加：名稱、編號、樓層粉刷代號、牆面粉刷代號、天花板粉刷代號、樓層 6 大欄位。
"""

import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')

from Autodesk.Revit.DB import *
from pyrevit import forms

doc = __revit__.ActiveUIDocument.Document

SCHEDULE_TITLE = "房間粉刷計畫明細表(JJP提取)"

# 欲按順序加入明細表的欄位名稱 (包含正體中文與英文相容)
TARGET_FIELDS_ORDER = [
    {"keys": ["名稱", "Name"], "label": "房間名稱"},
    {"keys": ["編號", "Number"], "label": "房間編號"},
    {"keys": ["樓層粉刷代號", "Floor Finish"], "label": "樓層粉刷代號"},
    {"keys": ["牆面粉刷代號", "Wall Finish"], "label": "牆面粉刷代號"},
    {"keys": ["天花板粉刷代號", "Ceiling Finish"], "label": "天花板粉刷代號"},
    {"keys": ["樓層", "Level"], "label": "樓層"}
]

def create_jjp_room_schedule():
    # 1. 取得房間品類 (Rooms Category)
    cat_id = ElementId(BuiltInCategory.OST_Rooms)

    # 2. 開始交易
    t = Transaction(doc, '建立 JJP 房間粉刷計畫明細表')
    t.Start()

    try:
        # 避免名稱重複衝突：若已有同名明細表則自動遞增編號
        existing_views = FilteredElementCollector(doc).OfClass(ViewSchedule).ToElements()
        existing_names = [v.Name for v in existing_views]

        final_name = SCHEDULE_TITLE
        count = 1
        while final_name in existing_names:
            final_name = "{}_{}".format(SCHEDULE_TITLE, count)
            count += 1

        # 3. 建立 Room ViewSchedule
        schedule = ViewSchedule.CreateSchedule(doc, cat_id)
        schedule.Name = final_name

        definition = schedule.Definition
        schedulable_fields = definition.GetSchedulableFields()

        # 4. 依序尋找並加入指定欄位
        added_labels = []
        missing_labels = []

        for field_info in TARGET_FIELDS_ORDER:
            matched_sf = None
            for sf in schedulable_fields:
                sf_name = sf.GetName(doc)
                if sf_name in field_info["keys"]:
                    matched_sf = sf
                    break
            
            if matched_sf:
                definition.AddField(matched_sf)
                added_labels.append(field_info["label"])
            else:
                missing_labels.append(field_info["label"])

        t.Commit()

        # 5. 將新建的明細表設為當前 View
        __revit__.ActiveUIDocument.ActiveView = schedule

        # 顯示成果結果訊息
        msg = "【一鍵建立成功！】\n\n明細表名稱：{}\n\n成功添加欄位 (依序):\n".format(final_name)
        for idx, lbl in enumerate(added_labels, 1):
            msg += "{}. {}\n".format(idx, lbl)

        if missing_labels:
            msg += "\n未找到的欄位 (請確認已在專案新增參數)：\n"
            for lbl in missing_labels:
                msg += "- {}\n".format(lbl)

        forms.alert(msg, title="JJP 房間粉刷明細表模板", warn_icon=False)

    except Exception as e:
        t.RollBack()
        forms.alert("建立明細表時發生錯誤:\n{}".format(str(e)), title="錯誤", warn_icon=True)

# 執行主程式
if __name__ == '__main__':
    create_jjp_room_schedule()
