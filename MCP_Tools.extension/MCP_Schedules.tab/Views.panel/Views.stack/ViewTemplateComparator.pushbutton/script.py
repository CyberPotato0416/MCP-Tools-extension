# -*- coding: utf-8 -*-
__title__  = "樣板比較器"
__doc__    = "比較多個視圖樣板之設定差異，可導出簡報級 Excel 矩陣報告 (.xls/.csv) 並開立 Drafting View 圖面說明"

import os
import csv
import datetime
from Autodesk.Revit.DB import (
    FilteredElementCollector, View, ViewDrafting, ViewFamilyType, ViewFamily,
    Transaction, TextNote, TextNoteOptions, ElementTypeGroup, XYZ, Level
)
from pyrevit import revit, script, forms

def xml_escape(text):
    if text is None:
        return u""
    if not isinstance(text, unicode):
        try:
            text = unicode(str(text), "utf-8")
        except Exception:
            text = unicode(str(text))
    return text.replace(u"&", u"&amp;").replace(u"<", u"&lt;").replace(u">", u"&gt;").replace(u'"', u"&quot;")

def collect_template_level_info(doc, tpl):
    """
    收集視圖樣板所套用的視圖及其樓層白名單 (保留顯示樓層)
    """
    all_levels = FilteredElementCollector(doc).OfClass(Level).ToElements()
    all_levels = sorted(all_levels, key=lambda l: l.Elevation)
    
    all_views = FilteredElementCollector(doc).OfClass(View).ToElements()
    child_views = [v for v in all_views if not v.IsTemplate and v.ViewTemplateId == tpl.Id]
    
    sample_view = child_views[0] if child_views else None
    
    visible_levels = []
    hidden_levels = []
    
    if sample_view:
        for lvl in all_levels:
            try:
                if lvl.IsHidden(sample_view):
                    hidden_levels.append(lvl.Name)
                else:
                    visible_levels.append(lvl.Name)
            except Exception:
                visible_levels.append(lvl.Name)
    else:
        visible_levels = [lvl.Name for lvl in all_levels]
        
    return {
        "view_count": len(child_views),
        "visible_levels": visible_levels,
        "hidden_levels": hidden_levels,
        "total_levels": len(all_levels),
        "all_levels": [l.Name for l in all_levels]
    }

