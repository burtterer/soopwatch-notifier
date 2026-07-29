"""
GitHub Actions에서 5~10분마다 실행되는 스크립트.
- 서버(/internal/watchlist)에서 즐겨찾기 전체 목록을 받아옴
- 각 스트리머의 라이브 여부를 확인 (soop_unofficial.is_live)
- 이전 상태(server/internal/broadcast-state)와 비교해서 "방금 라이브 시작"만 골라
- 해당 스트리머를 즐겨찾기한 사용자들 워치에 FCM 푸시 발송
- 새 상태를 서버에 다시 기록

필요한 환경변수 (GitHub Secrets에 등록):
  SERVER_URL                  예) https://your-oracle-vm.example.com
  INTERNAL_API_KEY            서버의 internal_routes.py와 동일한 값
  FIREBASE_SERVICE_ACCOUNT    Firebase 서비스 계정 JSON 전체 내용 (문자열)
"""
import os
import json
import asyncio
import aiohttp
import firebase_admin
from firebase_admin import credentials, messaging

import soop_unofficial

SERVER_URL = os.environ["SERVER_URL"].rstrip("/")
INTERNAL_API_KEY = os.environ["INTERNAL_API_KEY"]
HEADERS = {"Authorization": f"Bearer {INTERNAL_API_KEY}"}


def init_firebase():
    service_account_info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
    cred = credentials.Certificate(service_account_info)
    firebase_admin.initialize_app(cred)


def send_push(fcm_token: str, streamer_nick: str):
    message = messaging.Message(
        notification=messaging.Notification(
            title="방송 시작",
            body=f"{streamer_nick}님이 방송을 시작했어요",
        ),
        data={"type": "broadcast_start", "streamer_nick": streamer_nick},
        token=fcm_token,
    )
    try:
        messaging.send(message)
    except Exception as e:
        print(f"[FCM 발송 실패] {streamer_nick} -> {e}")


async def main():
    init_firebase()

    async with aiohttp.ClientSession(headers=HEADERS) as s:
        async with s.get(f"{SERVER_URL}/internal/watchlist") as r:
            watchlist = (await r.json())["streamers"]
        async with s.get(f"{SERVER_URL}/internal/broadcast-state") as r:
            old_state = (await r.json())["state"]

        for entry in watchlist:
            streamer_id = entry["streamer_id"]
            streamer_nick = entry["streamer_nick"] or streamer_id
            was_live = old_state.get(streamer_id, False)

            live_now = await soop_unofficial.is_live(streamer_id)

            if live_now and not was_live:
                print(f"[알림 발송] {streamer_nick} 방송 시작 감지")
                for sub in entry["subscribers"]:
                    send_push(sub["fcm_token"], streamer_nick)

            if live_now != was_live:
                await s.post(f"{SERVER_URL}/internal/broadcast-state", json={
                    "streamer_id": streamer_id,
                    "is_live": live_now,
                })


if __name__ == "__main__":
    asyncio.run(main())
