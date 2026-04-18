import os
from PyQt5.QtWidgets import (QMainWindow, QVBoxLayout, QHBoxLayout,
                             QWidget, QPushButton, QLabel, QTextEdit, QGroupBox,
                             QFormLayout, QComboBox, QFileDialog, QMessageBox,
                             QRadioButton, QButtonGroup,
                             QMenu, QFrame, QSplitter, QScrollArea, QToolButton, QAction,
                             QSizePolicy, QStackedWidget, QSlider, QSpinBox, QDoubleSpinBox)
from PyQt5.QtCore import Qt, QPoint, QRect, QSize, pyqtSignal
import numpy as np

from fcs_handler import FCSHandler
from plot_widget import PlotWidget
from data_analysis import AnalysisWidget


APP_STYLESHEET = """
QWidget {
    font-family: "Segoe UI", "Microsoft YaHei UI", sans-serif;
    font-size: 13px;
    color: #0d1b2a;
}
QMainWindow, QWidget#CentralRoot {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #f8fbff, stop:0.5 #eef6ff, stop:1 #e8f4fc);
}
QGroupBox {
    background-color: rgba(255, 255, 255, 0.92);
    border: 1px solid #c5dff5;
    border-radius: 10px;
    margin-top: 14px;
    padding: 12px 10px 10px 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #0466c8;
    font-weight: 600;
}
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #ffffff, stop:1 #dbefff);
    border: 1px solid #7ec8ff;
    border-radius: 8px;
    padding: 8px 14px;
    min-height: 22px;
    color: #023e8a;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #ffffff, stop:1 #c8e7ff);
    border-color: #48b4ff;
}
QPushButton:pressed {
    background: #b8deff;
    border-color: #0096c7;
    padding-top: 10px;
    padding-bottom: 6px;
}
QPushButton:checked {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #90e0ef, stop:1 #48cae4);
    border-color: #0096c7;
    color: #03045e;
    font-weight: 600;
}
QComboBox {
    background-color: #ffffff;
    border: 1px solid #a8d8ff;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 22px;
}
QComboBox:hover { border-color: #48b4ff; }
QComboBox::drop-down { border: none; width: 22px; }
QRadioButton { spacing: 8px; color: #023e8a; }
QRadioButton::indicator {
    width: 16px;
    height: 16px;
}
QLabel { color: #0d1b2a; }
QTextEdit, QPlainTextEdit {
    background-color: #ffffff;
    border: 1px solid #b6e0ff;
    border-radius: 8px;
    padding: 6px;
    selection-background-color: #90e0ef;
}
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical {
    background: #e3f2fd;
    width: 10px;
    margin: 2px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #7ec8ff;
    min-height: 24px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover { background: #48b4ff; }
QMenu {
    background-color: #ffffff;
    border: 1px solid #7ec8ff;
    border-radius: 8px;
    padding: 4px;
}
QMenu::item { padding: 8px 28px; border-radius: 6px; }
QMenu::item:selected { background-color: #c8e7ff; color: #023e8a; }
QToolButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #ffffff, stop:1 #dbefff);
    border: 1px solid #7ec8ff;
    border-radius: 8px;
    padding: 6px;
    color: #023e8a;
    font-weight: 600;
}
QToolButton:hover {
    background: #e8f6ff;
    border-color: #48b4ff;
}
QToolButton:pressed {
    background: #b8deff;
    padding-top: 8px;
    padding-bottom: 4px;
}
QSplitter::handle {
    background: #b6e0ff;
    width: 3px;
}
QSplitter::handle:hover { background: #48b4ff; }
QPushButton#ImportCtaButton {
    font-size: 15px;
    font-weight: 600;
    padding: 16px 32px;
    min-height: 32px;
    min-width: 260px;
    color: #023e8a;
    border: 2px solid #48b4ff;
    border-radius: 12px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #ffffff, stop:1 #c8e7ff);
}
QPushButton#ImportCtaButton:hover {
    border-color: #0096c7;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #ffffff, stop:1 #90e0ef);
}
QPushButton#ImportCtaButton:pressed {
    padding-top: 18px;
    padding-bottom: 14px;
}
"""


