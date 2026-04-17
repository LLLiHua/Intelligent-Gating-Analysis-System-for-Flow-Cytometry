import os
import sys
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QLabel, QTextEdit, QGroupBox, QFormLayout, QComboBox, 
                             QFileDialog, QMessageBox, QRadioButton, QButtonGroup,
                             QSplitter, QScrollArea, QMenu, QFrame, QApplication,
                             QMainWindow, QHBoxLayout)
from PyQt5.QtCore import Qt, QPoint, QRect, pyqtSignal, QPropertyAnimation, QSize, QTimer
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QMouseEvent
import numpy as np

from fcs_handler import FCSHandler
from plot_widget import PlotWidget


class PlotPanel(QFrame):
    """可拖拽和调整大小的画板面板"""
    closed = pyqtSignal(object)  # 发送被关闭的面板对象
    
    def __init__(self, plot_widget, parent=None):
        super().__init__(parent)
        self.plot_widget = plot_widget
        self.setFrameStyle(QFrame.Box)
        self.setLineWidth(2)
        self.setStyleSheet("""
            PlotPanel {
                background-color: white;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            PlotPanel:hover {
                border: 2px solid #999;
            }
            PlotPanel[dragging="true"] {
                border: 2px solid #0078d4;
                background-color: rgba(0, 120, 212, 0.1);
            }
        """)
        
        # 设置布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.addWidget(plot_widget)
        
        # 拖拽相关
        self.dragging = False
        self.drag_start_pos = QPoint()
        self.original_pos = QPoint()
        
        # 性能优化相关
        self.drag_timer = QTimer()
        self.drag_timer.setSingleShot(True)
        self.drag_timer.timeout.connect(self._perform_delayed_move)
        self.target_pos = QPoint()
        self.last_move_pos = QPoint()
        self.move_counter = 0
        
        # 设置最小尺寸
        self.setMinimumSize(300, 200)
        
        # 启用鼠标跟踪
        self.setMouseTracking(True)
        
        # 设置属性用于样式表
        self.setProperty("dragging", False)
        
    def mousePressEvent(self, event):
        """鼠标按下事件 - 高性能优化版"""
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_start_pos = event.pos()
            self.original_pos = self.pos()
            self.last_move_pos = self.pos()
            self.move_counter = 0
            
            # 性能优化：禁用更新以减少闪烁
            self.setUpdatesEnabled(False)
            
            # 设置拖拽样式
            self.setProperty("dragging", True)
            self.setStyleSheet(self.styleSheet())  # 重新应用样式
            
            # 将面板置于最上层
            self.raise_()
            
            # 停止之前的定时器
            self.drag_timer.stop()
            
    def mouseMoveEvent(self, event):
        """鼠标移动事件 - 高性能优化版"""
        if self.dragging and event.buttons() & Qt.LeftButton:
            # 计算新位置
            delta = event.pos() - self.drag_start_pos
            new_pos = self.original_pos + delta
            
            # 边界检查（优化：只在必要时进行）
            parent_rect = self.parent().rect()
            new_rect = QRect(new_pos, self.size())
            
            if parent_rect.contains(new_rect):
                # 性能优化：只有当位置发生显著变化时才更新
                if (abs(new_pos.x() - self.target_pos.x()) > 2 or 
                    abs(new_pos.y() - self.target_pos.y()) > 2):
                    
                    self.target_pos = new_pos
                    
                    # 智能更新频率：根据移动速度调整更新频率
                    self.move_counter += 1
                    
                    # 每N次移动更新一次，或者如果移动距离很大则立即更新
                    move_distance = (new_pos - self.pos()).manhattanLength()
                    
                    if (self.move_counter % 2 == 0 or move_distance > 20):
                        # 如果定时器没激活，启动它
                        if not self.drag_timer.isActive():
                            self.drag_timer.start(16)  # 约60fps
                        
                        # 重置计数器
                        if self.move_counter > 1000:
                            self.move_counter = 0
                
                # 始终提供光标反馈（轻量级操作）
                if not QApplication.overrideCursor():
                    QApplication.setOverrideCursor(Qt.ClosedHandCursor)
                
    def _perform_delayed_move(self):
        """执行延迟的移动操作 - 使用更平滑的算法"""
        if self.target_pos != self.pos():
            # 使用直接移动而不是动画，减少计算开销
            current_pos = self.pos()
            
            # 计算距离，如果距离很小则直接设置
            distance = (self.target_pos - current_pos).manhattanLength()
            if distance < 5:  # 小于5像素直接移动
                self.move(self.target_pos)
            else:
                # 较大的移动使用插值，但保持简单
                step_x = (self.target_pos.x() - current_pos.x()) // 2
                step_y = (self.target_pos.y() - current_pos.y()) // 2
                
                # 确保至少移动1像素
                if step_x == 0 and self.target_pos.x() != current_pos.x():
                    step_x = 1 if self.target_pos.x() > current_pos.x() else -1
                if step_y == 0 and self.target_pos.y() != current_pos.y():
                    step_y = 1 if self.target_pos.y() > current_pos.y() else -1
                
                new_x = current_pos.x() + step_x
                new_y = current_pos.y() + step_y
                self.move(QPoint(new_x, new_y))
                
                # 如果还没到达目标，继续定时器
                if self.target_pos != self.pos():
                    self.drag_timer.start(8)  # 更快的更新频率
            
    def mouseReleaseEvent(self, event):
        """鼠标释放事件 - 优化版"""
        if event.button() == Qt.LeftButton:
            self.dragging = False
            
            # 停止定时器
            self.drag_timer.stop()
            
            # 确保最终位置正确
            if self.target_pos != self.pos():
                self.move(self.target_pos)
            
            # 恢复样式
            self.setProperty("dragging", False)
            self.setStyleSheet(self.styleSheet())  # 重新应用样式
            
            # 恢复光标
            QApplication.restoreOverrideCursor()
            
    def enterEvent(self, event):
        """鼠标进入事件"""
        if not self.dragging:
            QApplication.setOverrideCursor(Qt.OpenHandCursor)
            
    def leaveEvent(self, event):
        """鼠标离开事件"""
        if not self.dragging:
            QApplication.restoreOverrideCursor()
                
    def mouseReleaseEvent(self, event):
        """鼠标释放事件 - 高性能优化版"""
        if event.button() == Qt.LeftButton:
            self.dragging = False
            
            # 停止定时器
            self.drag_timer.stop()
            
            # 确保最终位置正确
            if self.target_pos != self.pos():
                self.move(self.target_pos)
            
            # 性能优化：重新启用更新
            self.setUpdatesEnabled(True)
            self.update()  # 手动触发一次重绘
            
            # 恢复样式
            self.setProperty("dragging", False)
            self.setStyleSheet(self.styleSheet())  # 重新应用样式
            
            # 恢复光标
            QApplication.restoreOverrideCursor()
            
    def contextMenuEvent(self, event):
        """右键菜单事件"""
        menu = QMenu(self)
        close_action = menu.addAction("关闭画板")
        action = menu.exec_(event.globalPos())
        
        if action == close_action:
            self.closed.emit(self)


