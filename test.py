from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(sys.executable).parents[1]))
from PySide6.QtCore import Qt,QPoint,QPointF,QSignalBlocker
from PySide6.QtGui import QPixmap,QWheelEvent
from PySide6.QtWidgets import QApplication
from kc_scale.window import Window
app=QApplication([])
def wheel(widget,delta,pos):
    event=QWheelEvent(pos,widget.mapToGlobal(pos),QPoint(),QPoint(0,delta),Qt.NoButton,Qt.NoModifier,Qt.ScrollPhase.NoScrollPhase,False)
    app.sendEvent(widget,event)
    return event.isAccepted()
with tempfile.TemporaryDirectory() as tmp:
    win=Window(Path(tmp),language="pt_BR")
    win.show()
    app.processEvents()
    c=win.canvas
    p=QPointF(100,130)
    assert not wheel(c,120,p)
    pic=QPixmap(800,600)
    pic.fill(Qt.red)
    crop=(.2,.1,.7,.6)
    c.images(pic,pic,crop)
    def check(v):
        assert win.zoom.value()==v and win.zoom_label.text()==str(v)+'%' and c.zoom==v/100
    def anchor():
        a=c.image_rect()
        return (p-a.topLeft())/a.width()
    for mode in ('crop','compare'):
        c.mode=mode
        p=c.image_rect().center()+QPointF(53,-42)
        for delta,v in [(120,110),(240,130),(-120,120),(60,125),(6000,500),(120,500)]:
            a=anchor()
            assert wheel(c,delta,p)
            check(v)
            assert (a-anchor()).manhattanLength()<1e-8
        p+=QPointF(-64,28)
        a=anchor()
        wheel(c,-120,p)
        check(490)
        assert (a-anchor()).manhattanLength()<1e-8
        wheel(c,-6000,p)
        check(100)
        assert c.pan.isNull() and c.crop==crop and c.split==.5
    win.zoom.setValue(170)
    check(170)
    with QSignalBlocker(win.queue):
        win.queue.addItems([str(i) for i in range(100)])
        win.queue.doItemsLayout()
        wheel(win.queue.viewport(),-120,QPointF(25,25))
        assert win.queue.verticalScrollBar().value()>0
        win.queue.clear()
    check(170)
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QLabel
    from kc_scale import __version__
    from kc_scale.i18n import LANGUAGES,tr
    assert __version__=='2.0.2'
    for lang in LANGUAGES:
        win.change_language(lang)
        assert win.windowTitle()==win.findChild(QLabel,'title').text()=='KC Wallpaper Scaler'
        seen=[]
        def inspect():
            dlg=app.activeModalWidget()
            seen.extend(x.text() for x in dlg.findChildren(QLabel))
            dlg.reject()
        QTimer.singleShot(0,inspect)
        win.about()
        assert tr("Versão 2.0.2") in seen and not any("1.0" in x for x in seen)
    print('PASS About 9 languages and main title')
    win.close()
    print('PASS wheel, anchor, slider, limits, crop, compare, queue')