def generate_spreadsheetml_xls(doc, project_name, selected_templates, tpl_dict, matrix_data, diff_data):
    """
    生成相容於 Microsoft Excel 的 SpreadsheetML (.xls) 檔案
    Tab 1 參考「樣板樓層管理工具 (TemplateLevelManager)」卡片與白名單佈局
    """
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    xml = []
    xml.append(u'<?xml version="1.0" encoding="UTF-8"?>')
    xml.append(u'<?mso-application progid="Excel.Sheet"?>')
    xml.append(u'<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"')
    xml.append(u' xmlns:o="urn:schemas-microsoft-com:office:office"')
    xml.append(u' xmlns:x="urn:schemas-microsoft-com:office:excel"')
    xml.append(u' xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet"')
    xml.append(u' xmlns:html="http://www.w3.org/TR/REC-html40">')
    
    # --- Styles ---
    xml.append(u' <Styles>')
    # Title Style
    xml.append(u'  <Style ss:ID="Title">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="16" ss:Bold="1" ss:Color="#1F4E78"/>')
    xml.append(u'   <Alignment ss:Horizontal="Left" ss:Vertical="Center"/>')
    xml.append(u'  </Style>')
    # SubTitle / Meta Style
    xml.append(u'  <Style ss:ID="Meta">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="10" ss:Color="#595959"/>')
    xml.append(u'   <Alignment ss:Horizontal="Left" ss:Vertical="Center"/>')
    xml.append(u'  </Style>')
    # Main Header Style
    xml.append(u'  <Style ss:ID="Header">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="11" ss:Bold="1" ss:Color="#FFFFFF"/>')
    xml.append(u'   <Interior ss:Color="#1F4E78" ss:Pattern="Solid"/>')
    xml.append(u'   <Alignment ss:Horizontal="Center" ss:Vertical="Center" ss:WrapText="1"/>')
    xml.append(u'   <Borders>')
    xml.append(u'    <Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="2" ss:Color="#000000"/>')
    xml.append(u'    <Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#FFFFFF"/>')
    xml.append(u'   </Borders>')
    xml.append(u'  </Style>')
    # Category Group Header Style
    xml.append(u'  <Style ss:ID="GroupHeader">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="11" ss:Bold="1" ss:Color="#1F4E78"/>')
    xml.append(u'   <Interior ss:Color="#D9E1F2" ss:Pattern="Solid"/>')
    xml.append(u'   <Alignment ss:Horizontal="Left" ss:Vertical="Center"/>')
    xml.append(u'   <Borders>')
    xml.append(u'    <Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#8EA9DB"/>')
    xml.append(u'    <Border ss:Position="Top" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#8EA9DB"/>')
    xml.append(u'   </Borders>')
    xml.append(u'  </Style>')
    # Tab Label Style (樣板 A, 樣板 B...)
    xml.append(u'  <Style ss:ID="TabBadge">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="11" ss:Bold="1" ss:Color="#1F4E78"/>')
    xml.append(u'   <Interior ss:Color="#F2F2F2" ss:Pattern="Solid"/>')
    xml.append(u'   <Alignment ss:Horizontal="Center" ss:Vertical="Center"/>')
    xml.append(u'   <Borders>')
    xml.append(u'    <Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#D9D9D9"/>')
    xml.append(u'    <Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#D9D9D9"/>')
    xml.append(u'   </Borders>')
    xml.append(u'  </Style>')
    # Normal Cell
    xml.append(u'  <Style ss:ID="Normal">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="10" ss:Color="#000000"/>')
    xml.append(u'   <Alignment ss:Vertical="Center" ss:WrapText="1"/>')
    xml.append(u'   <Borders>')
    xml.append(u'    <Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#E0E0E0"/>')
    xml.append(u'    <Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#E0E0E0"/>')
    xml.append(u'   </Borders>')
    xml.append(u'  </Style>')
    # Whitelist Cell Style
    xml.append(u'  <Style ss:ID="WhitelistCell">')
    xml.append(u'   <Font ss:FontName="Consolas" ss:Size="9.5" ss:Color="#1F4E78"/>')
    xml.append(u'   <Interior ss:Color="#F9FAFB" ss:Pattern="Solid"/>')
    xml.append(u'   <Alignment ss:Vertical="Center" ss:WrapText="1"/>')
    xml.append(u'   <Borders>')
    xml.append(u'    <Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#E0E0E0"/>')
    xml.append(u'    <Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#E0E0E0"/>')
    xml.append(u'   </Borders>')
    xml.append(u'  </Style>')
    # Mismatch / Difference Cell Style (Red)
    xml.append(u'  <Style ss:ID="MismatchCell">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="10" ss:Bold="1" ss:Color="#9C0006"/>')
    xml.append(u'   <Interior ss:Color="#FFC7CE" ss:Pattern="Solid"/>')
    xml.append(u'   <Alignment ss:Horizontal="Center" ss:Vertical="Center"/>')
    xml.append(u'   <Borders>')
    xml.append(u'    <Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#FFC7CE"/>')
    xml.append(u'    <Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#FFC7CE"/>')
    xml.append(u'   </Borders>')
    xml.append(u'  </Style>')
    # Match Cell Style (Green)
    xml.append(u'  <Style ss:ID="MatchCell">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="10" ss:Color="#276A3C"/>')
    xml.append(u'   <Interior ss:Color="#E2EFDA" ss:Pattern="Solid"/>')
    xml.append(u'   <Alignment ss:Horizontal="Center" ss:Vertical="Center"/>')
    xml.append(u'   <Borders>')
    xml.append(u'    <Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#E2EFDA"/>')
    xml.append(u'    <Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#E2EFDA"/>')
    xml.append(u'   </Borders>')
    xml.append(u'  </Style>')
    # Mismatch Status Badge Style
    xml.append(u'  <Style ss:ID="StatusMismatch">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="10" ss:Bold="1" ss:Color="#C00000"/>')
    xml.append(u'   <Alignment ss:Horizontal="Center" ss:Vertical="Center"/>')
    xml.append(u'  </Style>')
    # Match Status Badge Style
    xml.append(u'  <Style ss:ID="StatusMatch">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="10" ss:Color="#385723"/>')
    xml.append(u'   <Alignment ss:Horizontal="Center" ss:Vertical="Center"/>')
    xml.append(u'  </Style>')
    xml.append(u' </Styles>')

    # Pre-collect level info for each template
    tpl_level_data = {}
    for t_name in selected_templates:
        tpl_obj = tpl_dict[t_name]
        tpl_level_data[t_name] = collect_template_level_info(doc, tpl_obj)

    # -------------------------------------------------------------
    # Worksheet 1: 視圖樣板動態白名單與樓層總覽 (參考 TemplateLevelManager 設計)
    # -------------------------------------------------------------
    xml.append(u' <Worksheet ss:Name="樣板動態白名單總覽">')
    xml.append(u'  <Table ss:ExpandedColumnCount="8" ss:DefaultRowHeight="22">')
    xml.append(u'   <Column ss:Width="100"/>') # 樣板標籤 (樣板 A...)
    xml.append(u'   <Column ss:Width="220"/>') # 樣板名稱
    xml.append(u'   <Column ss:Width="130"/>') # 領域
    xml.append(u'   <Column ss:Width="130"/>') # 類型
    xml.append(u'   <Column ss:Width="100"/>') # 套用視圖數
    xml.append(u'   <Column ss:Width="300"/>') # 保留顯示樓層 (白名單)
    xml.append(u'   <Column ss:Width="100"/>') # 隱藏樓層數
    xml.append(u'   <Column ss:Width="100"/>') # 總樓層數

    xml.append(u'   <Row ss:Height="30"><Cell ss:StyleID="Title"><Data ss:Type="String">視圖樣板動態白名單與樓層管理總覽</Data></Cell></Row>')
    xml.append(u'   <Row><Cell ss:StyleID="Meta"><Data ss:Type="String">專案名稱：' + xml_escape(project_name) + u'</Data></Cell></Row>')
    xml.append(u'   <Row><Cell ss:StyleID="Meta"><Data ss:Type="String">產出時間：' + xml_escape(now_str) + u'</Data></Cell></Row>')
    xml.append(u'   <Row></Row>')

    # Statistics Cards
    xml.append(u'   <Row ss:Height="24">')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">樣板標籤</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">選擇視圖樣板</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">領域 (Discipline)</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">視圖類型 (ViewType)</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">套用視圖數</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">保留顯示樓層 (白名單)</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">隱藏樓層數</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">總樓層數</Data></Cell>')
    xml.append(u'   </Row>')

    labels = [chr(65 + idx) for idx in range(len(selected_templates))] # A, B, C...
    for i, t_name in enumerate(selected_templates):
        tab_label = u"樣板 " + labels[i]
        tpl_obj = tpl_dict[t_name]
        lvl_info = tpl_level_data[t_name]
        
        # Get Discipline safely
        try:
            disc_str = tpl_obj.Discipline.ToString()
        except Exception:
            disc_str = u"N/A"
            
        # Get ViewType
        vtype_str = tpl_obj.ViewType.ToString()
        
        # Format whitelist levels
        wl_str = u", ".join(lvl_info["visible_levels"]) if lvl_info["visible_levels"] else u"(全隱藏)"

        xml.append(u'   <Row ss:Height="26">')
        xml.append(u'    <Cell ss:StyleID="TabBadge"><Data ss:Type="String">' + xml_escape(tab_label) + u'</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + xml_escape(t_name) + u'</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + xml_escape(disc_str) + u'</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + xml_escape(vtype_str) + u'</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + unicode(lvl_info["view_count"]) + u' 張視圖</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="WhitelistCell"><Data ss:Type="String">' + xml_escape(wl_str) + u'</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + unicode(len(lvl_info["hidden_levels"])) + u'</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + unicode(lvl_info["total_levels"]) + u'</Data></Cell>')
        xml.append(u'   </Row>')

    xml.append(u'   <Row></Row>')
    xml.append(u'   <Row><Cell ss:StyleID="Meta"><Data ss:Type="String">💡 提示：比較矩陣細項與差異高亮請參考「樣板矩陣對照表」與「僅顯示差異項」分頁。</Data></Cell></Row>')
    xml.append(u'  </Table>')
    xml.append(u' </Worksheet>')

    # -------------------------------------------------------------
    # Individual Worksheets for Each Template (樣板 A, 樣板 B, 樣板 C...)
    # -------------------------------------------------------------
    for i, t_name in enumerate(selected_templates):
        tab_name = u"樣板 " + labels[i] + u" 明細"
        tpl_obj = tpl_dict[t_name]
        lvl_info = tpl_level_data[t_name]

        xml.append(u' <Worksheet ss:Name="' + xml_escape(tab_name) + u'">')
        xml.append(u'  <Table ss:ExpandedColumnCount="4" ss:DefaultRowHeight="20">')
        xml.append(u'   <Column ss:Width="200"/>')
        xml.append(u'   <Column ss:Width="250"/>')
        xml.append(u'   <Column ss:Width="100"/>')
        
        xml.append(u'   <Row ss:Height="26"><Cell ss:StyleID="Title"><Data ss:Type="String">樣板 ' + labels[i] + u'：' + xml_escape(t_name) + u'</Data></Cell></Row>')
        xml.append(u'   <Row><Cell ss:StyleID="Meta"><Data ss:Type="String">視圖類型：' + xml_escape(tpl_obj.ViewType.ToString()) + u'</Data></Cell></Row>')
        xml.append(u'   <Row></Row>')
        
        # Level Whitelist Detail Section
        xml.append(u'   <Row ss:Height="24">')
        xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">樓層名稱 (Level)</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">白名單狀態 (Visibility)</Data></Cell>')
        xml.append(u'   </Row>')

        for lvl_name in lvl_info["all_levels"]:
            is_vis = lvl_name in lvl_info["visible_levels"]
            status_str = u"☑ 保留顯示 (白名單)" if is_vis else u"☐ 隱藏 (Off)"
            cell_st = u"MatchCell" if is_vis else u"Normal"
            
            xml.append(u'   <Row>')
            xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + xml_escape(lvl_name) + u'</Data></Cell>')
            xml.append(u'    <Cell ss:StyleID="' + cell_st + u'"><Data ss:Type="String">' + xml_escape(status_str) + u'</Data></Cell>')
            xml.append(u'   </Row>')
            
        xml.append(u'  </Table>')
        xml.append(u' </Worksheet>')

    # -------------------------------------------------------------
    # Helper to build matrix worksheets
    # -------------------------------------------------------------
    def build_matrix_sheet(sheet_name, data_list):
        xml.append(u' <Worksheet ss:Name="' + xml_escape(sheet_name) + u'">')
        col_count = len(selected_templates) + 3
        xml.append(u'  <Table ss:ExpandedColumnCount="' + unicode(col_count) + u'" ss:DefaultRowHeight="20">')
        
        # Column widths
        xml.append(u'   <Column ss:Width="160"/>') # 分組
        xml.append(u'   <Column ss:Width="200"/>') # 設定名稱
        for _ in selected_templates:
            xml.append(u'   <Column ss:Width="140"/>')
        xml.append(u'   <Column ss:Width="130"/>') # 比對狀態

        # Header Row
        xml.append(u'   <Row ss:Height="26">')
        xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">分組類別</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">設定項目 / 類別名稱</Data></Cell>')
        for idx, t_name in enumerate(selected_templates):
            lbl = u"樣板 " + labels[idx] + u"\n(" + t_name + u")"
            xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">' + xml_escape(lbl) + u'</Data></Cell>')
        xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">比對結果</Data></Cell>')
        xml.append(u'   </Row>')

        # Data Rows
        cur_grp = None
        for grp, item, vals, is_diff in data_list:
            # Group separator header
            if grp != cur_grp:
                cur_grp = grp
                xml.append(u'   <Row ss:Height="22">')
                xml.append(u'    <Cell ss:MergeAcross="' + unicode(col_count - 1) + u'" ss:StyleID="GroupHeader"><Data ss:Type="String">▶ [' + xml_escape(cur_grp) + u']</Data></Cell>')
                xml.append(u'   </Row>')

            xml.append(u'   <Row ss:OutlineLevel="1">')
            xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + xml_escape(grp) + u'</Data></Cell>')
            xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + xml_escape(item) + u'</Data></Cell>')
            
            cell_style = u"MismatchCell" if is_diff else u"MatchCell"
            for val in vals:
                xml.append(u'    <Cell ss:StyleID="' + cell_style + u'"><Data ss:Type="String">' + xml_escape(val) + u'</Data></Cell>')
            
            status_text = u"⚠️ 存在差異" if is_diff else u"✔️ 一致"
            status_style = u"StatusMismatch" if is_diff else u"StatusMatch"
            xml.append(u'    <Cell ss:StyleID="' + status_style + u'"><Data ss:Type="String">' + xml_escape(status_text) + u'</Data></Cell>')
            xml.append(u'   </Row>')

        xml.append(u'  </Table>')
        xml.append(u'  <WorksheetOptions xmlns="urn:schemas-microsoft-com:office:excel">')
        xml.append(u'   <FreezePanes/>')
        xml.append(u'   <FrozenNoSplit/>')
        xml.append(u'   <SplitHorizontal>1</SplitHorizontal>')
        xml.append(u'   <TopRowBottomPane>1</TopRowBottomPane>')
        xml.append(u'   <ActivePane>2</ActivePane>')
        xml.append(u'  </WorksheetOptions>')
        xml.append(u' </Worksheet>')

    # Worksheet: 樣板比較矩陣 (Matrix)
    build_matrix_sheet(u"樣板矩陣對照表", matrix_data)

    # Worksheet: 僅顯示差異項 (Differences Only)
    build_matrix_sheet(u"僅顯示差異項", diff_data)

    xml.append(u'</Workbook>')
    return u"\n".join(xml)


