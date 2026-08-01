# -*- coding: utf-8 -*-
__title__  = "QuickExportSchedule"
__author__ = "Jerry / Antigravity"
__doc__    = "自動辨識當前頁面與快速/批次匯出明細表至外部 Excel/CSV (自動修正 UTF-8 BOM 無亂碼)。"

import os
import io
import re
import json
from Autodesk.Revit.DB import (
    FilteredElementCollector, ViewSchedule, ViewScheduleExportOptions,
    ExportTextQualifier, ExportColumnHeaders
)
from pyrevit import revit, forms, script

XAML_FILE = os.path.join(os.path.dirname(__file__), "ui.xaml")
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "schedule_export_config.json")

def sanitize_filename(filename):
    """移除或替換檔名中的無效字元"""
    return re.sub(r'[\\/*?:"<>|]', '_', filename)

class ScheduleItem(object):
    def __init__(self, schedule, is_active=False):
        self.Schedule = schedule
        self.Id = schedule.Id
        self.Name = schedule.Name
        self.IsActive = is_active
        self.IsChecked = is_active  # 當前視圖預設勾選
        prefix = u"★ [當前頁面] " if is_active else u""
        self.DisplayName = u"{}{}".format(prefix, schedule.Name)

class QuickScheduleExporter(forms.WPFWindow):
    def __init__(self):
        forms.WPFWindow.__init__(self, XAML_FILE)
        self.title = u"快速明細表匯出器"
        self._doc = revit.doc
        self._active_view = self._doc.ActiveView
        
        # 1. 檢索模型中所有的 ViewSchedule (排除 Template 與內建金鑰表)
        all_schedules = [
            v for v in FilteredElementCollector(self._doc).OfClass(ViewSchedule).ToElements()
            if not v.IsTemplate and not v.IsTitleblockRevisionSchedule
        ]
        
        # 2. 判斷當前開啟視圖是否為 ViewSchedule
        self._active_schedule = None
        if isinstance(self._active_view, ViewSchedule) and not self._active_view.IsTemplate:
            self._active_schedule = self._active_view
        
        # 3. 建立清單資料 (若為當前視圖則置頂)
        self._master_items = []
        active_items = []
        normal_items = []
        
        for s in all_schedules:
            is_act = (self._active_schedule is not None and s.Id == self._active_schedule.Id)
            item = ScheduleItem(s, is_active=is_act)
            if is_act:
                active_items.append(item)
            else:
                normal_items.append(item)
                
        normal_items.sort(key=lambda x: x.Name)
        self._master_items = active_items + normal_items
        
        # 4. 更新當前狀態 Banner
        if self._active_schedule:
            self.ActiveViewStatusTxt.Text = u"⚡ 當前開啟頁面：[{}] (已自動高亮標定與預勾選)".format(self._active_schedule.Name)
        else:
            v_name = self._active_view.Name if self._active_view else u"無"
            self.ActiveViewStatusTxt.Text = u"ℹ️ 當前開啟非明細表視圖 (當前：{})".format(v_name)

        # 5. 預設匯出目錄 (使用者「下載」資料夾)
        downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.exists(downloads_path):
            downloads_path = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.exists(downloads_path):
            downloads_path = script.get_document_data_file("", "")
        self.OutputPathTxt.Text = downloads_path

        # 載入上次設定
        self.load_user_config()

        # 繫結資料到 UI
        self.refresh_list()

    def refresh_list(self):
        search_query = self.SearchBox.Text.strip().lower() if self.SearchBox.Text else ""
        if search_query:
            filtered = [item for item in self._master_items if search_query in item.Name.lower()]
        else:
            filtered = self._master_items

        self.ScheduleListBox.ItemsSource = filtered
        self.update_count_status()

    def update_count_status(self):
        checked_count = sum(1 for item in self._master_items if item.IsChecked)
        total_count = len(self._master_items)
        self.CountStatusTxt.Text = u"已選擇 {} / 共 {} 份明細表".format(checked_count, total_count)

    def OnSearchTextChanged(self, sender, e):
        self.refresh_list()

    # --- 快選按鈕事件處理 ---
    def OnPresetActiveViewOnly(self, sender, e):
        for item in self._master_items:
            item.IsChecked = item.IsActive
        self.refresh_list()

    def OnPresetDoorWindow(self, sender, e):
        keywords = [u"門", u"窗", u"door", u"window"]
        for item in self._master_items:
            item.IsChecked = any(kw in item.Name.lower() for kw in keywords)
        self.refresh_list()

    def OnPresetRoom(self, sender, e):
        keywords = [u"房間", u"空間", u"room", u"space"]
        for item in self._master_items:
            item.IsChecked = any(kw in item.Name.lower() for kw in keywords)
        self.refresh_list()

    def OnPresetEquipment(self, sender, e):
        keywords = [u"設備", u"配件", u"附件", u"equipment", u"accessory", u"fitting"]
        for item in self._master_items:
            item.IsChecked = any(kw in item.Name.lower() for kw in keywords)
        self.refresh_list()

    def OnPresetPipes(self, sender, e):
        keywords = [u"管", u"pipe", u"duct", u"conduit", u"cable"]
        for item in self._master_items:
            item.IsChecked = any(kw in item.Name.lower() for kw in keywords)
        self.refresh_list()

    def OnSelectAll(self, sender, e):
        current_list = self.ScheduleListBox.ItemsSource or self._master_items
        for item in current_list:
            item.IsChecked = True
        self.refresh_list()

    def OnClearAll(self, sender, e):
        for item in self._master_items:
            item.IsChecked = False
        self.refresh_list()

    # --- 瀏覽資料夾 ---
    def OnBrowseFolder(self, sender, e):
        selected_folder = forms.pick_folder(title="請選擇明細表匯出資料夾")
        if selected_folder:
            self.OutputPathTxt.Text = selected_folder

    # --- 記憶與載入設定 ---
    def load_user_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with io.open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                    if "output_path" in cfg and os.path.exists(cfg["output_path"]):
                        self.OutputPathTxt.Text = cfg["output_path"]
                    if "is_csv" in cfg:
                        self.FormatCsvRadio.IsChecked = cfg["is_csv"]
                        self.FormatTxtRadio.IsChecked = not cfg["is_csv"]
                    if "auto_open" in cfg:
                        self.AutoOpenCheck.IsChecked = cfg["auto_open"]
            except Exception:
                pass

    def save_user_config(self):
        try:
            cfg = {
                "output_path": self.OutputPathTxt.Text,
                "is_csv": self.FormatCsvRadio.IsChecked,
                "auto_open": self.AutoOpenCheck.IsChecked
            }
            with io.open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                f.write(unicode(json.dumps(cfg, ensure_ascii=False, indent=4)))
        except Exception:
            pass

    # --- 執行匯出 ---
    def OnExportActiveOnly(self, sender, e):
        if not self._active_schedule:
            forms.alert(u"⚠️ 當前視圖非明細表！請點擊『批次匯出選取項目』或手動切換至明細表頁面。", title=u"提醒")
            return
        
        target_item = [item for item in self._master_items if item.IsActive]
        if target_item:
            self.do_export(target_item)
        else:
            item = ScheduleItem(self._active_schedule, is_active=True)
            self.do_export([item])

    def OnExportSelected(self, sender, e):
        selected = [item for item in self._master_items if item.IsChecked]
        if not selected:
            forms.alert(u"⚠️ 請先勾選至少一份要匯出的明細表！", title=u"提醒")
            return
        self.do_export(selected)

    def do_export(self, target_items):
        out_dir = self.OutputPathTxt.Text.strip()
        if not out_dir or not os.path.exists(out_dir):
            forms.alert(u"⚠️ 匯出路徑不存在，請先指定有效的資料夾！", title=u"錯誤")
            return

        is_csv = self.FormatCsvRadio.IsChecked
        ext = ".csv" if is_csv else ".txt"

        # 配置 ViewScheduleExportOptions
        opt = ViewScheduleExportOptions()
        opt.FieldDelimiter = "," if is_csv else "\t"
        opt.TextQualifier = ExportTextQualifier.DoubleQuote
        opt.ColumnHeaders = ExportColumnHeaders.OneRow
        opt.HeadersFootersBlanks = False
        opt.Title = True

        success_files = []
        fail_files = []

        for item in target_items:
            sched = item.Schedule
            clean_name = sanitize_filename(sched.Name)
            file_name = clean_name + ext
            
            try:
                # Revit Export: 傳入 資料夾 與 檔名
                sched.Export(out_dir, file_name, opt)
                file_path = os.path.join(out_dir, file_name)

                # 後處理：若是 CSV，為檔案寫入 UTF-8 BOM Header，防止 Excel 雙擊開啟時中文字元亂碼
                if is_csv and os.path.exists(file_path):
                    try:
                        with io.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                        with io.open(file_path, 'w', encoding='utf-8-sig') as f:
                            f.write(content)
                    except Exception:
                        pass

                success_files.append(file_name)
            except Exception as ex:
                fail_files.append(u"{} ({})".format(sched.Name, str(ex)))

        # 儲存使用者設定
        self.save_user_config()

        # 關閉視窗
        self.Close()

        # 成果報告與提示
        msg_lines = [u"✅ 成功匯出 {} 份明細表至資料夾：".format(len(success_files)), out_dir, u""]
        if success_files:
            msg_lines.append(u"📁 成功項目：")
            for sf in success_files[:10]:
                msg_lines.append(u"  - " + sf)
            if len(success_files) > 10:
                msg_lines.append(u"  ... 等共 {} 份檔案".format(len(success_files)))

        if fail_files:
            msg_lines.append(u"\n⚠️ 失敗項目：")
            for ff in fail_files:
                msg_lines.append(u"  - " + ff)

        forms.alert(u"\n".join(msg_lines), title=u"明細表匯出完成")

        # 開啟資料夾
        if self.AutoOpenCheck.IsChecked:
            try:
                os.startfile(out_dir)
            except Exception:
                pass

    def OnCancel(self, sender, e):
        self.Close()

if __name__ == "__main__":
    QuickScheduleExporter().show_dialog()
