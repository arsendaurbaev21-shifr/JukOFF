"""Run JukOFF as a native Windows application: python main.py."""
import argparse
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer
from jukoff.app import JukOFFWindow, load_fonts
from jukoff.theme import DAY, NIGHT


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--data-dir',type=Path,default=Path(__file__).resolve().parent/'data')
    parser.add_argument('--capture',type=Path,help='Capture UI states for development QA, then exit.')
    parser.add_argument('--snapshot',type=Path,help='Save one screenshot of the running native window.')
    args=parser.parse_args()
    app=QApplication(sys.argv)
    app.setApplicationName('JukOFF');app.setOrganizationName('JukOFF')
    app.setStyle('Fusion');load_fonts(app)
    try:
        window=JukOFFWindow(args.data_dir)
    except ValueError as error:
        QMessageBox.critical(None,'JukOFF · Дерекқор',str(error))
        return 1
    window.show()
    if args.snapshot:
        args.snapshot.parent.mkdir(parents=True,exist_ok=True)
        QTimer.singleShot(1500,lambda: window.grab().save(str(args.snapshot)))
    if args.capture:
        args.capture.mkdir(parents=True,exist_ok=True)
        states=[(DAY,False,'day-login'),(NIGHT,False,'night-login'),
                (DAY,True,'day-register'),(NIGHT,True,'night-register')]
        def capture_next():
            if not states:app.quit();return
            theme,registering,name=states.pop(0)
            window.theme=theme;window.apply_theme();window.auth.set_mode(registering)
            window.position_floating();app.processEvents()
            window.grab().save(str(args.capture/(name+'.png')))
            QTimer.singleShot(180,capture_next)
        QTimer.singleShot(450,capture_next)
    return app.exec()


if __name__=='__main__':
    raise SystemExit(main())
