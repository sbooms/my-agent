import os
import re
import smtplib
import uuid
from email.mime.text import MIMEText

from mcp.server.fastmcp import FastMCP

SMTP_HOST = os.environ.get("SMTP_HOST", "mailhog")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "1025"))

mcp = FastMCP("mcp-server-mail", host="0.0.0.0", port=5001)


@mcp.tool()
def send_mail(to: str, subject: str, body: str) -> dict:
    """Send an email via SMTP. Use this to send emails to recipients."""
    if not to or not re.match(r"[^@]+@[^@]+\.[^@]+", to):
        return {"success": False, "error": f"Invalid email address: {to}"}

    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = "aina-agent@company.com"
        msg["To"] = to
        message_id = f"<{uuid.uuid4()}@aina-agent>"
        msg["Message-ID"] = message_id

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.sendmail(msg["From"], [to], msg.as_string())

        return {"success": True, "message_id": message_id}
    except Exception as e:
        return {"success": False, "error": str(e)}


@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    from starlette.responses import JSONResponse
    return JSONResponse({"status": "ok", "server": "mcp-server-mail"})


if __name__ == "__main__":
    mcp.run(transport="sse")
