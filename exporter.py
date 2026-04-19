import re
import pandas as pd
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime


class ExcelExporter:
    def __init__(self, output_dir: str = "./exports", filename_template: str = "{date}_{query}.xlsx"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.filename_template = filename_template

    def export(self, data: List[Dict[str, Any]], filename: str = None, query: str = None) -> str:
        if not data:
            raise ValueError("没有数据可导出")

        df = pd.DataFrame(data)

        if filename is None:
            filename = self._generate_filename(query)

        if not filename.endswith(".xlsx"):
            filename += ".xlsx"

        filepath = self.output_dir / filename

        df.to_excel(filepath, index=False, engine='openpyxl')

        return str(filepath)

    def _generate_filename(self, query: Optional[str] = None) -> str:
        date_str = datetime.now().strftime("%Y%m%d")
        query_str = "query"

        if query:
            # 移除非字母数字字符，转小写，截断
            sanitized = re.sub(r'[^\w\u4e00-\u9fff]', '', query)
            sanitized = sanitized.lower()[:20]
            query_str = sanitized if sanitized else "query"

        return self.filename_template.replace("{date}", date_str).replace("{query}", query_str)