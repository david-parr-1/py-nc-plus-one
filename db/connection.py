from collections.abc import Generator

import psycopg2
from psycopg2.extensions import connection

from db.configuration import DBConfig
from src.logging_config import get_logger

logger = get_logger(__name__)


def get_db_connection() -> Generator[psycopg2.extensions.connection, None, None]:
    """
    Establishes a connection to a database using credentials provided as arguments. The connection
    is yielded for use elsewhere.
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
    config = DBConfig.get_config()
    logger.info("Attempting to connect to database...")
    return psycopg2.connect(
        dbname=config.db_name,
        host=config.db_host,
        port=config.db_port,
        user=config.db_username,
        password=config.db_password,
    )
