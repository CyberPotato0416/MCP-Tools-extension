# -*- coding: utf-8 -*-
__title__  = "樣板比較器"
__doc__    = "比較兩種目標視圖樣板之設定差異，可導出 CSV 並開立 Drafting View 圖面說明"

import csv
from Autodesk.Revit.DB import (
    FilteredElementCollector, View, ViewDrafting, ViewFamilyType, ViewFamily,
    Transaction, TextNote, TextNoteOptions, ElementTypeGroup, XYZ
)
from pyrevit import revit, script, forms

def main():
    doc = revit.doc

    all_views = FilteredElementCollector(doc).OfClass(View).ToElements()
    templates = [v for v in all_views if v.IsTemplate]

    if len(templates) < 2:
        forms.alert("⚠️ 模型中的視圖樣板少於 2 個，無法進行比較！", title="視圖樣板比較器")
        return

    temp_dict = {t.Name: t for t in templates}
    temp_names = sorted(temp_dict.keys())

    sel_a = forms.SelectFromList.show(temp_names, title="請選擇【第一個視圖樣板 (樣板 A)】", multiselect=False)
    if not sel_a:
        return

    rem_names = [n for n in temp_names if n != sel_a]
    sel_b = forms.SelectFromList.show(rem_names, title="請選擇【第二個視圖樣板 (樣板 B)】", multiselect=False)
    if not sel_b:
        return

    tpl_a = temp_dict[sel_a]
    tpl_b = temp_dict[sel_b]

    diffs = []

    if tpl_a.Scale != tpl_b.Scale:
        diffs.append(("基本樣板屬性", "視圖比例 (Scale)", "1:{}".format(tpl_a.Scale), "1:{}".format(tpl_b.Scale)))

    if tpl_a.DetailLevel.ToString() != tpl_b.DetailLevel.ToString():
        diffs.append(("基本樣板屬性", "詳細程度 (Detail Level)", tpl_a.DetailLevel.ToString(), tpl_b.DetailLevel.ToString()))

    if tpl_a.DisplayStyle.ToString() != tpl_b.DisplayStyle.ToString():
        diffs.append(("基本樣板屬性", "視覺樣式 (Display Style)", tpl_a.DisplayStyle.ToString(), tpl_b.DisplayStyle.ToString()))

    categories = doc.Settings.Categories
    for cat in categories:
        if not cat.AllowsVisibilityControl:
            continue
        try:
            hid_a = tpl_a.GetCategoryHidden(cat.Id)
            hid_b = tpl_b.GetCategoryHidden(cat.Id)
            if hid_a != hid_b:
                cat_type = cat.CategoryType.ToString()
                status_a = "隱藏 (Off)" if hid_a else "顯示 (On)"
                status_b = "隱藏 (Off)" if hid_b else "顯示 (On)"
                diffs.append(("類別可見性 ({})".format(cat_type), cat.Name, status_a, status_b))
        except Exception:
            pass

    output = script.get_output()
    output.print_md("# 📊 視圖樣板比較對照報告")
    output.print_md("**樣板 A**: `{}` vs **樣板 B**: `{}`".format(sel_a, sel_b))

    if not diffs:
        output.print_md("### 🎉 兩視圖樣板設定 100% 完全相同！")
    else:
        output.print_md("### ⚠️ 發現 {} 項設定差異：".format(len(diffs)))
        output.print_table(table_data=diffs, columns=["分組類別", "設定項目 / 類別名稱", sel_a, sel_b])

    csv_path = script.get_document_data_file("Template_Compare_{}_vs_{}".format(
        sel_a.replace(" ", "_"), sel_b.replace(" ", "_")
    ), "csv")

    with open(csv_path, "w") as f:
        writer = csv.writer(f)
        writer.writerow(["Group", "Item/Category", sel_a, sel_b])
        for row in diffs:
            writer.writerow(row)

    output.print_md("📁 **CSV 報告已自動導出至：** `{}`".format(csv_path))

    ask_dv = forms.alert("是否於 Revit 中自動開一張繪圖視圖 (Drafting View) 並產出對照說明文字？",
                         options=["YES - 建立 Drafting View", "NO - 僅觀看螢幕報告"])

    if ask_dv == "YES - 建立 Drafting View":
        vft_col = FilteredElementCollector(doc).OfClass(ViewFamilyType).ToElements()
        dv_types = [vt for vt in vft_col if vt.ViewFamily == ViewFamily.Drafting]
        
        if dv_types:
            t = Transaction(doc, "建立樣板差異對照圖面")
            t.Start()
            
            new_dv = ViewDrafting.Create(doc, dv_types[0].Id)
            new_dv.Name = "視圖樣板比較表_{}_vs_{}".format(sel_a[:10], sel_b[:10])
            
            lines = [
                "==================================================",
                "  視圖樣板比較報告 (View Template Comparison)",
                "  樣板 A: " + sel_a,
                "  樣板 B: " + sel_b,
                "==================================================",
                ""
            ]
            if not diffs:
                lines.append("【結果】兩視圖樣板設定完全相同，無差異。")
            else:
                lines.append("【差異項統計】共計 " + str(len(diffs)) + " 項差異：\n")
                cur_grp = ""
                for grp, item, val_a, val_b in diffs:
                    if grp != cur_grp:
                        cur_grp = grp
                        lines.append("\n▶ [" + cur_grp + "]")
                    lines.append("  - " + item + " => A: " + val_a + " | B: " + val_b)
                    
            full_text = "\n".join(lines)
            
            tn_opts = TextNoteOptions()
            tn_opts.TypeId = doc.GetDefaultElementTypeId(ElementTypeGroup.TextNoteType)
            TextNote.Create(doc, new_dv.Id, XYZ(0, 0, 0), full_text, tn_opts)
            
            t.Commit()
            revit.active_view = new_dv
            forms.alert("✅ 已成功新建繪圖視圖：[{}]".format(new_dv.Name), title="視圖建立成功")

if __name__ == "__main__":
    main()