class PlotPanel(QFrame):
    """可拖拽和调整大小的画板面板"""
    closed = pyqtSignal(object)  # 发送被关闭的面板对象
    enlarge_requested = pyqtSignal(object)

    def __init__(self, plot_widget, parent=None):
        super().__init__(parent)
        self.plot_widget = plot_widget
        self.mapping_mode = "strong"  # strong / weak
        self.setFrameStyle(QFrame.Box)
        self.setLineWidth(2)
        self.setStyleSheet("""
            PlotPanel {
                background-color: #ffffff;
                border: 2px solid #7ec8ff;
                border-radius: 10px;
            }
            PlotPanel:hover {
                border: 2px solid #48b4ff;
                box-shadow: none;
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
        
        # 设置最小尺寸
        self.setMinimumSize(300, 200)
        
        # 启用鼠标跟踪
        self.setMouseTracking(True)
        self._update_mapping_tooltip()

    def set_mapping_mode(self, mode):
        if mode not in ("strong", "weak"):
            return
        if self.mapping_mode == mode:
            return
        self.mapping_mode = mode
        if self.mapping_mode == "weak":
            # 切到弱映射时立即清空该画板历史框选，避免保留映射残留效果
            self.plot_widget.clear_selection()
        self._update_mapping_tooltip()

    def _update_mapping_tooltip(self):
        mode_text = "强映射" if self.mapping_mode == "strong" else "弱映射"
        self.setToolTip(f"当前映射模式: {mode_text}")
        
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_start_pos = event.pos()
            self.original_pos = self.pos()
            self.raise_()  # 将面板置于最上层
            
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.dragging and event.buttons() & Qt.LeftButton:
            # 计算新位置
            delta = event.pos() - self.drag_start_pos
            new_pos = self.original_pos + delta
            
            # 确保面板不会移出父容器
            parent_rect = self.parent().rect()
            new_rect = QRect(new_pos, self.size())
            
            if parent_rect.contains(new_rect):
                self.move(new_pos)
                
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.LeftButton:
            self.dragging = False
            
    def contextMenuEvent(self, event):
        """右键菜单事件"""
        menu = QMenu(self)
        mapping_menu = menu.addMenu("映射模式")
        strong_mapping_action = QAction("强映射", self)
        strong_mapping_action.setCheckable(True)
        strong_mapping_action.setChecked(self.mapping_mode == "strong")
        mapping_menu.addAction(strong_mapping_action)

        weak_mapping_action = QAction("弱映射", self)
        weak_mapping_action.setCheckable(True)
        weak_mapping_action.setChecked(self.mapping_mode == "weak")
        mapping_menu.addAction(weak_mapping_action)

        menu.addSeparator()
        clear_selection_action = menu.addAction("取消数据框选")
        menu.addSeparator()
        enlarge_action = menu.addAction("放大")
        menu.addSeparator()
        close_action = menu.addAction("关闭画板")
        action = menu.exec_(event.globalPos())

        if action == strong_mapping_action:
            self.set_mapping_mode("strong")
        elif action == weak_mapping_action:
            self.set_mapping_mode("weak")
        elif action == clear_selection_action:
            # 仅清除当前子画板框选，不影响其它画板
            self.plot_widget.clear_selection()
        elif action == enlarge_action:
            self.enlarge_requested.emit(self)
        elif action == close_action:
            self.closed.emit(self)


class CanvasContainer(QWidget):
    """画布容器，支持自由放置多个画板"""
    new_panel_requested = pyqtSignal(QPoint)  # 请求新建画板的信号
    resized = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            CanvasContainer {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #e8f4fc, stop:1 #dceefb);
                border-left: 1px solid #b6e0ff;
            }
        """)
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
            # 发送新建画板请求信号
            self.new_panel_requested.emit(event.pos())
        elif action == clear_all_action:
            self.clear_all_panels()
            
    def get_panel_count(self):
        """获取画板数量"""
        return len(self.panels)
        
    def get_panels(self):
        """获取所有画板"""
        return self.panels.copy()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resized.emit()


