import sys
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout,
                             QWidget, QPushButton, QLabel, QTextEdit, QGroupBox,
                             QSpinBox, QDoubleSpinBox, QFormLayout, QComboBox,
                             QFileDialog, QMessageBox, QMenu, QAction, QButtonGroup,
                             QRadioButton)
from PyQt5.QtCore import Qt
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.patches import Rectangle, Circle
import fcsparser  # 用于解析FCS文件

plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial', 'DejaVu Sans']  # 中文优先，英文备用
plt.rcParams['axes.unicode_minus'] = False
#这是一个 散点图框选工具 ，用于可视化FCS文件中的数据点。
#它支持矩形和圆形两种选择模式，用户可以通过点击和拖动鼠标来框选数据点。
#选中的数据点会在右侧的文本框中显示，用户可以导出这些数据点到CSV文件。
class ScatterSelector(QMainWindow):
    def __init__(self):
        super().__init__()

        # 初始化属性
        self.selected_points = np.array([], dtype=int)
        self.selecting = False
        self.rect_start = None
        self.rect_end = None
        self.selection_shape = None
        self.fcs_data = None  # 存储FCS文件数据
        self.column_names = []  # 存储列名
        self.current_x_col = 0  # 当前X轴列索引
        self.current_y_col = 1  # 当前Y轴列索引
        self.selection_mode = "rectangle"  # 选择模式：rectangle 或 circle

        self.initUI()
        self.updatePlot()

    def initUI(self):
        """初始化用户界面"""
        self.setWindowTitle('FCS文件散点图框选工具 - 支持矩形和圆形选择')
        self.setGeometry(100, 100, 1400, 900)

        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QHBoxLayout(central_widget)

        # 左侧：控制面板
        control_panel = self.createControlPanel()
        main_layout.addWidget(control_panel, 1)

        # 右侧：图表区域
        plot_widget = self.createPlotWidget()
        main_layout.addWidget(plot_widget, 3)

    def createControlPanel(self):
        """创建控制面板"""
        panel = QGroupBox("控制面板")
        layout = QVBoxLayout(panel)

        # 文件操作
        file_group = QGroupBox("文件操作")
        file_layout = QVBoxLayout(file_group)

        self.load_btn = QPushButton("加载FCS文件")
        self.load_btn.clicked.connect(self.loadFCSFile)
        file_layout.addWidget(self.load_btn)

        self.file_label = QLabel("未加载文件")
        self.file_label.setWordWrap(True)
        file_layout.addWidget(self.file_label)

        layout.addWidget(file_group)

        # 坐标轴选择
        axis_group = QGroupBox("坐标轴选择")
        axis_layout = QFormLayout(axis_group)

        self.x_axis_combo = QComboBox()
        self.x_axis_combo.currentIndexChanged.connect(self.updateAxes)
        axis_layout.addRow("X轴:", self.x_axis_combo)

        self.y_axis_combo = QComboBox()
        self.y_axis_combo.currentIndexChanged.connect(self.updateAxes)
        axis_layout.addRow("Y轴:", self.y_axis_combo)

        layout.addWidget(axis_group)

        # 选择模式
        mode_group = QGroupBox("选择模式")
        mode_layout = QVBoxLayout(mode_group)

        # 创建单选按钮组
        self.mode_group = QButtonGroup(self)

        self.rect_radio = QRadioButton("矩形选择")
        self.rect_radio.setChecked(True)
        self.rect_radio.toggled.connect(self.onSelectionModeChanged)
        mode_layout.addWidget(self.rect_radio)

        self.circle_radio = QRadioButton("圆形选择")
        self.circle_radio.toggled.connect(self.onSelectionModeChanged)
        mode_layout.addWidget(self.circle_radio)

        # 添加到按钮组
        self.mode_group.addButton(self.rect_radio)
        self.mode_group.addButton(self.circle_radio)

        layout.addWidget(mode_group)

        # 选择控制
        select_group = QGroupBox("选择控制")
        select_layout = QVBoxLayout(select_group)

        self.select_btn = QPushButton("开始框选")
        self.select_btn.setCheckable(True)
        self.select_btn.toggled.connect(self.toggleSelection)
        select_layout.addWidget(self.select_btn)

        self.clear_btn = QPushButton("清除选择")
        self.clear_btn.clicked.connect(self.clearSelection)
        select_layout.addWidget(self.clear_btn)

        self.export_btn = QPushButton("导出选中数据")
        self.export_btn.clicked.connect(self.exportSelectedData)
        select_layout.addWidget(self.export_btn)

        layout.addWidget(select_group)

        # 统计信息
        stats_group = QGroupBox("统计信息")
        stats_layout = QVBoxLayout(stats_group)

        self.stats_label = QLabel("选中点数: 0")
        stats_layout.addWidget(self.stats_label)

        self.details_text = QTextEdit()
        self.details_text.setMaximumHeight(200)
        self.details_text.setReadOnly(True)
        stats_layout.addWidget(self.details_text)

        layout.addWidget(stats_group)

        # 使用说明
        performance_group = QGroupBox("使用说明")
        performance_layout = QVBoxLayout(performance_group)

        performance_text = QLabel(
            "💡 使用说明:\n"
            "• 点击'加载FCS文件'导入数据\n"
            "• 通过下拉菜单选择X/Y轴\n"
            "• 选择矩形或圆形选择模式\n"
            "• 右键点击图表可快速切换坐标轴\n"
            "• 使用框选功能选择感兴趣的区域"
        )
        performance_text.setWordWrap(True)
        performance_layout.addWidget(performance_text)

        layout.addWidget(performance_group)

        layout.addStretch()

        return panel

    def createPlotWidget(self):
        """创建图表部件"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # 创建 matplotlib 图形
        self.figure, self.ax = plt.subplots(figsize=(10, 8), tight_layout=True)
        self.canvas = FigureCanvas(self.figure)

        # 添加工具栏
        toolbar = NavigationToolbar(self.canvas, self)
        layout.addWidget(toolbar)
        layout.addWidget(self.canvas)

        # 连接鼠标事件
        self.canvas.mpl_connect('button_press_event', self.on_press)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_motion)

        # 添加上下文菜单事件
        self.canvas.mpl_connect('button_press_event', self.on_right_click)

        return widget

    def onSelectionModeChanged(self):
        """选择模式改变时的处理"""
        if self.rect_radio.isChecked():
            self.selection_mode = "rectangle"
            print("🔷 切换到矩形选择模式")
        elif self.circle_radio.isChecked():
            self.selection_mode = "circle"
            print("🔵 切换到圆形选择模式")

        # 清除当前的选择形状
        if self.selection_shape:
            self.selection_shape.remove()
            self.selection_shape = None
            self.canvas.draw_idle()

    def loadFCSFile(self):
        """加载FCS文件"""
        try:
            filepath, _ = QFileDialog.getOpenFileName(
                self, "选择FCS文件", "", "FCS Files (*.fcs);;All Files (*)"
            )

            if filepath:
                # 使用fcsparser解析FCS文件
                meta, data = fcsparser.parse(filepath, reformat_meta=True)

                self.fcs_data = data
                self.column_names = list(data.columns)

                # 更新文件标签
                self.file_label.setText(f"已加载: {filepath.split('/')[-1]}\n"
                                        f"数据维度: {data.shape[0]} × {data.shape[1]}")

                # 更新坐标轴选择下拉菜单
                self.x_axis_combo.clear()
                self.y_axis_combo.clear()

                for col_name in self.column_names:
                    self.x_axis_combo.addItem(col_name)
                    self.y_axis_combo.addItem(col_name)

                # 设置默认选择（前两列）
                if len(self.column_names) >= 2:
                    self.x_axis_combo.setCurrentIndex(0)
                    self.y_axis_combo.setCurrentIndex(1)
                    self.current_x_col = 0
                    self.current_y_col = 1

                # 更新图表
                self.updatePlot()

                QMessageBox.information(self, "成功", f"成功加载FCS文件!\n数据维度: {data.shape}")

        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载FCS文件失败:\n{str(e)}")

    def updateAxes(self):
        """更新坐标轴选择"""
        if self.fcs_data is not None:
            self.current_x_col = self.x_axis_combo.currentIndex()
            self.current_y_col = self.y_axis_combo.currentIndex()
            self.updatePlot()

    def on_right_click(self, event):
        """右键点击事件 - 显示上下文菜单选择坐标轴"""
        if event.button == 3 and event.inaxes == self.ax and self.fcs_data is not None:  # 右键
            # 创建上下文菜单
            context_menu = QMenu(self)

            # X轴子菜单
            x_menu = QMenu("设为X轴", self)
            for i, col_name in enumerate(self.column_names):
                action = QAction(col_name, self)
                action.triggered.connect(lambda checked, idx=i: self.setXAxis(idx))
                x_menu.addAction(action)

            # Y轴子菜单
            y_menu = QMenu("设为Y轴", self)
            for i, col_name in enumerate(self.column_names):
                action = QAction(col_name, self)
                action.triggered.connect(lambda checked, idx=i: self.setYAxis(idx))
                y_menu.addAction(action)

            context_menu.addMenu(x_menu)
            context_menu.addMenu(y_menu)

            # 显示菜单
            context_menu.exec_(self.mapToGlobal(event.guiEvent.pos()))

    def setXAxis(self, col_index):
        """设置X轴"""
        self.x_axis_combo.setCurrentIndex(col_index)

    def setYAxis(self, col_index):
        """设置Y轴"""
        self.y_axis_combo.setCurrentIndex(col_index)

    def updatePlot(self):
        """更新图表"""
        self.ax.clear()

        if self.fcs_data is not None:
            # 获取当前选择的列数据
            x_data = self.fcs_data.iloc[:, self.current_x_col].values
            y_data = self.fcs_data.iloc[:, self.current_y_col].values
            positive_mask = (
                np.isfinite(x_data) & np.isfinite(y_data) & (x_data > 0) & (y_data > 0)
            )
            x_data = x_data[positive_mask]
            y_data = y_data[positive_mask]

            x_label = self.column_names[self.current_x_col]
            y_label = self.column_names[self.current_y_col]

            if len(x_data) == 0:
                self.ax.text(
                    0.5, 0.5, '当前坐标轴无正数数据，无法使用对数坐标',
                    horizontalalignment='center', verticalalignment='center',
                    transform=self.ax.transAxes, fontsize=12
                )
            else:
                # 绘制散点图
                self.scatter = self.ax.scatter(x_data, y_data, alpha=0.6, s=10, c='blue')

                # 如果有选中的点，用红色显示
                if len(self.selected_points) > 0:
                    valid_indices = self.selected_points[self.selected_points < len(self.fcs_data)]
                    selected_x = self.fcs_data.iloc[valid_indices, self.current_x_col].values
                    selected_y = self.fcs_data.iloc[valid_indices, self.current_y_col].values
                    selected_mask = (
                        np.isfinite(selected_x) & np.isfinite(selected_y) & (selected_x > 0) & (selected_y > 0)
                    )
                    if np.any(selected_mask):
                        self.selected_scatter = self.ax.scatter(
                            selected_x[selected_mask], selected_y[selected_mask],
                            c='red', alpha=0.8, s=15, label='选中点'
                        )
                        self.ax.legend()

                self.ax.set_xscale('log', nonpositive='clip')
                self.ax.set_yscale('log', nonpositive='clip')

            self.ax.set_xlabel(x_label)
            self.ax.set_ylabel(y_label)
            self.ax.set_title(f'FCS数据散点图: {x_label} vs {y_label} - {"矩形" if self.selection_mode == "rectangle" else "圆形"}框选模式')
            self.ax.grid(True, alpha=0.3)

        else:
            # 没有数据时显示提示
            self.ax.text(0.5, 0.5, '请加载FCS文件',
                         horizontalalignment='center', verticalalignment='center',
                         transform=self.ax.transAxes, fontsize=16)
            self.ax.set_xlabel('X轴')
            self.ax.set_ylabel('Y轴')
            self.ax.set_title('FCS文件散点图框选工具')

        self.canvas.draw()

    def toggleSelection(self, checked):
        """切换选择模式"""
        if self.fcs_data is None:
            QMessageBox.warning(self, "警告", "请先加载FCS文件!")
            self.select_btn.setChecked(False)
            return

        self.selecting = checked
        if checked:
            self.select_btn.setText("停止框选")
            self.clearSelection()
            print(f"🔵 {self.selection_mode}框选模式已激活")
        else:
            self.select_btn.setText("开始框选")
            self.finishSelection()
            print("⚪ 框选模式已关闭")

    def on_press(self, event):
        """鼠标按下事件"""
        if not self.selecting or event.inaxes != self.ax or self.fcs_data is None:
            return

        # 记录起始点坐标
        self.rect_start = (event.xdata, event.ydata)
        self.rect_end = (event.xdata, event.ydata)

        if self.selection_mode == "rectangle":
            # 创建矩形选择框
            self.selection_shape = Rectangle(
                self.rect_start, 0, 0,
                fill=False, edgecolor='red', linewidth=1.5, alpha=0.8, linestyle='-'
            )
        else:  # circle mode
            # 创建圆形选择框（初始半径为0）
            self.selection_shape = Circle(
                self.rect_start, 0,
                fill=False, edgecolor='red', linewidth=1.5, alpha=0.8, linestyle='-'
            )

        self.ax.add_patch(self.selection_shape)
        self.canvas.draw_idle()

    def on_motion(self, event):
        """鼠标移动事件"""
        if not self.selecting or self.rect_start is None or event.inaxes != self.ax:
            return

        if self.selection_shape and event.xdata is not None and event.ydata is not None:
            self.rect_end = (event.xdata, event.ydata)

            if self.selection_mode == "rectangle":
                # 更新矩形位置和大小
                x0, y0 = self.rect_start
                x1, y1 = self.rect_end

                x = min(x0, x1)
                y = min(y0, y1)
                width = abs(x1 - x0)
                height = abs(y1 - y0)

                self.selection_shape.set_xy((x, y))
                self.selection_shape.set_width(width)
                self.selection_shape.set_height(height)
            else:
                # 更新圆形半径
                x0, y0 = self.rect_start
                x1, y1 = self.rect_end
                radius = np.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)

                self.selection_shape.set_radius(radius)

            self.canvas.draw_idle()

    def on_release(self, event):
        """鼠标释放事件"""
        if not self.selecting or self.rect_start is None or event.inaxes != self.ax:
            return

        if event.xdata is not None and event.ydata is not None:
            self.rect_end = (event.xdata, event.ydata)
            self.selectPoints()

    def selectPoints(self):
        """选择形状内的点"""
        if self.rect_start is None or self.rect_end is None or self.fcs_data is None:
            return

        x0, y0 = self.rect_start
        x1, y1 = self.rect_end

        # 获取当前坐标轴数据
        x_data = self.fcs_data.iloc[:, self.current_x_col].values
        y_data = self.fcs_data.iloc[:, self.current_y_col].values

        if self.selection_mode == "rectangle":
            # 矩形选择
            x_min, x_max = min(x0, x1), max(x0, x1)
            y_min, y_max = min(y0, y1), max(y0, y1)

            print(f"📐 矩形选择区域: X[{x_min:.2f}, {x_max:.2f}], Y[{y_min:.2f}, {y_max:.2f}]")

            # 找出在矩形内的点
            mask = (x_data >= x_min) & (x_data <= x_max) & (y_data >= y_min) & (y_data <= y_max)

        else:
            # 圆形选择
            radius = np.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)

            print(f"🔵 圆形选择区域: 中心({x0:.2f}, {y0:.2f}), 半径{radius:.2f}")

            # 计算每个点到圆心的距离
            distances = np.sqrt((x_data - x0) ** 2 + (y_data - y0) ** 2)

            # 找出在圆内的点
            mask = distances <= radius

        self.selected_points = np.where(mask)[0]

        # 更新显示
        self.updatePlot()
        self.updateStatistics()

        # 移除选择形状
        if self.selection_shape:
            self.selection_shape.remove()
            self.selection_shape = None

        print(f"✅ 选中了 {len(self.selected_points)} 个点")

    def finishSelection(self):
        """完成选择"""
        if self.selection_shape:
            self.selection_shape.remove()
            self.selection_shape = None
        self.rect_start = None
        self.rect_end = None

    def clearSelection(self):
        """清除选择"""
        self.selected_points = np.array([], dtype=int)
        self.updatePlot()
        self.updateStatistics()

        if self.selection_shape:
            self.selection_shape.remove()
            self.selection_shape = None

        self.rect_start = None
        self.rect_end = None
        print("🗑️ 选择已清除")

    def updateStatistics(self):
        """更新统计信息"""
        count = len(self.selected_points)
        self.stats_label.setText(f"选中点数: {count}")

        details = f"选择模式: {self.selection_mode}\n"
        details += f"选中点数: {count}\n\n"

        if count > 0 and self.fcs_data is not None:
            # 获取当前坐标轴数据
            x_data = self.fcs_data.iloc[:, self.current_x_col].values
            y_data = self.fcs_data.iloc[:, self.current_y_col].values

            selected_x = x_data[self.selected_points]
            selected_y = y_data[self.selected_points]

            details += f"X 坐标范围: [{np.min(selected_x):.3f}, {np.max(selected_x):.3f}]\n"
            details += f"Y 坐标范围: [{np.min(selected_y):.3f}, {np.max(selected_y):.3f}]\n"
            details += f"X 坐标均值: {np.mean(selected_x):.3f}\n"
            details += f"Y 坐标均值: {np.mean(selected_y):.3f}\n"
            details += f"X 坐标标准差: {np.std(selected_x):.3f}\n"
            details += f"Y 坐标标准差: {np.std(selected_y):.3f}\n"

            if count <= 20:
                details += f"\n选中点索引: {self.selected_points.tolist()}"
            else:
                details += f"\n选中点索引: {self.selected_points[:10].tolist()} ... (共{count}个)"

        self.details_text.setText(details)

    def exportSelectedData(self):
        """导出选中数据"""
        if len(self.selected_points) == 0 or self.fcs_data is None:
            self.details_text.setText("没有选中的数据可以导出")
            return

        try:
            # 导出选中的所有列数据
            selected_data = self.fcs_data.iloc[self.selected_points]

            # 保存到文件
            filename = f"selected_fcs_data_{len(self.selected_points)}_points.csv"
            selected_data.to_csv(filename, index=False)

            self.details_text.setText(f"数据已导出到: {filename}\n\n" + self.details_text.toPlainText())
            print(f"💾 数据已导出到: {filename}")

        except Exception as e:
            self.details_text.setText(f"导出失败: {str(e)}")
            print(f"❌ 导出失败: {e}")


def main():
    app = QApplication(sys.argv)

    # 设置应用程序样式
    app.setStyle('Fusion')

    window = ScatterSelector()
    window.show()

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
