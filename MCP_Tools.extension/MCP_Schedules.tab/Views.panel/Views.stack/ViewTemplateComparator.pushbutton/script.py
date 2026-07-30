# -*- coding: utf-8 -*-
__title__  = "樣板比較器"
__doc__    = "比較多個視圖樣板之設定差異，可導出簡報級 Excel 矩陣報告 (.xls/.csv) 並開立 Drafting View 圖面說明"

import os
import csv
import datetime
from Autodesk.Revit.DB import (
    FilteredElementCollector, View, ViewDrafting, ViewFamilyType, ViewFamily,
    Transaction, TextNote, TextNoteOptions, ElementTypeGroup, XYZ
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

def generate_spreadsheetml_xls(project_name, selected_templates, matrix_data, diff_data):
    """
    生成相容於 Microsoft Excel 的 SpreadsheetML (.xls) 檔案，包含精美顏色樣式與多工作表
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
    # Normal Cell
    xml.append(u'  <Style ss:ID="Normal">')
    xml.append(u'   <Font ss:FontName="Microsoft JhengHei" ss:Size="10" ss:Color="#000000"/>')
    xml.append(u'   <Alignment ss:Vertical="Center"/>')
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

    # -------------------------------------------------------------
    # Worksheet 1: 執行摘要 (Executive Summary)
    # -------------------------------------------------------------
    xml.append(u' <Worksheet ss:Name="執行摘要">')
    xml.append(u'  <Table ss:ExpandedColumnCount="5" ss:DefaultRowHeight="20">')
    xml.append(u'   <Column ss:Width="160"/>')
    xml.append(u'   <Column ss:Width="250"/>')
    
    xml.append(u'   <Row ss:Height="30"><Cell ss:StyleID="Title"><Data ss:Type="String">視圖樣板多樣板比較摘要報告</Data></Cell></Row>')
    xml.append(u'   <Row><Cell ss:StyleID="Meta"><Data ss:Type="String">專案名稱：' + xml_escape(project_name) + u'</Data></Cell></Row>')
    xml.append(u'   <Row><Cell ss:StyleID="Meta"><Data ss:Type="String">產出時間：' + xml_escape(now_str) + u'</Data></Cell></Row>')
    xml.append(u'   <Row></Row>')
    
    xml.append(u'   <Row ss:Height="24">')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">統計指標</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">數值 / 詳細資訊</Data></Cell>')
    xml.append(u'   </Row>')
    
    xml.append(u'   <Row>')
    xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">比較樣板數量</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + unicode(len(selected_templates)) + u' 個樣板</Data></Cell>')
    xml.append(u'   </Row>')
    
    xml.append(u'   <Row>')
    xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">涵蓋樣板清單</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + xml_escape(u", ".join(selected_templates)) + u'</Data></Cell>')
    xml.append(u'   </Row>')
    
    xml.append(u'   <Row>')
    xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">總檢查項目數</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">' + unicode(len(matrix_data)) + u' 項設定</Data></Cell>')
    xml.append(u'   </Row>')
    
    xml.append(u'   <Row>')
    xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">全體一致項目數</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="StatusMatch"><Data ss:Type="String">' + unicode(len(matrix_data) - len(diff_data)) + u' 項 (100% 相同)</Data></Cell>')
    xml.append(u'   </Row>')

    xml.append(u'   <Row>')
    xml.append(u'    <Cell ss:StyleID="Normal"><Data ss:Type="String">存在差異項目數</Data></Cell>')
    xml.append(u'    <Cell ss:StyleID="StatusMismatch"><Data ss:Type="String">' + unicode(len(diff_data)) + u' 項 ⚠️</Data></Cell>')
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
        for t_name in selected_templates:
            xml.append(u'    <Cell ss:StyleID="Header"><Data ss:Type="String">' + xml_escape(t_name) + u'</Data></Cell>')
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

            xml.append(u'   <Row>')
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
        xml.append(u' </Worksheet>')

    # Worksheet 2: 樣板比較矩陣 (Matrix)
    build_matrix_sheet(u"樣板矩陣對照表", matrix_data)

    # Worksheet 3: 僅顯示差異項 (Differences Only)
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

    # 多樣板選擇機制
    sel_templates = forms.SelectFromList.show(
        temp_names,
        title="請選擇要比對的視圖樣板（可複選 2 個以上）",
        multiselect=True
    )

    if not sel_templates or len(sel_templates) < 2:
        forms.alert("⚠️ 請至少選擇 2 個視圖樣板進行交叉比對！", title="視圖樣板比較器")
        return

    tpl_objs = [temp_dict[name] for name in sel_templates]

    matrix_data = []

    # 1. 基本樣板屬性比對
    # Scale
    scales = ["1:{}".format(t.Scale) for t in tpl_objs]
    matrix_data.append(("基本樣板屬性", "視圖比例 (Scale)", scales, len(set(scales)) > 1))

    # DetailLevel
    details = [t.DetailLevel.ToString() for t in tpl_objs]
    matrix_data.append(("基本樣板屬性", "詳細程度 (Detail Level)", details, len(set(details)) > 1))

    # DisplayStyle
    styles = [t.DisplayStyle.ToString() for t in tpl_objs]
    matrix_data.append(("基本樣板屬性", "視覺樣式 (Display Style)", styles, len(set(styles)) > 1))

    # Discipline
    disciplines = [t.Discipline.ToString() for t in tpl_objs]
    matrix_data.append(("基本樣板屬性", "專業領域 (Discipline)", disciplines, len(set(disciplines)) > 1))

    # 2. 類別可見性比對
    categories = doc.Settings.Categories
    for cat in sorted(categories, key=lambda c: c.Name):
        if not cat.AllowsVisibilityControl:
            continue
        try:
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
    # 導出 1: 精美 Excel 報告 (.xls)
    # -------------------------------------------------------------
    proj_title = doc.Title if doc.Title else "Revit Project"
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    xls_filename = "Template_Matrix_{}".format(timestamp)
    xls_path = script.get_document_data_file(xls_filename, "xls")

    xls_content = generate_spreadsheetml_xls(proj_title, sel_templates, matrix_data, diff_data)
    with open(xls_path, "wb") as f:
        f.write(xls_content.encode("utf-8"))

    output.print_md("📁 **簡報級 Excel 報告 (.xls) 已自動導出至：** `{}`".format(xls_path))

    # -------------------------------------------------------------
    # 導出 2: 標準 CSV 矩陣檔 (.csv)
    # -------------------------------------------------------------
    csv_filename = "Template_Matrix_{}".format(timestamp)
    csv_path = script.get_document_data_file(csv_filename, "csv")
    with open(csv_path, "w") as f:
        writer = csv.writer(f)
        writer.writerow(["Group", "Item"] + sel_templates + ["Result"])
        for grp, item, vals, is_diff in matrix_data:
            res_str = "Mismatch" if is_diff else "Match"
            writer.writerow([grp, item] + vals + [res_str])

    output.print_md("📁 **標準 CSV 矩陣檔 (.csv) 已導出至：** `{}`".format(csv_path))

    # -------------------------------------------------------------
    # 導出 3: Revit 繪圖視圖 (Drafting View)
    # -------------------------------------------------------------
    ask_dv = forms.alert(
        "簡報級 Excel 矩陣報告已匯出！\n\n是否於 Revit 中自動開一張繪圖視圖 (Drafting View) 並產出對照說明文字？",
        options=["YES - 建立 Drafting View", "NO - 僅觀看螢幕報告與 Excel"]
    )

    if ask_dv == "YES - 建立 Drafting View":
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
