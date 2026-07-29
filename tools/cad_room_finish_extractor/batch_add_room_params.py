# -*- coding: utf-8 -*-
"""
批次建立房間共享/專案參數 (Batch Create Room Parameters)
作者: Antigravity Assistant
"""

import os
import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')

from Autodesk.Revit.DB import *
from pyrevit import forms, script

doc = __revit__.ActiveUIDocument.Document
app = __revit__.Application

# 1. 欲新增的共享參數定義
PARAMS_TO_ADD = [
    '樓層粉刷代號',
    '牆面粉刷代號',
    '天花板粉刷代號'
]

# 2. 設定共享參數檔路徑
sp_file_path = r'H:\646_CADtoREVIT\房間粉刷計畫_共享參數.txt'

# 寫入共享參數檔 (若不存在則建立)
def prepare_shared_parameter_file(filepath):
    if not os.path.exists(filepath):
        content = """# This is a Revit shared parameter file.
# Do not edit manually.
*META	VERSION	MINVERSION
META	2.0	2000
*GROUP	ID	NAME
GROUP	1	房間粉刷參數
*PARAM	GUID	NAME	DATATYPE	DATACAT	GROUP	VISIBLE	DESCRIPTION	USERMODIFIABLE
PARAM	7b9e02a1-2d7c-482a-a92a-111111111111	樓層粉刷代號	TEXT		1	1		1
PARAM	7b9e02a1-2d7c-482a-a92a-222222222222	牆面粉刷代號	TEXT		1	1		1
PARAM	7b9e02a1-2d7c-482a-a92a-333333333333	天花板粉刷代號	TEXT		1	1		1
"""
        with open(filepath, 'w') as f:
            f.write(content)

prepare_shared_parameter_file(sp_file_path)

# 設定 Application 的 SharedParametersFilename
original_sp_filename = app.SharedParametersFilename
app.SharedParametersFilename = sp_file_path
definition_file = app.OpenSharedParameterFile()

# 取得 Room Category
room_category = doc.Settings.Categories.get_Item(BuiltInCategory.OST_Rooms)
cat_set = app.Create.NewCategorySet()
cat_set.Insert(room_category)

# 開始交易寫入專案
t = Transaction(doc, '批次新增房間粉刷專案參數')
t.Start()

added_count = 0
skipped_count = 0

try:
    group = None
    for g in definition_file.Groups:
        if g.Name == '房間粉刷參數':
            group = g
            break
            
    if group:
        # 相容不同 Revit 版本的參數群組設定
        try:
            param_group_id = GroupTypeId.Data
        except:
            param_group_id = BuiltInParameterGroup.PG_TEXT

        for p_name in PARAMS_TO_ADD:
            def_item = group.Definitions.get_Item(p_name)
            if def_item:
                # 檢查是否已存在該專案參數
                binding = doc.ParameterBindings.get_Item(def_item)
                if binding is None:
                    instance_binding = app.Create.NewInstanceBinding(cat_set)
                    doc.ParameterBindings.Insert(def_item, instance_binding, param_group_id)
                    added_count += 1
                else:
                    skipped_count += 1

    t.Commit()
    forms.alert("完成批次建立參數！\n成功新增: {} 個\n跳過(已存在): {} 個".format(added_count, skipped_count), title="執行結果")
except Exception as e:
    t.RollBack()
    forms.alert("發生錯誤: {}".format(str(e)), title="錯誤提示")
finally:
    # 復原使用者原先設定的共享參數檔路徑
    if original_sp_filename:
        app.SharedParametersFilename = original_sp_filename
