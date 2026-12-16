"""Контраст текста и подбор цветов по расстоянию в OKLab."""
from functools import lru_cache
from math import dist
from PyQt6.QtGui import QColor


@lru_cache(maxsize=4096)
def linear_rgb(value):
    rgb = QColor(value).getRgbF()[:3]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb)


def luminance(value):
    r,g,b = linear_rgb(value)
    return .2126*r + .7152*g + .0722*b


def contrast(a,b):
    x,y = sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)


def foreground(color):
    return "#101016" if contrast(color,"#101016")>=4.5 else (
        "#ffffff" if contrast(color,"#ffffff")>=4.5 else "#000000")


@lru_cache(maxsize=4096)
def lab(value):
    r,g,b = linear_rgb(value)
    l = (.41222147*r+.53633254*g+.05144599*b)**(1/3)
    m = (.21190350*r+.68069955*g+.10739696*b)**(1/3)
    s = (.08830246*r+.28171884*g+.62997870*b)**(1/3)
    return (.21045426*l+.79361779*m-.00407205*s,
            1.97799850*l-2.42859221*m+.45059371*s,
            .02590404*l+.78277177*m-.80867577*s)


@lru_cache(maxsize=4096)
def tone(raw,dark):
    """Подбираем читаемый цвет подписи, сохраняя исходный цветовой тон."""
    bg = "#19191d" if dark else "#ffffff"
    h,s,l,_ = QColor(raw).getHsl()
    if not dark and s>=45:
        # В светлой теме сохраняем насыщенность при снижении светлоты текста.
        s = min(255,max(s,196))
    for level in range(l,256 if dark else -1,3 if dark else -3):
        value = QColor.fromHsl(h,s,level).name()
        if contrast(value,bg)>=4.6:
            return value
    return "#ffffff" if dark else "#000000"


@lru_cache(maxsize=2048)
def card_colors(subject,accent,dark,active=False,done=False):
    """Оттенки заливки и кромки, независимые от цвета текста предмета."""
    h,s,_,_ = QColor(subject).getHsl()
    # Разводим близкие оттенки, не меняя цвет в редакторе и боковом меню.
    if s>=45 and accent and QColor(accent).hslSaturation()>=45:
        delta = (h-QColor(accent).hslHue()+180)%360-180
        if abs(delta)<45:
            direction = 1 if delta>0 else -1
            h = (h+direction*round(15*(1-abs(delta)/45)))%360
    chroma = min(1,s/115)
    if dark:
        lightness = 57 + (8 if active else 0)
        saturation = round(chroma*105)
        edge = 88
    else:
        lightness = 225 - (8 if active else 0)
        saturation = round(chroma*215)
        edge = 192
    if done:
        lightness = 49 if dark else 238
        saturation = round(saturation*.52)
    fill = QColor.fromHsl(h,saturation,lightness).name()
    line = QColor.fromHsl(h,round(chroma*(115 if dark else 178)),edge).name()
    return fill,line


def separation(a,b):
    return min(dist(lab(tone(a,dark)),lab(tone(b,dark))) for dark in (True,False))


def suggest(used,accent):
    """Выбираем самый удалённый от соседей кандидат с учётом обеих тем."""
    def score(value):
        return min([separation(value,accent)*.85]+[separation(value,color) for color in used])
    candidates = (QColor.fromHsl(h,s,l).name() for h in range(0,360,5)
                  for s,l in ((163,151),(135,125),(176,106),(145,176)))
    return max(candidates,key=score)
