import os


class Settings:
    ANTHROPIC_API_KEY: str = os.environ.get("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL: str = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250514")
    USE_BEDROCK: bool = os.environ.get("USE_BEDROCK", "false").lower() == "true"
    AWS_REGION: str = os.environ.get("AWS_REGION", "ca-central-1")
    MAX_TOKENS: int = 4096

    POSTGRES_LOG_HOST: str = os.environ.get("POSTGRES_LOG_HOST", "postgres-log")
    POSTGRES_LOG_PORT: int = int(os.environ.get("POSTGRES_LOG_PORT", "5432"))
    POSTGRES_LOG_DB: str = os.environ.get("POSTGRES_LOG_DB", "aina_log")
    POSTGRES_LOG_USER: str = os.environ.get("POSTGRES_LOG_USER", "log_user")
    POSTGRES_LOG_PASSWORD: str = os.environ.get("POSTGRES_LOG_PASSWORD", "log_password")

    MCP_SERVERS: dict = {}

    HITL_TOOLS: set = {"send_mail", "run_python_script"}
    APPROVAL_TIMEOUT: int = 300  # 5 minutes

    MAX_CONVERSATION_MESSAGES: int = 50

    def __init__(self):
        self.MCP_SERVERS = {
            "mcp-server-mail": os.environ.get("MCP_SERVER_MAIL_URL", "http://mcp-server-mail:5001"),
            "mcp-server-dw": os.environ.get("MCP_SERVER_DW_URL", "http://mcp-server-dw:5002"),
            "mcp-server-code": os.environ.get("MCP_SERVER_CODE_URL", "http://mcp-server-code:5003"),
        }

    @property
    def log_db_dsn(self) -> str:
        return f"postgresql://{self.POSTGRES_LOG_USER}:{self.POSTGRES_LOG_PASSWORD}@{self.POSTGRES_LOG_HOST}:{self.POSTGRES_LOG_PORT}/{self.POSTGRES_LOG_DB}"


settings = Settings()
