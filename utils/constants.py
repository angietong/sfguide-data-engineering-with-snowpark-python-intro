# Shared configuration constants for the HOL (Hands-On Lab) project.

DATABASE_NAME = "HOL_DB"
SCHEMA_NAME = "HOL_SCHEMA"
WAREHOUSE_NAME = "HOL_WH"

# Task definitions used in both procedural and DAG-based task creation.
# Each entry defines a task name and its SQL definition.
TASK_DEFINITIONS = [
    {
        "name": "LOAD_ORDER_DETAIL_TASK",
        "definition": (
            "CALL LOAD_EXCEL_WORKSHEET_TO_TABLE_SP("
            "BUILD_SCOPED_FILE_URL(@FROSTBYTE_RAW_STAGE, 'intro/order_detail.xlsx'), "
            "'order_detail', 'ORDER_DETAIL')"
        ),
    },
    {
        "name": "LOAD_LOCATION_TASK",
        "definition": (
            "CALL LOAD_EXCEL_WORKSHEET_TO_TABLE_SP("
            "BUILD_SCOPED_FILE_URL(@FROSTBYTE_RAW_STAGE, 'intro/location.xlsx'), "
            "'location', 'LOCATION')"
        ),
    },
    {
        "name": "LOAD_DAILY_CITY_METRICS_TASK",
        "definition": "CALL LOAD_DAILY_CITY_METRICS_SP()",
    },
]
