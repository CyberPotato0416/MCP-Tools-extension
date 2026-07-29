# -*- coding: utf-8 -*-
"""
自動從 Excel 讀取粉刷代號並寫入 Revit 房間參數
作者: Antigravity Assistant
"""

import openpyxl
import clr
clr.AddReference('RevitAPI')

from Autodesk.Revit.DB import *
from pyrevit import forms

doc = __revit__.ActiveUIDocument.Document

# Excel 路徑
excel_path = r'H:\646_CADtoREVIT\房間粉刷計畫_CAD萃取資料.xlsx'

# 1. 讀取 Excel
wb = openpyxl.load_workbook(excel_path)
ws = wb.active

# 建立字典: {房間編號: {'樓層粉刷代號': ..., '牆面粉刷代號': ..., '天花板粉刷代號': ...}}
excel_data = {}
for row in ws.iter_rows(min_row=2, values_only=True):
    r_name, r_num, floor_code, wall_code, ceil_code = row
    excel_data[str(r_num).strip()] = {
        '房間名': str(r_name),
        '樓層粉刷代號': str(floor_code),
        '牆面粉刷代號': str(wall_code),
        '天花板粉刷代號': str(ceil_code)
    }

# 2. 搜尋 Revit 內所有房間
collector = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Rooms).WhereElementIsNotElementType()

t = Transaction(doc, '從 Excel 寫入房間粉刷參數')
t.Start()

updated_count = 0

for room in collector:
    # 取得房間編號
    num_param = room.get_Parameter(BuiltInParameter.ROOM_NUMBER)
    if num_param:
        r_num = num_param.AsString().strip()
        if r_num in excel_data:
            data = excel_data[r_num]
            
            # 更新名稱 (Revit內建參數)
            name_param = room.get_Parameter(BuiltInParameter.ROOM_NAME)
            if name_param and not name_param.IsReadOnly:
                name_param.Set(data['房間名'])
                
            # 更新自訂共享參數
            for p_name in ['樓層粉刷代號', '牆面粉刷代號', '天花板粉刷代號']:
                p = room.LookupParameter(p_name)
                if p and not p.IsReadOnly:
                    p.Set(data[p_name])
                    
            updated_count += 1

t.Commit()
forms.alert("成功更新 {} 間房間的粉刷資料！".format(updated_count), title="執行結果")
