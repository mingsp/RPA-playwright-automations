from __future__ import annotations

import time
from datetime import datetime
from typing import Any

import pymysql

from .config import QnhConfig
from .models import StatusRecord
from .token_provider import get_et_from_skill


class QnhRepository:
    def __init__(self, config: QnhConfig) -> None:
        self.config = config

    def connect(self, dict_cursor: bool = True):
        if not self.config.mysql.host or not self.config.mysql.user or not self.config.mysql.password:
            raise RuntimeError("Missing QNH absence database environment variables")
        kwargs: dict[str, Any] = {
            "host": self.config.mysql.host,
            "user": self.config.mysql.user,
            "password": self.config.mysql.password,
            "database": self.config.mysql.database,
            "charset": self.config.mysql.charset,
        }
        if dict_cursor:
            kwargs["cursorclass"] = pymysql.cursors.DictCursor
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                return pymysql.connect(**kwargs)
            except pymysql.MySQLError as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(3)
        assert last_error is not None
        raise last_error

    def get_token(self) -> str | None:
        return get_et_from_skill()

    def has_successful_record(self, store_name: str, start_date: str, end_date: str) -> bool:
        connection = self.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT data_storage_status
                    FROM qnh_data_export_status_table
                    WHERE data_source_name = %s
                      AND store = %s
                      AND start_date = %s
                      AND end_date = %s
                    ORDER BY createTime DESC
                    LIMIT 1
                    """,
                    (self.config.data_source_name, store_name, start_date, end_date),
                )
                row = cursor.fetchone()
                return bool(row and row.get("data_storage_status") == "入库成功")
        finally:
            connection.close()

    def insert_export_status(
        self,
        store_name: str,
        start_date: str,
        end_date: str,
        export_before_time: str,
        export_after_time: str,
        remark: str,
    ) -> None:
        connection = self.connect()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO qnh_data_export_status_table
                    (taskName, data_source_name, store, start_date, end_date,
                     createTime, export_before_time, export_after_time, remark)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        self.config.task_name,
                        self.config.data_source_name,
                        store_name,
                        start_date,
                        end_date,
                        now,
                        export_before_time,
                        export_after_time,
                        remark,
                    ),
                )
            connection.commit()
        finally:
            connection.close()

    def query_pending_records(self) -> list[StatusRecord]:
        rows = None
        for attempt in range(3):
            connection = self.connect()
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = datetime.now().replace(hour=23, minute=59, second=59, microsecond=999999)
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT data_source_name, store, start_date, end_date,
                               data_storage_status, createTime, export_before_time,
                               export_after_time, remark
                        FROM qnh_data_export_status_table
                        WHERE data_source_name = %s
                          AND status IS NULL
                          AND data_storage_status IS NULL
                          AND createTime BETWEEN %s AND %s
                        """,
                        (self.config.data_source_name, today_start, today_end),
                    )
                    rows = cursor.fetchall()
                    break
            except pymysql.MySQLError:
                if attempt == 2:
                    raise
                time.sleep(3)
            finally:
                connection.close()

        if rows is None:
            rows = []

        return [
            StatusRecord(
                data_source_name=row["data_source_name"],
                store=row["store"],
                start_date=row["start_date"],
                end_date=row["end_date"],
                data_storage_status=row["data_storage_status"],
                create_time=row["createTime"],
                export_before_time=row["export_before_time"],
                export_after_time=row["export_after_time"],
                remark=row["remark"],
            )
            for row in rows
        ]

    def update_matched_record(
        self,
        record: StatusRecord,
        executing_state: str | None,
        download_url: str | None,
        data_storage_status: str | None,
    ) -> bool:
        connection = self.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE qnh_data_export_status_table
                    SET status = %s,
                        url = %s,
                        data_storage_status = %s
                    WHERE data_source_name = %s
                      AND store = %s
                      AND start_date = %s
                      AND end_date = %s
                      AND createTime = %s
                    """,
                    (
                        executing_state,
                        download_url,
                        data_storage_status,
                        record.data_source_name,
                        record.store,
                        record.start_date,
                        record.end_date,
                        record.create_time,
                    ),
                )
            connection.commit()
            return True
        except Exception:
            connection.rollback()
            return False
        finally:
            connection.close()

    def update_storage_success(self, conn, record: StatusRecord) -> bool:
        try:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE qnh_data_export_status_table
                    SET data_storage_status = %s,
                        data_storage_time = %s
                    WHERE data_source_name = %s
                      AND store = %s
                      AND start_date = %s
                      AND end_date = %s
                      AND createTime = %s
                    """,
                    (
                        "入库成功",
                        current_time,
                        record.data_source_name,
                        record.store,
                        record.start_date,
                        record.end_date,
                        record.create_time,
                    ),
                )
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            return False
