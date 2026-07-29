# -*- coding: utf-8 -*-
__title__  = "三切標頭"
__doc__    = "剖面與立面視圖之樓層標頭三切切換 (1:關右, 2:關左, 3:全關, 4:全開復原)"

from Autodesk.Revit.DB import FilteredElementCollector, Level, DatumEnds, Transaction
from pyrevit import revit, script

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
    state_key = "view_state_{}".format(active_view.Id.IntegerValue)
    current_state = config.get_option(state_key, 0)

    # 循環切換: 0 -> 1 -> 2 -> 3 -> 0
    # 1: 關右 (End1 Off), 開左 (End0 On)
    # 2: 關左 (End0 Off), 開右 (End1 On)
    # 3: 兩側全關 (End0 Off, End1 Off)
    # 0: 兩側全開 (End0 On, End1 On)
    next_state = (current_state + 1) % 4

    t = Transaction(doc, "三切切換樓層標頭 (State {})".format(next_state))
    t.Start()

    for lvl in levels:
        try:
            if next_state == 1:
                lvl.HideBubbleInView(DatumEnds.End1, active_view)
                lvl.ShowBubbleInView(DatumEnds.End0, active_view)
            elif next_state == 2:
                lvl.HideBubbleInView(DatumEnds.End0, active_view)
                lvl.ShowBubbleInView(DatumEnds.End1, active_view)
            elif next_state == 3:
                lvl.HideBubbleInView(DatumEnds.End0, active_view)
                lvl.HideBubbleInView(DatumEnds.End1, active_view)
            else:
                lvl.ShowBubbleInView(DatumEnds.End0, active_view)
                lvl.ShowBubbleInView(DatumEnds.End1, active_view)
        except Exception:
            pass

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

if __name__ == "__main__":
    main()
