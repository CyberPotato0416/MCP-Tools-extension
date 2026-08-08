# -*- coding: utf-8 -*-
__title__  = "三切標頭"
__doc__    = "剖面與立面視圖之樓層標頭三切切換 (1:關右, 2:關左, 3:全關, 0:全開復原)"

from Autodesk.Revit.DB import FilteredElementCollector, Level, DatumEnds, DatumExtentType, Transaction, BuiltInParameter, ElementId
from pyrevit import revit, script

def get_left_right_ends(lvl, active_view):
    """
    透過 2D/3D 幾何端點在視圖畫面 (RightDirection) 上的點積投影，
    精準判斷何者為畫面的左端 (left_end) 與右端 (right_end)。
    """
    curves = None
    try:
        curves = lvl.GetCurvesInView(DatumExtentType._2D, active_view)
    except Exception:
        pass
        
    if not curves or len(curves) == 0:
        try:
            curves = lvl.GetCurvesInView(DatumExtentType._3D, active_view)
        except Exception:
            pass

    if curves and len(curves) > 0:
        try:
            curve = curves[0]
            p0 = curve.GetEndPoint(0)
            p1 = curve.GetEndPoint(1)
            right_dir = active_view.RightDirection
            
            dot0 = p0.DotProduct(right_dir)
            dot1 = p1.DotProduct(right_dir)
            
            if dot0 <= dot1:
                return DatumEnds.End0, DatumEnds.End1
            else:
                return DatumEnds.End1, DatumEnds.End0
        except Exception:
            pass
            
    # 備用降級：若取不到幾何則預設 End0=左, End1=右
    return DatumEnds.End0, DatumEnds.End1

def ensure_2d_extent(lvl, active_view):
    """
    若樓層未綁定範圍框且處於 3D 範圍狀態，嘗試轉換為 2D 範圍模式。
    """
    try:
        if lvl.GetDatumExtentType(DatumEnds.End0, active_view) == DatumExtentType._3D:
            lvl.SetDatumExtentType(DatumEnds.End0, active_view, DatumExtentType._2D)
    except Exception:
        pass
    try:
        if lvl.GetDatumExtentType(DatumEnds.End1, active_view) == DatumExtentType._3D:
            lvl.SetDatumExtentType(DatumEnds.End1, active_view, DatumExtentType._2D)
    except Exception:
        pass

def main():
    doc = revit.doc
    active_view = revit.active_view

    if active_view.ViewType.ToString() not in ["Section", "Elevation"]:
        script.get_output().print_md("⚠️ **請在剖面視圖 (Section) 或立面視圖 (Elevation) 中執行此工具！**")
        return

    levels = FilteredElementCollector(doc, active_view.Id).OfClass(Level).ToElements()

    if not levels:
        script.get_output().print_md("⚠️ **當前視圖中未搜尋到任何樓層 (Level) 標註！**")
        return

    config = script.get_config("LevelBubbleToggleState")
    state_key = "view_state_{}".format(active_view.Id.Value)
    current_state = config.get_option(state_key, 0)

    # 循環切換: 0 -> 1 -> 2 -> 3 -> 0
    # 1: 關閉畫面右側 (開左關右)
    # 2: 關閉畫面左側 (開右關左)
    # 3: 兩側全關
    # 0: 兩側全開復原
    next_state = (current_state + 1) % 4

    t = Transaction(doc, "三切切換樓層標頭 (State {})".format(next_state))
    t.Start()

    other_failed_levels = []

    for lvl in levels:
        try:
            ensure_2d_extent(lvl, active_view)
            left_end, right_end = get_left_right_ends(lvl, active_view)
            
            if next_state == 1:
                lvl.HideBubbleInView(right_end, active_view)
                lvl.ShowBubbleInView(left_end, active_view)
            elif next_state == 2:
                lvl.HideBubbleInView(left_end, active_view)
                lvl.ShowBubbleInView(right_end, active_view)
            elif next_state == 3:
                lvl.HideBubbleInView(DatumEnds.End0, active_view)
                lvl.HideBubbleInView(DatumEnds.End1, active_view)
            else:
                lvl.ShowBubbleInView(DatumEnds.End0, active_view)
                lvl.ShowBubbleInView(DatumEnds.End1, active_view)
        except Exception as ex:
            other_failed_levels.append("{} ({})".format(lvl.Name, str(ex)))

    t.Commit()

    config.set_option(state_key, next_state)
    script.save_config()

    state_names = {
        1: "👉 已關閉所有【右側】樓層標頭 (開左關右)",
        2: "👈 已關閉所有【左側】樓層標頭 (開右關左)",
        3: "🚫 已關閉所有【左右兩側】樓層標頭 (全關)",
        0: "✅ 已開啟所有【左右兩側】樓層標頭 (全開復原)"
    }

    print(state_names[next_state])
        
    if other_failed_levels:
        print("\n⚠️ **其他失敗樓層：**")
        for f in other_failed_levels:
            print(" - " + f)

if __name__ == "__main__":
    main()

