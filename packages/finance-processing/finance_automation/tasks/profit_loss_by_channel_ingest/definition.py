from __future__ import annotations

from finance_automation.tasks.profit_loss_ingest_common import ColumnDef, ProfitLossTaskDefinition


DECIMAL = "decimal(15,2) DEFAULT 0"
DECIMAL4 = "decimal(15,4) DEFAULT 0"
RATE = "decimal(8,4) DEFAULT 0"
INT = "int(11) DEFAULT 0"


BY_CHANNEL_DEFINITION = ProfitLossTaskDefinition(
    task_id="finance-profit-loss-by-channel-ingest",
    table_name="profit_loss_analysis_by_channel",
    table_comment="盈亏分析-分渠道",
    view_code="financial_analysis_poi_tab_channel_table_new_v1",
    channel_ids=("100", "200", "300"),
    unique_columns=("store_name", "channel_name", "date"),
    index_columns=("date", "store_name", "channel_name", "poitype"),
    columns=(
        ColumnDef("date", "date NOT NULL", "数据日期"),
        ColumnDef("store_name", "varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL", "门店"),
        ColumnDef("poitype", "varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT ''", "门店类别"),
        ColumnDef("channel_name", "varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT ''", "渠道名称", "channel_name", True),
        ColumnDef("settlement_amt", DECIMAL, "实收交易金额", "settlement_amt"),
        ColumnDef("order_cnt", INT, "订单量", "order_cnt"),
        ColumnDef("ord_net_profit_online", DECIMAL, "线上毛利", "ord_net_profit_online"),
        ColumnDef("ord_interest_rate_online", RATE, "线上毛利率", "ord_interest_rate_online"),
        ColumnDef("income_amt", DECIMAL, "总收入", "income_amt"),
        ColumnDef("ord_prod_original_amt", DECIMAL4, "商品原价总金额", "ord_prod_original_amt"),
        ColumnDef("delivery_amt", DECIMAL4, "配送收入", "delivery_amt"),
        ColumnDef("package_amt", DECIMAL, "商品包装费", "package_amt"),
        ColumnDef("act_amt", DECIMAL, "营销活动费用", "act_amt"),
        ColumnDef("package_subsidy_amt", DECIMAL, "包装费补贴", "package_subsidy_amt"),
        ColumnDef("cost_amt", DECIMAL, "总成本", "cost_amt"),
        ColumnDef("prod_cost_amt", DECIMAL, "商品成本", "prod_cost_amt"),
        ColumnDef("payout_amt", DECIMAL, "总费用", "payout_amt"),
        ColumnDef("poi_shipping_amt", DECIMAL, "三方配送费", "poi_shipping_amt"),
        ColumnDef("performance_service_amt", DECIMAL, "配送服务费", "performance_service_amt"),
        ColumnDef("platform_charge_amt", DECIMAL, "佣金", "platform_charge_amt"),
        ColumnDef("pw_amt", DECIMAL, "公益捐款", "pw_amt"),
        ColumnDef("ord_net_profit_online.1", DECIMAL, "线上毛利.1", "ord_net_profit_online"),
        ColumnDef("excl_tax_ord_net_profit_online", DECIMAL, "线上毛利(不含税)", "excl_tax_ord_net_profit_online"),
        ColumnDef("ord_income_amt", DECIMAL, "收入", "ord_income_amt"),
        ColumnDef("excl_tax_ord_income_amt", DECIMAL, "线上收入(不含税)", "excl_tax_ord_income_amt"),
        ColumnDef("prod_cost_amt_1", DECIMAL, "商品成本.1", "prod_cost_amt"),
        ColumnDef("excl_tax_prod_cost_amt", DECIMAL, "商品成本(不含税)", "excl_tax_prod_cost_amt"),
        ColumnDef("ord_payout_amt", DECIMAL, "费用", "ord_payout_amt"),
        ColumnDef("open_days", INT, "营业天数", "open_days"),
        ColumnDef("order_sale_amt_gmv", DECIMAL, "订单金额", "order_sale_amt_gmv"),
        ColumnDef("order_actual_pay_amt", DECIMAL, "实付金额", "order_actual_pay_amt"),
        ColumnDef("order_unit_price", DECIMAL, "客单价", "order_unit_price"),
        ColumnDef("order_actual_unit_price", DECIMAL, "实付客单价", "order_actual_unit_price"),
        ColumnDef("car_delivery_service_amt", DECIMAL, "汽车配送服务费", "car_delivery_service_amt"),
        ColumnDef("order_prod_sale_amt", DECIMAL, "商品销售额", "order_prod_sale_amt"),
        ColumnDef("order_poi_charge_amt", DECIMAL, "商家商品优惠", "order_poi_charge_amt"),
        ColumnDef("order_sale_income", DECIMAL, "商品收入", "order_sale_income"),
        ColumnDef("order_poi_charge_fee_pct", RATE, "商品补贴率", "order_poi_charge_fee_pct"),
        ColumnDef("order_prod_net_profit", DECIMAL, "商品毛利润", "order_prod_net_profit"),
        ColumnDef("order_prod_interest_rate", RATE, "实收毛利率", "order_prod_interest_rate"),
        ColumnDef("order_prod_sale_interest_rate", RATE, "商品原价毛利率", "order_prod_sale_interest_rate"),
    ),
)
