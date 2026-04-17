# FCS数据可视化与框选工具

这是一个基于PyQt5和Matplotlib的FCS（Flow Cytometry Standard）数据可视化工具，支持多画板自由布局、交互式框选、数据导出等功能。

## 🎯 功能特性

### 核心功能
- **多画板系统**：支持自由布局的多个画板，可拖拽移动、右键删除
- **交互式框选**：支持矩形和圆形框选模式，框选结果实时显示
- **颜色自定义**：15种颜色选项，可自定义选中点的显示颜色
- **坐标轴切换**：支持对数/线性坐标轴切换，框选状态保持不变
- **数据导出**：可将框选的数据导出为CSV文件
- **持久化选择**：选择框在颜色变化、坐标轴切换时保持显示

### 新增功能
- **自由布局**：右侧画布为空白背景，可任意放置画板
- **多种创建方式**：顶部按钮栏和右键菜单都可创建新画板
- **拖拽移动**：鼠标拖拽画板标题栏可移动位置
- **原比例显示**：新画板按照原始比例显示为小窗口
- **独立操作**：每个画板有独立的坐标设置和框选状态

## 📁 文件结构

### 主程序文件
```
main.py                 # 应用程序入口点，创建并显示主窗口
main_window.py         # 主窗口类，包含完整的UI布局和逻辑控制
```

### 核心功能模块
```
plot_widget.py         # 绘图组件，实现框选、显示、交互功能
fcs_handler.py         # FCS文件处理模块，支持读取和导出
```

### 测试和演示文件
```
test_multi_panel_final.py    # 多画板功能测试脚本
multi_panel_main.py         # 多画板系统演示（备用）
```

### 其他文件
```
.gitignore              # Git忽略文件配置
README.md              # 项目说明文档
```

## 🔧 详细功能说明

### main.py
**功能**：应用程序入口点
**主要作用**：
- 创建QApplication实例
- 实例化MainWindow主窗口
- 启动应用程序事件循环

### main_window.py
**功能**：主窗口类，核心UI和逻辑控制中心
**主要类和方法**：

#### MainWindow类
**功能**：主应用程序窗口，包含所有UI组件和逻辑

**关键方法**：
- `initUI()` - 初始化用户界面，设置窗口标题和大小
- `create_control_panel()` - 创建左侧控制面板，包含文件操作、坐标轴选择、颜色设置等
- `create_new_panel(panel_name, blank=False, position=None)` - 创建新的子画板
- `load_fcs_file()` - 加载FCS文件并更新所有画板
- `update_axes()` - 更新所有画板的坐标轴设置
- `toggle_selection(checked)` - 切换框选模式
- `on_color_changed(color_name)` - 改变所有画板选中点的颜色
- `export_selected_data()` - 导出框选的数据到CSV文件

#### CanvasContainer类
**功能**：画布容器，支持自由放置多个画板
**关键特性**：
- 支持右键菜单新建画板
- 支持拖拽移动画板
- 提供画板管理功能

**关键方法**：
- `add_panel(plot_widget, position=None)` - 添加新的画板到容器
- `remove_panel(panel)` - 从容器中移除画板
- `get_panels()` - 获取所有画板列表
- `contextMenuEvent(event)` - 右键菜单事件处理

#### PlotPanel类
**功能**：可拖拽、可调整大小的画板组件
**关键特性**：
- 支持鼠标拖拽移动
- 支持右键关闭
- 保持原始比例显示

**关键方法**：
- `mousePressEvent(event)` - 鼠标按下事件，开始拖拽
- `mouseMoveEvent(event)` - 鼠标移动事件，处理拖拽
- `mouseReleaseEvent(event)` - 鼠标释放事件，结束拖拽

### plot_widget.py
**功能**：核心绘图组件，实现数据可视化和框选功能
**主要类和方法**：

#### PlotWidget类
**功能**：Matplotlib绘图组件，集成到PyQt5中

**关键方法**：
- `set_data(data, column_names)` - 设置绘图数据
- `set_axes(x_col, y_col)` - 设置X/Y坐标轴
- `update_plot()` - 更新绘图显示
- `set_selection_mode(mode)` - 设置框选模式（矩形/圆形）
- `start_selection(enabled)` - 开始/停止框选模式
- `set_selected_points_color(color)` - 设置选中点的颜色
- `clear_selection()` - 清除当前选择
- `on_press(event)` - 鼠标按下事件处理
- `on_release(event)` - 鼠标释放事件处理
- `_update_selection_shape_from_points()` - 根据选中点更新选择框形状

**信号**：
- `selection_finished` - 框选完成时发出
- `axis_changed` - 坐标轴改变时发出
- `selection_mode_finished` - 选择模式结束时发出

### fcs_handler.py
**功能**：FCS文件处理工具类
**主要类和方法**：

#### FCSHandler类
**功能**：处理FCS文件的读取和导出

**关键方法**：
- `read_fcs_file(filepath)` - 读取FCS文件，返回数据和列名
- `export_data(data, filepath)` - 将数据导出为CSV文件

## 🎮 使用方法

### 基本操作
1. **启动应用**：运行 `python main.py`
2. **加载数据**：点击"加载FCS文件"按钮选择FCS文件
3. **创建画板**：点击"新建子画板"按钮或右键画布空白处
4. **框选数据**：点击"开始框选"按钮，在画板上拖拽鼠标进行框选
5. **切换颜色**：使用颜色下拉框改变选中点颜色
6. **导出数据**：点击"导出数据"按钮保存框选结果

### 高级功能
1. **移动画板**：拖拽画板标题栏到任意位置
2. **删除画板**：右键点击画板选择"关闭画板"
3. **切换坐标轴**：使用X/Y轴下拉框切换显示参数
4. **切换坐标类型**：在对数/线性坐标间切换
5. **多画板对比**：创建多个画板进行数据对比分析

### 快捷键和提示
- **框选模式**：支持矩形和圆形两种框选方式
- **选择持久化**：选择框在颜色变化、坐标轴切换时保持显示
- **双击删除**：双击选择框内部可清除选择
- **原比例显示**：新画板保持数据的原始比例关系

## 🔧 技术栈

- **GUI框架**：PyQt5
- **数据可视化**：Matplotlib
- **数据处理**：Pandas, NumPy
- **文件格式**：FCS（Flow Cytometry Standard）

## 📋 环境要求

```bash
pip install PyQt5 matplotlib pandas numpy
```

## 🚀 运行项目

```bash
# 克隆项目
git clone https://github.com/LLLiHua/BDProject.git

# 进入项目目录
cd BDProject

# 安装依赖
pip install -r requirements.txt

# 运行应用
python main.py
```

## 📈 更新日志

### 最新版本（当前）
- ✨ 实现自由布局的多画板系统
- 🎯 支持拖拽移动和右键删除画板
- 🎨 优化画板创建和布局体验
- 🔧 改进坐标轴和框选的独立控制

### 历史版本
- 初始版本：FCS文件读取、单画板框选、颜色选择、数据导出

## 🤝 贡献

欢迎提交Issue和Pull Request来改进这个项目！

## 📄 许可证

本项目采用MIT许可证 - 详见LICENSE文件