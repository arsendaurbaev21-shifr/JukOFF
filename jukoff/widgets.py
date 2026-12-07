from pathlib import Path
from PySide6.QtCore import Qt, QSize, QRectF, QVariantAnimation, QEasingCurve, Signal
from PySide6.QtGui import QFont, QPainter, QColor, QIcon, QPixmap, QPainterPath
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QLabel, QPushButton, QFrame, QVBoxLayout, QHBoxLayout, QWidget
from .i18n import tr, place_name

ASSETS = Path(__file__).resolve().parent.parent / 'assets'


class SlidingPanel(QWidget):
    """Clip the list as it slides left, yielding its actual layout space to the map."""
    settled=Signal()
    def __init__(self,content,width=370,parent=None):
        super().__init__(parent);self.content=content;content.setParent(self)
        self.full_width=width;self.expanded=True;self.gap=16
        self.animation=QVariantAnimation(self);self.animation.setDuration(260)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.animation.valueChanged.connect(self.set_extent);self.animation.finished.connect(self.finish)
        self.set_extent(width+self.gap)
    def set_extent(self,value):
        extent=max(0,int(value));self.setFixedWidth(extent)
        self.content.setFixedWidth(self.full_width);self.content.resize(self.full_width,self.height())
        self.content.move(min(0,extent-self.full_width-self.gap),0)
    def set_full_width(self,width):
        self.full_width=width
        if self.animation.state()==QVariantAnimation.State.Running:
            self.animation.setEndValue(width+self.gap if self.expanded else 0)
        else:self.set_extent(width+self.gap if self.expanded else 0)
    def toggle(self):
        self.animation.stop();self.expanded=not self.expanded
        self.content.show();self.show()
        self.animation.setStartValue(self.width());self.animation.setEndValue(self.full_width+self.gap if self.expanded else 0)
        self.animation.start()
    def finish(self):
        self.content.setVisible(self.expanded);self.setVisible(self.expanded);self.settled.emit()
    def resizeEvent(self,event):
        super().resizeEvent(event);self.content.resize(self.full_width,self.height())


def label(text, role=None, wrap=False):
    w = QLabel(text)
    if role:
        w.setProperty('role', role)
    w.setWordWrap(wrap)
    w.setTextFormat(Qt.TextFormat.PlainText)
    return w


def button(text, callback=None, role=None, width=None):
    b = QPushButton(text)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setMinimumHeight(44)
    if role:
        b.setProperty('role', role)
    if width:
        b.setFixedWidth(width)
    if callback:
        b.clicked.connect(callback)
    return b


def svg_icon(name):
    return QIcon(str(ASSETS / (name + '.svg')))


class Mascot(QPushButton):
    """The original purple Figma mascot, in both application themes."""
    def __init__(self, size=64, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setStyleSheet(f'QPushButton {{ background:transparent; border:0; padding:0; min-height:{size}px; min-width:{size}px; }}')
        self.setAccessibleName('JukAI көмекшісін ашу')
        self.setToolTip('JukAI көмекшісі')
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.renderer = QSvgRenderer(str(ASSETS / 'imgJukAiMascot.svg'))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip=QPainterPath();clip.addEllipse(QRectF(0,0,self.width(),self.height()));p.setClipPath(clip)
        # Keep the original SVG geometry (120 × 120, including shadow margins).
        p.save()
        p.scale(self.width()/64, self.height()/64)
        self.renderer.render(p, QRectF(-28, -20, 120, 120))
        p.restore()
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QColor('#8B7CC7'))
            p.drawEllipse(QRectF(0, 0, self.width()-1, self.height()-1))


class LocationCard(QFrame):
    def __init__(self, location, selected, choose, language='kk'):
        super().__init__()
        self.setObjectName('Card')
        self.setProperty('selected', selected)
        self.setMinimumHeight(158)
        self.location = location
        box = QVBoxLayout(self)
        box.setContentsMargins(20, 16, 20, 16)
        box.setSpacing(10)
        box.addWidget(label(place_name(location['name'],language), 'heading'))
        box.addWidget(label(place_name(location['district'],language)+' · '+tr('Демо сақтау орны',language), 'muted'))
        row = QHBoxLayout()
        self.availability=label(tr('Бос: {free} / {capacity}' if location['free'] else 'Бос ұяшық жоқ · 0 / {capacity}',language,**location))
        row.addWidget(self.availability);row.addStretch()
        self.size_summary=label(' · '.join(f"{size}: {location['free_by_size'][size]}" for size in ('S','M','L')),'caption')
        self.size_summary.setToolTip(tr('Өлшем бойынша бос ұяшықтар',language));row.addWidget(self.size_summary)
        box.addLayout(row)
        box.addStretch()
        actions = QHBoxLayout()
        actions.addWidget(label(tr('{rate} ₸/сағ бастап',language,**location) if location['free'] else '—'))
        actions.addStretch()
        self.select = button(tr('Таңдау',language), lambda: choose(location['id']),
                             'primary' if selected else None)
        self.select.setEnabled(location['free'] > 0)
        self.select.setAccessibleName(place_name(location['name'],language) + ': '+tr('Ұяшықты таңдау',language))
        actions.addWidget(self.select)
        box.addLayout(actions)
