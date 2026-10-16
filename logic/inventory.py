from copy import deepcopy
from threading import RLock


INVENTORY_ACTIONS = {
    0: 'exchange_item_added', 1: 'exchange_item_removed', 3: 'exchange_money',
    4: 'slot_to_inventory', 5: 'inventory_to_exchange', 6: 'money_result',
    7: 'exchange_status', 8: 'exchange_confirmed', 16: 'close',
    17: 'exchange_open', 18: 'item_deleted', 19: 'item_used', 20: 'hunger',
    23: 'inventory_moved', 24: 'exchange_to_inventory', 26: 'exchange_status_26',
    27: 'exchange_slot_to_inventory', 31: 'exchange_message',
    32: 'slot_to_inventory_32', 33: 'skin', 34: 'close_for_other_interface',
}


def parse_inventory(data):
    if data.get('c') == 1 or data.get('t') in (16, 34):
        state = 'inventory_closed'
    elif data.get('o') == 1:
        state = 'inventory_opened'
    else:
        state = 'inventory_update'
    action = data.get('t')
    name = INVENTORY_ACTIONS.get(action, 'unknown') if isinstance(action, int) else 'unknown'
    return {'state': state, 'inventory_action': name}


class Inventory:
    """Минимальный трекер: нужен только флаг открытия.

    Предметы и скин не хранятся — они отдаются эвентом OnOpenInventory
    в момент открытия (GUIUsersInventory.getStartData: i==0, it, ps).
    """

    def __init__(self, session):
        self.session = session
        self._lock = RLock()
        self.reset()

    def reset(self):
        with self._lock:
            self._state = {'is_open': False}

    def snapshot(self):
        with self._lock:
            return deepcopy(self._state)

    def handle(self, result):
        data = result['json']
        state = result['state']
        emit_args = None
        with self._lock:
            if state == 'inventory_opened':
                self._state['is_open'] = True
                # mutableTypeInterface (ключ "i"): 0 — свой инвентарь,
                # 1 — обмен/трейд. Эвент только для своего инвентаря.
                if data.get('i', 0) == 0:
                    items = deepcopy(data['it']) if isinstance(data.get('it'), list) else []
                    skin = data.get('ps', 0)
                    try:
                        skin = int(skin)
                    except (TypeError, ValueError):
                        skin = 0
                    emit_args = (items, skin)
            elif state == 'inventory_closed':
                was_open = self._state['is_open']
                self.reset()
                if not was_open:
                    return
        if emit_args is not None:
            self.session._emit_callback('OnOpenInventory', *emit_args)