class PanelEnlargeOverlay(QFrame):
    """将子画板铺满画布区域显示，Esc 或按钮返回。"""

    def __init__(self, canvas_container, source_panel, main_window, parent=None):
        super().__init__(parent or canvas_container)
        self._canvas = canvas_container
        self._source_panel = source_panel
        self._plot_widget = source_panel.plot_widget
        self._main_window = main_window
        self.setObjectName("PanelEnlargeOverlay")
        self.setStyleSheet("""
            QFrame#PanelEnlargeOverlay {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #f0f9ff, stop:1 #e0f2fe);
                border: 2px solid #48b4ff;
                border-radius: 12px;
            }
        """)
        self.setFocusPolicy(Qt.StrongFocus)

        bar = QHBoxLayout()
        bar.setContentsMargins(12, 8, 12, 8)
        hint = QLabel("放大视图 · Esc 返回")
        hint.setStyleSheet("color: #023e8a; font-weight: 600; border: none; background: transparent;")
        back_btn = QPushButton("返回")
        back_btn.setToolTip("关闭放大并还原到多画板布局")
        back_btn.clicked.connect(self._restore)
        bar.addWidget(hint)
        bar.addStretch(1)
        bar.addWidget(back_btn)

        inner = QVBoxLayout(self)
        inner.setContentsMargins(8, 0, 8, 8)
        inner.setSpacing(0)
        inner.addLayout(bar)

        lay = source_panel.layout()
        if lay is not None:
            lay.removeWidget(self._plot_widget)
        self._plot_widget.setParent(self)
        inner.addWidget(self._plot_widget, 1)

        self._source_panel.hide()
        self.setGeometry(self._canvas.rect())
        self.show()
        self.raise_()
        self.setFocus(Qt.OtherFocusReason)

    def _restore(self):
        inner_layout = self.layout()
        if inner_layout is not None:
            inner_layout.removeWidget(self._plot_widget)
        self._plot_widget.setParent(self._source_panel)
        sl = self._source_panel.layout()
        if sl is not None:
            sl.addWidget(self._plot_widget)
        self._source_panel.show()
        self._main_window._enlarge_overlay = None
        self.deleteLater()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self._restore()
        else:
            super().keyPressEvent(event)

    def sync_geometry(self):
        if self._canvas is not None:
            self.setGeometry(self._canvas.rect())


