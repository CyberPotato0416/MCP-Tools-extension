# -*- coding: utf-8 -*-
"""
匯入房間粉刷計畫 Excel 數據並自動寫入 Revit 房間參數 (100% 精確名稱與編號對照)
"""

import os
import sys
import clr

from pyrevit import script, forms, revit
from Autodesk.Revit.DB import FilteredElementCollector, BuiltInCategory, BuiltInParameter, Transaction

output = script.get_output()
doc = revit.doc

def load_excel_data(file_path):
    """讀取 Excel 檔案並轉成 { "房間編號": { "欄位名": "數值" } }"""
    data_map = {}
    headers = []
    
    try:
        clr.AddReference("Microsoft.Office.Interop.Excel")
        import Microsoft.Office.Interop.Excel as Excel
        excel = Excel.ApplicationClass()
        excel.Visible = False
        wb = excel.Workbooks.Open(file_path)
        sheet = wb.Sheets[1]
        used_range = sheet.UsedRange
        
        col_count = used_range.Columns.Count
        row_count = used_range.Rows.Count
        
        for c in range(1, col_count + 1):
            val = used_range.Cells[1, c].Value2
            headers.append(str(val).strip() if val is not None else "")
            
        num_col_idx = -1
        for idx, h in enumerate(headers):
            if h in [u"房間編號", u"編號", u"Room Number", u"Number"]:
                num_col_idx = idx
                break
                
        if num_col_idx == -1:
            wb.Close(False)
            excel.Quit()
            forms.alert(u"Excel 標題列：\n{}\n\n找不到欄位名稱為『房間編號』或『編號』的欄位！".format(", ".join(headers)), exitscript=True)

        for r in range(2, row_count + 1):
            num_val = used_range.Cells[r, num_col_idx + 1].Value2
            if num_val is None:
                continue
            if isinstance(num_val, float) and num_val.is_integer():
                room_num = str(int(num_val))
            else:
                room_num = str(num_val).strip()
                
            row_data = {}
            for c in range(1, col_count + 1):
                if c - 1 == num_col_idx:
                    continue
                cell_val = used_range.Cells[r, c].Value2
                if cell_val is None:
                    val_str = ""
                elif isinstance(cell_val, float) and cell_val.is_integer():
                    val_str = str(int(cell_val))
                else:
                    val_str = str(cell_val).strip()
                row_data[headers[c - 1]] = val_str
                
            data_map[room_num] = row_data
            
        wb.Close(False)
        excel.Quit()
        return data_map, headers
    except Exception as ex:
        forms.alert(u"讀取 Excel 發生錯誤：\n" + str(ex), exitscript=True)

def main():
    # 彈出檔案選擇對話框，由使用者自行選擇其專案 Excel 檔案
    file_path = forms.pick_file(
        file_ext='xlsx', 
        title=u'【請選取專案房間粉刷計畫 Excel 檔案 (.xlsx)】'
    )
        
    if not file_path:
        return

    excel_data, headers = load_excel_data(file_path)

    rooms = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Rooms).WhereElementIsNotElementType().ToElements()
    if not rooms:
        forms.alert(u"Revit 當前專案中找不到任何房間 (Room)！請先放置房間。", exitscript=True)
        return

    updated_count = 0
    matched_keys = []
    written_details = []

    t = Transaction(doc, "Batch Import Room Finishes from Excel")
    t.Start()
    try:
        for room in rooms:
            num_param = room.get_Parameter(BuiltInParameter.ROOM_NUMBER)
            if not num_param:
                continue
            room_num = num_param.AsString().strip() if num_param.AsString() else ""

            if room_num in excel_data:
                matched_keys.append(room_num)
                data = excel_data[room_num]
                
                written_params_for_this_room = []
                for h_name, val in data.items():
                    p = room.LookupParameter(h_name)
                    if p and not p.IsReadOnly and val != "":
                        p.Set(str(val))
                        written_params_for_this_room.append(u"{}:{}".format(h_name, val))
                        
                if written_params_for_this_room:
                    updated_count += 1
                    written_details.append(u"RM {}: {}".format(room_num, u", ".join(written_params_for_this_room)))
        t.Commit()
    except Exception as ex:
        t.RollBack()
        forms.alert(u"寫入發生錯誤：\n" + str(ex))
        return

    msg = u"【診斷與匯入報告】\n\n"
    msg += u"📁 匯入檔案：{}\n\n".format(os.path.basename(file_path))
    msg += u"📊 Excel 讀到的所有編號 Key (共{}筆):\n  {}\n\n".format(len(excel_data), ", ".join(sorted(excel_data.keys())))
    msg += u"📊 Excel 欄位標題:\n  {}\n\n".format(", ".join(headers))
    msg += u"✅ 比對成功的編號 ({}) 筆:\n  {}\n\n".format(len(matched_keys), ", ".join(matched_keys))
    msg += u"✏️ 實際成功寫入數值的房間數: {} 間\n".format(updated_count)
    if written_details:
        msg += u"寫入細節 (範例):\n  " + u"\n  ".join(written_details[:3]) + u"\n\n"

    forms.alert(msg, title=u"對照診斷報告")

if __name__ == "__main__":
    main()
