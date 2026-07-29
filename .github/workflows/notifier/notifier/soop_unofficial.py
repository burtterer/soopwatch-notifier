"""
특정 스트리머 한 명의 "지금 라이브인지" 여부를 확인하는 기능은
숲 공식 Open API 목록에 없습니다 (broad/list는 카테고리별 전체 목록만 제공).

아래는 커뮤니티에서 통용되는 비공식 방식을 기반으로 한 best-effort 구현입니다.
숲이 플레이어 내부 로직을 바꾸면 깨질 수 있으니, 실제 배포 전에 아래 두 가지로
반드시 검증하세요:

  1) https://github.com/HO-Silverplate/SOOP_APIs (커뮤니티가 정리한 최신 비공식 문서)
  2) 브라우저 개발자도구(F12) > Network 탭에서 play.sooplive.co.kr/{아이디} 접속 시
     호출되는 실제 요청을 직접 확인 — 문서보다 이게 제일 정확합니다.

바뀐 게 있으면 이 파일의 is_live() 함수 안쪽만 고치면 되고,
서버/워치/GitHub Actions 쪽 코드는 전혀 손댈 필요 없습니다.
"""
import aiohttp

# TODO: 위 방법으로 최신 엔드포인트를 확인해서 필요하면 URL을 교체하세요.
LIVE_CHECK_URL = "https://live.sooplive.co.kr/afreeca/player_live_api.php"


async def is_live(streamer_id: str) -> bool:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Origin": "https://play.sooplive.co.kr",
        "Referer": "https://play.sooplive.co.kr/",
    }
    async with aiohttp.ClientSession(headers=headers) as s:
        async with s.post(LIVE_CHECK_URL, data={"bid": streamer_id, "type": "live"}) as resp:
            if resp.status != 200:
                return False
            try:
                data = await resp.json(content_type=None)
            except Exception:
                return False
            # 실제 응답 구조는 위 1)/2) 방법으로 확인 후 아래 조건을 맞춰주세요.
            channel = data.get("CHANNEL", {})
            return str(channel.get("RESULT", "0")) == "1"
