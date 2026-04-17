#!/usr/bin/env python3
"""
测试跨画板选中点同步功能
"""

import sys
import numpy as np
from PyQt5.QtWidgets import QApplication
from main_window import MainWindow

def test_cross_panel_sync():
    """测试跨画板同步功能"""
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    
    print("=== 跨画板选中点同步功能测试 ===")
    
    # 模拟加载数据
    print("\n1. 模拟加载FCS数据...")
    # 创建模拟数据
    import pandas as pd
    np.random.seed(42)
    n_points = 100
    mock_data = pd.DataFrame({
        'FSC-A': np.random.randn(n_points) * 100,
        'SSC-A': np.random.randn(n_points) * 50,
        'FL1-A': np.random.randn(n_points) * 20,
        'FL2-A': np.random.randn(n_points) * 10
    })
    
    # 设置数据到主窗口
    main_window.fcs_data = mock_data
    main_window.column_names = list(mock_data.columns)
    
    # 创建多个画板
    print("\n2. 创建多个画板...")
    main_window.create_new_panel("画板A")
    main_window.create_new_panel("画板B") 
    main_window.create_new_panel("画板C")
    
    panels = main_window.canvas_container.get_panels()
    print(f"   成功创建 {len(panels)} 个画板")
    
    # 测试选中点同步
    print("\n3. 测试选中点同步...")
    
    # 模拟在第一个画板上框选一些点
    test_selected_points = np.array([10, 20, 30, 40, 50])
    
    # 设置第一个画板的选中点
    if len(panels) >= 1:
        panel_a = panels[0].plot_widget
        panel_a.selected_points = test_selected_points
        panel_a.update_plot()
        
        # 通过主窗口同步到其他画板
        main_window.on_selection_finished(test_selected_points)
        
        # 检查其他画板的同步情况
        sync_results = []
        for i, panel in enumerate(panels):
            selected_count = len(panel.plot_widget.selected_points)
            expected_count = len(test_selected_points)
            is_synced = np.array_equal(panel.plot_widget.selected_points, test_selected_points)
            sync_results.append({
                'panel': i,
                'selected_count': selected_count,
                'expected_count': expected_count,
                'is_synced': is_synced
            })
            print(f"   画板{i+1}: 选中点数={selected_count}, 预期={expected_count}, 同步状态={'✅' if is_synced else '❌'}")
        
        # 检查颜色同步
        print("\n4. 测试颜色同步...")
        expected_color = 'red'  # 默认颜色
        color_synced = True
        for i, panel in enumerate(panels):
            actual_color = panel.plot_widget.selected_points_color
            is_color_synced = actual_color == expected_color
            if not is_color_synced:
                color_synced = False
            print(f"   画板{i+1}: 颜色={actual_color}, 预期={expected_color}, 同步状态={'✅' if is_color_synced else '❌'}")
        
        # 测试改变颜色后的同步
        print("\n5. 测试改变颜色后的同步...")
        new_color = "绿色"  # 使用中文颜色名称
        main_window.on_color_changed(new_color)
        
        color_synced_after = True
        for i, panel in enumerate(panels):
            actual_color = panel.plot_widget.selected_points_color
            expected_color_value = "green"  # 映射后的英文颜色值
            is_color_synced = actual_color == expected_color_value
            if not is_color_synced:
                color_synced_after = False
            print(f"   画板{i+1}: 颜色={actual_color}, 预期={expected_color_value}, 同步状态={'✅' if is_color_synced else '❌'}")
        
        # 总结结果
        print("\n=== 测试结果总结 ===")
        all_synced = all(r['is_synced'] for r in sync_results) and color_synced and color_synced_after
        print(f"✅ 跨画板选中点同步: {'通过' if all_synced else '失败'}")
        print(f"✅ 选中点数量同步: {'通过' if all(r['selected_count'] == r['expected_count'] for r in sync_results) else '失败'}")
        print(f"✅ 颜色同步: {'通过' if color_synced else '失败'}")
        print(f"✅ 颜色改变后同步: {'通过' if color_synced_after else '失败'}")
        
        if all_synced:
            print("\n🎉 跨画板同步功能测试通过！")
        else:
            print("\n⚠️  部分功能需要调试")
    
    # 保持应用运行一段时间让用户观察
    QTimer.singleShot(3000, app.quit)
    sys.exit(app.exec_())

if __name__ == "__main__":
    from PyQt5.QtCore import QTimer
    test_cross_panel_sync()