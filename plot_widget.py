import time
import numpy as np
import matplotlib.pyplot as plt
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QMenu, QAction, QPushButton, QHBoxLayout, QComboBox, QLabel
from PyQt5.QtCore import pyqtSignal, Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.patches import Rectangle, Circle
from sklearn.cluster import KMeans, DBSCAN

plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 超过该点数时用像素级 plot(',', ...) 绘制全体，显著快于 scatter，框选仍基于全量数据
_FAST_SCATTER_THRESHOLD = 40_000
#这是一个封装了所有 绘图和图表交互 逻辑的自定义界面组件。
#所有与 matplotlib 相关的操作，如绘制散点图、处理鼠标框选（矩形和圆形）、响应右键菜单等，都在这个文件里完成。
#它通过信号（signals）与主窗口通信，实现了UI和绘图逻辑的完全分离。
class PlotWidget(QWidget):
    """
    封装了Matplotlib的绘图和交互逻辑。
    """
    selection_finished = pyqtSignal(np.ndarray)
    axis_changed = pyqtSignal(str, int)
    selection_mode_finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.fcs_data = None
        self.column_names = []
        self.current_x_col = 0
        self.current_y_col = 1
        self.selected_points = np.array([], dtype=int)
        self.selection_mode = "rectangle"
        self.selecting = False
        self.rect_start = None
        self.selection_shape = None
        self.selected_points_color = 'red'
        self.selection_box_color = 'red'
        self._selection_blit_bg = None
        self._selection_blit_ready = False
        self._last_motion_blit_t = 0.0
        self._motion_blit_interval = 1.0 / 60.0
        self.plot_type = 'scatter'  # scatter, density, contour
        self.filtered_data = None
        self._colorbar = None  # 存储colorbar实例，用于清除

        self.initUI()

    def set_plot_type(self, plot_type):
        self.plot_type = plot_type
        self.update_plot()

    def apply_cluster(self, algorithm, n_clusters=3, eps=0.5, min_samples=5):
        if self.fcs_data is None:
            return
        
        # 清除之前的聚类结果，确保每次点击都是全新的聚类
        self.selected_points = np.array([], dtype=int)
        
        data = self.get_filtered_data()
        if data is None:
            return
        
        x_data = data.iloc[:, self.current_x_col].values
        y_data = data.iloc[:, self.current_y_col].values
        data_points = np.vstack((x_data, y_data)).T
        
        try:
            if algorithm == 'kmeans':
                # 限制数据量，避免计算量过大
                if len(data_points) > 10000:
                    # 随机采样10000个点
                    sample_indices = np.random.choice(len(data_points), 10000, replace=False)
                    sample_data = data_points[sample_indices]
                    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
                    labels = kmeans.fit_predict(sample_data)
                    # 找到最大的簇
                    unique, counts = np.unique(labels, return_counts=True)
                    largest_cluster = unique[np.argmax(counts)]
                    # 对所有数据点进行预测
                    all_labels = kmeans.predict(data_points)
                    self.selected_points = np.where(all_labels == largest_cluster)[0]
                else:
                    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
                    labels = kmeans.fit_predict(data_points)
                    unique, counts = np.unique(labels, return_counts=True)
                    largest_cluster = unique[np.argmax(counts)]
                    self.selected_points = np.where(labels == largest_cluster)[0]
            elif algorithm == 'dbscan':
                # 限制数据量，避免计算量过大
                if len(data_points) > 5000:
                    # 随机采样5000个点
                    sample_indices = np.random.choice(len(data_points), 5000, replace=False)
                    sample_data = data_points[sample_indices]
                    # 对DBSCAN参数进行调整，适应数据范围
                    # 计算数据范围的1%作为eps
                    data_range = np.max(data_points, axis=0) - np.min(data_points, axis=0)
                    eps = max(0.01, np.mean(data_range) * 0.01)
                    dbscan = DBSCAN(eps=eps, min_samples=min_samples)
                    labels = dbscan.fit_predict(sample_data)
                    # 找到最大的簇（排除噪声点）
                    valid_labels = labels[labels != -1]
                    if len(valid_labels) > 0:
                        unique, counts = np.unique(valid_labels, return_counts=True)
                        largest_cluster = unique[np.argmax(counts)]
                        # 对所有数据点进行预测
                        all_labels = dbscan.fit_predict(data_points)
                        self.selected_points = np.where(all_labels == largest_cluster)[0]
                else:
                    # 对DBSCAN参数进行调整，适应数据范围
                    data_range = np.max(data_points, axis=0) - np.min(data_points, axis=0)
                    eps = max(0.01, np.mean(data_range) * 0.01)
                    dbscan = DBSCAN(eps=eps, min_samples=min_samples)
                    labels = dbscan.fit_predict(data_points)
                    valid_labels = labels[labels != -1]
                    if len(valid_labels) > 0:
                        unique, counts = np.unique(valid_labels, return_counts=True)
                        largest_cluster = unique[np.argmax(counts)]
                        self.selected_points = np.where(labels == largest_cluster)[0]
        except Exception as e:
            print(f"聚类错误: {e}")
            return
        
        self.update_plot()
        self.selection_finished.emit(self.selected_points)

    def update_data_filter(self, min_value, max_value, filter_column=None):
        if self.fcs_data is None:
            return

        if filter_column is None:
            # 默认使用 FSC-A 列
            fsc_columns = [col for col in self.column_names if 'FSC-A' in col]
            if not fsc_columns:
                return
            filter_column = fsc_columns[0]

        try:
            # 创建过滤掩码
            mask = (self.fcs_data[filter_column] >= min_value) & (self.fcs_data[filter_column] <= max_value)
            self.filtered_data = self.fcs_data[mask]
            
            # 清除之前的选中点，因为数据筛选后选中点可能无效
            self.selected_points = np.array([], dtype=int)
            self.selection_shape = None
            
            # 更新图表
            self.update_plot()
        except Exception as e:
            print(f"数据筛选错误: {e}")
            return

    def get_filtered_data(self):
        return self.filtered_data if self.filtered_data is not None else self.fcs_data

    def _filter_positive_xy(self, x_data, y_data):
        x_arr = np.asarray(x_data)
        y_arr = np.asarray(y_data)
        mask = np.isfinite(x_arr) & np.isfinite(y_arr) & (x_arr > 0) & (y_arr > 0)
        return x_arr[mask], y_arr[mask]

    def _set_log_axes(self):
        self.ax.set_xscale('log', nonpositive='clip')
        self.ax.set_yscale('log', nonpositive='clip')

    def _is_compact_view(self):
        # 非放大模式下画板通常较小，使用更紧凑的坐标样式以放大图面占比
        return self.width() < 900 or self.height() < 650

    def _apply_axes_layout_style(self):
        compact = self._is_compact_view()
        if compact:
            self.figure.subplots_adjust(left=0.08, right=0.995, top=0.96, bottom=0.09)
            title_size = 10
            label_size = 9
            tick_size = 7
            legend_size = 7
        else:
            self.figure.subplots_adjust(left=0.12, right=0.98, top=0.93, bottom=0.12)
            title_size = 13
            label_size = 11
            tick_size = 9
            legend_size = 9

        self.ax.tick_params(axis='both', labelsize=tick_size, pad=1)
        self.ax.xaxis.label.set_size(label_size)
        self.ax.yaxis.label.set_size(label_size)
        self.ax.title.set_size(title_size)
        if self.ax.get_legend() is not None:
            self.ax.legend(fontsize=legend_size)

    def _invalidate_selection_blit(self):
        self._selection_blit_bg = None
        self._selection_blit_ready = False

    def set_selected_points(self, selected_indices):
        """设置选中点（用于跨画板同步）"""
        new_sel = np.asarray(selected_indices, dtype=int)
        if self.selected_points.shape == new_sel.shape and np.array_equal(
            self.selected_points, new_sel
        ):
            return
        self.selected_points = new_sel
        self.update_plot()

    def set_selected_points_color(self, color):
        self.selected_points_color = color
        if len(self.selected_points) > 0:
            self.update_plot()

    def initUI(self):
        layout = QVBoxLayout(self)
        # 增大画板尺寸
        self.figure, self.ax = plt.subplots(figsize=(12, 9), tight_layout=True)
        self.figure.patch.set_facecolor('#f0f7ff')
        self.ax.set_facecolor('#ffffff')
        self._apply_axes_layout_style()
        self.canvas = FigureCanvas(self.figure)
        toolbar = NavigationToolbar(self.canvas, self)

        layout.addWidget(toolbar)
        layout.addWidget(self.canvas)

        self.canvas.mpl_connect('button_press_event', self.on_press)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_motion)
        self.canvas.mpl_connect('button_press_event', self.on_right_click)
        self.canvas.mpl_connect('resize_event', self._on_mpl_canvas_resize)

    def _on_mpl_canvas_resize(self, event):
        self._invalidate_selection_blit()

    def set_data(self, fcs_data, column_names):
        self.fcs_data = fcs_data
        self.column_names = column_names
        self.current_x_col = 0
        self.current_y_col = 1
        self.clear_selection()
        self.update_plot()

    def update_plot(self):
        self._invalidate_selection_blit()
        
        # 清除之前的colorbar
        if self._colorbar is not None:
            try:
                self._colorbar.remove()
            except Exception:
                pass
            self._colorbar = None
        
        # 完全清除当前轴并重新创建，确保布局不会累积调整
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor('#ffffff')

        data = self.get_filtered_data()

        if data is not None:
            try:
                x_label = self.column_names[self.current_x_col]
                y_label = self.column_names[self.current_y_col]
            except Exception:
                x_label = 'X'
                y_label = 'Y'
            
            n_pts = 0
            x_data = None
            y_data = None
            
            try:
                x_data = data.iloc[:, self.current_x_col].values
                y_data = data.iloc[:, self.current_y_col].values
                x_data, y_data = self._filter_positive_xy(x_data, y_data)

                if len(x_data) == 0:
                    raise ValueError("当前坐标轴下没有可用于对数坐标的正数数据")

                n_pts = len(x_data)

                if n_pts > 20000:
                    sample_indices = np.random.choice(n_pts, 20000, replace=False)
                    x_data = x_data[sample_indices]
                    y_data = y_data[sample_indices]
                    n_pts = len(x_data)

                # 根据绘图类型绘制不同的图表
                if self.plot_type == 'scatter':
                    if n_pts > _FAST_SCATTER_THRESHOLD:
                        self.ax.plot(
                            x_data,
                            y_data,
                            ',',
                            color='blue',
                            alpha=0.45,
                            rasterized=True,
                        )
                    else:
                        self.ax.scatter(x_data, y_data, alpha=0.6, s=10, c='blue')
                elif self.plot_type == 'density':
                    # 绘制密度热力图
                    hb = self.ax.hist2d(x_data, y_data, bins=50, cmap='viridis', alpha=0.8)
                    # 添加colorbar，使用固定的位置
                    self._colorbar = self.figure.colorbar(hb[3], ax=self.ax, label='密度', fraction=0.046, pad=0.04)
                elif self.plot_type == 'contour':
                    # 绘制等高线图
                    # 创建直方图数据用于等高线
                    H, xedges, yedges = np.histogram2d(x_data, y_data, bins=50)
                    X, Y = np.meshgrid(xedges[:-1] + np.diff(xedges)/2, yedges[:-1] + np.diff(yedges)/2)
                    # 绘制等高线图
                    contour = self.ax.contourf(X, Y, H.T, levels=10, cmap='viridis', alpha=0.8)
                    # 添加colorbar，使用固定的位置
                    self._colorbar = self.figure.colorbar(contour, ax=self.ax, label='密度', fraction=0.046, pad=0.04)
                self._set_log_axes()
            except Exception as e:
                print(f"绘制图表错误: {e}")
                # 绘制一个简单的散点图作为 fallback
                try:
                    x_data = data.iloc[:, self.current_x_col].values
                    y_data = data.iloc[:, self.current_y_col].values
                    x_data, y_data = self._filter_positive_xy(x_data, y_data)
                    self.ax.scatter(x_data[:10000], y_data[:10000], alpha=0.6, s=10, c='blue')
                    self._set_log_axes()
                except Exception:
                    pass

            try:
                if len(self.selected_points) > 0:
                    valid_indices = self.selected_points[self.selected_points < len(data)]
                    if len(valid_indices) > 0:
                        selected_x = data.iloc[valid_indices, self.current_x_col].values
                        selected_y = data.iloc[valid_indices, self.current_y_col].values
                        selected_x, selected_y = self._filter_positive_xy(selected_x, selected_y)
                        self.ax.scatter(selected_x, selected_y, c=self.selected_points_color, alpha=0.8, s=15, label='选中点')
                        self.ax.legend()
            except Exception as e:
                print(f"绘制选中点错误: {e}")

            self.ax.set_xlabel(x_label)
            self.ax.set_ylabel(y_label)
            mode_text = "矩形" if self.selection_mode == 'rectangle' else "圆形"
            density_note = (
                f" | 共{n_pts}点·高密度显示" if n_pts > _FAST_SCATTER_THRESHOLD else ""
            )
            plot_type_text = {
                'scatter': '散点图',
                'density': '密度热力图',
                'contour': '等高线图'
            }[self.plot_type]
            self.ax.set_title(
                f'FCS数据{plot_type_text}: {x_label} vs {y_label} - {mode_text}框选模式{density_note}'
            )
            self.ax.grid(True, alpha=0.35, color='#b0cfe8', linestyle='-', linewidth=0.6)
        else:
            empty_fontsize = 12 if self._is_compact_view() else 16
            self.ax.text(
                0.5, 0.5, '请加载FCS文件',
                ha='center', va='center',
                transform=self.ax.transAxes, fontsize=empty_fontsize
            )
            self.ax.set_xlabel('X轴')
            self.ax.set_ylabel('Y轴')
            self.ax.set_title('FCS文件散点图框选工具')

        if self.selection_shape:
            self.ax.add_patch(self.selection_shape)

        self._apply_axes_layout_style()

        self.canvas.draw()

    def set_selection_mode(self, mode):
        self.selection_mode = mode
        if self.selection_shape:
            self.selection_shape.remove()
            self.selection_shape = None
            self.canvas.draw_idle()
            self._invalidate_selection_blit()
        self.update_plot()

    def set_axes(self, x_col, y_col):
        self.current_x_col = x_col
        self.current_y_col = y_col

        if len(self.selected_points) > 0:
            self._update_selection_shape_from_points()

        self.update_plot()

    def _update_selection_shape_from_points(self):
        if self.fcs_data is None or len(self.selected_points) == 0:
            return

        # 获取选中点在新坐标系下的数据
        selected_x_data = self.fcs_data.iloc[self.selected_points, self.current_x_col].values
        selected_y_data = self.fcs_data.iloc[self.selected_points, self.current_y_col].values

        if len(selected_x_data) == 0 or len(selected_y_data) == 0:
            if self.selection_shape:
                self.selection_shape.remove()
                self.selection_shape = None
            return

        # 计算新的边界
        min_x, max_x = selected_x_data.min(), selected_x_data.max()
        min_y, max_y = selected_y_data.min(), selected_y_data.max()

        width = max_x - min_x
        height = max_y - min_y

        # 如果之前的选择框存在，就更新它；否则创建一个新的
        if isinstance(self.selection_shape, Rectangle):
            self.selection_shape.set_bounds(min_x, min_y, width, height)
        else:
            # 如果之前是圆形或者不存在，我们创建一个新的矩形来包裹
            if self.selection_shape:
                self.selection_shape.remove()
            self.selection_shape = Rectangle((min_x, min_y), width, height, fill=False, edgecolor=self.selection_box_color, linewidth=1.5)

        # 确保选择模式是矩形，因为我们已经统一为矩形框
        self.selection_mode = "rectangle"


    def clear_selection(self):
        self.selected_points = np.array([], dtype=int)
        if self.selection_shape:
            self.selection_shape.remove()
            self.selection_shape = None
        self.update_plot()

    def start_selection(self, start):
        self.selecting = start

    def on_press(self, event):
        if event.inaxes != self.ax or self.fcs_data is None:
            return

        # 双击删除逻辑
        if event.dblclick:
            if self.selection_shape and self.selection_shape.contains(event)[0]:
                self.clear_selection()
                return

        if not self.selecting:
            return

        # 如果已经有一个选框了，先把它删掉
        if self.selection_shape:
            self.selection_shape.remove()
            self.selection_shape = None

        self.rect_start = (event.xdata, event.ydata)
        if self.selection_mode == "rectangle":
            self.selection_shape = Rectangle(self.rect_start, 0, 0, fill=False, edgecolor=self.selection_box_color, linewidth=1.5)
        else:
            self.selection_shape = Circle(self.rect_start, 0, fill=False, edgecolor=self.selection_box_color, linewidth=1.5)
        self.ax.add_patch(self.selection_shape)
        self.canvas.draw()
        try:
            self._selection_blit_bg = self.canvas.copy_from_bbox(self.ax.bbox)
            self._selection_blit_ready = True
        except Exception:
            self._selection_blit_bg = None
            self._selection_blit_ready = False

    def on_motion(self, event):
        if not self.selecting or self.rect_start is None or event.inaxes != self.ax:
            return

        now = time.perf_counter()
        if now - self._last_motion_blit_t < self._motion_blit_interval:
            return
        self._last_motion_blit_t = now

        x1, y1 = event.xdata, event.ydata
        if x1 is None or y1 is None:
            return

        x0, y0 = self.rect_start
        if self.selection_mode == "rectangle":
            self.selection_shape.set_width(x1 - x0)
            self.selection_shape.set_height(y1 - y0)
            self.selection_shape.set_xy((x0, y0))
        else:
            radius = np.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
            self.selection_shape.set_radius(radius)

        if self._selection_blit_ready and self._selection_blit_bg is not None:
            try:
                self.canvas.restore_region(self._selection_blit_bg)
                self.ax.draw_artist(self.selection_shape)
                self.canvas.blit(self.ax.bbox)
            except Exception:
                self._invalidate_selection_blit()
                self.canvas.draw_idle()
        else:
            self.canvas.draw_idle()

    def on_release(self, event):
        if not self.selecting or self.rect_start is None:
            return

        x_data = self.fcs_data.iloc[:, self.current_x_col].values
        y_data = self.fcs_data.iloc[:, self.current_y_col].values
        points = np.vstack((x_data, y_data)).T

        if self.selection_mode == "rectangle":
            x0, y0 = self.rect_start
            x1, y1 = event.xdata, event.ydata
            min_x, max_x = min(x0, x1), max(x0, x1)
            min_y, max_y = min(y0, y1), max(y0, y1)
            mask = (
                (points[:, 0] >= min_x)
                & (points[:, 0] <= max_x)
                & (points[:, 1] >= min_y)
                & (points[:, 1] <= max_y)
            )
            self.selected_points = np.flatnonzero(mask)
        else:
            center = self.selection_shape.center
            radius = self.selection_shape.radius
            dx = points[:, 0] - center[0]
            dy = points[:, 1] - center[1]
            mask = (dx * dx + dy * dy) <= (radius * radius)
            self.selected_points = np.flatnonzero(mask)

        self.rect_start = None
        self._invalidate_selection_blit()
        # 保持选择框显示，发出完成信号
        self.update_plot()
        self.selection_finished.emit(self.selected_points)  # 简化信号，只传递选中点
        self.selection_mode_finished.emit()  # 发出信号，让主窗口取消"开始框选"按钮的选中状态

    def on_right_click(self, event):
        if event.button == 3 and event.inaxes == self.ax and self.fcs_data is not None:
            context_menu = QMenu(self)
            x_menu = QMenu("设为X轴", self)
            for i, col_name in enumerate(self.column_names):
                action = QAction(col_name, self)
                action.triggered.connect(lambda checked, idx=i: self.axis_changed.emit("x", idx))
                x_menu.addAction(action)
            y_menu = QMenu("设为Y轴", self)
            for i, col_name in enumerate(self.column_names):
                action = QAction(col_name, self)
                action.triggered.connect(lambda checked, idx=i: self.axis_changed.emit("y", idx))
                y_menu.addAction(action)
            context_menu.addMenu(x_menu)
            context_menu.addMenu(y_menu)
            context_menu.exec_(self.mapToGlobal(event.guiEvent.pos()))
