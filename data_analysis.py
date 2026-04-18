"""
数据分析模块 - 提供多种图表可视化功能
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QComboBox, QPushButton, 
                             QLabel, QHBoxLayout, QTextEdit, QMessageBox,
                             QProgressBar, QApplication)
from PyQt5.QtCore import pyqtSignal, QDateTime, QTimer
from PyQt5.QtCore import Qt

# 导入 AI 分析类（不在此处依赖 openai，openai 在首次创建分析器时加载）
try:
    from ai_analyzer import AIDataAnalyzer
except ImportError as _e:
    AIDataAnalyzer = None
    _AI_ANALYZER_IMPORT_ERROR = str(_e)
else:
    _AI_ANALYZER_IMPORT_ERROR = None


class AnalysisWidget(QWidget):
    """数据分析基础组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = None
        self.selected_indices = []
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI布局"""
        self.layout = QVBoxLayout(self)
        
        # 图表类型选择
        self.chart_type_combo = QComboBox()
        self.chart_type_combo.addItems(["直方图", "饼状图", "折线图", "散点图矩阵", "相关性热图"])
        self.chart_type_combo.currentTextChanged.connect(self.update_chart)
        self.layout.addWidget(QLabel("图表类型:"))
        self.layout.addWidget(self.chart_type_combo)
        
        # 参数选择
        self.param_combo = QComboBox()
        self.layout.addWidget(QLabel("选择参数:"))
        self.layout.addWidget(self.param_combo)
        
        # 刷新按钮
        self.refresh_btn = QPushButton("刷新图表")
        self.refresh_btn.clicked.connect(self.update_chart)
        self.layout.addWidget(self.refresh_btn)
        
        # AI 分析（始终显示入口；缺少依赖时在点击时提示）
        ai_layout = QHBoxLayout()
        self.ai_analyze_btn = QPushButton("AI智能分析")
        self.ai_analyze_btn.clicked.connect(self.run_ai_analysis)
        ai_layout.addWidget(self.ai_analyze_btn)

        self.ai_quick_btn = QPushButton("快速分析")
        self.ai_quick_btn.clicked.connect(self.run_quick_analysis)
        ai_layout.addWidget(self.ai_quick_btn)

        self.ai_chat_btn = QPushButton("AI对话")
        self.ai_chat_btn.clicked.connect(self.open_chat_dialog)
        ai_layout.addWidget(self.ai_chat_btn)

        self.layout.addLayout(ai_layout)

        # 图表画布
        self.figure = Figure(figsize=(8, 6))
        self.canvas = FigureCanvas(self.figure)
        self.layout.addWidget(self.canvas)

        self.ai_result_text = QTextEdit()
        self.ai_result_text.setReadOnly(True)
        self.ai_result_text.setMaximumHeight(200)
        self.ai_result_text.setPlaceholderText("AI分析结果将显示在这里...")
        self.layout.addWidget(QLabel("AI分析结果:"))
        self.layout.addWidget(self.ai_result_text)
    
    def set_data(self, data, column_names):
        """设置数据"""
        self.data = data
        self.column_names = column_names
        self.param_combo.clear()
        self.param_combo.addItems(column_names)
        self.update_chart()
    
    def set_selected_indices(self, indices):
        """设置选中点索引"""
        self.selected_indices = indices
        self.update_chart()

    def _positive_values(self, values):
        arr = np.asarray(values)
        return arr[np.isfinite(arr) & (arr > 0)]
    
    def update_chart(self):
        """根据选择的图表类型更新图表"""
        if self.data is None or len(self.column_names) == 0:
            return
        
        chart_type = self.chart_type_combo.currentText()
        selected_param = self.param_combo.currentText()
        
        try:
            self.figure.clear()
            
            if chart_type == "直方图":
                self.plot_histogram(selected_param)
            elif chart_type == "饼状图":
                self.plot_pie_chart(selected_param)
            elif chart_type == "折线图":
                self.plot_line_chart(selected_param)
            elif chart_type == "散点图矩阵":
                self.plot_scatter_matrix()
            elif chart_type == "相关性热图":
                self.plot_correlation_heatmap()
            
            self.canvas.draw()
        except Exception as e:
            print(f"更新图表错误: {e}")
            # 显示错误信息
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, f"图表绘制失败: {str(e)}", 
                    ha='center', va='center', transform=ax.transAxes)
            self.canvas.draw()
    
    def plot_histogram(self, param_name):
        """绘制直方图"""
        ax = self.figure.add_subplot(111)
        param_data = self._positive_values(self.data[param_name])
        if len(param_data) == 0:
            ax.text(0.5, 0.5, "无正数数据，无法使用对数坐标", ha='center', va='center', transform=ax.transAxes)
            return
        
        # 绘制整体数据直方图
        ax.hist(param_data, bins=50, alpha=0.7, label='全部数据', color='lightblue')
        
        # 如果有选中数据，绘制选中数据的直方图
        if self.selected_indices:
            selected_data = self._positive_values(self.data.iloc[self.selected_indices][param_name])
            if len(selected_data) > 0:
                ax.hist(selected_data, bins=50, alpha=0.7, label='选中数据', color='red')
        
        ax.set_title(f'{param_name} - 直方图')
        ax.set_xlabel(param_name)
        ax.set_ylabel('频数')
        ax.set_xscale('log', nonpositive='clip')
        ax.set_yscale('log', nonpositive='clip')
        ax.legend()
        ax.grid(True, alpha=0.3)
    
    def plot_pie_chart(self, param_name):
        """绘制饼状图"""
        ax = self.figure.add_subplot(111)
        param_data = self.data[param_name]
        
        # 将数据分成几个区间
        bins = np.linspace(param_data.min(), param_data.max(), 6)
        labels = [f'{bins[i]:.1f}-{bins[i+1]:.1f}' for i in range(len(bins)-1)]
        
        # 计算每个区间的数据量
        counts, _ = np.histogram(param_data, bins=bins)
        
        # 如果有选中数据，计算选中数据的分布
        if self.selected_indices:
            selected_data = self.data.iloc[self.selected_indices][param_name]
            selected_counts, _ = np.histogram(selected_data, bins=bins)
            
            # 绘制两个饼图对比
            ax.pie(counts, labels=labels, autopct='%1.1f%%', startangle=90)
            ax.set_title(f'{param_name} - 全部数据分布')
        else:
            ax.pie(counts, labels=labels, autopct='%1.1f%%', startangle=90)
            ax.set_title(f'{param_name} - 数据分布')
    
    def plot_line_chart(self, param_name):
        """绘制折线图（时间序列或排序后的数据）"""
        ax = self.figure.add_subplot(111)
        param_data = self._positive_values(self.data[param_name])
        if len(param_data) == 0:
            ax.text(0.5, 0.5, "无正数数据，无法使用对数坐标", ha='center', va='center', transform=ax.transAxes)
            return
        
        # 对数据进行排序以便绘制折线图
        sorted_data = np.sort(param_data)
        
        ax.plot(sorted_data, 'b-', label='全部数据', alpha=0.7)
        
        # 如果有选中数据，绘制选中数据的折线
        if self.selected_indices:
            selected_data = self._positive_values(self.data.iloc[self.selected_indices][param_name])
            if len(selected_data) > 0:
                sorted_selected = np.sort(selected_data)
                ax.plot(sorted_selected, 'r-', label='选中数据', alpha=0.7)
        
        ax.set_title(f'{param_name} - 折线图')
        ax.set_xlabel('数据点索引')
        ax.set_ylabel(param_name)
        ax.set_yscale('log', nonpositive='clip')
        ax.legend()
        ax.grid(True, alpha=0.3)
    
    def plot_scatter_matrix(self):
        """绘制散点图矩阵"""
        # 选择前3个参数进行散点图矩阵展示，减少子图数量
        selected_columns = self.column_names[:3]
        if len(selected_columns) < 2:
            return
        
        data_subset = self.data[selected_columns]
        
        # 清除当前figure
        self.figure.clear()
        
        # 创建散点图矩阵
        n_cols = len(selected_columns)
        for i, col1 in enumerate(selected_columns):
            for j, col2 in enumerate(selected_columns):
                ax = self.figure.add_subplot(n_cols, n_cols, i * n_cols + j + 1)
                if i == j:
                    # 对角线显示直方图
                    # 限制数据点数量
                    diag_data = self._positive_values(data_subset[col1])
                    n_points = len(diag_data)
                    if n_points > 10000:
                        sample_data = np.random.choice(diag_data, 10000, replace=False)
                        ax.hist(sample_data, bins=30, alpha=0.7)
                    elif n_points > 0:
                        ax.hist(diag_data, bins=30, alpha=0.7)
                    ax.set_xscale('log', nonpositive='clip')
                    ax.set_yscale('log', nonpositive='clip')
                    ax.set_title(col1)
                else:
                    # 非对角线显示散点图
                    # 限制数据点数量，避免内存溢出
                    x_values = np.asarray(data_subset[col2])
                    y_values = np.asarray(data_subset[col1])
                    positive_mask = (
                        np.isfinite(x_values) & np.isfinite(y_values) & (x_values > 0) & (y_values > 0)
                    )
                    x_values = x_values[positive_mask]
                    y_values = y_values[positive_mask]
                    n_points = len(x_values)
                    if n_points > 5000:
                        sample_indices = np.random.choice(n_points, 5000, replace=False)
                        ax.scatter(x_values[sample_indices], y_values[sample_indices], alpha=0.6, s=5)
                    elif n_points > 0:
                        ax.scatter(x_values, y_values, alpha=0.6, s=5)
                    ax.set_xscale('log', nonpositive='clip')
                    ax.set_yscale('log', nonpositive='clip')
                    ax.set_xlabel(col2)
                    ax.set_ylabel(col1)
        
        self.figure.suptitle('散点图矩阵')
        self.figure.tight_layout()
    
    def plot_correlation_heatmap(self):
        """绘制相关性热图"""
        # 限制参数数量，避免内存溢出
        max_params = 10
        selected_columns = self.column_names[:max_params]
        if len(selected_columns) < 2:
            return
        
        # 计算相关性矩阵
        correlation_matrix = self.data[selected_columns].corr()
        
        # 清除当前figure
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        # 绘制热图
        im = ax.imshow(correlation_matrix, cmap='coolwarm', aspect='auto', 
                      vmin=-1, vmax=1)
        
        # 设置坐标轴标签
        n_params = len(selected_columns)
        ax.set_xticks(range(n_params))
        ax.set_yticks(range(n_params))
        ax.set_xticklabels(selected_columns, rotation=45, ha='right')
        ax.set_yticklabels(selected_columns)
        
        # 添加颜色条
        cbar = self.figure.colorbar(im, ax=ax)
        cbar.set_label('相关系数')
        
        # 添加数值标签
        for i in range(n_params):
            for j in range(n_params):
                text = ax.text(j, i, f'{correlation_matrix.iloc[i, j]:.2f}',
                              ha="center", va="center", color="black")
        
        ax.set_title('参数相关性热图（前10个参数）')
    
    # AI分析相关方法
    def _ensure_ai_analyzer_class(self):
        if AIDataAnalyzer is None:
            detail = _AI_ANALYZER_IMPORT_ERROR or "未知原因"
            QMessageBox.warning(
                self,
                "AI 分析不可用",
                "未能加载 AI 分析模块（ai_analyzer）。\n\n"
                f"详情: {detail}\n\n"
                "若仅缺少 openai 库，请执行: pip install openai",
            )
            return False
        return True

    def run_ai_analysis(self):
        """运行完整的AI分析"""
        if not self._ensure_ai_analyzer_class():
            return
        
        if self.data is None:
            QMessageBox.warning(self, "警告", "请先加载数据")
            return
        
        # 显示分析中状态
        self.ai_result_text.setPlainText("AI分析中，请稍候...")
        
        try:
            # 创建AI分析器实例
            analyzer = AIDataAnalyzer()
            
            # 运行分析
            result = analyzer.analyze_fcs_data(self.data, self.column_names)
            
            # 显示结果
            self.ai_result_text.setPlainText(result)
            
        except Exception as e:
            self.ai_result_text.setPlainText(f"AI分析失败: {str(e)}")
    
    def run_quick_analysis(self):
        """运行快速AI分析"""
        if not self._ensure_ai_analyzer_class():
            return
        
        if self.data is None:
            QMessageBox.warning(self, "警告", "请先加载数据")
            return
        
        # 显示分析中状态
        self.ai_result_text.setPlainText("快速分析中，请稍候...")
        
        try:
            # 创建AI分析器实例
            analyzer = AIDataAnalyzer()
            
            # 运行快速分析
            result = analyzer.quick_analysis(self.data, self.column_names)
            
            # 显示结果
            self.ai_result_text.setPlainText(result)
            
        except Exception as e:
            self.ai_result_text.setPlainText(f"快速分析失败: {str(e)}")

    def open_chat_dialog(self):
        """打开AI聊天对话框"""
        if not self._ensure_ai_analyzer_class():
            return
        
        if self.data is None:
            QMessageBox.warning(self, "警告", "请先加载数据")
            return
        
        try:
            # 如果对话框已存在，则显示它
            if hasattr(self, 'chat_dialog') and self.chat_dialog:
                self.chat_dialog.show()
                self.chat_dialog.activateWindow()
                return
            
            # 创建AI分析器实例
            analyzer = AIDataAnalyzer()
            
            # 创建并显示聊天对话框
            self.chat_dialog = AIChatDialog(self, analyzer, self.data, self.column_names)
            # 存储对话历史在AnalysisWidget中，而不是对话框中
            if hasattr(self, 'chat_conversation_history'):
                self.chat_dialog.conversation_history = self.chat_conversation_history
                # 重新显示历史消息
                self.chat_dialog.refresh_history_display()
            
            self.chat_dialog.show()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法打开聊天对话框: {str(e)}")


class AIChatDialog(QWidget):
    """AI聊天对话框"""
    
    def __init__(self, parent=None, analyzer=None, fcs_data=None, column_names=None):
        super().__init__(parent)
        self.analyzer = analyzer
        self.fcs_data = fcs_data
        self.column_names = column_names
        
        # 对话历史存储在父组件中以便持久化
        if parent and hasattr(parent, 'chat_conversation_history'):
            self.conversation_history = parent.chat_conversation_history
        else:
            self.conversation_history = []
        
        self.setWindowTitle("AI数据分析对话")
        self.setGeometry(300, 300, 600, 500)
        # 设置窗口标志，使其有最小化、最大化和关闭按钮
        self.setWindowFlags(self.windowFlags() | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint)
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI布局"""
        layout = QVBoxLayout(self)
        
        # 对话历史显示
        self.history_text = QTextEdit()
        self.history_text.setReadOnly(True)
        self.history_text.setPlaceholderText("对话历史将显示在这里...")
        layout.addWidget(QLabel("对话历史:"))
        layout.addWidget(self.history_text)
        
        # 进度指示器
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 0)  # 无限循环模式
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        layout.addWidget(self.progress_bar)
        
        # 问题输入
        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel("您的问题:"))
        
        self.question_input = QTextEdit()
        self.question_input.setMaximumHeight(80)
        self.question_input.setPlaceholderText("请输入您关于数据的问题...")
        # 添加回车键发送功能
        self.question_input.installEventFilter(self)
        input_layout.addWidget(self.question_input)
        
        self.send_btn = QPushButton("发送")
        self.send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_btn)
        
        layout.addLayout(input_layout)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 清空按钮
        clear_btn = QPushButton("清空对话")
        clear_btn.clicked.connect(self.clear_conversation)
        button_layout.addWidget(clear_btn)
        
        # 导出Word按钮
        export_btn = QPushButton("导出Word")
        export_btn.clicked.connect(self.export_to_word)
        button_layout.addWidget(export_btn)
        
        # 最小化按钮
        minimize_btn = QPushButton("最小化")
        minimize_btn.clicked.connect(self.hide)
        button_layout.addWidget(minimize_btn)
        
        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.close_dialog)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        
        # 添加欢迎消息
        self.add_message("AI", "您好！我是流式细胞术数据分析助手。我可以帮助您分析FCS数据，请随时提问。")
    
    def send_message(self):
        """发送消息给AI"""
        question = self.question_input.toPlainText().strip()
        if not question:
            QMessageBox.warning(self, "提示", "请输入问题")
            return
        
        # 禁用发送按钮和输入框，防止重复发送
        self.send_btn.setEnabled(False)
        self.question_input.setEnabled(False)
        
        # 显示进度指示器
        self.progress_bar.setVisible(True)
        
        # 添加用户消息到历史
        self.add_message("用户", question)
        self.question_input.clear()
        
        # 显示思考中
        self.add_message("AI", "思考中...")
        
        # 使用定时器延迟执行AI调用，避免阻塞UI
        QTimer.singleShot(100, lambda: self._process_ai_response(question))
    
    def _process_ai_response(self, question):
        """处理AI响应（在后台线程中执行）"""
        try:
            # 调用AI对话（流式输出）
            response = self.analyzer.chat_with_data_stream(
                self.fcs_data, 
                self.column_names, 
                question,
                self.conversation_history,
                self._handle_streaming_chunk  # 流式输出回调
            )
            
            # 在主线程中更新UI（最终清理）
            self._update_ui_with_response(question, response)
            
        except Exception as e:
            # 在主线程中显示错误
            self._update_ui_with_error(str(e))
    
    def _update_ui_with_response(self, question, response):
        """在主线程中更新UI显示AI响应"""
        # 隐藏进度指示器
        self.progress_bar.setVisible(False)
        
        # 重新启用发送按钮和输入框
        self.send_btn.setEnabled(True)
        self.question_input.setEnabled(True)
        
        # 更新最后一条消息（替换"思考中..."）
        self.history_text.moveCursor(self.history_text.textCursor().End)
        self.history_text.textCursor().select(self.history_text.textCursor().BlockUnderCursor)
        self.history_text.textCursor().removeSelectedText()
        
        self.add_message("AI", response)
        
        # 添加到对话历史
        self.conversation_history.extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": response}
        ])
        
        # 限制对话历史长度（最多保留10轮对话）
        if len(self.conversation_history) > 20:  # 10轮对话（每轮包含用户和AI各一条）
            self.conversation_history = self.conversation_history[-20:]
    
    def _handle_streaming_chunk(self, chunk):
        """处理流式输出的单个数据块"""
        # 在主线程中更新UI显示流式内容
        self.history_text.moveCursor(self.history_text.textCursor().End)
        self.history_text.insertPlainText(chunk)
        self.history_text.ensureCursorVisible()
        
        # 强制UI立即更新
        QApplication.processEvents()
    
    def _update_ui_with_error(self, error_msg):
        """在主线程中更新UI显示错误"""
        # 隐藏进度指示器
        self.progress_bar.setVisible(False)
        
        # 重新启用发送按钮和输入框
        self.send_btn.setEnabled(True)
        self.question_input.setEnabled(True)
        
        # 更新错误消息
        self.history_text.moveCursor(self.history_text.textCursor().End)
        self.history_text.textCursor().select(self.history_text.textCursor().BlockUnderCursor)
        self.history_text.textCursor().removeSelectedText()
        
        self.add_message("AI", f"对话失败: {error_msg}")
    
    def eventFilter(self, obj, event):
        """事件过滤器 - 处理回车键发送消息"""
        if obj == self.question_input and event.type() == event.KeyPress:
            if event.key() == Qt.Key_Return:
                if event.modifiers() & Qt.ControlModifier:
                    # Ctrl+Enter 正常换行
                    return False  # 让事件继续传播
                else:
                    # 回车键发送消息
                    self.send_message()
                    return True  # 事件已处理
        
        # 其他事件正常处理
        return super().eventFilter(obj, event)
    
    def add_message(self, sender, message):
        """添加消息到对话历史"""
        timestamp = QDateTime.currentDateTime().toString("hh:mm:ss")
        formatted_message = f"[{timestamp}] {sender}: {message}\n\n"
        
        self.history_text.moveCursor(self.history_text.textCursor().End)
        self.history_text.insertPlainText(formatted_message)
        self.history_text.ensureCursorVisible()
    
    def clear_conversation(self):
        """清空对话"""
        self.history_text.clear()
        self.conversation_history = []
        self.add_message("AI", "对话已清空，请问我关于数据的问题吧！")
    
    def close_dialog(self):
        """关闭对话框并保存对话历史"""
        # 保存对话历史到父组件
        if self.parent():
            self.parent().chat_conversation_history = self.conversation_history
        self.close()
    
    def refresh_history_display(self):
        """刷新对话历史显示"""
        self.history_text.clear()
        for msg in self.conversation_history:
            role = "用户" if msg["role"] == "user" else "AI助手"
            timestamp = QDateTime.currentDateTime().toString("hh:mm:ss")
            formatted_message = f"[{timestamp}] {role}: {msg['content']}\n\n"
            self.history_text.insertPlainText(formatted_message)
        self.history_text.ensureCursorVisible()
    
    def export_to_word(self):
        """导出对话内容到Word文档"""
        if not self.conversation_history:
            QMessageBox.warning(self, "提示", "没有对话内容可导出")
            return
        
        try:
            # 获取当前时间作为文件名
            timestamp = QDateTime.currentDateTime().toString("yyyyMMdd_hhmmss")
            filename = f"AI对话记录_{timestamp}.txt"
            
            # 创建对话内容
            content = "AI数据分析对话记录\n"
            content += "=" * 50 + "\n\n"
            
            # 添加数据信息
            if self.fcs_data is not None:
                content += f"数据信息: {len(self.column_names)} 个参数, {len(self.fcs_data)} 个数据点\n\n"
            
            # 添加对话历史
            content += "对话记录:\n" + "-" * 30 + "\n"
            
            for i, msg in enumerate(self.conversation_history):
                role = "用户" if msg["role"] == "user" else "AI助手"
                content += f"{i+1}. [{role}] {msg['content']}\n\n"
            
            # 保存文件
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)
            
            QMessageBox.information(self, "导出成功", f"对话已导出到: {filename}")
            
        except Exception as e:
            QMessageBox.critical(self, "导出失败", f"导出对话时发生错误: {str(e)}")
