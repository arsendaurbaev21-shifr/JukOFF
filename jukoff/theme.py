from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    surface: str
    ink: str
    muted: str
    line: str
    tint: str
    primary: str
    active: str
    purple: str = '#5A3B8C'


DAY = Theme('day', '#F1F7F7', '#FFFFFF', '#344747', '#5D6B6B', '#DDD3D3',
            '#D5E5E5', '#F7CBCA', '#C9C2E3')
NIGHT = Theme('night', '#06141B', '#11212D', '#CCD0CF', '#9BA8AB', '#4A5C6A',
              '#253745', '#CCD0CF', '#253745')


def stylesheet(t: Theme):
    from .widgets import ASSETS
    arrow = (ASSETS/'imgIcon1.svg').as_posix()
    spin_up = (ASSETS/'spin-up.svg').as_posix()
    spin_down = (ASSETS/'spin-down.svg').as_posix()
    primary_ink = '#06141B' if t.name == 'night' else t.ink
    return f'''
      QWidget {{ color:{t.ink}; font-family:"Noto Sans"; font-size:14px; }}
      QMainWindow, QWidget#Root, QDialog {{ background:{t.bg}; }}
      QWidget#Header {{ background:{t.surface}; border-bottom:1px solid {t.line}; }}
      QLabel {{ background:transparent; border:0; }}
      QLabel[role="muted"] {{ color:{t.muted}; font-size:13px; }}
      QLabel[role="caption"] {{ color:{t.muted}; font-size:11px; }}
      QLabel[role="title"] {{ font-size:28px; font-weight:600; }}
      QLabel[role="heading"] {{ font-size:17px; font-weight:600; }}
      QPushButton, QToolButton {{ background:{t.tint}; border:1px solid transparent;
        border-radius:14px; padding:10px 18px; font-weight:500; min-height:22px; }}
      QPushButton:hover, QToolButton:hover {{ border-color:{t.muted}; }}
      QPushButton:focus, QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border:2px solid #8B7CC7; }}
      QPushButton:disabled {{ color:{t.muted}; background:{t.bg}; }}
      QPushButton[role="primary"] {{ background:{t.primary}; color:{primary_ink}; }}
      QPushButton[role="nav"] {{ background:transparent; color:{t.muted}; font-weight:400; }}
      QPushButton[role="nav"]:checked {{ background:{t.active}; color:{t.ink}; font-weight:500; }}
      QPushButton[role="theme"] {{ background:{t.active}; }}
      QPushButton[role="filter"] {{ background:{t.surface}; border:1px solid {t.line}; color:{t.muted}; }}
      QPushButton[role="filter"]:checked {{ background:{t.tint}; color:{t.ink}; }}
      QPushButton[role="close"] {{ padding:3px; min-height:28px; border-radius:9px; font-size:22px; }}
      QPushButton[role="avatar"] {{ border-radius:20px; padding:0; }}
      QFrame#Search, QFrame#Chat, QFrame#Card, QFrame#Panel, QFrame#AuthForm {{ background:{t.surface};
        border:1px solid {t.line}; border-radius:16px; }}
      QFrame#Card[selected="true"] {{ border:2px solid {t.primary}; }}
      QFrame#Chat {{ border-radius:18px; }}
      QFrame#Bubble {{ background:{t.tint}; border:0; border-radius:16px; }}
      QFrame#Suggestion {{ background:{t.bg}; border:1px solid {t.line}; border-radius:16px; }}
      QLineEdit, QComboBox, QSpinBox {{ background:{t.surface}; border:1px solid {t.line};
        border-radius:12px; padding:10px 12px; min-height:24px;
        selection-background-color:#C9C2E3; selection-color:#06141B; }}
      QLineEdit[role="search"], QComboBox[role="search"] {{ border:0; border-radius:0; }}
      QSpinBox {{ padding-right:36px; }}
      QSpinBox::up-button, QSpinBox::down-button {{ subcontrol-origin:border; width:30px;
        background:#5A3B8C; border:0; }}
      QSpinBox::up-button {{ subcontrol-position:top right; border-top-right-radius:10px; }}
      QSpinBox::down-button {{ subcontrol-position:bottom right; border-bottom-right-radius:10px; }}
      QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background:#7251A6; }}
      QSpinBox::up-button:disabled, QSpinBox::down-button:disabled {{ background:#8B7CC7; }}
      QSpinBox::up-arrow {{ image:url("{spin_up}"); width:12px; height:8px; }}
      QSpinBox::down-arrow {{ image:url("{spin_down}"); width:12px; height:8px; }}
      QFrame#AuthForm QLineEdit, QFrame#AuthForm QComboBox {{ min-height:18px; padding:8px 10px; }}
      QFrame#AuthForm QPushButton {{ min-height:18px; padding:8px 14px; }}
      QTabWidget::pane {{ background:{t.surface}; border:1px solid {t.line}; border-radius:12px; }}
      QTabBar::tab {{ background:{t.tint}; color:{t.ink}; padding:12px 16px; }}
      QTabBar::tab:selected {{ background:{t.active}; }}
      QComboBox::drop-down {{ border:0; width:24px; }}
      QComboBox::down-arrow {{ image:url("{arrow}"); width:16px; height:16px; }}
      QComboBox QAbstractItemView {{ background:{t.surface}; color:{t.ink};
        selection-background-color:#C9C2E3; selection-color:#06141B;
        border:1px solid {t.line}; padding:6px; outline:0; }}
      QComboBox QAbstractItemView::item:selected,
      QComboBox QAbstractItemView::item:hover {{ background:#C9C2E3; color:#06141B; }}
      QScrollArea {{ border:0; background:transparent; }}
      QScrollArea > QWidget > QWidget {{ background:transparent; }}
      QScrollBar:vertical {{ background:transparent; width:7px; margin:2px; }}
      QScrollBar::handle:vertical {{ background:{t.line}; border-radius:3px; min-height:28px; }}
      QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
      QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background:transparent; }}
      QCheckBox {{ spacing:10px; }}
      QCheckBox::indicator {{ width:18px; height:18px; border:1px solid {t.line}; border-radius:5px; }}
      QCheckBox::indicator:checked {{ background:#8B7CC7; }}
      QToolTip {{ background:{t.surface}; color:{t.ink}; border:1px solid {t.line}; padding:6px; }}
    '''