def main():
    doc = revit.doc

    all_views = FilteredElementCollector(doc).OfClass(View).ToElements()
    templates = [v for v in all_views if v.IsTemplate]

    if len(templates) < 2:
        forms.alert("⚠️ 模型中的視圖樣板少於 2 個，無法進行比較！", title="視圖樣板比較器")
        return

    temp_dict = {t.Name: t for t in templates}
    temp_names = sorted(temp_dict.keys())

    # 建立標示視圖類型 [ViewType] 的選單，避免平面與剖面誤選或屬性不合
    display_items = []
    item_map = {}
    for name in temp_names:
        tpl = temp_dict[name]
        try:
            vtype = tpl.ViewType.ToString()
        except Exception:
            vtype = "View"
        label = "[{}] {}".format(vtype, name)
        display_items.append(label)
        item_map[label] = name

    # 多樣板選擇機制
    sel_labels = forms.SelectFromList.show(
        display_items,
        title="請選擇要比對的視圖樣板（可複選 2 個以上，已標示 [視圖類型]）",
        multiselect=True,
        width=540,
        height=750
    )

    if not sel_labels or len(sel_labels) < 2:
        forms.alert("⚠️ 請至少選擇 2 個視圖樣板進行交叉比對！", title="視圖樣板比較器")
        return

    sel_templates = [item_map[lbl] for lbl in sel_labels]

    tpl_objs = [temp_dict[name] for name in sel_templates]

    matrix_data = []

    # 1. 基本樣板屬性比對
    # Scale
    scales = []
    for t in tpl_objs:
        try:
            scales.append("1:{}".format(t.Scale))
        except Exception:
            scales.append("N/A")
    if any(s != "N/A" for s in scales):
        matrix_data.append(("基本樣板屬性", "視圖比例 (Scale)", scales, len(set(scales)) > 1))

    # DetailLevel
    details = []
    for t in tpl_objs:
        try:
            details.append(t.DetailLevel.ToString())
        except Exception:
            details.append("N/A")
    if any(d != "N/A" for d in details):
        matrix_data.append(("基本樣板屬性", "詳細程度 (Detail Level)", details, len(set(details)) > 1))

    # DisplayStyle
    styles = []
    for t in tpl_objs:
        try:
            styles.append(t.DisplayStyle.ToString())
        except Exception:
            styles.append("N/A")
    if any(st != "N/A" for st in styles):
        matrix_data.append(("基本樣板屬性", "視覺樣式 (Display Style)", styles, len(set(styles)) > 1))

    # Discipline
    disciplines = []
    for t in tpl_objs:
        try:
            disciplines.append(t.Discipline.ToString())
        except Exception:
            disciplines.append("N/A")
    if any(disp != "N/A" for disp in disciplines):
        matrix_data.append(("基本樣板屬性", "專業領域 (Discipline)", disciplines, len(set(disciplines)) > 1))

    # 2. 類別可見性比對
    categories = doc.Settings.Categories
    for cat in sorted(categories, key=lambda c: c.Name):
        if not cat.AllowsVisibilityControl:
            continue
        try:
            # 排除外部 CAD/DWG 匯入圖檔（原生品類 Id 必小於 0）
            try:
                id_val = cat.Id.Value if hasattr(cat.Id, "Value") else cat.Id.IntegerValue
            except Exception:
                id_val = -1
            if id_val > 0 and cat.Parent is None:
                continue

            cat_type = cat.CategoryType.ToString()
            vis_list = []
            for tpl in tpl_objs:
                hid = tpl.GetCategoryHidden(cat.Id)
                vis_list.append("隱藏 (Off)" if hid else "顯示 (On)")
            
            is_diff = (len(set(vis_list)) > 1)
            matrix_data.append(("類別可見性 ({})".format(cat_type), cat.Name, vis_list, is_diff))
        except Exception:
            pass

    # 篩選出純差異資料集
    diff_data = [row for row in matrix_data if row[3]]

    # 螢幕畫面輸出 (pyRevit markdown)
    output = script.get_output()
    output.print_md("# 📊 多樣板比較矩陣報告 (View Template Matrix Report)")
    output.print_md("**比較樣板標的**: `{}`".format("`, `".join(sel_templates)))
    output.print_md("---")

    if not diff_data:
        output.print_md("### 🎉 選定的 {} 個視圖樣板設定 100% 完全相同！".format(len(sel_templates)))
    else:
        output.print_md("### ⚠️ 發現 {} 項設定存在跨樣板差異（共檢查 {} 項）：".format(len(diff_data), len(matrix_data)))
        
        # 建立畫面表格
        table_headers = ["分組類別", "設定項目"] + sel_templates + ["結果"]
        table_rows = []
        for grp, item, vals, is_diff in diff_data:
            res_str = "⚠️ 差異" if is_diff else "✔️ 一致"
            table_rows.append([grp, item] + vals + [res_str])
        
        output.print_table(table_data=table_rows, columns=table_headers)

    # -------------------------------------------------------------
    # 導出 1: 精美 Excel 報告 (.xls) - 直接寫入桌面以便於開啟
    # -------------------------------------------------------------
    proj_title = doc.Title if doc.Title else "Revit Project"
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    xls_filename = "視圖樣板比較表_{}".format(timestamp)
    
    # 取得使用者桌面路徑
    desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
    if not os.path.exists(desktop_path):
        desktop_path = script.get_document_data_file("", "")
        
    xls_path = os.path.join(desktop_path, xls_filename + ".xls")
    csv_path = os.path.join(desktop_path, xls_filename + ".csv")

    xls_content = generate_spreadsheetml_xls(doc, proj_title, sel_templates, temp_dict, matrix_data, diff_data)
    with open(xls_path, "wb") as f:
        f.write(xls_content.encode("utf-8"))

    output.print_md("📁 **簡報級 Excel 報告 (.xls) 已成功導出至【桌面】：**")
    output.print_md("`{}`".format(xls_path))

    # 導出 2: 標準 CSV 矩陣檔 (.csv)
    with open(csv_path, "w") as f:
        writer = csv.writer(f)
        writer.writerow(["Group", "Item"] + sel_templates + ["Result"])
        for grp, item, vals, is_diff in matrix_data:
            res_str = "Mismatch" if is_diff else "Match"
            writer.writerow([grp, item] + vals + [res_str])

    output.print_md("📁 **標準 CSV 矩陣檔 (.csv) 已導出至：** `{}`".format(csv_path))

    # 提示使用者並提供直接開啟 Excel / 開啟桌面資料夾選項
    ask_act = forms.alert(
        "✅ 簡報級 Excel 比較報告已成功匯出至【桌面】！\n\n檔名：" + xls_filename + ".xls\n路徑：" + xls_path + "\n\n請選擇您接下來要執行的操作：",
        title="Excel 匯出成功",
        options=["🟢 1. 綠色按鈕：立即在 Excel 中開啟報告", "📁 2. 開啟桌面資料夾", "📄 3. 自動建立 Revit Drafting View", "❌ 4. 關閉"]
    )

    if ask_act and ask_act.startswith("🟢"):
        try:
            os.startfile(xls_path)
        except Exception as ex:
            forms.alert("無法自動開啟 Excel，請直接至桌面開啟檔案：\n" + str(ex))
    elif ask_act and ask_act.startswith("📁"):
        try:
            os.system('explorer /select,"' + xls_path + '"')
        except Exception:
            pass
    elif ask_act and ask_act.startswith("📄"):
        vft_col = FilteredElementCollector(doc).OfClass(ViewFamilyType).ToElements()
        dv_types = [vt for vt in vft_col if vt.ViewFamily == ViewFamily.Drafting]
        
        if dv_types:
            t = Transaction(doc, "建立樣板矩陣差異對照圖面")
            t.Start()
            
            new_dv = ViewDrafting.Create(doc, dv_types[0].Id)
            dv_name = "視圖樣板矩陣比較_{}".format(timestamp[:13])
            new_dv.Name = dv_name
            
            lines = [
                "==================================================",
                "  多樣板比較矩陣報告 (View Template Matrix)",
                "  選定樣板: " + ", ".join(sel_templates),
                "==================================================",
                ""
            ]
            if not diff_data:
                lines.append("【結果】選定之樣板設定 100% 完全相同，無差異。")
            else:
                lines.append("【差異項統計】共發現 " + str(len(diff_data)) + " 項跨樣板差異：\n")
                cur_grp = ""
                for grp, item, vals, is_diff in diff_data:
                    if grp != cur_grp:
                        cur_grp = grp
                        lines.append("\n▶ [" + cur_grp + "]")
                    val_str = " | ".join([sel_templates[i] + ":" + vals[i] for i in range(len(vals))])
                    lines.append("  - " + item + " => " + val_str)
                    
            full_text = "\n".join(lines)
            
            tn_opts = TextNoteOptions()
            tn_opts.TypeId = doc.GetDefaultElementTypeId(ElementTypeGroup.TextNoteType)
            TextNote.Create(doc, new_dv.Id, XYZ(0, 0, 0), full_text, tn_opts)
            
            t.Commit()
            revit.active_view = new_dv
            forms.alert("✅ 已成功新建繪圖視圖：[{}]".format(dv_name), title="視圖建立成功")

if __name__ == "__main__":
    main()
