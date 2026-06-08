from __future__ import annotations

import os
import re
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .config import QnhConfig
from .models import StatusRecord
from .repository import QnhRepository


def extract_date_range_from_filename(file_path: str | Path) -> tuple[str, str, str, str]:
    filename = os.path.basename(file_path)
    pattern = r"(周|月)历史缺勤数据_(\d{4}-\d{2}-\d{2})-(\d{4}-\d{2}-\d{2})"
    match = re.search(pattern, filename)
    if match:
        data_type = match.group(1)
        start_date = match.group(2)
        end_date = match.group(3)
        return f"{start_date}-{end_date}", start_date, end_date, data_type

    dates = re.findall(r"\d{4}-\d{2}-\d{2}", filename)
    if len(dates) >= 2:
        return f"{dates[0]}-{dates[1]}", dates[0], dates[1], "未知"
    if len(dates) == 1:
        return dates[0], dates[0], dates[0], "未知"

    today = datetime.now().strftime("%Y-%m-%d")
    return today, today, today, "未知"


def clean_numeric_value(value):
    if pd.isna(value) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.replace("¥", "").replace("￥", "").replace(",", "").strip()
        if cleaned == "":
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def process_and_deduplicate_data(file_path: str | Path):
    path = Path(file_path)
    if not path.exists():
        return None, None, None, None, None

    current_date = datetime.now().strftime("%Y-%m-%d")
    date_range, start_date, end_date, data_type = extract_date_range_from_filename(path)
    df = pd.read_excel(path, header=1, engine="openpyxl")
    df = df.rename(columns={"Unnamed: 10": "供应商名称", "Unnamed: 20": "缺勤损失"})
    df["date"] = current_date
    df["date_range"] = date_range
    df["data_type"] = f"{data_type}历史缺勤"

    for col in ["小时均销量", "商品原价", "缺勤损失"]:
        if col in df.columns:
            df[col] = df[col].apply(clean_numeric_value)

    df = df.replace({np.nan: None})
    return df.drop_duplicates(keep="first"), current_date, date_range, start_date, end_date


def check_excel_store(file_path: str | Path, expected_store: str) -> bool:
    df_head = pd.read_excel(file_path, header=None, nrows=4, engine="openpyxl")
    cell_value = df_head.iat[2, 8]
    cell_store = str(cell_value).strip() if pd.notna(cell_value) else ""
    return cell_store == str(expected_store).strip()


class AbsenceWorkbookWriter:
    def __init__(self, config: QnhConfig, repository: QnhRepository) -> None:
        self.config = config
        self.repository = repository

    def delete_old_data(self, conn) -> bool:
        three_months_ago = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
        try:
            with conn.cursor() as cursor:
                cursor.execute(f"DELETE FROM `{self.config.target_table}` WHERE date < %s", (three_months_ago,))
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            return False

    def create_table_if_needed(self, conn) -> bool:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS `{self.config.target_table}` (
                        `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                        `date` char(10) COMMENT '处理日期',
                        `date_range` VARCHAR(50) COMMENT '数据日期范围',
                        `data_type` VARCHAR(20) COMMENT '数据类型(周/月历史缺勤)',
                        `product_name` VARCHAR(256) COMMENT '商品名称',
                        `spu_id` VARCHAR(32) COMMENT 'SPU',
                        `first_front_category_name` VARCHAR(64) COMMENT '店内一级分类',
                        `second_front_category_name` VARCHAR(64) COMMENT '店内二级分类',
                        `spu_label_names` VARCHAR(128) COMMENT 'SPU标签',
                        `specification` VARCHAR(256) COMMENT '规格',
                        `sku_id` VARCHAR(32) COMMENT 'SKU',
                        `sku_label_names` VARCHAR(128) COMMENT 'SKU标签',
                        `poi_name` VARCHAR(100) COMMENT '门店名称',
                        `channel_name` VARCHAR(32) COMMENT '渠道',
                        `supplier_name` VARCHAR(256) COMMENT '供应商名称',
                        `lack_type` VARCHAR(32) COMMENT '缺勤原因',
                        `lack_cnt` VARCHAR(32) COMMENT '缺勤次数',
                        `op_user` VARCHAR(32) COMMENT '操作人员',
                        `lack_start_time` VARCHAR(32) COMMENT '缺勤开始时间',
                        `lack_end_time` VARCHAR(32) COMMENT '缺勤结束时间',
                        `still_absence` VARCHAR(32) COMMENT '是否仍在缺勤',
                        `lack_duration` VARCHAR(32) COMMENT '缺勤时长',
                        `avg_hour_sale_30d` DECIMAL(12,2) COMMENT '小时均销量',
                        `product_price` DECIMAL(12,2) COMMENT '商品原价',
                        `lack_loss_amt` DECIMAL(12,2) COMMENT '缺勤损失',
                        UNIQUE INDEX `uidx_date_range_sku_poi`
                          (`date`, `date_range`, `sku_id`, `spu_id`, `poi_name`, `channel_name`, `lack_type`, `lack_start_time`),
                        INDEX `idx_date` (`date`),
                        INDEX `idx_data_type` (`data_type`)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                    COMMENT='数据-缺勤商品-历史缺勤分析'
                    """
                )
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            return False

    def insert_data_to_db(self, conn, df: pd.DataFrame) -> bool:
        insert_sql = f"""
        INSERT IGNORE INTO `{self.config.target_table}` (
            date, date_range, data_type, product_name, spu_id, first_front_category_name,
            second_front_category_name, spu_label_names, specification, sku_id, sku_label_names,
            poi_name, channel_name, supplier_name, lack_type, lack_cnt, op_user,
            lack_start_time, lack_end_time, still_absence, lack_duration,
            avg_hour_sale_30d, product_price, lack_loss_amt
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
        """
        column_map = [
            "date", "date_range", "data_type", "商品名称", "SPU", "店内一级分类", "店内二级分类",
            "spu标签", "规格", "SKU", "sku标签", "门店", "渠道名称", "供应商名称", "缺勤原因",
            "缺勤次数", "操作人员", "缺勤开始时间", "缺勤结束时间", "是否仍在缺勤", "缺勤时长",
            "小时均销量", "商品原价", "缺勤损失",
        ]
        try:
            for start in range(0, len(df), 5000):
                batch_df = df.iloc[start:start + 5000]
                batch = [tuple(row[col] for col in column_map) for _, row in batch_df.iterrows()]
                with conn.cursor() as cursor:
                    cursor.executemany(insert_sql, batch)
                conn.commit()
            return True
        except Exception:
            conn.rollback()
            return False

    def write(self, file_path: str | Path, record: StatusRecord, conn=None) -> bool:
        df, _, _, _, _ = process_and_deduplicate_data(file_path)
        if df is None:
            return False

        need_close = False
        if conn is None:
            conn = self.repository.connect(dict_cursor=False)
            need_close = True

        try:
            if not self.create_table_if_needed(conn):
                return False
            if not self.delete_old_data(conn):
                return False
            if not self.insert_data_to_db(conn, df):
                return False
            return self.repository.update_storage_success(conn, record)
        finally:
            if need_close and conn:
                conn.close()
