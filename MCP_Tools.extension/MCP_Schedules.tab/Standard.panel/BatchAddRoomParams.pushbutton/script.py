# -*- coding: utf-8 -*-
"""
批次建立房間粉刷專案參數 (一鍵寫入模式)
作者: Antigravity Assistant
"""

import os
import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')

from Autodesk.Revit.DB import *
from pyrevit import forms

doc = __revit__.ActiveUIDocument.Document
app = __revit__.Application

# 欲新增至房間的粉刷專案參數列表
PARAMS_TO_ADD = [
    '樓層粉刷代號',
    '牆面粉刷代號',
    '天花板粉刷代號'
]

# 步驟 1：優先讀取 Revit 當前已開啟/綁定的共享參數檔
definition_file = None
try:
    definition_file = app.OpenSharedParameterFile()
except Exception:
    definition_file = None

# 若 Revit 當前沒有設定共享參數檔（或讀取失敗），跳出選擇視窗讓使用者手動挑選 .txt
if definition_file is None:
    forms.alert("請選擇您的「共享參數 (.txt)」檔案。", title="選擇共享參數檔", warn_icon=False)
    selected_file = forms.pick_file(file_ext='txt', title='選擇共享參數檔 (.txt)')
    
    if selected_file and os.path.exists(selected_file):
        app.SharedParametersFilename = selected_file
        try:
            definition_file = app.OpenSharedParameterFile()
        except Exception as ex:
            forms.alert("Revit 無法讀取您選擇的檔案！\n錯誤: {}".format(str(ex)), title="讀取失敗", warn_icon=True)
            raise SystemExit
    else:
        forms.alert("未選擇檔案，動作已取消。", title="已取消", warn_icon=True)
        raise SystemExit

# 步驟 2：正式匯入與綁定至 Room 類別
room_category = doc.Settings.Categories.get_Item(BuiltInCategory.OST_Rooms)
cat_set = app.Create.NewCategorySet()
cat_set.Insert(room_category)

t = Transaction(doc, '批次新增房間粉刷專案參數')
t.Start()

added_count = 0
skipped_count = 0

try:
    # 尋找或建立「房間粉刷參數」群組
    group = None
    if definition_file.Groups:
        for g in definition_file.Groups:
            group = g
            break
            
    if group is None:
        group = definition_file.Groups.Create('房間粉刷參數')

    # 相容性取得 UI 參數群組
    try:
        param_group_id = GroupTypeId.Data
    except:
        param_group_id = BuiltInParameterGroup.PG_TEXT

    for p_name in PARAMS_TO_ADD:
        def_item = group.Definitions.get_Item(p_name)
        if def_item is None:
            try:
                opt = ExternalDefinitionCreationOptions(p_name, SpecTypeId.String.Text)
            except:
                opt = ExternalDefinitionCreationOptions(p_name, ParameterType.Text)
            def_item = group.Definitions.Create(opt)

        if def_item:
            binding = doc.ParameterBindings.get_Item(def_item)
            if binding is None:
                instance_binding = app.Create.NewInstanceBinding(cat_set)
                doc.ParameterBindings.Insert(def_item, instance_binding, param_group_id)
                added_count += 1
            else:
                skipped_count += 1

    t.Commit()
    forms.alert("【專案參數批次寫入完成】\n\n成功新增: {} 個專案參數\n跳過(已存在): {} 個專案參數\n\n已成功將『樓層粉刷代號』、『牆面粉刷代號』與『天花板粉刷代號』綁定至房間 (Rooms)！".format(added_count, skipped_count), title="執行結果", warn_icon=False)

except Exception as e:
    t.RollBack()
    forms.alert("【執行失敗】\n\n錯誤訊息: {}".format(str(e)), title="匯入失敗", warn_icon=True)
