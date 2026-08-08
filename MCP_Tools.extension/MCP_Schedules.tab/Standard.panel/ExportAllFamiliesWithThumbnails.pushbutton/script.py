# -*- coding: utf-8 -*-
"""
將專案中所有載入式族群另存為 .rfa 檔與 600x600 PNG 預覽縮圖檔至指定目錄 (預設 H:\646_CADtoREVIT)
自動註冊 FailuresProcessing 防止警告視窗卡住流程。
"""

import os
import sys
import clr
clr.AddReference('System.Drawing')
clr.AddReference('RevitAPI')

from System.Drawing import Size
from System.Drawing.Imaging import ImageFormat
from pyrevit import revit, DB, forms

doc = None
app = None

try:
    if hasattr(__revit__, 'ActiveUIDocument') and __revit__.ActiveUIDocument:
        doc = __revit__.ActiveUIDocument.Document
        app = __revit__.Application
    elif hasattr(__revit__, 'Application'):
        app = __revit__.Application
        for d in app.Documents:
            if not d.IsFamilyDocument:
                doc = d
                break
except Exception as e:
    pass

if not doc:
    print("⚠️ 找不到開啟的 Revit 專案檔。")
    sys.exit()

def sanitize(name):
    if not name:
        return "_"
    invalid = r'<>:"/\|?*'
    for c in invalid:
        name = name.replace(c, '_')
    return name.strip()

output_folder = r"H:\646_CADtoREVIT"
if not os.path.exists(output_folder):
    os.makedirs(output_folder)

families = DB.FilteredElementCollector(doc).OfClass(DB.Family).ToElements()

saved_count = 0
skipped_count = 0
error_count = 0
png_count = 0

def failure_handler(sender, args):
    try:
        accessor = args.GetFailuresAccessor()
        msgs = accessor.GetFailureMessages()
        for msg in msgs:
            if msg.GetSeverity() == DB.FailureSeverity.Warning:
                accessor.DeleteWarning(msg)
    except:
        pass

if app:
    app.FailuresProcessing += failure_handler

try:
    for fam in families:
        if fam.IsInPlace or not fam.IsEditable or fam.FamilyCategory is None:
            skipped_count += 1
            continue
            
        cat_name = sanitize(fam.FamilyCategory.Name)
        cat_dir = os.path.join(output_folder, cat_name)
        if not os.path.exists(cat_dir):
            os.makedirs(cat_dir)
            
        fam_name = sanitize(fam.Name)
        rfa_path = os.path.join(cat_dir, fam_name + ".rfa")
        png_path = os.path.join(cat_dir, fam_name + ".png")
        
        # 1. 另存 .rfa 族群檔
        fam_doc = None
        try:
            fam_doc = doc.EditFamily(fam)
            if fam_doc:
                opts = DB.SaveAsOptions()
                opts.OverwriteExistingFile = True
                fam_doc.SaveAs(rfa_path, opts)
                saved_count += 1
        except Exception as e:
            error_count += 1
        finally:
            if fam_doc:
                try:
                    fam_doc.Close(False)
                except:
                    pass

        # 2. 擷取預設 FamilySymbol 生成 600x600 PNG 預覽縮圖
        try:
            symbol_ids = fam.GetFamilySymbolIds()
            if symbol_ids and symbol_ids.Count > 0:
                symbol_id = list(symbol_ids)[0]
                symbol = doc.GetElement(symbol_id)
                if symbol:
                    bmp = symbol.GetPreviewImage(Size(600, 600))
                    if bmp:
                        bmp.Save(png_path, ImageFormat.Png)
                        bmp.Dispose()
                        png_count += 1
        except Exception as ex:
            pass
finally:
    if app:
        try:
            app.FailuresProcessing -= failure_handler
        except:
            pass

msg = "✅ 匯出完成！\n產出 .rfa 族群檔：%d 個\n產出 600x600 .png 縮圖：%d 個\n跳過/不可編輯：%d 個\n失敗數：%d 個\n\n目的地資料夾：\n%s" % (saved_count, png_count, skipped_count, error_count, output_folder)
print(msg)
try:
    forms.alert(msg, title="全族群與 600x600 縮圖匯出完成")
except:
    pass
