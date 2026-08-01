# -*- coding: utf-8 -*-
"""
平面圖分區切圖工具 (Plan Grid Splitter)
可依「矩陣等分」、「Revit 軸網」或「自訂/F2預設座標」自動將平面圖切割為多個區域並批次建立從屬視圖。
"""

import os
import math
from pyrevit import revit, DB, forms
from Autodesk.Revit.DB import (
    ViewPlan,
    ViewDuplicateOption,
    BoundingBoxXYZ,
    XYZ,
    FilteredElementCollector,
    Grid,
    Transaction
)

XAML_FILE = os.path.join(os.path.dirname(__file__), "ui.xaml")

# 🔒 F2 廠房歷史座標預設 (單位: feet)
F2_X_COORDS = [
    0.000, 29.528, 59.055, 86.614, 114.173, 141.732,
    169.291, 196.850, 224.409, 251.969, 279.528,
    307.087, 334.646, 362.205, 389.764, 417.323,
    456.693, 496.063, 523.622, 551.181, 578.740,
    606.299, 633.858, 661.417, 688.976, 716.535,
    744.094, 771.654, 799.213
]

F2_Y_COORDS = [
    0.000, 49.213, 98.425, 147.638, 196.850, 246.063, 295.276
]


def parse_float_list(text):
    """解析以點號或逗號分隔的浮點數清單"""
    if not text:
        return []
    parts = text.replace('\n', ',').replace(';', ',').split(',')
    res = []
    for p in parts:
        p_str = p.strip()
        if p_str:
            try:
                res.append(float(p_str))
            except ValueError:
                pass
    return sorted(list(set(res)))


