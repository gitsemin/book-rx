"""RunYour.ai(OpenAI 호환 라우터)로 대화를 돌리는 호출.

web.py의 call_claude와 같은 모양(Anthropic 메시지 형식)으로 받고 돌려준다.
대화 기록·도구 정의는 Anthropic 형식 그대로 두고 여기서만 OpenAI chat 형식으로 바꾼다.
키는 환경변수 RUNYOUR_API_KEY (서버 .env). 모델은 RUNYOUR_MODELS(쉼표로 여러 개, 앞에서부터 시도).
"""
import asyncio
import json
import os
import time

import httpx

BASE = os.environ.get("RUNYOUR_BASE", "https://api.runyour.ai/v1")
MODELS = [m.strip() for m in os.environ.get("RUNYOUR_MODELS", "openai/gpt-6-luna,openai/gpt-5.6-luna").split(",") if m.strip()]
_COOL: dict = {}  # 모델 -> 이 시각까지 쉬기
_SKIP = {"additionalProperties", "$schema", "default", "examples", "title"}


def available() -> bool:
    return bool(os.environ.get("RUNYOUR_API_KEY"))


def _schema(s):
    if isinstance(s, dict):
        return {k: _schema(v) for k, v in s.items() if k not in _SKIP}
    if isinstance(s, list):
        return [_schema(x) for x in s]
    return s


def _tools(tools):
    out = []
    for t in tools:
        sch = _schema(t.get("input_schema") or {"type": "object", "properties": {}})
        sch.setdefault("type", "object")
        sch.setdefault("properties", {})
        out.append({"type": "function", "function": {"name": t["name"], "description": t.get("description", ""), "parameters": sch}})
    return out


def _messages(system, msgs):
    out = [{"role": "system", "content": system}]
    for m in msgs:
        c = m["content"]
        if isinstance(c, str):
            if c.strip():
                out.append({"role": "assistant" if m["role"] == "assistant" else "user", "content": c})
            continue
        if m["role"] == "assistant":
            text = "\n".join(b.get("text", "") for b in c if b.get("type") == "text" and b.get("text", "").strip())
            calls = [{"id": b["id"], "type": "function", "function": {"name": b["name"], "arguments": json.dumps(b.get("input") or {}, ensure_ascii=False)}}
                     for b in c if b.get("type") == "tool_use"]
            msg = {"role": "assistant", "content": text or None}
            if calls:
                msg["tool_calls"] = calls
            if text or calls:
                out.append(msg)
        else:
            for b in c:  # tool_result는 assistant의 tool_calls 바로 뒤에 와야 하므로 먼저 낸다
                if b.get("type") == "tool_result":
                    cc = b.get("content", "")
                    if isinstance(cc, list):
                        cc = "\n".join(x.get("text", "") for x in cc if isinstance(x, dict))
                    out.append({"role": "tool", "tool_call_id": b.get("tool_use_id"), "content": str(cc)})
            text = "\n".join(b.get("text", "") for b in c if b.get("type") == "text" and b.get("text", "").strip())
            if text:
                out.append({"role": "user", "content": text})
    return out


def _force(msgs):
    """'결과 볼래요'를 고른 턴에는 pick_candidates를 꼭 부르게 한다(Gemini 쪽과 같은 규칙)."""
    for m in msgs:
        if isinstance(m.get("content"), list) and any(b.get("type") == "tool_use" and b.get("name") == "pick_candidates" for b in m["content"]):
            return None
    last = msgs[-1] if msgs else None
    if not last or last.get("role") != "user":
        return None
    c = last.get("content")
    if isinstance(c, list):
        c = " ".join(b.get("text", "") for b in c if b.get("type") == "text")
    if isinstance(c, str) and "결과" in c and "볼래" in c:
        return "pick_candidates"
    return None


async def call_runyour(system: str, tools: list, msgs: list) -> dict:
    key = os.environ.get("RUNYOUR_API_KEY", "")
    if not key:
        raise RuntimeError("runyour_nokey")
    body = {"messages": _messages(system, msgs), "tools": _tools(tools), "max_tokens": 3500}
    fn = _force(msgs)
    if fn:
        body["tool_choice"] = {"type": "function", "function": {"name": fn}}
    headers = {"Authorization": "Bearer " + key, "content-type": "application/json"}
    now = time.time()
    t0 = now
    order = [m for m in MODELS if _COOL.get(m, 0) <= now] or list(MODELS)
    r = None
    last = ""
    async with httpx.AsyncClient(timeout=httpx.Timeout(45, connect=10)) as c:
        for m in order:
            if time.time() - t0 > 70:
                break
            try:
                r = await c.post(BASE + "/chat/completions", headers=headers, json={**body, "model": m})
            except httpx.TimeoutException:
                _COOL[m] = time.time() + 120
                last = "timeout"
                r = None
                continue
            if r.status_code == 200:
                break
            last = "%s %s" % (r.status_code, r.text[:150])
            if r.status_code in (429, 500, 502, 503, 504):
                _COOL[m] = time.time() + 30
                r = None
                continue
            raise RuntimeError("runyour %s" % last)  # 키·잔액·요청 형식 오류는 다른 모델로 돌려도 같다
    if r is None or r.status_code != 200:
        raise RuntimeError("runyour_fail: " + last)
    d = r.json()
    msg = ((d.get("choices") or [{}])[0].get("message")) or {}
    blocks = []
    if (msg.get("content") or "").strip():
        blocks.append({"type": "text", "text": msg["content"]})
    for tc in msg.get("tool_calls") or []:
        fnc = tc.get("function") or {}
        try:
            args = json.loads(fnc.get("arguments") or "{}")
        except Exception:
            args = {}
        blocks.append({"type": "tool_use", "id": tc.get("id") or ("ry_" + str(int(time.time() * 1000))), "name": fnc.get("name", ""), "input": args})
    stop = "tool_use" if any(b["type"] == "tool_use" for b in blocks) else "end_turn"
    # usage는 비운다: web.py의 비용 계산이 Claude 단가라서 넣으면 하루 한도(cap)가 잘못 차오른다
    return {"content": blocks, "stop_reason": stop, "usage": {}}
