#------------------------------------------------------------------------------
# Hands-On Lab: Intro to Data Engineering with Snowpark Python
# Script:       07_deploy_task_dag.py
# Author:       Jeremiah Hansen
# Last Updated: 9/26/2023
#------------------------------------------------------------------------------

# SNOWFLAKE ADVANTAGE: Snowpark Python API
# SNOWFLAKE ADVANTAGE: Snowpark Python Task DAG API


import os
import sys
from datetime import timedelta

from snowflake.snowpark import Session
from snowflake.core.task import Task
from snowflake.core.task.dagv1 import DAGOperation, DAG, DAGTask

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.constants import WAREHOUSE_NAME, TASK_DEFINITIONS
from utils.session_utils import get_schema


# Alternative way to create the tasks
def create_tasks_procedurally(session: Session) -> str:
    schema = get_schema(session)
    tasks = schema.tasks

    # Define the tasks from shared definitions
    task_entities = []
    for task_def in TASK_DEFINITIONS:
        task_entities.append(
            Task(task_def["name"], definition=task_def["definition"], warehouse=WAREHOUSE_NAME)
        )

    # Set up predecessor chain
    for i in range(1, len(task_entities)):
        task_entities[i].predecessors = [task_entities[i - 1].name]

    # Create the tasks in Snowflake
    created_tasks = [tasks.create(entity, mode="orReplace") for entity in task_entities]

    # List the tasks in Snowflake
    for t in tasks.iter(like="%task"):
        print(f"Definition of {t.name}: \n\n", t.name, t.definition, sep="", end="\n\n--------------------------\n\n")

    created_tasks[0].execute()

#    created_tasks[0].get_current_graphs()

#    for t in reversed(created_tasks):
#        t.suspend()
#    for t in reversed(created_tasks):
#        t.delete()


# Create the tasks using the DAG API
def main(session: Session) -> str:
    schema = get_schema(session)
    dag_op = DAGOperation(schema)

    # Define the DAG
    dag_name = "HOL_DAG"
    dag = DAG(dag_name, schedule=timedelta(days=1), warehouse=WAREHOUSE_NAME)
    with dag:
        dag_tasks = [
            DAGTask(task_def["name"], definition=task_def["definition"], warehouse=WAREHOUSE_NAME)
            for task_def in TASK_DEFINITIONS
        ]

        # Set dependencies: task3 depends on task1 and task2
        dag_tasks[2] >> dag_tasks[0]
        dag_tasks[2] >> dag_tasks[1]

    # Create the DAG in Snowflake
    dag_op.deploy(dag, mode="orreplace")

    dagiter = dag_op.iter_dags(like='hol_dag%')
    for dag_name in dagiter:
        print(dag_name)

    dag_op.run(dag)

#    dag_op.delete(dag)

    return "Successfully created and started the DAG"


# For local debugging
# Be aware you may need to type-convert arguments if you add input parameters
if __name__ == '__main__':
    from utils.session_utils import run_locally
    run_locally(main)
