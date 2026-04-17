import fcsparser
import pandas as pd

class FCSHandler:
    """
    负责处理FCS文件的加载和数据导出。
    """
    @staticmethod
    def load_fcs_file(filepath):
        """
        加载FCS文件。
        
        Args:
            filepath (str): FCS文件的路径。
            
        Returns:
            tuple: (meta, data, error_message)。成功时 error_message 为 None；失败时
            meta、data 为 None，error_message 为可读错误说明。
        """
        try:
            meta, data = fcsparser.parse(filepath, reformat_meta=True)
            return meta, data, None
        except Exception as e:
            err = str(e)
            print(f"Error loading FCS file: {err}")
            return None, None, err

    @staticmethod
    def export_data(data_frame, filepath):
        """
        将DataFrame导出为CSV文件。
        
        Args:
            data_frame (pd.DataFrame): 需要导出的数据。
            filepath (str): 导出的文件路径。
            
        Returns:
            bool: 成功返回True，失败返回False。
        """
        try:
            data_frame.to_csv(filepath, index=False)
            return True
        except Exception as e:
            print(f"Error exporting data: {e}")
            return False
