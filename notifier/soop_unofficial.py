"""
특정 스트리머 한 명의 "지금 라이브인지" 여부를 확인.
2026-07-29 실제 브라우저 요청으로 검증 완료된 버전입니다.
"""
import aiohttp

LIVE_CHECK_URL = "https://live.sooplive.com/afreeca/player_live_api.php"


async def is_live(streamer_id: str) -> bool:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Origin": "https://play.sooplive.co.kr",
        "Referer": "https://play.sooplive.co.kr/",
    }
    params = {"bjid": streamer_id}
    async with aiohttp.ClientSession(headers=headers) as s:
        async with s.post(LIVE_CHECK_URL, params=params) as resp:
            if resp.status != 200:
                return False
            try:
                data = await resp.json(content_type=None)
            except Exception:
                return False
            channel = data.get("CHANNEL", {})
            return int(channel.get("RESULT", 0)) == 1
