import re

from core import logger
from .packets import PacketBuilder
from .interfaces import parse_json_payload

class JsonAPI:

    def send_npc_dialog_response(self, button_key: int) -> None:
        if not self.session.connected:
            return
        self._send_interface_packet(PacketBuilder.interface_npc_dialog_response(int(button_key)), packet_name='interface_npc_dialog_response')

    def setbotfood(self, item_id: int) -> None:
        if not self.session.connected:
            return
        self._send_interface_packet(PacketBuilder.interface_shop_food(int(item_id)), packet_name='interface_shop_food')

    def GetFreeReward(self) -> bool:
        if not self.session.connected:
            return False
        self._send_interface_packet(PacketBuilder.interface_get_free_reward(), packet_name='interface_get_free_reward')
        return True

    def DonatMenuClose(self) -> bool:
        if not self.session.connected:
            return False
        self._send_interface_packet(PacketBuilder.interface_donat_menu_close(), packet_name='interface_donat_menu_close')
        return True

    def CaseOpen(self, case_id: int, skip_animation: bool=True) -> bool:
        if not self.session.connected:
            return False
        try:
            case_id = int(case_id)
        except (TypeError, ValueError):
            return False
        if case_id <= 0:
            return False
        self._send_interface_packet(PacketBuilder.interface_case_open(case_id, skip_animation), packet_name='interface_case_open')
        return True

    def _set_case_reward_cache(self, prize_ids) -> None:
        try:
            self._case_reward_cache = [int(value) for value in prize_ids]
        except (TypeError, ValueError):
            self._case_reward_cache = []

    def CaseCollectReward(self, prize_ids=None) -> bool:
        if not self.session.connected:
            return False
        if prize_ids is None:
            normalized_ids = list(self._case_reward_cache)
        elif isinstance(prize_ids, (list, tuple, set)):
            try:
                normalized_ids = [int(value) for value in prize_ids]
            except (TypeError, ValueError):
                return False
        else:
            try:
                normalized_ids = [int(prize_ids)]
            except (TypeError, ValueError):
                return False
        if not normalized_ids:
            return False
        self._send_interface_packet(PacketBuilder.interface_case_collect_reward(normalized_ids), packet_name='interface_case_collect_reward')
        return True

    def CaseMenuClose(self) -> bool:
        if not self.session.connected:
            return False
        self._send_interface_packet(PacketBuilder.interface_case_menu_close(), packet_name='interface_case_menu_close')
        self._case_reward_cache = []
        return True

    def SendDialogResponse(self, r: int, l: int=-1, i: str | None=None, *, text: str | None=None) -> bool:
        if not self.session.connected:
            return False
        if not isinstance(r, int) or r not in (0, 1):
            raise ValueError('r must be 0 or 1')
        if not isinstance(l, int) or l < -1:
            raise ValueError('l must be -1 or a zero-based row index')
        if i is not None and text is not None:
            raise ValueError('Pass either i or text, not both')
        if i is not None:
            text = i
        dialog = self.session.chat.get_last_dialog()
        if text is None and l >= 0:
            if not dialog or dialog.get('dialog_id') in (-1, 65535):
                raise ValueError('No open dialog to resolve the selected row')
            style = dialog.get('dialog_style')
            if style not in (2, 4, 5):
                raise ValueError('Automatic row text requires a list dialog')
            rows = dialog.get('dialog_info', '').replace('\r\n', '\n').split('\n')
            while rows and rows[-1] == '':
                rows.pop()
            if style == 5:
                rows = rows[1:]
            if l >= len(rows):
                raise ValueError(f'Dialog row {l} does not exist')
            text = re.sub(r'\{[^{}]{6}\}', '', rows[l].split('\t', 1)[0])
        if text is None:
            text = ''
        if not isinstance(text, str):
            raise TypeError('text must be a string')
        return self._send_interface_packet(
            PacketBuilder.interface_dialog_menu_select(r, l, text),
            packet_name='interface_dialog_menu_select',
        )

    def send_call_notification_response(self, notification_type: int=2, button: int=1) -> None:
        if not self.session.connected:
            return
        self._send_interface_packet(PacketBuilder.interface_call_notification_response(int(notification_type), int(button)), packet_name='interface_call_notification_response')

    def send_notification_response(self, c: int=13, notification_type: int=0, notification_s: int=0, button: int=0) -> None:
        if not self.session.connected:
            return
        self._send_interface_packet(PacketBuilder.interface_notification_response(int(c), int(notification_type), int(notification_s), int(button)), packet_name='interface_notification_response')

    def _set_reward_cache(self, rewards) -> None:
        try:
            self._reward_cache = list(rewards or [])
        except Exception:
            self._reward_cache = []

    def get_rewards(self) -> list:
        return list(getattr(self, '_reward_cache', []) or [])

    @staticmethod
    def _clean_reward_name(value: str) -> str:
        return ' '.join(str(value or '').strip().lower().split())

    def _resolve_reward_id(self, reward) -> int | None:
        if reward is None:
            return None
        if isinstance(reward, dict):
            reward = reward.get('id') or reward.get('reward_id') or reward.get('name')
        try:
            return int(reward)
        except Exception:
            pass
        wanted = self._clean_reward_name(str(reward))
        if not wanted:
            return None
        rewards = self.get_rewards()
        for item in rewards:
            if not isinstance(item, dict):
                continue
            name = self._clean_reward_name(item.get('name', ''))
            if name == wanted:
                try:
                    return int(item.get('id'))
                except Exception:
                    return None
        for item in rewards:
            if not isinstance(item, dict):
                continue
            name = self._clean_reward_name(item.get('name', ''))
            if wanted in name or name in wanted:
                try:
                    return int(item.get('id'))
                except Exception:
                    return None
        return None

    def take_reward(self, reward=None, *, reward_id: int | None=None, name: str | None=None) -> bool:
        target = reward_id if reward_id is not None else name if name is not None else reward
        resolved_id = self._resolve_reward_id(target)
        if resolved_id is None:
            logger.error(f'take_reward failed: reward not found: {target!r}')
            return False
        if not self.session.connected:
            return False
        self._send_interface_packet(PacketBuilder.interface_reward_take(resolved_id), packet_name='interface_reward_take')
        return True

    def close_reward(self) -> bool:
        if not self.session.connected:
            return False
        self._send_interface_packet(PacketBuilder.interface_close_reward(), packet_name='interface_close_reward')
        return True

    def _send_interface_packet(self, payload, *, packet_name=None):
        parsed = parse_json_payload(payload[1:])
        if parsed is None:
            raise ValueError("Invalid interface packet")
        return self.session.send_json(parsed["interface_id"], parsed["json"], packet_name=packet_name or "interface_sync")

    def Sendpassword(self, password=None):
        if password is None:
            password = self.session.registration.config.password
        return self.send_auth_password(str(password))

    def stop_cinematic(self):
        return self.session.send_json(76, {"t": 1}, packet_name="interface_cinematic_stop")

    def close_npc_dialog(self):
        return self.close_interface(114)


    def pickup_interact(self, pickup_id: int) -> None:
        if not self.session.connected:
            return
        self.session._sender.send(
            PacketBuilder.rpc_build("picked_up_interact", int(pickup_id)),
            rpc_name="picked_up_interact",
        )

    def open_inventory(self) -> bool:
        if not self.session.connected:
            return False
        self.sendchat('/inv')
        return True

    # Клиентские взаимодействия с предметами (interface 33).
    # Источник: InvActionWithJSON + вызовы в UILayoutUsersInventory.
    # t=19 use: sendIdAndPositionToServer(19, oldInvId, oldPos) -> {t,ga,s}
    # t=18 delete: deleteThisItem -> sendIdAndPositionToServer(18, oldInvId, pos)
    # t=23 move в инвентаре: sendIdWithOldAndNewPositionsToServer(23, id, oldPos, newPos)
    # t=4 slot->inv: sendIdWithOldAndNewPositionsToServer(4, id, slotPos, invPos)
    # t=32 sim slot->inv: sendIdAndPositionToServer(32, oldSlotId, pos)
    INVENTORY_ITEM_ACTIONS = {
        4: 'slot_to_inventory',
        18: 'delete_item',
        19: 'use_item',
        23: 'move_in_inventory',
        32: 'sim_slot_to_inventory',
    }

    def inventory_action(self, item_id: int, action: int, position: int = 0, old_position: int = 0) -> bool:
        try:
            item_id = int(item_id)
            action = int(action)
            position = int(position)
            old_position = int(old_position)
        except (TypeError, ValueError):
            return False
        if action not in self.INVENTORY_ITEM_ACTIONS:
            return False
        if not self.session.connected:
            return False
        if action in (4, 23):
            data = {'t': action, 'ga': item_id, 'os': old_position, 's': position}
        elif action == 19:
            # Пример живого пакета: {"ga":58,"os":0,"s":0,"t":19}.
            # Ванилла шлет {t,ga,s}, лишний os сервер игнорит (optInt), шлем как в примере.
            data = {'t': action, 'ga': item_id, 'os': old_position, 's': position}
        else:  # 18, 32 -> {t,ga,s}
            data = {'t': action, 'ga': item_id, 's': position}
        return bool(self.send_json(33, data))
