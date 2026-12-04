from collections.abc import Generator

import psycopg2
from psycopg2.extensions import connection

from db.configuration import DBConfig
from src.logging_config import get_logger

logger = get_logger(__name__)


def get_db_connection() -> Generator[psycopg2.extensions.connection, None, None]:
    """
    Establish and yield a connection to the database.

    Uses the database configuration stored in the `DBConfig` class.

    Yields the connection so it can be injected as a dependency into app endpoints.

    Yields:
        A psycopg2 connection object connected to the database using `DBConfig` parameters.
    """

    # Initialise `conn` to `None` so that the cleanup in the `finally:` block can
    # test if `conn` is `None` in the event that the database connection fails and,
    # therefore, no object is assigned to `conn`.
    conn = None
    try:
        config = DBConfig.get_config()
        logger.info("Attempting to connect to database...")
        conn = psycopg2.connect(
            dbname=config.db_name,
            host=config.db_host,
            port=config.db_port,
            user=config.db_username,
            password=config.db_password,
        )

        logger.info(f"Successfully connected to database '{config.db_name}'.")
        yield conn

    finally:
        if conn is not None:
            conn.close()


def create_db_connection() -> connection:
    """
    Establish and return a connection to the database.

    Uses the database configuration stored in the `DBConfig` class.

    Returns:
        A psycopg2 connection object connected to the database using `DBConfig` parameters.
    """
    config = DBConfig.get_config()
    logger.info("Attempting to connect to database...")
    return psycopg2.connect(
        dbname=config.db_name,
        host=config.db_host,
        port=config.db_port,
        user=config.db_username,
        password=config.db_password,
    )
