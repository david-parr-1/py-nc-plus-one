import os

from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

from src.logging_config import get_logger
from src.utils import fetch_secret, fetch_ssm_parameter

logger = get_logger(__name__)


class DBConfig:
    """
    Environment configuration for connection to the database instance.

    Defaults to locally-available environment variables if these exist. Attempts
    to retrieve from AWS SSM parameter store if not.

    Implements a singleton pattern to ensure a single database configuraton is
    maintained.

    Attributes:
        `aws_region`: The AWS region to use when deploying or retrieving parameters
            from AWS SSM parameter store.
        `ssm_parameter_prefix`: The prefix used in SSM parameter paths for retrieval
            of SSM parameters. Used to identify the AWS environment being deployed
            to.
        `db_host`: The host path of the database to be connected to.
        `db_port`: The database host's port to connect to.
        `db_name`: The name of the database to connect to.
        `db_username`: The username to use when connecting to the database.
        `db_password`: The password to use when connecting to the database.
    """

    _instance: "DBConfig | None" = None

    def __init__(self) -> None:
        """
        Initialise `DBConfig` class with environment variables.

        Defaults to locally-available environment variables if these exist. Attempts
        to retrieve from AWS SSM parameter store if not.

        Raises:
            `BotoCoreError`: If connection to AWS was not successful.
            `ClientError`: If AWS returned an error response.
        """
        logger.info("Retrieving database configuration...")
        load_dotenv()
        try:
            self.aws_region = os.getenv("AWS_REGION", "eu-west-2")
            self.ssm_parameter_prefix = os.getenv(
                "SSM_PARAMETER_PREFIX", "/nc-plus-one"
            )
            self.db_host = os.getenv("DB_HOST") or self.get_parameter_name("DB_HOST")
            self.db_port = os.getenv("DB_PORT") or self.get_parameter_name("DB_PORT")
            self.db_name = os.getenv("DB_NAME") or self.get_parameter_name("DB_NAME")
            self.db_username = os.getenv("DB_USERNAME") or self.get_parameter_name(
                "DB_USERNAME"
            )
            self.db_password = os.getenv("DB_PASSWORD")
            if self.db_password is None or self.db_password == "":
                self._db_secret_arn = os.getenv(
                    "DB_SECRET_ARN"
                ) or self.get_parameter_name("DB_SECRET_ARN")
                self.db_password = fetch_secret(self._db_secret_arn)["password"]
            logger.info("DB Configuration initialised successfully.")

        except (BotoCoreError, ClientError) as err:
            logger.error(f"DB Configuration did not initialise successfully: {err}")
            raise

    def get_parameter_name(self, parameter: str) -> str:
        """
        Combine an AWS SSM parameter name with the correct SSM parameter prefix.

        Args:
            `parameter`: The name of the parameter to be combined.

        Returns:
            A string of the parameter name combined with the correct SSM parameter
            prefix.
        """
        return fetch_ssm_parameter(f"{self.ssm_parameter_prefix}/{parameter}")

    @classmethod
    def get_config(cls) -> "DBConfig":
        """
        Get the `DBConfig` instance.

        Retrieves the `DBConfig` instance if it has already been initialised.
        Initialises and returns `DBConfig` if it has not yet been
        initialised.

        Returns:
            The `DBConfig` instance.
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


class JWTConfig:
    """
    Configuration for use when creating JWT tokens.

    Defaults to locally-available environment variables if these exist. Attempts
    to retrieve from AWS SSM parameter store if not.

    Implements a singleton pattern to ensure a single JWT configuraton is
    maintained.

    Attributes:
        `ssm_parameter_prefix`: The prefix used in SSM parameter paths for retrieval
            of SSM parameters. Used to identify the AWS environment being deployed
            to.
        `jwt_expiry_minutes`: The duration for the validity of any issued JWT token.
        `jwt_algorithm`: The algorithm used to encode the JWT token.
        `jwt_secret`: The secret key to be used when generating a JWT token.
    """

    _instance: "JWTConfig | None" = None

    def __init__(self) -> None:
        """
        Initialise `JWTConfig` class with environment variables.

        Defaults to locally-available environment variables if these exist. Attempts
        to retrieve from AWS SSM parameter store if not.

        Raises:
            `BotoCoreError`: If connection to AWS was not successful.
            `ClientError`: If AWS returned an error response.
        """
        logger.info("Retrieving JWT configuration...")
        load_dotenv()
        try:
            self.ssm_parameter_prefix = os.getenv(
                "SSM_PARAMETER_PREFIX", "/nc-plus-one"
            )
            self.jwt_expiry_minutes = os.getenv(
                "JWT_EXPIRY_MINUTES"
            ) or self.get_parameter_name("JWT_EXPIRY_MINUTES")
            self.jwt_algorithm = os.getenv("JWT_ALGORITHM") or self.get_parameter_name(
                "JWT_ALGORITHM"
            )
            self.jwt_secret = os.getenv("JWT_SECRET") or self.get_parameter_name(
                "JWT_SECRET"
            )
            logger.info("JWT Configuration initialised successfully.")

        except (BotoCoreError, ClientError) as err:
            logger.error(f"JWT Configuration did not initialise successfully: {err}")
            raise

    def get_parameter_name(self, parameter: str) -> str:
        """
        Combine an AWS SSM parameter name with the correct SSM parameter prefix.

        Args:
            `parameter`: The name of the parameter to be combined.

        Returns:
            A string of the parameter name combined with the correct SSM parameter
            prefix.
        """
        return fetch_ssm_parameter(f"{self.ssm_parameter_prefix}/{parameter}")

    @classmethod
    def get_config(cls) -> "JWTConfig":
        """
        Get the `JWTConfig` instance.

        Retrieves the `JWTConfig` instance if it has already been initialised.
        Initialises and returns `JWTConfig` if it has not yet been
        initialised.

        Returns:
            The `JWTConfig` instance.
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
