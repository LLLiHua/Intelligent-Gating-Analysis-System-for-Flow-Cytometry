#!/usr/bin/env python3
"""
AI分析模块 - 使用本地Ollama DeepSeek模型对FCS数据进行分析
"""

import os
import pandas as pd
import numpy as np

class AIDataAnalyzer:
    """AI数据分析器，使用本地Ollama DeepSeek模型"""
    
    def __init__(self, api_key=None, base_url=None):
        """
        初始化AI分析器
        
        Args:
            api_key (str): 可选的API密钥（用于兼容性）
            base_url (str): 覆盖 Ollama OpenAI 兼容地址，默认读环境变量 OLLAMA_BASE_URL
        """
        try:
            from openai import OpenAI
        except ImportError as e:
            raise ImportError(
                "未安装 openai 库，无法使用 AI 分析。请在项目环境中执行: pip install openai"
            ) from e

        # 默认 127.0.0.1 避免部分环境下 localhost 解析到 IPv6 而 Ollama 只监听 IPv4
        env_base = os.environ.get("OLLAMA_BASE_URL", "").strip()
        self.base_url = (base_url or env_base or "http://127.0.0.1:11434/v1").rstrip("/")
        self.api_key = api_key or os.environ.get("OLLAMA_API_KEY") or "ollama"
        self._model_name = (os.environ.get("OLLAMA_MODEL", "deepseek-r1:7b") or "deepseek-r1:7b").strip()

        self.client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=120.0,
            max_retries=2,
        )

        # 与真实请求走同一套 HTTP 客户端（此前误用未安装的 requests，导致永远判定连接失败）
        try:
            self.client.models.list()
        except Exception as e:
            raise ConnectionError(
                "无法连接 Ollama 服务。\n"
                f"- 当前 API 地址: {self.base_url}\n"
                "- 请确认：已安装 Ollama 且进程在运行；命令行可执行 `ollama list`；\n"
                "- 浏览器可访问 http://127.0.0.1:11434/ ；\n"
                "- 若服务在其他主机或端口，设置环境变量 OLLAMA_BASE_URL，例如 http://192.168.1.2:11434/v1\n"
                "- 模型名通过 OLLAMA_MODEL 指定（默认 deepseek-r1:7b），需先 `ollama pull <模型名>`\n"
                f"原始错误: {type(e).__name__}: {e}"
            ) from e
    
    def analyze_fcs_data(self, fcs_data, column_names):
        """
        分析FCS数据并返回AI分析结果
        
        Args:
            fcs_data (pd.DataFrame): FCS数据
            column_names (list): 列名列表
            
        Returns:
            str: AI分析结果
        """
        # 检查连接状态
        if not self._test_connection():
            return (
                "AI分析失败: 无法连接 Ollama。请确认服务已启动，或设置环境变量 OLLAMA_BASE_URL。"
                f" 当前地址: {self.base_url}"
            )
        
        try:
            # 准备数据摘要用于AI分析
            data_summary = self._prepare_data_summary(fcs_data, column_names)
            
            # 构建AI提示词
            prompt = self._build_analysis_prompt(data_summary)
            
            # 调用本地Ollama模型
            response = self.client.chat.completions.create(
                model=self._model_name,
                messages=[
                    {
                        "role": "system", 
                        "content": "你是一个专业的流式细胞术数据分析专家。请提供详细、专业的分析报告，包括数据质量评估、细胞群体识别、统计分析结果和实验建议。"
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                stream=False,
                max_tokens=6000  # 增加到6000 tokens以支持更详细的分析报告
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"AI分析失败: {str(e)}"
    
    def _prepare_data_summary(self, fcs_data, column_names):
        """准备数据摘要"""
        summary = {
            'shape': fcs_data.shape,
            'columns': column_names,
            'dtypes': str(fcs_data.dtypes.to_dict()),
            'basic_stats': fcs_data.describe().to_dict(),
            'null_counts': fcs_data.isnull().sum().to_dict(),
            'sample_data': fcs_data.head(3).to_dict('records')
        }
        return summary
    
    def _build_analysis_prompt(self, data_summary):
        """构建AI分析提示词"""
        prompt = f"""
请分析以下流式细胞术(FCS)数据，并提供专业的分析报告：

数据概况：
- 数据形状: {data_summary['shape']}
- 列名: {data_summary['columns']}
- 数据类型: {data_summary['dtypes']}

基本统计信息：
{data_summary['basic_stats']}

空值统计：
{data_summary['null_counts']}

样本数据（前3行）：
{data_summary['sample_data']}

请提供以下分析内容：
1. 数据质量评估（完整性、异常值、数据分布）
2. 主要细胞群体的识别和分析
3. 各荧光通道的相关性分析
4. 统计显著性分析
5. 实验建议和下一步分析方向
6. 可能的技术问题和改进建议

请用中文回复，保持专业性和详细性。
"""
        return prompt
    
    def quick_analysis(self, fcs_data, column_names):
        """快速分析 - 返回简化的分析结果"""
        # 检查连接状态
        if not self._test_connection():
            return (
                "快速分析失败: 无法连接 Ollama。请确认服务已启动，或设置 OLLAMA_BASE_URL。"
                f" 当前地址: {self.base_url}"
            )
        
        try:
            data_summary = self._prepare_data_summary(fcs_data, column_names)
            
            prompt = f"""
请快速分析以下流式细胞术数据：

数据: {data_summary['shape']} 形状, 列: {data_summary['columns']}

请用3-5句话简要分析数据质量、主要发现和建议。用中文回复。
"""
            
            response = self.client.chat.completions.create(
                model=self._model_name,
                messages=[
                    {
                        "role": "system", 
                        "content": "你是一个流式细胞术专家，请提供简洁专业的分析。"
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                stream=False,
                max_tokens=2000  # 增加到2000 tokens以支持更完整的快速分析
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"快速分析失败: {str(e)}"

    def chat_with_data(self, fcs_data, column_names, user_question, conversation_history=None):
        """
        与AI进行关于数据的对话
        
        Args:
            fcs_data: FCS数据
            column_names: 列名列表
            user_question: 用户问题
            conversation_history: 对话历史
            
        Returns:
            str: AI回复
        """
        try:
            data_summary = self._prepare_data_summary(fcs_data, column_names)
            
            # 构建对话消息
            messages = [
                {
                    "role": "system", 
                    "content": "你是一个专业的流式细胞术数据分析专家。请根据用户的问题提供详细、专业的回答。"
                }
            ]
            
            # 添加数据上下文
            messages.append({
                "role": "system",
                "content": f"当前分析的数据概况：形状{data_summary['shape']}，列名：{data_summary['columns']}"
            })
            
            # 添加对话历史
            if conversation_history:
                messages.extend(conversation_history)
            
            # 添加当前问题
            messages.append({
                "role": "user",
                "content": user_question
            })
            
            response = self.client.chat.completions.create(
                model=self._model_name,
                messages=messages,
                stream=False,
                max_tokens=4000  # 增加到4000 tokens以支持更长的对话响应
            )
            
            # 获取原始响应并清理格式
            raw_response = response.choices[0].message.content
            cleaned_response = self._clean_ai_response(raw_response)
            return cleaned_response
            
        except Exception as e:
            return f"对话失败: {str(e)}"
    
    def _test_connection(self):
        """测试 Ollama 是否仍可用（与 __init__ 使用相同的 OpenAI 客户端）。"""
        try:
            self.client.models.list()
            return True
        except Exception:
            return False
    
    def chat_with_data_stream(self, fcs_data, column_names, user_question, conversation_history=None, callback=None):
        """
        与AI进行关于数据的对话（流式输出）
        
        Args:
            fcs_data: FCS数据
            column_names: 列名列表
            user_question: 用户问题
            conversation_history: 对话历史
            callback: 流式输出回调函数
            
        Returns:
            str: 完整的AI回复（用于历史记录）
        """
        try:
            data_summary = self._prepare_data_summary(fcs_data, column_names)
            
            # 构建对话消息
            messages = [
                {
                    "role": "system", 
                    "content": "你是一个专业的流式细胞术数据分析专家。请根据用户的问题提供详细、专业的回答。"
                }
            ]
            
            # 添加数据上下文
            messages.append({
                "role": "system",
                "content": f"当前分析的数据概况：形状{data_summary['shape']}，列名：{data_summary['columns']}"
            })
            
            # 添加对话历史
            if conversation_history:
                messages.extend(conversation_history)
            
            # 添加当前问题
            messages.append({
                "role": "user",
                "content": user_question
            })
            
            full_response = ""
            
            # 流式调用AI对话
            stream = self.client.chat.completions.create(
                model=self._model_name,
                messages=messages,
                stream=True,  # 启用流式输出
                max_tokens=4000
            )
            
            # 处理流式响应
            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    chunk_content = chunk.choices[0].delta.content
                    full_response += chunk_content
                    if callback:
                        callback(chunk_content)
            
            # 清理最终响应格式
            cleaned_response = self._clean_ai_response(full_response)
            return cleaned_response
            
        except Exception as e:
            if callback:
                callback(f"对话失败: {str(e)}")
            return f"对话失败: {str(e)}"
    
    def _clean_ai_response(self, response):
        """
        清理AI响应中的格式标记，使其更符合自然语言
        
        Args:
            response (str): 原始AI响应
            
        Returns:
            str: 清理后的响应
        """
        if not response:
            return response
        
        # 移除Markdown格式标记
        cleaned = response
        
        # 移除 ** 粗体标记
        cleaned = cleaned.replace('**', '')
        
        # 移除 ## 标题标记
        cleaned = cleaned.replace('##', '')
        
        # 移除 # 标题标记
        cleaned = cleaned.replace('#', '')
        
        # 移除 * 斜体标记（但保留项目符号点）
        cleaned = cleaned.replace('* ', '• ')
        
        # 移除代码块标记
        cleaned = cleaned.replace('```', '')
        
        # 移除表格标记
        cleaned = cleaned.replace('|', '')
        
        # 移除多余的换行和空格
        lines = []
        for line in cleaned.split('\n'):
            line = line.strip()
            # 移除段落前的 -- 符号
            if line.startswith('-- '):
                line = line[3:]  # 移除开头的 -- 和空格
            elif line.startswith('-'):
                line = line[1:]  # 移除开头的 -
            # 移除纯符号行
            if line and not all(c in '-=|*' for c in line.replace(' ', '')):
                lines.append(line)
        
        cleaned = '\n'.join(lines)
        
        # 确保段落之间有1.5倍行距（使用两个换行符）
        cleaned = cleaned.replace('\n\n\n', '\n\n')  # 先移除多余的空行
        cleaned = cleaned.replace('\n\n', '\n')      # 将双换行转为单换行
        cleaned = cleaned.replace('\n', '\n\n')       # 添加一个空行实现1.5倍行距
        
        # 移除其他特殊格式字符
        cleaned = cleaned.replace('`', '')
        
        return cleaned

# 全局实例（可选）
def create_analyzer(api_key=None):
    """创建AI分析器实例"""
    if api_key is None:
        # 从环境变量获取或使用默认key
        api_key = os.environ.get('DEEPSEEK_API_KEY', 'sk-88ee2458b240417f8c2791ab2b0d8825')
    
    return AIDataAnalyzer(api_key)

# 测试函数
if __name__ == "__main__":
    # 测试AI分析器
    analyzer = AIDataAnalyzer("sk-88ee2458b240417f8c2791ab2b0d8825")
    
    # 创建测试数据
    test_data = pd.DataFrame({
        'FSC-A': np.random.randn(100) * 100 + 500,
        'SSC-A': np.random.randn(100) * 50 + 300,
        'FL1-A': np.random.randn(100) * 20 + 100
    })
    
    result = analyzer.quick_analysis(test_data, ['FSC-A', 'SSC-A', 'FL1-A'])
    print("AI分析结果:")
    print(result)