import os

from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

from src.logging_config import get_logger
from src.utils import fetch_secret, fetch_ssm_parameter

logger = get_logger(__name__)


class DBConfig:
    _instance: "DBConfig | None" = None

    def __init__(self) -> None:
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
        return fetch_ssm_parameter(f"{self.ssm_parameter_prefix}/{parameter}")

    @classmethod
    def get_config(cls) -> "DBConfig":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


class JWTConfig:
    _instance: "JWTConfig | None" = None

    def __init__(self) -> None:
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
        return fetch_ssm_parameter(f"{self.ssm_parameter_prefix}/{parameter}")

    @classmethod
    def get_config(cls) -> "JWTConfig":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
