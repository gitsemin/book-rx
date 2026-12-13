# 책 처방

질문 몇 개에 편하게 답하면, 말 밑에 흐르는 패턴을 읽어 맞는 책 한 권과 그 책이 건네는 조언을 처방 카드로 만들어 주는 모바일 웹 서비스입니다.
고려대 SuperWeek x Vooy(HASHED) AI Native 해커톤에서 만들었습니다. 원래 Vooy 안에서 쓰는 레시피와 MCP 서버로 시작했고, Vooy가 초대 코드로만 가입할 수 있어서 웹 버전도 함께 만들었습니다.

써 보기: https://gitsemin.github.io/book-rx/

## 어떻게 돌아가나

1. 화면(`docs/index.html`)은 정적 파일입니다. GitHub Pages가 보여 주고, 대화와 카드는 따로 둔 서버(`web.py`)가 처리합니다.
2. 서버는 Claude로 대화를 이끌고, 도구(`tools.py`, `picker.py`)로 질문을 고르고 후보 책을 뽑고 카드를 그립니다. 책 후보는 직접 모은 약 240권 데이터(`data/book_db.json`)에서만 고릅니다.
3. 질문 흐름과 말투는 `web/system_prompt.md`에 있습니다. 질문은 영역을 먼저 고르고 사실을 묻고 마지막에 "하려다 못 한 것" 하나를 묻는 순서입니다.
4. 카드는 `design/`의 코드로 그립니다(Pillow). 책 표지는 카카오 책 검색, 저자 사진은 위키백과에서 가져옵니다.
5. Claude 크레딧이 떨어지면 서버가 알아채고 무료 Gemini(`gemini_fallback.py`)로 넘어가고, 디스코드로 알립니다. 크레딧을 채우면 다시 Claude로 돌아옵니다.
6. 하루 비용 상한, IP당 하루 대화 수, 대화당 턴 수 제한이 있습니다.

## 이 저장소에 없는 것

- 글꼴 파일(Pretendard, Paperlogy, KoPub, Noto Serif KR)과 카드에 쓰는 그림 에셋은 라이선스 때문에 올리지 않았습니다. 그래서 이 저장소만으로는 카드가 똑같이 그려지지 않습니다.
- API 키, 서버 설정(`.env`), 사용자 대화 기록, 응모 이메일은 올리지 않았습니다. `.env.example`에 필요한 항목만 적어 두었습니다.

## 실행 (참고)

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt     # macOS/Linux는 .venv/bin/pip
cp .env.example .env                              # 값을 채운다
PORT=8090 .venv/Scripts/python web.py
```

by semin
