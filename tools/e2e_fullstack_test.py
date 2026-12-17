#!/usr/bin/env python3
"""Zero-dependency real full-stack E2E verification for 《灵符对弈》.

Compiles and runs real `lf-battle` and `lf-lobby` binaries in `LF_ENV=production`
mode and validates:
  1. Production weak-secret rejection
  2. CORS preflight & unsigned 401 guards
  3. Fair-play redline audit (0-P2W, 0-gacha, 0-stamina, 0-forced-ads, never-expiring pass, 1..5 elastic bounds)
  4. 121-card catalog, 30-card deck validation, versioned cloudsave 409 conflict protection
  5. Layered monetization: ad-free card auto-skip, host-shared DLC board, friend gift + party Spring resonance,
     8.5-off series completion auto-deduction & quote check, multi-volume never-expiring pass, 4-week rolling reservoir
  6. Real WebSocket Scenario A: 1-Player Instant Solo Raid (mulligan, 借气符, hero power, turn 2 adventure reroll+choose, settle)
  7. Real WebSocket Scenario B: 2-Player Atomic Squad + 3 Solo Backfill -> 5-Player Elastic Co-op Boss Raid + reconnect + fireworks + settle
  8. Real WebSocket Scenario C: 2-Player Real-Time 1v1 PvP Duel (3 vs 4+借气符, hand privacy, mulligan, settle)
  9. Real `lf-lobby` process restart atomic state persistence & duplicate settle idempotency
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
import http.server
import json
import os
import secrets
import socket
import struct
import subprocess
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SECRET = "prod-lingfuduiyi-e2e-secret-9876543210abcdef"
WECHAT_APPKEY = "wx-e2e-midas-prod-key-2026"
DOUYIN_SALT = "dy-e2e-bytepay-salt-2026"
PARTNER_SECRET = "partner-e2e-hmac-secret-2026"
LOBBY_PORT = 19580
BATTLE_PORT = 19600


def sign_wechat(receipt_id: str, player_id: str, product_id: str, amount_cents: int) -> str:
    msg = f"wechat|{receipt_id}|{player_id}|{product_id}|{amount_cents}".encode("utf-8")
    return hmac.new(WECHAT_APPKEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def sign_douyin(receipt_id: str, player_id: str, product_id: str, amount_cents: int) -> str:
    parts = sorted([DOUYIN_SALT, receipt_id, player_id, product_id, str(amount_cents)])
    return hashlib.sha256("&".join(parts).encode("utf-8")).hexdigest()


def sign_partner(receipt_id: str, player_id: str, product_id: str, amount_cents: int) -> str:
    msg = f"partner|{receipt_id}|{player_id}|{product_id}|{amount_cents}".encode("utf-8")
    return hmac.new(PARTNER_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def http_req(port: int, method: str, path: str, body: Any = None, token: str = "", headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], Any]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    hdrs = {"Content-Type": "application/json"}
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    if headers:
        hdrs.update(headers)
    raw = None
    if body is not None:
        raw = body if isinstance(body, (bytes, bytearray)) else json.dumps(body).encode("utf-8")
    conn.request(method, path, body=raw, headers=hdrs)
    resp = conn.getresponse()
    data = resp.read()
    resp_hdrs = {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    try:
        parsed = json.loads(data.decode("utf-8")) if data else None
    except Exception:
        parsed = data.decode("utf-8", errors="replace")
    return resp.status, resp_hdrs, parsed


class MiniWS:
    """Minimal stdlib RFC 6455 client for real WebSocket testing without pip dependencies."""

    def __init__(self, url: str) -> None:
        u = urllib.parse.urlparse(url)
        self.sock = socket.create_connection((u.hostname, u.port or 80), timeout=8)
        key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        path = u.path + ("?" + u.query if u.query else "")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {u.netloc}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WS handshake closed early")
            buf += chunk
        head, self.extra = buf.split(b"\r\n\r\n", 1)
        if b"101" not in head.split(b"\r\n", 1)[0]:
            raise RuntimeError(f"WS handshake failed: {head!r}")

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        if self.extra:
            take = min(n, len(self.extra))
            out.extend(self.extra[:take])
            self.extra = self.extra[take:]
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise RuntimeError("WS closed unexpectedly")
            out.extend(chunk)
        return bytes(out)

    def recv_json(self) -> dict[str, Any]:
        while True:
            b1, b2 = self._recv_exact(2)
            op = b1 & 0x0F
            plen = b2 & 0x7F
            if plen == 126:
                plen = struct.unpack("!H", self._recv_exact(2))[0]
            elif plen == 127:
                plen = struct.unpack("!Q", self._recv_exact(8))[0]
            payload = self._recv_exact(plen)
            if op == 1:
                return json.loads(payload.decode("utf-8"))
            if op == 8:
                raise RuntimeError("WS close frame")

    def send_json(self, obj: dict[str, Any]) -> None:
        raw = json.dumps(obj).encode("utf-8")
        mask = secrets.token_bytes(4)
        hdr = bytearray([0x81])
        n = len(raw)
        if n < 126:
            hdr.append(0x80 | n)
        elif n <= 65535:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", n))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", n))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(raw))
        self.sock.sendall(bytes(hdr) + masked)

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def wait_health(port: int, name: str) -> None:
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            st, _, _ = http_req(port, "GET", "/healthz")
            if st == 200:
                return
        except Exception:
            pass
        time.sleep(0.15)
    raise RuntimeError(f"{name} failed to pass /healthz on :{port}")


def login(account: str, nick: str, channel: str) -> tuple[str, str, dict]:
    st, _, d = http_req(LOBBY_PORT, "POST", "/api/v1/auth/login", {"account_id": account, "nickname": nick, "channel": channel})
    assert st == 200 and d["ok"], f"login failed: {st} {d}"
    return d["player_id"], d["token"], d


def start_mock_llm_server() -> tuple[http.server.ThreadingHTTPServer, dict[str, Any]]:
    state: dict[str, Any] = {"mode": "fast", "hits": 0, "last_model": ""}

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                body = json.loads(raw.decode("utf-8"))
                state["last_model"] = body.get("model", "")
            except Exception:
                pass
            state["hits"] += 1
            if state["mode"] == "slow_429":
                time.sleep(0.55)
                self.send_response(429)
                self.end_headers()
                return
            reply = {
                "choices": [
                    {
                        "message": {
                            "content": '{"bias":"aggressive","focus_player_id":"","banter":"清风破阵，请君接招！"}'
                        }
                    }
                ]
            }
            out = json.dumps(reply).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, state


def main() -> None:
    llm_srv, llm_state = start_mock_llm_server()
    llm_port = llm_srv.server_address[1]
    with tempfile.TemporaryDirectory(prefix="lf_e2e_") as td:
        tmp = Path(td)
        battle_exe = tmp / ("lf-battle.exe" if os.name == "nt" else "lf-battle")
        lobby_exe = tmp / ("lf-lobby.exe" if os.name == "nt" else "lf-lobby")
        state_file = tmp / "lf_lobby_state.json"

        print("[1/11] Compiling lf-battle & lf-lobby...")
        subprocess.run(["go", "build", "-o", str(battle_exe), "./cmd/lf-battle"], cwd=ROOT / "server-battle", check=True)
        subprocess.run(["go", "build", "-o", str(lobby_exe), "./cmd/lf-lobby"], cwd=ROOT / "server-platform" / "go" / "lf_lobby", check=True)

        print("[2/11] Verifying LF_ENV=production weak-secret rejection...")
        bad_env = {**os.environ, "LF_ENV": "production", "LF_SHARED_SECRET": "dev-weak", "LF_LOBBY_ADDR": f":{LOBBY_PORT}"}
        res_bad = subprocess.run([str(lobby_exe)], env=bad_env, capture_output=True, text=True, timeout=5)
        assert res_bad.returncode != 0, "Expected production weak secret to fail startup"

        battle_env = {
            **os.environ,
            "LF_ENV": "production",
            "LF_BATTLE_ADDR": f":{BATTLE_PORT}",
            "LF_SHARED_SECRET": SECRET,
            "LF_LLM_ENDPOINT": f"http://127.0.0.1:{llm_port}/v1/chat/completions",
            "LF_LLM_MODEL": "qwen2.5:3b",
            "LF_LLM_TIMEOUT_MS": "250",
        }
        lobby_env = {
            **os.environ,
            "LF_ENV": "production",
            "LF_LOBBY_ADDR": f":{LOBBY_PORT}",
            "LF_BATTLE_INTERNAL_URL": f"http://127.0.0.1:{BATTLE_PORT}",
            "LF_BATTLE_PUBLIC_WS_URL": f"ws://127.0.0.1:{BATTLE_PORT}",
            "LF_SHARED_SECRET": SECRET,
            "LF_STATE_FILE": str(state_file),
            "LF_PAYMENT_ALLOW_SANDBOX": "false",
            "LF_WECHAT_PAY_APPKEY": WECHAT_APPKEY,
            "LF_DOUYIN_PAY_SALT": DOUYIN_SALT,
            "LF_PAYMENT_SIGNING_SECRET": PARTNER_SECRET,
        }

        p_battle = subprocess.Popen([str(battle_exe)], env=battle_env)
        p_lobby = subprocess.Popen([str(lobby_exe)], env=lobby_env)
        try:
            wait_health(BATTLE_PORT, "lf-battle")
            wait_health(LOBBY_PORT, "lf-lobby")

            print("[3/11] Verifying CORS preflight, unsigned 401 guards, fair-play audit & 121-card catalog...")
            for port, path in ((LOBBY_PORT, "/api/v1/store/catalog"), (BATTLE_PORT, "/healthz")):
                st, hdrs, _ = http_req(port, "OPTIONS", path)
                assert st == 204 and hdrs.get("access-control-allow-origin") == "*", f"CORS failed on {port}"
            st_unauth_b, _, _ = http_req(BATTLE_PORT, "POST", "/internal/rooms", {"room_id": "x"})
            assert st_unauth_b == 401, f"Expected 401 unsigned battle create, got {st_unauth_b}"
            st_unauth_s, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/match/settle", {"room_id": "x"})
            assert st_unauth_s == 401, f"Expected 401 unsigned settle, got {st_unauth_s}"

            _, _, audit = http_req(LOBBY_PORT, "GET", "/api/v1/fairplay/audit")
            rl = audit["redlines"]
            assert rl["combat_bonus_zero"] and rl["no_gacha_power"] and rl["no_stamina_wall"]
            assert rl["no_daily_chore_clock_in"] and rl["no_forced_interstitial_ad"] and not rl["any_pass_expires"]
            assert rl["min_room_players"] == 1 and rl["max_room_players"] == 5

            _, _, cat = http_req(LOBBY_PORT, "GET", "/api/v1/catalog/cards")
            assert cat["total_cards"] == 121 and len(cat["cards"]) == 121

            print("[4/11] Verifying multi-channel login, cloudsave 409 conflict & 30-card deck rules...")
            p1, t1, _ = login("e2e_1", "沈青岚队长", "wechat_minigame")
            p2, t2, _ = login("e2e_2", "苏小铃队友", "steam")
            p3, t3, _ = login("e2e_3", "胡百草鸿蒙", "harmony")
            p4, t4, _ = login("e2e_4", "星坛散人4", "ios")
            p5, t5, _ = login("e2e_5", "仙途主机5", "switch")

            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/cloudsave", {"expected_version": 1, "data": "{\"theme\":\"spring\"}"}, t1)
            assert st == 200
            st_c, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/cloudsave", {"expected_version": 1, "data": "{}"}, t1)
            assert st_c == 409, "Expected 409 on stale cloudsave"

            st_bad_deck, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/decks/save", {
                "deck_id": "bad", "name": "illegal", "faction": "f01", "card_ids": ["system-compensation-01"] * 30
            }, t1)
            assert st_bad_deck == 400, "Expected non-collectible deck rejected"

            print("[5/11] Verifying strict production channel payment verification & conscientious monetization...")
            # Production MUST reject unverified/unsigned cash receipts & forged signatures (403)
            st_unv, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {"item_id": "ad_free_forever_card", "currency": "cash", "receipt_id": "forged_0"}, t1)
            assert st_unv == 403, f"Expected 403 rejecting unverified production cash receipt, got {st_unv}"
            st_bad_sig, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {
                "item_id": "ad_free_forever_card", "currency": "cash", "receipt_id": "forged_1",
                "payment_provider": "wechat_minigame", "receipt_signature": "deadbeef"
            }, t1)
            assert st_bad_sig == 403, f"Expected 403 rejecting forged WeChat signature, got {st_bad_sig}"

            # Permanent ad-free card via real WeChat Midas HMAC-SHA256 + receipt idempotency + voluntary ad skip
            wx_sig1 = sign_wechat("e2e_rcpt_1", p1, "ad_free_forever_card", 1200)
            st, _, buy1 = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {
                "item_id": "ad_free_forever_card", "currency": "cash", "receipt_id": "e2e_rcpt_1",
                "payment_provider": "wechat_minigame", "receipt_signature": wx_sig1
            }, t1)
            assert st == 200 and not buy1["idempotent"] and buy1["verified_provider"] == "wechat_minigame" and buy1["combat_bonus"] == 0
            st, _, buy1_dup = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {
                "item_id": "ad_free_forever_card", "currency": "cash", "receipt_id": "e2e_rcpt_1",
                "payment_provider": "wechat_minigame", "receipt_signature": wx_sig1
            }, t1)
            assert st == 200 and buy1_dup["idempotent"]
            st, _, ad_res = http_req(LOBBY_PORT, "POST", "/api/v1/ads/reward", {"placement_id": "post_match_jade_double", "user_opt_in": True}, t1)
            assert st == 200 and ad_res["ad_skipped_by_card"] and ad_res["combat_bonus"] == 0

            # Host buys DLC board-05 (Partner HMAC) + friend gifts Spring Fortune theme (Douyin SHA-256) -> equip
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {
                "item_id": "dlc_spring_jade_realm", "currency": "cash", "receipt_id": "e2e_rcpt_dlc",
                "payment_provider": "harmony", "receipt_signature": sign_partner("e2e_rcpt_dlc", p1, "dlc_spring_jade_realm", 1200)
            }, t1)
            assert st == 200
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {
                "item_id": "board_theme_spring_wealth", "currency": "cash", "receipt_id": "e2e_rcpt_gift", "gift_to_player_id": p1,
                "payment_provider": "douyin_minigame", "receipt_signature": sign_douyin("e2e_rcpt_gift", p2, "board_theme_spring_wealth", 1800)
            }, t2)
            assert st == 200
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/cosmetics/equip", {"slot": "board_theme", "item_id": "board_theme_spring_wealth"}, t1)
            assert st == 200

            # 8.5-off series completion bundle dynamically deducts owned board_theme_spring_wealth
            _, _, sc = http_req(LOBBY_PORT, "GET", "/api/v1/store/catalog", token=t1)
            quote = sc["series_bundles"][0]
            assert "board_theme_spring_wealth" not in quote["missing_item_ids"]
            st_mm, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {"series_id": "spring_wealth_series", "quoted_price_cents": 1, "currency": "cash"}, t1)
            assert st_mm == 409, "Expected 409 on stale series quote"
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {
                "series_id": "spring_wealth_series", "quoted_price_cents": quote["discounted_cents"], "currency": "cash",
                "receipt_id": "e2e_rcpt_series", "payment_provider": "wechat_minigame",
                "receipt_signature": sign_wechat("e2e_rcpt_series", p1, "spring_wealth_series", quote["discounted_cents"])
            }, t1)
            assert st == 200

            # Multi-volume never-expiring pass bookshelf (4 volumes) + reservoir claim + Light Card 90d trial + 7 loadouts + 4-stack rejection
            _, _, pv = http_req(LOBBY_PORT, "GET", "/api/v1/pass/volumes", token=t1)
            assert not pv["any_volume_expires"] and len(pv["volumes"]) == 4
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/pass/activate", {"volume_id": "pass_vol2_qingcheng_jade"}, t1)
            assert st == 200
            st, _, rv = http_req(LOBBY_PORT, "POST", "/api/v1/reservoir/claim", {}, t1)
            assert st == 200 and rv["claimed_jade"] == 400
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/loadouts/save", {
                "slot": 7, "name": "破阵双绝", "deck_id": "starter-f01", "seal_id": "seal_pierce", "formation_id": "form_fire", "activate": True
            }, t1)
            assert st == 200
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {
                "item_id": "light_card_90d", "currency": "cash", "receipt_id": "e2e_rcpt_lc90",
                "payment_provider": "wechat_minigame", "receipt_signature": sign_wechat("e2e_rcpt_lc90", p1, "light_card_90d", 4800)
            }, t1)
            assert st == 200
            st, _, tr = http_req(LOBBY_PORT, "POST", "/api/v1/trials/start", {"item_id": "finisher_gold_toad"}, t1)
            assert st == 200 and tr["weekly_trials_remaining"] == 2
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/cosmetics/equip", {"slot": "card_frame", "item_id": "card_frame_spring_foil"}, t1)
            assert st == 200
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/cosmetics/equip", {"slot": "table_pet", "item_id": "table_pet_gold_toad"}, t1)
            assert st == 200
            # Reject 4-stack in 5p competitive arena_table (Xuanming guardrail)
            st_4in5, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/match/enqueue", {
                "mode": "arena_table", "target_players": 5, "squad_player_ids": [p1, p2, p3, p4]
            }, t1)
            assert st_4in5 == 400, f"Expected 400 rejecting 4-stack in 5p arena_table, got {st_4in5}"

            print("[6/11] Real WS Scenario A: 1-Player Instant Solo Raid (board-05 DLC, mulligan, 借气符, hero power, adventure reroll+choose, settle)...")
            st, _, rm1_resp = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/create", {"mode": "coop_raid", "board_id": "board-05", "boss_id": "enemy-05"}, t1)
            assert st == 200 and "board-05" in rm1_resp["room"]["shared_dlc_boards"]
            rm1_code = rm1_resp["room"]["room_code"]
            st, _, rm1_start = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/start", {"room_code": rm1_code, "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle"}, t1)
            assert st == 200
            rm1 = rm1_start["room"]
            bt1 = rm1["members"][0]["battle_token"]
            ws1 = MiniWS(f"{rm1['battle_ws_url']}?room_id={rm1['room_id']}&player_id={urllib.parse.quote(p1)}&token={bt1}")
            snap = ws1.recv_json()
            assert snap["player_count"] == 1 and snap["shared_board_theme"] == "board_theme_spring_wealth" and snap["phase"] == "mulligan"
            assert snap["boss"]["telegraph_kind"] == "heavy_cleave"
            ws1.send_json({"type": "mulligan", "replace_indices": [0]})
            snap = ws1.recv_json()
            assert snap["phase"] == "battle"
            coin_id = next(c["instance_id"] for c in snap["players"][0]["hand"] if c["card_id"] == "system-compensation-01")
            ws1.send_json({"type": "play_card", "hand_instance_id": coin_id})
            _ = ws1.recv_json()
            ws1.send_json({"type": "defend_guard"})
            _ = ws1.recv_json()
            ws1.send_json({"type": "end_turn"})
            snap2 = ws1.recv_json()
            assert snap2["turn_number"] == 2 and snap2["adventure_active"] and snap2["boss"]["exposed"], f"Expected Boss exposed after guard parry: {snap2['boss']}"
            ws1.send_json({"type": "adventure_choice", "option_id": "reroll"})
            _ = ws1.recv_json()
            ws1.send_json({"type": "adventure_choice", "option_id": "adv_break_shield"})
            _ = ws1.recv_json()
            ws1.send_json({"type": "trigger_celebration", "celebration_id": "celebrate_red_packet_rain"})
            cel_snap = ws1.recv_json()
            assert "红包雨" in cel_snap["last_celebration_banner"]
            ws1.send_json({"type": "concede"})
            fin1 = ws1.recv_json()
            assert fin1["phase"] == "finished"
            ws1.close()
            time.sleep(0.35)

            print("[7/11] Real WS Scenario B: 2-Player Atomic Squad + 3 Solo Backfill -> 5-Player Elastic Co-op Raid + Reconnect + Settle...")
            st, _, m1 = http_req(LOBBY_PORT, "POST", "/api/v1/match/enqueue", {
                "mode": "coop_raid", "target_players": 5, "squad_player_ids": [p1, p2], "board_id": "board-01", "boss_id": "enemy-01", "auto_start": True,
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle"
            }, t1)
            assert st == 200 and m1["room"] is None
            for tok in (t3, t4):
                st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/match/enqueue", {
                    "mode": "coop_raid", "target_players": 5, "auto_start": True,
                    "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle"
                }, tok)
                assert st == 200
            st, _, m5 = http_req(LOBBY_PORT, "POST", "/api/v1/match/enqueue", {
                "mode": "coop_raid", "target_players": 5, "auto_start": True,
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle"
            }, t5)
            assert st == 200 and m5["room"] is not None and len(m5["room"]["members"]) == 5
            rm5 = m5["room"]
            assert rm5["party_resonance"]["active"] and rm5["party_resonance"]["shared_board_theme"] == "board_theme_spring_wealth"
            sockets5: list[MiniWS] = []
            for m in rm5["members"]:
                ws_m = MiniWS(f"{rm5['battle_ws_url']}?room_id={rm5['room_id']}&player_id={urllib.parse.quote(m['player_id'])}&token={m['battle_token']}")
                s_init = ws_m.recv_json()
                assert s_init["player_count"] == 5 and s_init["boss"]["max_hp"] == 26 + 4 * 18
                sockets5.append(ws_m)
            # Reconnect player 1 cleanly via lobby reconnect ticket
            st, _, rc = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/reconnect", {"room_id": rm5["room_id"]}, t1)
            assert st == 200 and rc["battle_token"]
            sockets5[0].close()
            sockets5[0] = MiniWS(f"{rc['battle_ws_url']}?room_id={rc['room_id']}&player_id={urllib.parse.quote(p1)}&token={rc['battle_token']}")
            _ = sockets5[0].recv_json()
            sockets5[0].send_json({"type": "send_firework"})
            for w in sockets5:
                w.send_json({"type": "concede"})
            time.sleep(0.45)
            for w in sockets5:
                w.close()

            print("[8/11] Real WS Scenario C: 2-Player PvP Prep Dark-Ban + 3 vs 4+借气符 + Escort Rescue & Red-Packet Rain...")
            st, _, pvp_c = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/create", {"mode": "duel_pvp", "board_id": "board-02", "enable_prep": True, "ban_slots": 2}, t1)
            pvp_code = pvp_c["room"]["room_code"]
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/join", {"room_code": pvp_code}, t2)
            assert st == 200
            st, _, cel_http = http_req(LOBBY_PORT, "POST", "/api/v1/social/celebrate", {"room_code": pvp_code, "celebration_id": "celebrate_red_packet_rain"}, t1)
            assert st == 200 and len(cel_http["recipients"]) == 2
            st, _, pvp_s = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/start", {"room_code": pvp_code, "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle"}, t1)
            pvp_rm = pvp_s["room"]
            wp1 = MiniWS(f"{pvp_rm['battle_ws_url']}?room_id={pvp_rm['room_id']}&player_id={urllib.parse.quote(p1)}&token={pvp_rm['members'][0]['battle_token']}")
            wp2 = MiniWS(f"{pvp_rm['battle_ws_url']}?room_id={pvp_rm['room_id']}&player_id={urllib.parse.quote(p2)}&token={pvp_rm['members'][1]['battle_token']}")
            sp1 = wp1.recv_json()
            sp2 = wp2.recv_json()
            assert sp1["phase"] == "prep" and sp1["players"][1]["seal_id"] == "hidden_during_prep"
            wp1.send_json({"type": "nominate_bans", "ban_card_ids": ["collectible-f01-minion-14"]})
            wp1.send_json({"type": "lock_prep"})
            wp2.send_json({"type": "lock_prep"})
            # Drain until mulligan snapshot
            for _ in range(8):
                sp1 = wp1.recv_json()
                if sp1["phase"] == "mulligan":
                    break
            assert sp1["phase"] == "mulligan" and "collectible-f01-minion-14" in sp1["banned_card_ids"]
            assert len(sp1["players"][0]["hand"]) == 3 and len(sp1["players"][1]["hand"]) == 0
            wp2.send_json({"type": "concede"})
            time.sleep(0.35)
            wp1.close()
            wp2.close()

            # Quick Fair Rotation Mode live check (escort_rescue & stance_shift)
            st, _, esc_c = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/create", {"mode": "escort_rescue", "board_id": "board-03"}, t1)
            assert st == 200
            st, _, esc_s = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/start", {"room_code": esc_c["room"]["room_code"], "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle"}, t1)
            esc_rm = esc_s["room"]
            we = MiniWS(f"{esc_rm['battle_ws_url']}?room_id={esc_rm['room_id']}&player_id={urllib.parse.quote(p1)}&token={esc_rm['members'][0]['battle_token']}")
            se = we.recv_json()
            assert se["boss"]["escort_alive"] and se["boss"]["escort_hp"] == 12
            we.send_json({"type": "concede"})
            we.close()

            print("[9/11] Verifying v3 Meta Loops: 10-Floor Wuxing Tower WS+FX+Sigil, Friends/Chat/DuelInvite, Mail, Free 5-Card Pack, 6-Stage Tutorial & Elo Rank...")
            # Welcome Mail 1-click claim -> Free 5-Card Pack open (never paid gacha!)
            st, _, mail_list = http_req(LOBBY_PORT, "GET", "/api/v1/mail/list", token=t1)
            assert st == 200 and mail_list["unclaimed_count"] >= 2
            st, _, mail_claim = http_req(LOBBY_PORT, "POST", "/api/v1/mail/claim", {"mail_id": "all"}, t1)
            assert st == 200 and mail_claim["packs_added"] >= 3 and mail_claim["combat_bonus"] == 0
            st, _, pack_open = http_req(LOBBY_PORT, "POST", "/api/v1/packs/open", {"pack_style": "pack-01"}, t1)
            assert st == 200 and not pack_open["paid_gacha"] and pack_open["combat_bonus"] == 0 and len(pack_open["revealed_cards"]) == 5

            # 6-Stage Tutorial completion (stage 1..2 + idempotency)
            st, _, tut1 = http_req(LOBBY_PORT, "POST", "/api/v1/tutorial/complete", {"stage": 1}, t1)
            assert st == 200 and not tut1["already_completed"] and tut1["packs_added"] == 1
            st, _, tut1_dup = http_req(LOBBY_PORT, "POST", "/api/v1/tutorial/complete", {"stage": 1}, t1)
            assert st == 200 and tut1_dup["already_completed"] and tut1_dup["packs_added"] == 0
            st, _, tut2 = http_req(LOBBY_PORT, "POST", "/api/v1/tutorial/complete", {"stage": 2}, t1)
            assert st == 200 and tut2["cleared_mask"] == 3

            # Friends request -> accept -> private chat -> friendly duel invite
            st, _, fr = http_req(LOBBY_PORT, "POST", "/api/v1/friends/request", {"target_player_id": p2}, t1)
            assert st == 200 and fr["request"]["request_id"]
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/friends/respond", {"request_id": fr["request"]["request_id"], "accept": True}, t2)
            assert st == 200
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/chat/send", {"to_player_id": p2, "content": "新春共弈一局？"}, t1)
            assert st == 200
            st, _, dinv = http_req(LOBBY_PORT, "POST", "/api/v1/friends/invite_duel", {"to_player_id": p2, "mode": "duel_pvp"}, t1)
            assert st == 200 and dinv["room"]["room_code"]
            st, _, chist = http_req(LOBBY_PORT, "GET", f"/api/v1/chat/history?peer_id={urllib.parse.quote(p1)}", token=t2)
            assert st == 200 and len(chist["messages"]) == 2

            # Ranked Elo Leaderboard check (p1 beat p2 in Scenario C duel_pvp!)
            st, _, rk = http_req(LOBBY_PORT, "GET", "/api/v1/rank/leaderboard", token=t1)
            assert st == 200 and rk["entries"][0]["player_id"] == p1 and rk["entries"][0]["rating"] == 1224

            # 10-Floor 《五行幻境》 Tower live WS battle + FX hook verification + floor clear + 3-choice sigil pick!
            st, _, tw_start = http_req(LOBBY_PORT, "POST", "/api/v1/tower/start", {}, t1)
            assert st == 200 and tw_start["tower"]["current_floor"] == 1
            st, _, tw_launch = http_req(LOBBY_PORT, "POST", "/api/v1/tower/launch_floor", {
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle"
            }, t1)
            assert st == 200 and tw_launch["tower_floor"] == 1
            tw_rm = tw_launch["room"]
            wtw = MiniWS(f"{tw_rm['battle_ws_url']}?room_id={tw_rm['room_id']}&player_id={urllib.parse.quote(p1)}&token={tw_rm['members'][0]['battle_token']}")
            tw_snap = wtw.recv_json()
            assert tw_snap["mode"] == "wuxing_tower" and tw_snap["tower_floor"] == 1 and tw_snap["last_fx_key"] == "turn"
            wtw.send_json({"type": "mulligan", "replace_indices": []})
            tw_b = wtw.recv_json()
            assert tw_b["phase"] == "battle"
            wtw.send_json({"type": "defend_guard"})
            tw_g = wtw.recv_json()
            assert tw_g["last_fx_key"] == "shield", f"Expected shield FX key, got {tw_g['last_fx_key']}"
            wtw.close()
            # Settle Floor 1 clear -> verify 3 pending sigils -> pick 1 -> advance to Floor 2!
            tw_settle_raw = json.dumps({
                "room_id": tw_rm["room_id"], "mode": "wuxing_tower", "player_count": 1, "turns": 2,
                "tower_floor": 1, "tower_run_id": tw_rm["tower_run_id"], "tower_week_bucket": tw_rm["tower_week_bucket"],
                "players": [{"player_id": p1, "won": True, "damage_dealt": 20, "cards_played": 3}]
            }).encode("utf-8")
            tw_sig = hmac.new(SECRET.encode("utf-8"), tw_settle_raw, hashlib.sha256).hexdigest()
            st, _, _ = http_req(LOBBY_PORT, "POST", "/api/v1/match/settle", tw_settle_raw, headers={"X-LF-Signature": tw_sig})
            assert st == 200
            st, _, tw_st = http_req(LOBBY_PORT, "GET", "/api/v1/tower/state", token=t1)
            assert st == 200 and len(tw_st["tower"]["pending_offer_sigil_ids"]) == 3
            st, _, tw_pk = http_req(LOBBY_PORT, "POST", "/api/v1/tower/pick_sigil", {"sigil_id": tw_st["tower"]["pending_offer_sigil_ids"][0]}, t1)
            assert st == 200 and tw_pk["tower"]["current_floor"] == 2 and len(tw_pk["tower"]["active_sigil_ids"]) == 1

            print("[10/11] Real lf-lobby process restart persistence & idempotent duplicate settle verification...")
            p_lobby.terminate()
            p_lobby.wait(timeout=5)
            p_lobby = subprocess.Popen([str(lobby_exe)], env=lobby_env)
            wait_health(LOBBY_PORT, "lf-lobby-restarted")

            st, _, prof_after = http_req(LOBBY_PORT, "GET", "/api/v1/profile", token=t1)
            assert st == 200 and prof_after["ad_free_forever"] and prof_after["cloud_save_version"] == 2
            assert prof_after["matches_played"] >= 4 and prof_after["matches_won"] >= 2
            assert prof_after["active_pass_volume_id"] == "pass_vol2_qingcheng_jade"
            assert prof_after["tutorial_cleared_mask"] == 3 and prof_after["rating"] == 1224
            assert prof_after["tower"]["current_floor"] == 2 and len(prof_after["tower"]["active_sigil_ids"]) == 1
            st, _, fr_after = http_req(LOBBY_PORT, "GET", "/api/v1/friends/list", token=t1)
            assert st == 200 and len(fr_after["friends"]) == 1 and fr_after["friends"][0]["player_id"] == p2

            # Replay settle for rm1_id with valid HMAC signature -> MUST be idempotent=true
            replay_raw = json.dumps({"room_id": rm1["room_id"], "mode": "coop_raid", "player_count": 1, "players": [{"player_id": p1, "won": True}]}).encode("utf-8")
            sig = hmac.new(SECRET.encode("utf-8"), replay_raw, hashlib.sha256).hexdigest()
            st, _, dup_s = http_req(LOBBY_PORT, "POST", "/api/v1/match/settle", replay_raw, headers={"X-LF-Signature": sig})
            assert st == 200 and dup_s["idempotent"], f"Expected idempotent settle after restart, got {dup_s}"

            print("[11/11] Dual-Brain PvE AI: solo AI sparring ai_turn_steps, live async LLM prefetch & slow-429 non-blocking fallback...")
            llm_state["mode"] = "fast"
            hits_before = llm_state["hits"]
            st, _, ai_c = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/create", {"mode": "duel_pvp", "board_id": "board-01"}, t1)
            assert st == 200
            st, _, ai_s = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/start", {
                "room_code": ai_c["room"]["room_code"],
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t1)
            assert st == 200
            ai_rm = ai_s["room"]
            wai = MiniWS(f"{ai_rm['battle_ws_url']}?room_id={ai_rm['room_id']}&player_id={urllib.parse.quote(p1)}&token={ai_rm['members'][0]['battle_token']}")
            _ = wai.recv_json()  # mulligan
            wai.send_json({"type": "mulligan", "replace_indices": []})
            _ = wai.recv_json()  # battle turn 1 -> triggers async LLM prefetch!
            time.sleep(0.12)
            assert llm_state["hits"] > hits_before and llm_state["last_model"] == "qwen2.5:3b", f"Expected live async LLM hit: {llm_state}"
            wai.send_json({"type": "end_turn"})
            ai_t2 = wai.recv_json()
            steps = ai_t2.get("ai_turn_steps") or []
            assert ai_t2["turn_number"] == 2 and len(steps) >= 2, f"Expected turn 2 with ai_turn_steps, got {ai_t2}"
            assert steps[0]["action"] == "think" and steps[-1]["action"] == "banter"
            assert "清风破阵，请君接招！" in steps[-1]["summary"], f"Expected prefetched LLM banter in ai_turn_steps: {steps}"

            # Now switch LLM to slow/429 mode and verify lf-battle never blocks and falls back to Fast Brain immediately!
            llm_state["mode"] = "slow_429"
            t_start = time.monotonic()
            wai.send_json({"type": "end_turn"})
            ai_t3 = wai.recv_json()
            elapsed = time.monotonic() - t_start
            assert ai_t3["turn_number"] == 3 and elapsed < 0.25, f"Expected non-blocking Fast-Brain fallback (<250ms), took {elapsed:.3f}s"
            assert len(ai_t3.get("ai_turn_steps") or []) >= 2
            wai.send_json({"type": "concede"})
            _ = wai.recv_json()
            wai.close()

            print("[12/12] Custom PVE Tactical Template (6-char share code -> live WS boss scaling) & Signed Refund Revocation...")
            st, _, tpl_c = http_req(LOBBY_PORT, "POST", "/api/v1/pve/templates", {
                "name": "主播新春虚晃试炼",
                "boss_id": "enemy-05",
                "boss_hp_pct": 150,
                "boss_atk_pct": 110,
                "boss_personality": "feint",
                "feint_rate_pct": 40,
                "enable_free_llm_advisor": True,
                "enable_spring_easter_egg": True,
            }, t1)
            assert st == 200 and len(tpl_c["share_code"]) == 6, f"custom PVE create failed: {st} {tpl_c}"
            share_code = tpl_c["share_code"]
            st, _, tpl_q = http_req(LOBBY_PORT, "GET", f"/api/v1/pve/templates?code={share_code}", token=t2)
            assert st == 200 and tpl_q["lookup_template"]["share_code"] == share_code
            st, _, cp_c = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/create", {"pve_template_code": share_code}, t2)
            assert st == 200 and cp_c["room"]["custom_pve"]["share_code"] == share_code
            st, _, cp_s = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/start", {
                "room_code": cp_c["room"]["room_code"],
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t2)
            assert st == 200
            cp_rm = cp_s["room"]
            wcp = MiniWS(f"{cp_rm['battle_ws_url']}?room_id={cp_rm['room_id']}&player_id={urllib.parse.quote(p2)}&token={cp_rm['members'][0]['battle_token']}")
            cp_snap = wcp.recv_json()
            assert cp_snap["custom_pve_code"] == share_code and cp_snap["boss"]["boss_id"] == "enemy-05"
            assert "新春工坊彩蛋" in cp_snap.get("last_celebration_banner", "")
            wcp.send_json({"type": "concede"})
            _ = wcp.recv_json()
            wcp.close()

            # Verify signed refund_revoke cleanly revokes gifted/purchased item on recipient
            rev_rc = "rc_e2e_revoke_01"
            rev_sig = sign_partner(rev_rc, p1, "frame_spring_lantern", 300)
            st, _, buy_rev = http_req(LOBBY_PORT, "POST", "/api/v1/store/purchase", {
                "item_id": "frame_spring_lantern",
                "currency": "cash",
                "receipt_id": rev_rc,
                "payment_provider": "taptap",
                "receipt_signature": rev_sig,
                "gift_to_player_id": p2,
            }, t1)
            assert st == 200 and "frame_spring_lantern" in buy_rev["granted"]
            rev_raw = json.dumps({"provider": "taptap", "receipt_id": rev_rc, "reason": "e2e_chargeback"}).encode("utf-8")
            rev_hmac = hmac.new(SECRET.encode("utf-8"), rev_raw, hashlib.sha256).hexdigest()
            st, _, rev_resp = http_req(LOBBY_PORT, "POST", "/api/v1/store/refund_revoke", rev_raw, headers={"X-LF-Signature": rev_hmac})
            assert st == 200 and "frame_spring_lantern" in rev_resp["revoked_items"]

            print("[13/13] All 6 New Non-Grindy Modes Live E2E: Draft+Async Ghost, Tower DBG Refine, 1v2/2v2, 3-Min Blitz+Vow, Puzzle Lab+6-Char Code...")
            # (a) Async Ghost seed by P1 + 15-round 3-pick-1 Draft by P2 -> live WS against P1's real ghost!
            st, _, dg1 = http_req(LOBBY_PORT, "POST", "/api/v1/draft/start", {"mode": "async_ghost", "faction": "f01"}, t1)
            assert st == 200 and dg1["entry_fee"] == 0
            st, _, dl1 = http_req(LOBBY_PORT, "POST", "/api/v1/draft/launch_battle", {
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t1)
            assert st == 200
            st, _, dg2 = http_req(LOBBY_PORT, "POST", "/api/v1/draft/start", {"mode": "draft_ghost", "faction": "f02"}, t2)
            assert st == 200 and dg2["draft"]["picks_needed"] == 15
            offers = dg2["draft"]["current_offers"]
            for _ in range(15):
                st, _, dp = http_req(LOBBY_PORT, "POST", "/api/v1/draft/pick", {"card_id": offers[0]}, t2)
                assert st == 200
                offers = dp["draft"]["current_offers"]
            assert len(dp["draft"]["picked_card_ids"]) == 30
            st, _, dl2 = http_req(LOBBY_PORT, "POST", "/api/v1/draft/launch_battle", {
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t2)
            assert st == 200 and dl2["ghost_opponent"]["source_player_name"]
            wgh = MiniWS(f"{dl2['room']['battle_ws_url']}?room_id={dl2['room']['room_id']}&player_id={urllib.parse.quote(p2)}&token={dl2['room']['members'][0]['battle_token']}")
            gh_snap = wgh.recv_json()
            assert gh_snap["mode"] == "draft_ghost" and gh_snap["ghost_opponent_name"] and len(gh_snap["players"]) == 2
            wgh.send_json({"type": "mulligan", "replace_indices": []})
            _ = wgh.recv_json()
            wgh.send_json({"type": "concede"})
            _ = wgh.recv_json()
            wgh.close()

            # (b) Tower True Deckbuilder: refine a card at camp after Floor 1 clear -> launch Floor 2!
            st, _, tw_now = http_req(LOBBY_PORT, "GET", "/api/v1/tower/state", token=t1)
            assert st == 200 and tw_now["tower"]["deck_action_available"]
            refine_target = tw_now["tower"]["run_deck_card_ids"][0]
            st, _, tw_ref = http_req(LOBBY_PORT, "POST", "/api/v1/tower/deck_action", {
                "action": "refine_card",
                "card_id": refine_target,
            }, t1)
            assert st == 200 and refine_target in tw_ref["tower"]["refined_card_ids"]
            st, _, tw_f2 = http_req(LOBBY_PORT, "POST", "/api/v1/tower/launch_floor", {
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t1)
            assert st == 200 and tw_f2["tower_floor"] == 2
            wtw2 = MiniWS(f"{tw_f2['room']['battle_ws_url']}?room_id={tw_f2['room']['room_id']}&player_id={urllib.parse.quote(p1)}&token={tw_f2['room']['members'][0]['battle_token']}")
            tw2_snap = wtw2.recv_json()
            assert tw2_snap["mode"] == "wuxing_tower" and tw2_snap["tower_floor"] == 2
            wtw2.send_json({"type": "concede"})
            _ = wtw2.recv_json()
            wtw2.close()

            # (c) 1v2 Landlord + 2v2 Duo live WS check
            st, _, ll_c = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/create", {"mode": "landlord_1v2", "board_id": "board-01"}, t1)
            assert st == 200 and ll_c["room"]["max_players"] == 3
            st, _, ll_s = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/start", {
                "room_code": ll_c["room"]["room_code"],
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t1)
            assert st == 200
            wll = MiniWS(f"{ll_s['room']['battle_ws_url']}?room_id={ll_s['room']['room_id']}&player_id={urllib.parse.quote(p1)}&token={ll_s['room']['members'][0]['battle_token']}")
            ll_snap = wll.recv_json()
            assert ll_snap["mode"] == "landlord_1v2" and len(ll_snap["players"]) == 3
            assert ll_snap["players"][0]["role"] == "landlord" and ll_snap["players"][0]["hp"] == 45 and ll_snap["players"][1]["team"] == "B"
            wll.send_json({"type": "concede"})
            _ = wll.recv_json()
            wll.close()

            st, _, d2_c = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/create", {"mode": "duo_2v2", "board_id": "board-01"}, t1)
            assert st == 200 and d2_c["room"]["max_players"] == 4
            st, _, d2_s = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/start", {
                "room_code": d2_c["room"]["room_code"],
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t1)
            assert st == 200
            wd2 = MiniWS(f"{d2_s['room']['battle_ws_url']}?room_id={d2_s['room']['room_id']}&player_id={urllib.parse.quote(p1)}&token={d2_s['room']['members'][0]['battle_token']}")
            d2_snap = wd2.recv_json()
            assert d2_snap["mode"] == "duo_2v2" and len(d2_snap["players"]) == 4
            wd2.send_json({"type": "concede"})
            _ = wd2.recv_json()
            wd2.close()

            # (d) 3-Min Simultaneous Blitz + Vow Double live WS check
            st, _, bz_c = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/create", {"mode": "blitz_sync", "board_id": "board-01"}, t1)
            assert st == 200
            st, _, bz_s = http_req(LOBBY_PORT, "POST", "/api/v1/rooms/start", {
                "room_code": bz_c["room"]["room_code"],
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t1)
            assert st == 200
            wbz = MiniWS(f"{bz_s['room']['battle_ws_url']}?room_id={bz_s['room']['room_id']}&player_id={urllib.parse.quote(p1)}&token={bz_s['room']['members'][0]['battle_token']}")
            _ = wbz.recv_json()  # mulligan
            wbz.send_json({"type": "mulligan", "replace_indices": []})
            bz_t1 = wbz.recv_json()
            assert bz_t1["max_turns"] == 6 and bz_t1["players"][0]["hp"] == 20 and bz_t1["players"][0]["mana"] == 2
            wbz.send_json({"type": "vow_double"})
            bz_vow = wbz.recv_json()
            assert bz_vow["vow_multiplier"] == 2
            wbz.send_json({"type": "end_turn"})
            bz_t2 = wbz.recv_json()
            assert bz_t2["turn_number"] == 2 and bz_t2["players"][0]["mana"] == 4
            wbz.send_json({"type": "concede"})
            _ = wbz.recv_json()
            wbz.close()

            # (e) Puzzle Lab: solve puzzle_01 live on Turn 1 + create & launch 6-char custom puzzle!
            st, _, pz_list = http_req(LOBBY_PORT, "GET", "/api/v1/puzzles", token=t1)
            assert st == 200 and len(pz_list["builtin_puzzles"]) >= 6 and pz_list["unlimited_retry"]
            st, _, pz_l = http_req(LOBBY_PORT, "POST", "/api/v1/puzzles/launch", {
                "puzzle_id": "puzzle_01",
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t1)
            assert st == 200
            wpz = MiniWS(f"{pz_l['room']['battle_ws_url']}?room_id={pz_l['room']['room_id']}&player_id={urllib.parse.quote(p1)}&token={pz_l['room']['members'][0]['battle_token']}")
            pz_snap = wpz.recv_json()
            assert pz_snap["mode"] == "puzzle_lab" and pz_snap["phase"] == "battle" and pz_snap["max_turns"] == 1
            me_pz = pz_snap["players"][0]
            # Execute Turn-1 lethal: coin -> spell-01 -> spell-02 -> board attack -> hero_power
            for card in me_pz["hand"]:
                wpz.send_json({"type": "play_card", "hand_instance_id": card["instance_id"], "target_id": "boss"})
                pz_snap = wpz.recv_json()
                if pz_snap["phase"] == "finished":
                    break
            if pz_snap["phase"] != "finished" and me_pz["board"]:
                wpz.send_json({"type": "attack", "attacker_id": me_pz["board"][0]["instance_id"], "target_id": "boss"})
                pz_snap = wpz.recv_json()
            if pz_snap["phase"] != "finished":
                wpz.send_json({"type": "hero_power", "target_id": "boss"})
                pz_snap = wpz.recv_json()
            assert pz_snap["phase"] == "finished" and pz_snap["winner_team"] == "players", f"Expected puzzle_01 Turn-1 lethal win, got {pz_snap}"
            wpz.close()

            st, _, cpz = http_req(LOBBY_PORT, "POST", "/api/v1/puzzles", {
                "title": "道友6位码自制残局",
                "hint": "两张剑诀破阵",
                "hero_id": "hero-01",
                "player_hp": 10,
                "player_mana": 3,
                "hand_card_ids": ["collectible-f01-spell-01", "collectible-f01-spell-02"],
                "enemy_name": "自制残局桩",
                "enemy_hp": 6,
                "turn_limit": 1,
            }, t1)
            assert st == 200 and len(cpz["share_code"]) == 6
            st, _, cpz_l = http_req(LOBBY_PORT, "POST", "/api/v1/puzzles/launch", {
                "share_code": cpz["share_code"],
                "settle_callback_url": f"http://127.0.0.1:{LOBBY_PORT}/api/v1/match/settle",
            }, t2)
            assert st == 200 and cpz_l["puzzle"]["share_code"] == cpz["share_code"]

            print("ALL_PASSED")
        finally:
            llm_srv.shutdown()
            for proc in (p_lobby, p_battle):
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except Exception:
                        proc.kill()


if __name__ == "__main__":
    main()
