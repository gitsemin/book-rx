"""Vooy 연결용 실행 설정. 고치지 마세요. 도구는 tools.py에서 만듭니다.

이 설정이 바뀌면 Vooy가 연결하지 못합니다.
- streamable-http + /mcp 경로: Vooy가 부르는 주소 형식
- json_response=True: 임시 터널(trycloudflare)은 SSE 스트리밍을 못 넘김
- stateless_http=True: 세션 없이 요청마다 바로 응답
- DNS rebinding 검사 끔: 터널 주소(Host)로 들어온 요청을 421로 막지 않게
"""

import os
from pathlib import Path

from mcp.server.transport_security import TransportSecuritySettings

# .env가 있으면 환경변수로 읽어 둔다 (외부 API 키용). tools.py보다 먼저 실행돼야 한다.
_env = Path(__file__).with_name(".env")
if _env.exists():
    for line in _env.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() and not key.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

from tools import mcp  # noqa: E402

PORT = int(os.environ.get("PORT", "8000"))

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=PORT,
        json_response=True,
        stateless_http=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