#这是新的 主窗口模块 。
#它包含了应用界面的布局（控制面板、按钮、标签等）
#并负责协调其他模块来完成任务
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.fcs_data = None
        self.column_names = []
        self.selected_points = np.array([], dtype=int)
        self._enlarge_overlay = None
        self._saved_sidebar_width = 300

        self.initUI()

    def initUI(self):
        self.setWindowTitle('流式细胞术智能门控分析系统')
        self.setGeometry(100, 100, 1400, 900)

        central_widget = QWidget()
        central_widget.setObjectName("CentralRoot")
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)

        self.sidebar_toggle = QToolButton()
        self.sidebar_toggle.setCheckable(True)
        self.sidebar_toggle.setChecked(True)
        self.sidebar_toggle.setText("⟨")
        self.sidebar_toggle.setFixedWidth(36)
        self.sidebar_toggle.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.MinimumExpanding)
        self.sidebar_toggle.setToolTip("收起侧边栏")
        self.sidebar_toggle.toggled.connect(self._on_sidebar_toggled)
        main_layout.addWidget(self.sidebar_toggle, 0, Qt.AlignTop)

        control_panel = self.create_control_panel()
        self._sidebar_scroll = QScrollArea()
        self._sidebar_scroll.setWidgetResizable(True)
        self._sidebar_scroll.setWidget(control_panel)
        self._sidebar_scroll.setMinimumWidth(260)
        self._sidebar_scroll.setMaximumWidth(420)
        self._sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.canvas_container = CanvasContainer()
        self.canvas_container.resized.connect(self._on_canvas_resized)

        self._workspace_stack = QStackedWidget()
        self._import_hint_page = QWidget()
        self._import_hint_page.setObjectName("ImportHintPage")
        self._import_hint_page.setStyleSheet("""
            QWidget#ImportHintPage {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #e8f4fc, stop:1 #dceefb);
            }
        """)
        hint_layout = QVBoxLayout(self._import_hint_page)
        hint_layout.addStretch(1)
        self._import_cta_btn = QPushButton("请导入文件进行分析")
        self._import_cta_btn.setObjectName("ImportCtaButton")
        self._import_cta_btn.setCursor(Qt.PointingHandCursor)
        self._import_cta_btn.setToolTip("选择 FCS 文件并开始分析")
        self._import_cta_btn.clicked.connect(self.load_fcs_file)
        hint_layout.addWidget(self._import_cta_btn, 0, Qt.AlignCenter)
        hint_layout.addStretch(2)

        self._workspace_stack.addWidget(self._import_hint_page)
        self._workspace_stack.addWidget(self.canvas_container)
        self._workspace_stack.setCurrentWidget(self._import_hint_page)

        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.addWidget(self._sidebar_scroll)
        self.main_splitter.addWidget(self._workspace_stack)
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setSizes([320, 1080])

        main_layout.addWidget(self.main_splitter, 1)
        
        # 连接画布容器的信号
        self.canvas_container.new_panel_requested.connect(self.on_new_panel_requested)

    def create_control_panel(self):
        panel = QGroupBox("控制面板")
        layout = QVBoxLayout(panel)

        # File operations
        file_group = QGroupBox("文件操作")
        file_layout = QVBoxLayout(file_group)
        self.load_btn = QPushButton("加载FCS文件")
        self.load_btn.clicked.connect(self.load_fcs_file)
        file_layout.addWidget(self.load_btn)
        
        # 新建子画板按钮（未加载数据时创建空白画板）
        self.new_panel_btn = QPushButton("新建子画板")
        self.new_panel_btn.clicked.connect(self._on_new_panel_button)
        file_layout.addWidget(self.new_panel_btn)
        
        self.file_label = QLabel("未加载文件")
        self.file_label.setWordWrap(True)
        file_layout.addWidget(self.file_label)
        layout.addWidget(file_group)

        # 数据分析功能
        analysis_group = QGroupBox("数据分析")
        analysis_layout = QVBoxLayout(analysis_group)
        
        self.analysis_btn = QPushButton("打开数据分析面板")
        self.analysis_btn.clicked.connect(self.open_analysis_panel)
        analysis_layout.addWidget(self.analysis_btn)
        
        layout.addWidget(analysis_group)

        # Axis selection
        axis_group = QGroupBox("坐标轴选择")
        axis_layout = QFormLayout(axis_group)
        self.x_axis_combo = QComboBox()
        self.x_axis_combo.currentIndexChanged.connect(self.update_axes)
        axis_layout.addRow("X轴:", self.x_axis_combo)
        self.y_axis_combo = QComboBox()
        self.y_axis_combo.currentIndexChanged.connect(self.update_axes)
        axis_layout.addRow("Y轴:", self.y_axis_combo)
        layout.addWidget(axis_group)

        # Selection mode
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

        # Selection control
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

        # Stats
        stats_group = QGroupBox("统计信息")
        stats_layout = QVBoxLayout(stats_group)
        self.stats_label = QLabel("选中点数: 0")
        stats_layout.addWidget(self.stats_label)
        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        stats_layout.addWidget(self.details_text)
        layout.addWidget(stats_group)
        
        # Color selection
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

        # 绘图类型
        plot_type_group = QGroupBox("绘图类型")
        plot_type_layout = QFormLayout(plot_type_group)
        self.plot_type_combo = QComboBox()
        self.plot_type_combo.addItems(["散点图", "密度热力图", "等高线图"])
        self.plot_type_combo.currentIndexChanged.connect(self.on_plot_type_changed)
        plot_type_layout.addRow("绘图类型:", self.plot_type_combo)
        layout.addWidget(plot_type_group)

        # 聚类算法
        cluster_group = QGroupBox("聚类算法")
        cluster_layout = QVBoxLayout(cluster_group)
        self._last_cluster_time = 0  # 上次聚类时间
        self._cluster_cooldown = 500  # 冷却时间（毫秒）
        
        def cluster_with_cooldown(algorithm):
            from PyQt5.QtCore import QDateTime
            current_time = QDateTime.currentMSecsSinceEpoch()
            if current_time - self._last_cluster_time < self._cluster_cooldown:
                return
            self._last_cluster_time = current_time
            self.apply_cluster(algorithm)
        
        kmeans_btn = QPushButton("KMeans 聚类")
        kmeans_btn.clicked.connect(lambda: cluster_with_cooldown('kmeans'))
        cluster_layout.addWidget(kmeans_btn)
        dbscan_btn = QPushButton("DBSCAN 聚类")
        dbscan_btn.clicked.connect(lambda: cluster_with_cooldown('dbscan'))
        cluster_layout.addWidget(dbscan_btn)
        layout.addWidget(cluster_group)

        # 数据筛选
        filter_group = QGroupBox("数据筛选")
        filter_layout = QVBoxLayout(filter_group)
        
        # FSC-A 筛选
        fsc_layout = QVBoxLayout()
        fsc_label = QLabel("FSC-A 数值范围:")
        fsc_layout.addWidget(fsc_label)
        
        slider_layout = QHBoxLayout()
        self.fsc_min_spin = QDoubleSpinBox()
        self.fsc_min_spin.setRange(0, 1000000)
        self.fsc_min_spin.setValue(0)
        self.fsc_min_spin.valueChanged.connect(self.on_filter_changed)
        
        self.fsc_slider = QSlider(Qt.Horizontal)
        self.fsc_slider.setRange(0, 1000)
        self.fsc_slider.setValue(0)
        self.fsc_slider.valueChanged.connect(self.on_filter_slider_changed)
        
        self.fsc_max_spin = QDoubleSpinBox()
        self.fsc_max_spin.setRange(0, 1000000)
        self.fsc_max_spin.setValue(1000000)
        self.fsc_max_spin.valueChanged.connect(self.on_filter_changed)
        
        slider_layout.addWidget(self.fsc_min_spin)
        slider_layout.addWidget(self.fsc_slider)
        slider_layout.addWidget(self.fsc_max_spin)
        fsc_layout.addLayout(slider_layout)
        
        filter_layout.addLayout(fsc_layout)
        layout.addWidget(filter_group)

        # 主题切换
        theme_group = QGroupBox("主题设置")
        theme_layout = QFormLayout(theme_group)
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["浅色主题", "深色主题"])
        self.theme_combo.currentIndexChanged.connect(self.on_theme_changed)
        theme_layout.addRow("主题:", self.theme_combo)
        layout.addWidget(theme_group)

        layout.addStretch()
        return panel

    def _show_canvas_workspace(self):
        self._workspace_stack.setCurrentWidget(self.canvas_container)

    def _on_new_panel_button(self):
        blank = self.fcs_data is None
        self.create_new_panel(
            f"画板 {self.canvas_container.get_panel_count() + 1}",
            blank=blank,
        )

    def create_new_panel(self, panel_name, blank=False, position=None):
        """创建新的子画板"""
        self._show_canvas_workspace()
        plot_widget = PlotWidget()
        
        if not blank and self.fcs_data is not None:
            plot_widget.set_data(self.fcs_data, self.column_names)
            plot_widget.set_axes(self.x_axis_combo.currentIndex(), self.y_axis_combo.currentIndex())
        
        # 连接信号
        plot_widget.selection_finished.connect(self.on_selection_finished)
        plot_widget.axis_changed.connect(self.on_axis_changed)
        plot_widget.selection_mode_finished.connect(self.on_selection_mode_finished)
        
        # 关键：同步现有的选中点数据到新画板
        if len(self.selected_points) > 0:
            plot_widget.set_selected_points(self.selected_points)
        
        if blank:
            plot_widget.update_plot()  # 显示空白画板
        
        # 添加到画布容器
        panel = self.canvas_container.add_panel(plot_widget, position)
        panel.enlarge_requested.connect(self._on_panel_enlarge)

        return plot_widget

    def _on_sidebar_toggled(self, checked):
        total = max(self.main_splitter.width(), 500)
        if checked:
            w = max(getattr(self, "_saved_sidebar_width", 300), 240)
            self._sidebar_scroll.show()
            self.main_splitter.setSizes([w, max(total - w, 300)])
            self.sidebar_toggle.setText("⟨")
            self.sidebar_toggle.setToolTip("收起侧边栏")
        else:
            sizes = self.main_splitter.sizes()
            if sizes and sizes[0] > 0:
                self._saved_sidebar_width = sizes[0]
            self._sidebar_scroll.hide()
            self.main_splitter.setSizes([0, total])
            self.sidebar_toggle.setText("⟩")
            self.sidebar_toggle.setToolTip("展开侧边栏")

    def _on_canvas_resized(self):
        if self._enlarge_overlay is not None:
            self._enlarge_overlay.sync_geometry()

    def _on_panel_enlarge(self, panel):
        if self._enlarge_overlay is not None:
            return
        self._enlarge_overlay = PanelEnlargeOverlay(
            self.canvas_container, panel, self, self.canvas_container
        )

    def request_new_panel(self, position):
        """请求创建新画板"""
        blank = self.fcs_data is None
        self.create_new_panel(
            f"画板 {self.canvas_container.get_panel_count() + 1}",
            blank=blank,
            position=position,
        )

    def on_new_panel_requested(self, position):
        """处理新建画板请求"""
        blank = self.fcs_data is None
        self.create_new_panel(
            f"画板 {self.canvas_container.get_panel_count() + 1}",
            blank=blank,
            position=position,
        )

    def load_fcs_file(self):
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

            if self.canvas_container.get_panel_count() == 0:
                self.create_new_panel("画板 1", blank=False)
            else:
                for panel in self.canvas_container.get_panels():
                    panel.plot_widget.set_data(self.fcs_data, self.column_names)
                    panel.plot_widget.set_axes(0, 1)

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
            # 更新所有画板的坐标轴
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
        # 仅同步“是否处于框选状态”，不要在停止时再人工触发一次选择完成，
        # 否则会用空/旧选择覆盖刚完成的真实框选结果，导致多画板逻辑错乱。
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.start_selection(checked)

    def clear_selection(self):
        """清除选择"""
        # 清除所有画板的选择
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.clear_selection()
        self.stats_label.setText("选中点数: 0")
        self.details_text.clear()
    def export_selected_data(self):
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
        """处理选择完成事件 - 核心功能：跨画板同步选中点"""
        source_widget = self.sender()
        source_panel = None
        if isinstance(source_widget, PlotWidget):
            for panel in self.canvas_container.get_panels():
                if panel.plot_widget is source_widget:
                    source_panel = panel
                    break

        # 弱映射选择是一次性任务：只在当前画板生效，不进入全局映射队列
        if source_panel is not None and source_panel.mapping_mode == "weak":
            count = len(selected_indices)
            self.stats_label.setText(f"选中点数: {count}")
            if count > 0 and self.fcs_data is not None:
                selected_data = self.fcs_data.iloc[selected_indices]
                self.details_text.setText(str(selected_data.describe()))
            else:
                self.details_text.clear()
            return

        # 强映射选择进入全局队列：用于后续新建画板继承、分析、导出等功能
        self.selected_points = selected_indices
        count = len(self.selected_points)
        self.stats_label.setText(f"选中点数: {count}")
        if count > 0 and self.fcs_data is not None:
            selected_data = self.fcs_data.iloc[self.selected_points]
            self.details_text.setText(str(selected_data.describe()))
        else:
            self.details_text.clear()

        # 强映射：同步到其它强映射画板；弱映射不接收
        for panel in self.canvas_container.get_panels():
            if panel is source_panel:
                continue
            if panel.mapping_mode == "weak":
                continue
            panel.plot_widget.set_selected_points(self.selected_points)
            
    def on_axis_changed(self, axis, index):
        if axis == "x":
            self.x_axis_combo.setCurrentIndex(index)
        elif axis == "y":
            self.y_axis_combo.setCurrentIndex(index)
        
        # 更新所有画板的坐标轴
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.set_axes(self.x_axis_combo.currentIndex(), self.y_axis_combo.currentIndex())

    def on_color_changed(self, color_name):
        """颜色改变"""
        color_value = self.colors.get(color_name, 'red')
        # 设置所有画板选中点颜色
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.set_selected_points_color(color_value)

    def on_selection_mode_finished(self):
        """
        当PlotWidget完成一次框选后，自动取消"开始框选"按钮的选中状态。
        """
        self.select_btn.setChecked(False)

    def open_analysis_panel(self):
        """打开数据分析面板"""
        if self.fcs_data is None:
            QMessageBox.warning(self, "警告", "请先加载FCS文件!")
            return
        
        # 创建数据分析窗口
        self.analysis_window = QMainWindow(self)
        self.analysis_window.setWindowTitle("数据分析面板")
        self.analysis_window.setGeometry(200, 200, 1000, 800)
        
        # 创建数据分析组件
        analysis_widget = AnalysisWidget()
        analysis_widget.set_data(self.fcs_data, self.column_names)
        
        # 如果有选中数据，传递给分析组件
        if len(self.selected_points) > 0:
            analysis_widget.set_selected_indices(self.selected_points)
        
        self.analysis_window.setCentralWidget(analysis_widget)
        self.analysis_window.show()

    def on_plot_type_changed(self, index):
        """处理绘图类型切换"""
        plot_types = ['scatter', 'density', 'contour']
        plot_type = plot_types[index]
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.set_plot_type(plot_type)

    def apply_cluster(self, algorithm):
        """应用聚类算法"""
        if self.fcs_data is None:
            QMessageBox.warning(self, "警告", "请先加载FCS文件!")
            return
        
        for panel in self.canvas_container.get_panels():
            # 先清除之前的聚类结果，确保每次点击都是全新的聚类
            panel.plot_widget.selected_points = np.array([], dtype=int)
            panel.plot_widget.selection_shape = None
            panel.plot_widget.apply_cluster(algorithm)

    def on_filter_changed(self, value):
        """处理筛选值变化"""
        min_value = self.fsc_min_spin.value()
        max_value = self.fsc_max_spin.value()
        
        if min_value > max_value:
            # 确保最小值不大于最大值
            self.fsc_min_spin.setValue(max_value)
            min_value = max_value
        
        # 同步滑块位置
        # 将实际数值范围映射到滑块的0-1000范围
        if max_value > 0:
            slider_value = int((min_value / max_value) * 1000)
            self.fsc_slider.setValue(slider_value)
        
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.update_data_filter(min_value, max_value)

    def on_filter_slider_changed(self, value):
        """处理滑块变化"""
        # 将滑块值映射回实际数值范围
        max_value = self.fsc_max_spin.value()
        min_value = (value / 1000) * max_value
        self.fsc_min_spin.setValue(min_value)
        
        for panel in self.canvas_container.get_panels():
            panel.plot_widget.update_data_filter(min_value, max_value)

    def on_theme_changed(self, index):
        """处理主题切换"""
        if index == 0:  # 浅色主题
            self.setStyleSheet(APP_STYLESHEET)
        else:  # 深色主题
            dark_stylesheet = """
            QWidget {
                font-family: "Segoe UI", "Microsoft YaHei UI", sans-serif;
                font-size: 13px;
                color: #e0e0e0;
            }
            QMainWindow, QWidget#CentralRoot {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #1a1a2e, stop:0.5 #16213e, stop:1 #0f3460);
            }
            QGroupBox {
                background-color: rgba(30, 41, 59, 0.92);
                border: 1px solid #334155;
                border-radius: 10px;
                margin-top: 14px;
                padding: 12px 10px 10px 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
                color: #60a5fa;
                font-weight: 600;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #334155, stop:1 #1e293b);
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 8px 14px;
                min-height: 22px;
                color: #e0e0e0;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #475569, stop:1 #334155);
                border-color: #64748b;
            }
            QPushButton:pressed {
                background: #334155;
                border-color: #60a5fa;
                padding-top: 10px;
                padding-bottom: 6px;
            }
            QPushButton:checked {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1e40af, stop:1 #1e3a8a);
                border-color: #3b82f6;
                color: #ffffff;
                font-weight: 600;
            }
            QComboBox {
                background-color: #334155;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 4px 8px;
                min-height: 22px;
                color: #e0e0e0;
            }
            QComboBox:hover { border-color: #64748b; }
            QComboBox::drop-down { border: none; width: 22px; }
            QRadioButton { spacing: 8px; color: #e0e0e0; }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
            }
            QLabel { color: #e0e0e0; }
            QTextEdit, QPlainTextEdit {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 6px;
                color: #e0e0e0;
                selection-background-color: #3b82f6;
            }
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical {
                background: #1e293b;
                width: 10px;
                margin: 2px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #475569;
                min-height: 24px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover { background: #64748b; }
            QMenu {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 4px;
            }
            QMenu::item { padding: 8px 28px; border-radius: 6px; color: #e0e0e0; }
            QMenu::item:selected { background-color: #334155; color: #ffffff; }
            QToolButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #334155, stop:1 #1e293b);
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 6px;
                color: #e0e0e0;
                font-weight: 600;
            }
            QToolButton:hover {
                background: #475569;
                border-color: #64748b;
            }
            QToolButton:pressed {
                background: #334155;
                padding-top: 8px;
                padding-bottom: 4px;
            }
            QSplitter::handle {
                background: #475569;
                width: 3px;
            }
            QSplitter::handle:hover { background: #64748b; }
            QPushButton#ImportCtaButton {
                font-size: 15px;
                font-weight: 600;
                padding: 16px 32px;
                min-height: 32px;
                min-width: 260px;
                color: #e0e0e0;
                border: 2px solid #60a5fa;
                border-radius: 12px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #334155, stop:1 #1e293b);
            }
            QPushButton#ImportCtaButton:hover {
                border-color: #3b82f6;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #475569, stop:1 #334155);
            }
            QPushButton#ImportCtaButton:pressed {
                padding-top: 18px;
                padding-bottom: 14px;
            }
            """
            self.setStyleSheet(dark_stylesheet)
            
            # 更新所有画板的背景色
            for panel in self.canvas_container.get_panels():
                panel.plot_widget.figure.patch.set_facecolor('#1e293b')
                panel.plot_widget.ax.set_facecolor('#1e293b')
                panel.plot_widget.update_plot()

