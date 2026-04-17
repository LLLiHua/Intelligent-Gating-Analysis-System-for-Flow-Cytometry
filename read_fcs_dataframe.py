#!/usr/bin/env python3
"""
简单的FCS文件读取程序 - 以Pandas DataFrame输出数据
"""

import pandas as pd
import fcsparser
import sys
import os

def read_fcs_to_dataframe(file_path):
    """
    读取FCS文件并返回Pandas DataFrame
    
    Args:
        file_path (str): FCS文件路径
        
    Returns:
        pd.DataFrame: FCS数据
    """
    try:
        # 使用fcsparser读取FCS文件
        meta, data = fcsparser.parse(file_path, reformat_meta=True)
        
        print(f"✅ 成功读取FCS文件: {file_path}")
        print(f"📊 数据形状: {data.shape}")
        print(f"📋 列名: {list(data.columns)}")
        print(f"🔢 数据类型: {data.dtypes.to_dict()}")
        print("-" * 50)
        
        return data
        
    except FileNotFoundError:
        print(f"❌ 文件不存在: {file_path}")
        return None
    except Exception as e:
        print(f"❌ 读取文件时出错: {e}")
        return None

def main():
    # 指定FCS文件路径
    fcs_file = "Specimen_002_kong_001.fcs"
    
    # 如果文件不存在，尝试其他路径
    if not os.path.exists(fcs_file):
        # 尝试上一级目录
        fcs_file = os.path.join("..", fcs_file)
        if not os.path.exists(fcs_file):
            print(f"❌ 找不到文件: {fcs_file}")
            print("请确保FCS文件在当前目录或上一级目录中")
            return
    
    # 读取FCS文件
    df = read_fcs_to_dataframe(fcs_file)
    
    if df is not None:
        print("\n📊 数据预览 (前5行):")
        print(df.head())
        
        print(f"\n📈 数据统计信息:")
        print(f"总行数: {len(df)}")
        print(f"总列数: {len(df.columns)}")
        print(f"列名: {', '.join(df.columns)}")
        
        # 显示基本统计信息
        print(f"\n📋 基本统计信息:")
        print(df.describe())

if __name__ == "__main__":
    main()