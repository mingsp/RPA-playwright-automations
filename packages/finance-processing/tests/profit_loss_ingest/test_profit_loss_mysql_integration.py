from __future__ import annotations

import os
from datetime import date

import pytest

from finance_automation.tasks.profit_loss_all_channel_ingest.definition import ALL_CHANNEL_DEFINITION
from finance_automation.tasks.profit_loss_by_channel_ingest.definition import BY_CHANNEL_DEFINITION
from finance_automation.tasks.profit_loss_ingest_common import (
    DatabaseConfig,
    create_table_if_needed,
    get_db_connection,
    replace_scope_data,
)


pytestmark = pytest.mark.skipif(
    os.environ.get("SPANAI_RUN_MYSQL_INTEGRATION") != "1",
    reason="Set SPANAI_RUN_MYSQL_INTEGRATION=1 to run local MySQL idempotency verification.",
)


def _row(definition, target_date, store_name, poitype, channel_name=None):
    values = []
    for column in definition.columns:
        if column.name == "date":
            values.append(target_date)
        elif column.name == "store_name":
            values.append(store_name)
        elif column.name == "poitype":
            values.append(poitype)
        elif column.name == "channel_name":
            values.append(channel_name)
        else:
            values.append(1)
    return tuple(values)


def test_profit_loss_scope_replace_is_idempotent_against_local_mysql():
    config = DatabaseConfig(
        host=os.environ.get("SPANAI_TEST_MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("SPANAI_TEST_MYSQL_PORT", "3306")),
        user=os.environ.get("SPANAI_TEST_MYSQL_USER", ""),
        password=os.environ.get("SPANAI_TEST_MYSQL_PASSWORD", ""),
        database=os.environ.get("SPANAI_TEST_MYSQL_DATABASE", "spanai_qnh_test"),
    )
    target_date = date(2026, 6, 2)
    store_name = "测试门店-幂等"
    poitype = "总部"

    conn = get_db_connection(config)
    try:
        create_table_if_needed(conn, BY_CHANNEL_DEFINITION)
        create_table_if_needed(conn, ALL_CHANNEL_DEFINITION)

        by_row = _row(BY_CHANNEL_DEFINITION, target_date, store_name, poitype, "美团")
        all_row = _row(ALL_CHANNEL_DEFINITION, target_date, store_name, poitype)

        replace_scope_data(conn, BY_CHANNEL_DEFINITION, target_date, poitype, [by_row])
        replace_scope_data(conn, BY_CHANNEL_DEFINITION, target_date, poitype, [by_row])
        replace_scope_data(conn, ALL_CHANNEL_DEFINITION, target_date, poitype, [all_row])
        replace_scope_data(conn, ALL_CHANNEL_DEFINITION, target_date, poitype, [all_row])

        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM profit_loss_analysis_by_channel
                WHERE date = %s AND poitype = %s AND store_name = %s
                """,
                (target_date, poitype, store_name),
            )
            by_count = cursor.fetchone()[0]
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM profit_loss_analysis_all_channel
                WHERE date = %s AND poitype = %s AND store_name = %s
                """,
                (target_date, poitype, store_name),
            )
            all_count = cursor.fetchone()[0]
    finally:
        conn.close()

    assert by_count == 1
    assert all_count == 1
