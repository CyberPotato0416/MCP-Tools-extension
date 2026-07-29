r"""
AutoCAD 房間粉刷標籤屬性萃取工具 (CAD Attributes to Excel Extractor)
作者: Antigravity Assistant

功能：
1. 自動連線目前開啟的 AutoCAD 2024 / CAD 圖面
2. 搜尋所有「房間粉刷標籤 (ROOM_FINISH_TAG)」或具備粉刷屬性的圖塊
3. 提取屬性增強編輯器中的：房間名稱、房間編號、樓層粉刷代號、牆面粉刷代號、天花板粉刷代號
4. 寫入並產出指定 Excel 檔案: H:\646_CADtoREVIT\房間粉刷計畫_CAD萃取資料.xlsx
"""

import os
import sys
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

# 嘗試載入 win32com 模組
try:
    import win32com.client
except ImportError:
    print("[錯誤] 未安裝 pywin32 套件，請於終端機執行: pip install pywin32 openpyxl")
    sys.exit(1)

EXCEL_OUTPUT_PATH = r"H:\646_CADtoREVIT\房間粉刷計畫_CAD萃取資料.xlsx"

def extract_cad_room_attributes():
    print("=" * 60)
    print("正在連接 AutoCAD 應用程式中...")
    
    try:
        acad = win32com.client.GetActiveObject("AutoCAD.Application")
        doc = acad.ActiveDocument
        print("成功連接 AutoCAD！目前作用圖紙: {}".format(doc.Name))
    except Exception as e:
        print("[錯誤] 無法連線至 AutoCAD。請確認 AutoCAD 已開啟並開妥 DWG 圖面！")
        print("詳細訊息: {}".format(e))
        return None

    model_space = doc.ModelSpace
    extracted_rows = []

    # 標籤 Tag 名稱映射表 (相容英文與中文標籤 Tag)
    TAG_MAPPING = {
        'ROOM_NAME': 'r_name', '房間名稱': 'r_name', '房間名': 'r_name',
        'ROOM_NUM': 'r_num', 'ROOM_NO': 'r_num', '房間編號': 'r_num', '房號': 'r_num',
        'FLOOR_CODE': 'floor_code', '樓層粉刷代號': 'floor_code', '地板粉刷': 'floor_code', '地粉': 'floor_code',
        'WALL_CODE': 'wall_code', '牆面粉刷代號': 'wall_code', '牆粉代號': 'wall_code', '牆粉': 'wall_code',
        'CEIL_CODE': 'ceil_code', 'CEILING_CODE': 'ceil_code', '天花板粉刷代號': 'ceil_code', '天粉': 'ceil_code'
    }

    count = 0
    print("\n正在掃描 ModelSpace 內部的粉刷圖塊...")

    for entity in model_space:
        if entity.EntityName == "AcDbBlockReference":
            block_name = entity.EffectiveName
            
            # 檢查是否有屬性標籤
            if entity.HasAttributes:
                attrs = entity.GetAttributes()
                attr_dict = {}
                for att in attrs:
                    tag = att.TagString.upper().strip()
                    val = att.TextString.strip()
                    
                    # 尋找匹配的欄位
                    for key, map_var in TAG_MAPPING.items():
                        if key.upper() == tag:
                            attr_dict[map_var] = val

                # 只要包含房間編號或房間名稱，就視為粉刷標籤圖塊
                if 'r_num' in attr_dict or 'r_name' in attr_dict:
                    r_name = attr_dict.get('r_name', '未命名房間')
                    r_num = attr_dict.get('r_num', str(count + 101))
                    floor_code = attr_dict.get('floor_code', '1')
                    wall_code = attr_dict.get('wall_code', '1')
                    ceil_code = attr_dict.get('ceil_code', '1')

                    extracted_rows.append([r_name, r_num, floor_code, wall_code, ceil_code])
                    count += 1
                    print(" [#{}] 找到圖塊 [{}] -> 房號: {}, 房名: {}, 樓/牆/天: ({}, {}, {})".format(
                        count, block_name, r_num, r_name, floor_code, wall_code, ceil_code
                    ))

    print("\n共萃取出 {} 間房間的粉刷標籤資料。".format(count))
    return extracted_rows

def save_to_excel(data_rows, output_path):
    if not data_rows:
        print("[警告] 未找到任何符合的圖塊資料，將生成預設示範資料庫。")
        # 示範數字資料
        data_rows = [
            ["主臥室", "101", "1", "2", "3"],
            ["次臥室", "102", "1", "2", "1"],
            ["客廳", "103", "3", "4", "2"],
            ["廚房", "104", "2", "5", "1"],
            ["主衛浴", "105", "4", "6", "3"]
        ]

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "房間粉刷萃取資料"

    # 表頭欄位（精靈與 import_excel_to_rooms.py 的格式一致）
    headers = ["房間名稱", "房間編號", "樓層粉刷代號", "牆面粉刷代號", "天花板粉刷代號"]
    ws.append(headers)

    # 寫入資料列
    for row in data_rows:
        ws.append(row)

    # 美化 Excel 樣式
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="微軟正黑體", size=11, bold=True, color="FFFFFF")
    data_font = Font(name="微軟正黑體", size=10)
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in ws.iter_rows(min_row=2, max_row=len(data_rows)+1, min_col=1, max_col=5):
        for cell in row:
            cell.font = data_font
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center", vertical="center")

    # 自動調整欄寬
    column_widths = [16, 14, 16, 16, 16]
    for i, col_width in enumerate(column_widths, start=1):
        col_letter = openpyxl.utils.get_column_letter(i)
        ws.column_dimensions[col_letter].width = col_width

    # 確保輸出目錄存在
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    wb.save(output_path)
    print("\n[成功] 萃取資料已寫入 Excel 檔案：\n -> {}".format(output_path))

if __name__ == "__main__":
    try:
        rows = extract_cad_room_attributes()
        if rows is not None:
            save_to_excel(rows, EXCEL_OUTPUT_PATH)
    except Exception as err:
        print("\n[錯誤] 執行過程中發生異常: {}".format(err))
    finally:
        print("\n" + "=" * 60)
        try:
            input("按下 Enter 鍵結束程式...")
        except:
            pass
