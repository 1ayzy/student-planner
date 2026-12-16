from pathlib import Path
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QImage, QPainter, QLinearGradient, QColor, QPen, QPolygonF
from PIL import Image
folder=Path('Planner.iconset')
folder.mkdir(exist_ok=True)
for px in (16,32,128,256,512):
    for scale in (1,2):
        n=px*scale
        image=QImage(n,n,QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        p=QPainter(image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(n/128,n/128)
        g=QLinearGradient(22,12,100,117)
        g.setColorAt(0,QColor('#5495ff'));g.setColorAt(1,QColor('#5243d9'))
        p.setBrush(g);p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(9,9,110,110),26,26)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor('#ffffff'),6.2,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
        for y in (46,63,80):
            pts=[(31,y),(64,y+17),(97,y)]
            if y==46: pts.extend([(64,y-17),(31,y)])
            p.drawPolyline(QPolygonF([QPointF(*q) for q in pts]))
        p.end()
        name=folder/f"icon_{px}x{px}{'@2x' if scale==2 else ''}.png"
        assert image.save(str(name))
Image.open(folder/'icon_512x512.png').save('planner.ico',sizes=[(x,x) for x in (16,24,32,48,64,128,256)])
