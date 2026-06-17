import importlib.util
import os
import sys
from datetime import timedelta
from unittest.mock import MagicMock, patch

import pytest

# Load the module with importlib since its filename starts with a digit
_spec = importlib.util.spec_from_file_location(
    "deploy_task_dag",
    os.path.join(os.path.dirname(__file__), "..", "steps", "07_deploy_task_dag.py"),
)
_mod = importlib.util.module_from_spec(_spec)  # type: ignore[arg-type]
sys.modules["deploy_task_dag"] = _mod
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

create_tasks_procedurally = _mod.create_tasks_procedurally
main_fn = _mod.main


class TestCreateTasksProcedurally:
    def _make_mock_session(self):
        session = MagicMock()
        mock_root = MagicMock()
        mock_schema = MagicMock()
        mock_tasks = MagicMock()

        mock_root.databases.__getitem__.return_value.schemas.__getitem__.return_value = mock_schema
        mock_schema.tasks = mock_tasks

        mock_task1 = MagicMock()
        mock_task2 = MagicMock()
        mock_task3 = MagicMock()
        mock_tasks.create.side_effect = [mock_task1, mock_task2, mock_task3]
        mock_tasks.iter.return_value = []

        return session, mock_root, mock_tasks, mock_task1

    def test_creates_three_tasks(self):
        session, mock_root, mock_tasks, _ = self._make_mock_session()
        with patch.object(_mod, "Root", return_value=mock_root):
            create_tasks_procedurally(session)
        assert mock_tasks.create.call_count == 3

    def test_tasks_created_with_or_replace(self):
        session, mock_root, mock_tasks, _ = self._make_mock_session()
        with patch.object(_mod, "Root", return_value=mock_root):
            create_tasks_procedurally(session)
        for c in mock_tasks.create.call_args_list:
            assert c.kwargs.get("mode") == "orReplace"

    def test_first_task_is_executed(self):
        session, mock_root, mock_tasks, mock_task1 = self._make_mock_session()
        with patch.object(_mod, "Root", return_value=mock_root):
            create_tasks_procedurally(session)
        mock_task1.execute.assert_called_once()

    def test_uses_correct_database_and_schema(self):
        session, mock_root, mock_tasks, _ = self._make_mock_session()
        with patch.object(_mod, "Root", return_value=mock_root):
            create_tasks_procedurally(session)
        mock_root.databases.__getitem__.assert_called_with("HOL_DB")
        mock_root.databases.__getitem__.return_value.schemas.__getitem__.assert_called_with("HOL_SCHEMA")

    def test_task_names(self):
        session, mock_root, mock_tasks, _ = self._make_mock_session()
        with patch.object(_mod, "Root", return_value=mock_root):
            create_tasks_procedurally(session)
        task_names = [c[0][0].name for c in mock_tasks.create.call_args_list]
        assert "LOAD_ORDER_DETAIL_TASK" in task_names
        assert "LOAD_LOCATION_TASK" in task_names
        assert "LOAD_DAILY_CITY_METRICS_TASK" in task_names

    def test_iterates_tasks(self):
        session, mock_root, mock_tasks, _ = self._make_mock_session()
        with patch.object(_mod, "Root", return_value=mock_root):
            create_tasks_procedurally(session)
        mock_tasks.iter.assert_called_once_with(like="%task")


class TestMain:
    def _make_mocks(self):
        session = MagicMock()
        mock_root = MagicMock()
        mock_schema = MagicMock()
        mock_tasks = MagicMock()
        mock_dag_op = MagicMock()

        mock_root.databases.__getitem__.return_value.schemas.__getitem__.return_value = mock_schema
        mock_schema.tasks = mock_tasks
        mock_dag_op.iter_dags.return_value = []

        return session, mock_root, mock_dag_op

    def test_returns_success_message(self):
        session, mock_root, mock_dag_op = self._make_mocks()
        with patch.object(_mod, "Root", return_value=mock_root), \
             patch.object(_mod, "DAGOperation", return_value=mock_dag_op):
            result = main_fn(session)
        assert "Successfully" in result

    def test_deploys_dag(self):
        session, mock_root, mock_dag_op = self._make_mocks()
        with patch.object(_mod, "Root", return_value=mock_root), \
             patch.object(_mod, "DAGOperation", return_value=mock_dag_op):
            main_fn(session)
        mock_dag_op.deploy.assert_called_once()
        assert mock_dag_op.deploy.call_args.kwargs.get("mode") == "orreplace"

    def test_runs_dag_after_deploy(self):
        session, mock_root, mock_dag_op = self._make_mocks()
        with patch.object(_mod, "Root", return_value=mock_root), \
             patch.object(_mod, "DAGOperation", return_value=mock_dag_op):
            main_fn(session)
        mock_dag_op.run.assert_called_once()

    def test_dag_has_daily_schedule(self):
        session, mock_root, mock_dag_op = self._make_mocks()
        with patch.object(_mod, "Root", return_value=mock_root), \
             patch.object(_mod, "DAGOperation", return_value=mock_dag_op):
            main_fn(session)
        deployed_dag = mock_dag_op.deploy.call_args[0][0]
        assert deployed_dag.schedule == timedelta(days=1)

    def test_dag_named_hol_dag(self):
        session, mock_root, mock_dag_op = self._make_mocks()
        with patch.object(_mod, "Root", return_value=mock_root), \
             patch.object(_mod, "DAGOperation", return_value=mock_dag_op):
            main_fn(session)
        deployed_dag = mock_dag_op.deploy.call_args[0][0]
        assert deployed_dag.name == "HOL_DAG"

    def test_iter_dags_called_with_like_pattern(self):
        session, mock_root, mock_dag_op = self._make_mocks()
        with patch.object(_mod, "Root", return_value=mock_root), \
             patch.object(_mod, "DAGOperation", return_value=mock_dag_op):
            main_fn(session)
        mock_dag_op.iter_dags.assert_called_once_with(like='hol_dag%')

    def test_dag_uses_hol_wh_warehouse(self):
        session, mock_root, mock_dag_op = self._make_mocks()
        with patch.object(_mod, "Root", return_value=mock_root), \
             patch.object(_mod, "DAGOperation", return_value=mock_dag_op):
            main_fn(session)
        deployed_dag = mock_dag_op.deploy.call_args[0][0]
        assert deployed_dag.warehouse == "HOL_WH"
