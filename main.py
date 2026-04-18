import sys
import matplotlib
import matplotlib.pyplot as plt
matplotlib.use("Qt5Agg")  # 解决 0xC0000409 崩溃
matplotlib.rcParams['figure.max_open_warning'] = 0  # 关闭过多绘图窗口警告
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
from PyQt5.QtWidgets import QApplication
from main_window import MainWindow, APP_STYLESHEET

def main():
    """
    应用程序的主入口点。
    """
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLESHEET)
    main_win = MainWindow()
    main_win.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main() 