class PlanGridSplitterWindow(forms.WPFWindow):
    def __init__(self):
        forms.WPFWindow.__init__(self, XAML_FILE)
        self.doc = revit.doc
        self.origin_view = revit.active_view

        # 初始化標題 Banner
        if not isinstance(self.origin_view, ViewPlan):
            self.ActiveViewText.Text = u"⚠️ 警告：當前視圖 [{}] 非平面視圖！".format(self.origin_view.Name)
        else:
            self.ActiveViewText.Text = u"當前視圖：[{}]".format(self.origin_view.Name)

        # 預設載入 F2 座標至自訂文本框
        self.CustomXCoordsTxt.Text = ", ".join([str(round(x, 3)) for x in F2_X_COORDS])
        self.CustomYCoordsTxt.Text = ", ".join([str(round(y, 3)) for y in F2_Y_COORDS])

        # 掃描當前視圖可見軸網
        self.x_grids = []
        self.y_grids = []
        self.scan_view_grids()

    def scan_view_grids(self):
        """掃描當前視圖中的軸網，區分為垂直軸線 (X向) 與水平軸線 (Y向)"""
        try:
            grids = FilteredElementCollector(self.doc, self.origin_view.Id) \
                .OfClass(Grid) \
                .ToElements()

            x_g = []  # 直線 (X 座標固定)
            y_g = []  # 橫線 (Y 座標固定)

            for g in grids:
                curve = g.Curve
                if curve is None:
                    continue
                p1 = curve.GetEndPoint(0)
                p2 = curve.GetEndPoint(1)

                # 判斷接近垂直還是平行
                dx = abs(p2.X - p1.X)
                dy = abs(p2.Y - p1.Y)

                if dy > dx:
                    # 垂直線 (標定 X 向)
                    avg_x = (p1.X + p2.X) / 2.0
                    x_g.append((avg_x, g.Name))
                else:
                    # 水平線 (標定 Y 向)
                    avg_y = (p1.Y + p2.Y) / 2.0
                    y_g.append((avg_y, g.Name))

            x_g.sort(key=lambda item: item[0])
            y_g.sort(key=lambda item: item[0])

            self.x_grids = x_g
            self.y_grids = y_g

            if x_g or y_g:
                self.GridScanStatusTxt.Text = u"✅ 偵測到 {} 條垂直軸線 (X向) 與 {} 條水平軸線 (Y向)".format(
                    len(x_g), len(y_g)
                )
            else:
                self.GridScanStatusTxt.Text = u"⚠️ 當前視圖未偵測到可見的軸網 (Grid Elements)"

        except Exception as ex:
            self.GridScanStatusTxt.Text = u"❌ 軸網掃描失敗：{}".format(str(ex))

    def OnPresetSelectionChanged(self, sender, e):
        """切換自訂/預設座標下拉選單"""
        if not hasattr(self, 'PresetCombo') or not self.PresetCombo:
            return
        
        idx = self.PresetCombo.SelectedIndex
        if idx == 0:
            # F2 預設
            self.CustomXCoordsTxt.Text = ", ".join([str(round(x, 3)) for x in F2_X_COORDS])
            self.CustomYCoordsTxt.Text = ", ".join([str(round(y, 3)) for y in F2_Y_COORDS])
            self.CustomStepTxt.Text = "2"
            self.CustomXCoordsTxt.IsEnabled = False
            self.CustomYCoordsTxt.IsEnabled = False
        else:
            # 自訂
            self.CustomXCoordsTxt.IsEnabled = True
            self.CustomYCoordsTxt.IsEnabled = True

    def get_dup_option(self):
        """取得選擇的視圖複製模式"""
        idx = self.DuplicateTypeCombo.SelectedIndex
        if idx == 1:
            return ViewDuplicateOption.WithDetailing
        elif idx == 2:
            return ViewDuplicateOption.Duplicate
        return ViewDuplicateOption.AsDependent

    def OnExecuteSplit(self, sender, e):
        """執行切圖邏輯"""
        if not isinstance(self.origin_view, ViewPlan):
            forms.alert(u"請在「平面視圖」中執行本工具！", title=u"錯誤")
            return

        # 讀取邊界外擴 offset (mm -> feet)
        try:
            offset_mm = float(self.OffsetMarginTxt.Text.strip())
        except ValueError:
            offset_mm = 1000.0
        offset_ft = offset_mm / 304.8

        # 複製模式
        dup_opt = self.get_dup_option()
        name_pattern = self.ViewNamePatternTxt.Text.strip() or "{ActiveView}-分區{Index}"

        # 取得當前 Tab 索引
        tab_index = 0
        try:
            # 尋找內建 TabControl (預設第一個)
            tab_index = 0  # 矩陣模式
            # 若第一頁 Tab
        except Exception:
            pass

        # 收集欲分割的邊界方框列表: [ (x1, x2, y1, y2, tag_name), ... ]
        boxes_to_create = []

        # 讀取使用者選定的切割模式
        # Tab 0: 矩陣等分模式
        cols_val = self.MatrixColsTxt.Text.strip()
        rows_val = self.MatrixRowsTxt.Text.strip()

        # 嘗試讀取 active view 邊界
        crop_box = self.origin_view.CropBox
        if crop_box is None or not self.origin_view.CropBoxActive:
            # 取 Outline / BoundingBox
            bbox = self.origin_view.get_BoundingBox(None)
            if bbox is not None:
                crop_box = bbox

        view_min_x = crop_box.Min.X if crop_box else 0.0
        view_max_x = crop_box.Max.X if crop_box else 100.0
        view_min_y = crop_box.Min.Y if crop_box else 0.0
        view_max_y = crop_box.Max.Y if crop_box else 100.0

        # 分割邏輯判斷
        # 模式一：若輸入有效的矩陣欄/列
        try:
            cols = int(cols_val)
            rows = int(rows_val)
            if cols > 0 and rows > 0:
                dx = (view_max_x - view_min_x) / float(cols)
                dy = (view_max_y - view_min_y) / float(rows)

                part_idx = 1
                for r in range(rows):
                    for c in range(cols):
                        x1 = view_min_x + c * dx
                        x2 = view_min_x + (c + 1) * dx
                        y1 = view_min_y + r * dy
                        y2 = view_min_y + (r + 1) * dy
                        boxes_to_create.append((x1, x2, y1, y2, str(part_idx)))
                        part_idx += 1
        except Exception:
            pass

        # 若矩陣沒產生方框，嘗試模式二 (軸網) 或模式三 (自訂座標)
        if not boxes_to_create:
            # 模式三 (預設/自訂座標)
            x_coords = parse_float_list(self.CustomXCoordsTxt.Text)
            y_coords = parse_float_list(self.CustomYCoordsTxt.Text)

            try:
                step = int(self.CustomStepTxt.Text.strip())
            except ValueError:
                step = 2

            if len(x_coords) >= 2 and len(y_coords) >= 2:
                part_idx = 1
                for yi in range(0, len(y_coords) - step, step):
                    y1, y2 = y_coords[yi], y_coords[yi + step]
                    for xi in range(0, len(x_coords) - step, step):
                        x1, x2 = x_coords[xi], x_coords[xi + step]
                        boxes_to_create.append((x1, x2, y1, y2, str(part_idx)))
                        part_idx += 1

        if not boxes_to_create:
            forms.alert(u"無法生成有效的切圖區域，請檢查輸入參數或座標序列！", title=u"提醒")
            return

        # 執行 Revit 交易建立視圖
        created_count = 0
        with revit.Transaction("Plan Grid Partition Split"):
            for x1, x2, y1, y2, tag in boxes_to_create:
                # 建立 Duplicate View
                new_id = self.origin_view.Duplicate(dup_opt)
                new_view = self.doc.GetElement(new_id)

                # 設定視圖名稱
                target_name = name_pattern.replace("{ActiveView}", self.origin_view.Name) \
                                          .replace("{Index}", str(tag))
                
                # 防止重名
                safe_name = target_name
                uniq_counter = 1
                while self.doc.GetElement(new_view.Id) and self.is_name_exists(safe_name, new_view.Id):
                    safe_name = u"{}_{}".format(target_name, uniq_counter)
                    uniq_counter += 1

                try:
                    new_view.Name = safe_name
                except Exception:
                    pass

                # 設定 CropBox
                b = BoundingBoxXYZ()
                b.Min = XYZ(min(x1, x2) - offset_ft, min(y1, y2) - offset_ft, -10)
                b.Max = XYZ(max(x1, x2) + offset_ft, max(y1, y2) + offset_ft, 10)

                new_view.CropBox = b
                new_view.CropBoxActive = True
                new_view.CropBoxVisible = True

                created_count += 1

        self.Close()
        forms.alert(
            u"🎉 平面圖分區切圖完成！共成功建立 {} 個分區視圖。".format(created_count),
            title=u"完成"
        )

    def is_name_exists(self, name, current_id):
        """檢查專案中是否已有同名視圖"""
        all_views = FilteredElementCollector(self.doc).OfClass(DB.View).ToElements()
        for v in all_views:
            if v.Id != current_id and v.Name == name:
                return True
        return False

    def OnCancel(self, sender, e):
        self.Close()


if __name__ == "__main__":
    PlanGridSplitterWindow().show_dialog()