class CanvasContainer(QWidget):
    """画布容器，支持自由放置多个画板"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background-color: #f0f0f0;")
        self.setMinimumSize(800, 600)
        
        # 存储所有画板
        self.panels = []
        
        # 设置接受拖放
        self.setAcceptDrops(True)
        
    def add_panel(self, plot_widget, position=None, size=None):
        """添加新的画板"""
        panel = PlotPanel(plot_widget, self)
        
        # 设置默认大小
        if size is None:
            size = QSize(400, 300)
        panel.resize(size)
        
        # 设置默认位置
        if position is None:
            # 计算一个合适的位置，避免重叠
            x = 20 + (len(self.panels) % 3) * 100
            y = 20 + (len(self.panels) // 3) * 80
            position = QPoint(x, y)
        
        panel.move(position)
        panel.show()
        
        # 连接关闭信号
        panel.closed.connect(self.remove_panel)
        
        self.panels.append(panel)
        return panel
        
    def remove_panel(self, panel):
        """移除画板"""
        if panel in self.panels:
            self.panels.remove(panel)
            panel.deleteLater()
            
    def clear_all_panels(self):
        """清除所有画板"""
        for panel in self.panels[:]:
            self.remove_panel(panel)
            
    def contextMenuEvent(self, event):
        """右键菜单事件"""
        menu = QMenu(self)
        new_panel_action = menu.addAction("新建画板")
        clear_all_action = menu.addAction("清除所有画板")
        
        action = menu.exec_(event.globalPos())
        
        if action == new_panel_action:
            self.request_new_panel(event.pos())
        elif action == clear_all_action:
            self.clear_all_panels()
            
    def request_new_panel(self, position):
        """请求创建新画板（由主窗口处理）"""
        # 这个信号会被主窗口捕获
        pass
        
    def get_panel_count(self):
        """获取画板数量"""
        return len(self.panels)
        
    def get_panels(self):
        """获取所有画板"""
        return self.panels.copy()


class MultiPanelMainWindow(QMainWindow):
    """支持多画板的主窗口"""
    
    def __init__(self):
        super().__init__()
        self.fcs_data = None
        self.column_names = []
        self.selected_points = np.array([], dtype=int)
        
        self.initUI()

    def initUI(self):
        self.setWindowTitle('FCS文件多画板散点图框选工具')
        self.setGeometry(100, 100, 1400, 900)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # 创建控制面板
        control_panel = self.create_control_panel()
        main_layout.addWidget(control_panel, 1)

        # 创建画布容器
        self.canvas_container = CanvasContainer()
        main_layout.addWidget(self.canvas_container, 3)
        
        # 创建初始空白画板
        self.create_new_panel("画板 1", blank=True)

    def create_control_panel(self):
        """创建控制面板"""
        panel = QGroupBox("控制面板")
        layout = QVBoxLayout(panel)

        # 文件操作
        file_group = QGroupBox("文件操作")
        file_layout = QVBoxLayout(file_group)
        
        self.load_btn = QPushButton("加载FCS文件")
        self.load_btn.clicked.connect(self.load_fcs_file)
        file_layout.addWidget(self.load_btn)
        
        # 新建子画板按钮
        self.new_panel_btn = QPushButton("新建子画板")
        self.new_panel_btn.clicked.connect(lambda: self.create_new_panel(f"画板 {self.canvas_container.get_panel_count() + 1}"))
        file_layout.addWidget(self.new_panel_btn)
        
        self.file_label = QLabel("未加载文件")
        self.file_label.setWordWrap(True)
        file_layout.addWidget(self.file_label)
        layout.addWidget(file_group)

        # 轴选择
        axis_group = QGroupBox("坐标轴选择")
        axis_layout = QFormLayout(axis_group)
        self.x_axis_combo = QComboBox()
        self.x_axis_combo.currentIndexChanged.connect(self.update_axes)
        axis_layout.addRow("X轴:", self.x_axis_combo)
        self.y_axis_combo = QComboBox()
        self.y_axis_combo.currentIndexChanged.connect(self.update_axes)
        axis_layout.addRow("Y轴:", self.y_axis_combo)
        layout.addWidget(axis_group)

        # 选择模式
        mode_group = QGroupBox("选择模式")
        mode_layout = QVBoxLayout(mode_group)
        self.mode_group = QButtonGroup(self)
        self.rect_radio = QRadioButton("矩形选择")
        self.rect_radio.setChecked(True)
        self.rect_radio.toggled.connect(self.on_selection_mode_changed)
        mode_layout.addWidget(self.rect_radio)
        self.circle_radio = QRadioButton("圆形选择")
        self.circle_radio.toggled.connect(self.on_selection_mode_changed)
        mode_layout.addWidget(self.circle_radio)
        self.mode_group.addButton(self.rect_radio)
        self.mode_group.addButton(self.circle_radio)
        layout.addWidget(mode_group)

        # 选择控制
        select_group = QGroupBox("选择控制")
        select_layout = QVBoxLayout(select_group)
        self.select_btn = QPushButton("开始框选")
        self.select_btn.setCheckable(True)
        self.select_btn.toggled.connect(self.toggle_selection)
        select_layout.addWidget(self.select_btn)
        self.clear_btn = QPushButton("清除选择")
        self.clear_btn.clicked.connect(self.clear_selection)
        select_layout.addWidget(self.clear_btn)
        self.export_btn = QPushButton("导出选中数据")
        self.export_btn.clicked.connect(self.export_selected_data)
        select_layout.addWidget(self.export_btn)
        layout.addWidget(select_group)

        # 统计信息
        stats_group = QGroupBox("统计信息")
        stats_layout = QVBoxLayout(stats_group)
        self.stats_label = QLabel("选中点数: 0")
        stats_layout.addWidget(self.stats_label)
        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        stats_layout.addWidget(self.details_text)
        layout.addWidget(stats_group)
        
        # 颜色选择
        color_group = QGroupBox("颜色选择")
        color_layout = QFormLayout(color_group)
        self.color_combo = QComboBox()
        self.colors = {
            "红色": "red", "蓝色": "blue", "绿色": "green", "黄色": "yellow", "黑色": "black",
            "紫色": "purple", "橙色": "orange", "青色": "cyan", "品红": "magenta",
            "灰色": "gray", "橄榄绿": "olive", "海军蓝": "navy", "水鸭色": "teal",
            "栗色": "maroon", "石灰色": "lime"
        }
        self.color_combo.addItems(self.colors.keys())
        self.color_combo.currentTextChanged.connect(self.on_color_changed)
        color_layout.addRow("选中点颜色:", self.color_combo)
        layout.addWidget(color_group)

        layout.addStretch()
        return panel

    def create_new_panel(self, panel_name, blank=False, position=None):
        """创建新的子画板"""
        plot_widget = PlotWidget()
        
        if not blank and self.fcs_data is not None:
            plot_widget.set_data(self.fcs_data, self.column_names)
            plot_widget.set_axes(self.x_axis_combo.currentIndex(), self.y_axis_combo.currentIndex())
        
        # 连接信号
        plot_widget.selection_finished.connect(self.on_selection_finished)
        plot_widget.axis_changed.connect(self.on_axis_changed)
        plot_widget.selection_mode_finished.connect(self.on_selection_mode_finished)
        
        if blank:
            plot_widget.update_plot()  # 显示空白画板
        
        # 添加到画布容器
        panel = self.canvas_container.add_panel(plot_widget, position)
        
        return plot_widget

    def load_fcs_file(self):
        """加载FCS文件"""
        filepath, _ = QFileDialog.getOpenFileName(self, "选择FCS文件", "", "FCS Files (*.fcs)")
        if not filepath:
            return
        
        meta, data, load_err = FCSHandler.load_fcs_file(filepath)
        if data is not None:
            self.fcs_data = data
            self.column_names = list(data.columns)
            basename = os.path.basename(filepath)
            self.file_label.setText(
                f"已加载: {basename}\n维度: {data.shape[0]}x{data.shape[1]}"
            )

            self.x_axis_combo.blockSignals(True)
            self.y_axis_combo.blockSignals(True)
            self.x_axis_combo.clear()
            self.y_axis_combo.clear()
            self.x_axis_combo.addItems(self.column_names)
            self.y_axis_combo.addItems(self.column_names)
            if len(self.column_names) >= 2:
                self.x_axis_combo.setCurrentIndex(0)
                self.y_axis_combo.setCurrentIndex(1)
            self.x_axis_combo.blockSignals(False)
            self.y_axis_combo.blockSignals(False)

            # 更新所有画板的数据
            for panel in self.canvas_container.get_panels():
                panel.plot_widget.set_data(self.fcs_data, self.column_names)

            QMessageBox.information(self, "成功", "FCS文件加载成功!")
        else:
            detail = load_err or "未知错误"
            QMessageBox.critical(
                self, "错误", f"加载FCS文件失败。\n\n{detail}"
            )

    def update_axes(self):
        """更新坐标轴"""
        if self.fcs_data is not None:
            x_col = self.x_axis_combo.currentIndex()
            y_col = self.y_axis_combo.currentIndex()
            # 更新所有画板
            for panel in self.canvas_container.get_panels():
                panel.plot_widget.set_axes(x_col, y_col)

    def on_selection_mode_changed(self):
        """选择模式改变"""
        mode = "rectangle" if self.rect_radio.isChecked() else "circle"
        # 同步到所有画板
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.set_selection_mode(mode)

    def toggle_selection(self, checked):
        """切换选择模式"""
        if self.fcs_data is None:
            QMessageBox.warning(self, "警告", "请先加载FCS文件!")
            self.select_btn.setChecked(False)
            return
        self.select_btn.setText("停止框选" if checked else "开始框选")
        # 同步到所有画板
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.start_selection(checked)
            if not checked:
                self.on_selection_finished(panel.plot_widget.selected_points)

    def clear_selection(self):
        """清除选择"""
        # 清除所有画板的选择
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.clear_selection()
        self.stats_label.setText("选中点数: 0")
        self.details_text.clear()

    def export_selected_data(self):
        """导出选中数据"""
        if self.selected_points is None or len(self.selected_points) == 0:
            QMessageBox.warning(self, "警告", "没有选中的数据可以导出!")
            return
        
        filepath, _ = QFileDialog.getSaveFileName(self, "导出数据", "", "CSV Files (*.csv)")
        if not filepath:
            return
            
        selected_data = self.fcs_data.iloc[self.selected_points]
        if FCSHandler.export_data(selected_data, filepath):
            QMessageBox.information(self, "成功", f"数据成功导出到 {filepath}")
        else:
            QMessageBox.critical(self, "错误", "导出数据失败!")

    def on_selection_finished(self, selected_indices):
        """选择完成"""
        self.selected_points = selected_indices
        count = len(self.selected_points)
        self.stats_label.setText(f"选中点数: {count}")
        if count > 0:
            selected_data = self.fcs_data.iloc[self.selected_points]
            self.details_text.setText(str(selected_data.describe()))
        else:
            self.details_text.clear()
            
    def on_axis_changed(self, axis, index):
        """坐标轴改变"""
        if axis == "x":
            self.x_axis_combo.setCurrentIndex(index)
        elif axis == "y":
            self.y_axis_combo.setCurrentIndex(index)

    def on_color_changed(self, color_name):
        """颜色改变"""
        color_value = self.colors.get(color_name, 'red')
        # 设置所有画板选中点颜色
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.set_selected_points_color(color_value)

    def on_selection_mode_finished(self):
        """选择模式完成"""
        self.select_btn.setChecked(False)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MultiPanelMainWindow()
    window.show()
    sys.exit(app.exec_())