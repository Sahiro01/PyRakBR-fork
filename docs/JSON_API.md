# JSON API

В скриптах методы вызываются через `bot`, как остальные методы API.

```python
bot.setbotfood(8)
bot.pickup_interact(18)
bot.SendDialogResponse(r=1, l=0)
```

## Методы

| Метод | Назначение |
|---|---|
| `Sendpassword(password=None)` | Вход; без аргумента берёт пароль из конфигурации регистрации |
| `send_npc_dialog_response(button_key)` | Ответ NPC по `bk`, не по позиции кнопки |
| `pickup_interact(pickup_id)` | Отправить кнопку взаимодействия |
| `setbotfood(item_id)` | Выбор еды |
| `GetFreeReward()` | Получить бесплатную награду донат-меню |
| `DonatMenuClose()` | Закрыть донат-меню |
| `CaseOpen(case_id, skip_animation=True)` | Открыть кейс |
| `CaseCollectReward(prize_ids=None)` | Забрать призы, по умолчанию из последнего CaseRewardOpen |
| `CaseMenuClose()` | Закрыть кейсы и очистить кэш призов |
| `SendDialogResponse(r, l=-1, i=None)` | Ответ меню 10 |
| `send_call_notification_response(notification_type=2, button=1)` | Ответ боковому уведомлению |
| `send_notification_response(c=13, notification_type=0, notification_s=0, button=0)` | Ответ обычному уведомлению |
| `get_rewards()` | Список последних наград |
| `take_reward(reward=None, *, reward_id=None, name=None)` | Забрать награду по ID или имени из кэша |
| `close_reward()` | Закрыть список наград |
| `send_json(interface_id, data)` | Отправить произвольный JSON-словарь |
| `close_interface(interface_id)` | Отправить `{"c":1}`; для кейсов и донат-меню используйте их методы |
| `stop_cinematic()` | Закрыть катсцену |
| `close_npc_dialog()` | Закрыть реплику NPC, интерфейс 114 |
| `select_spawn(spawn_id)` | Выбрать место появления |

`SendDialogResponse(r=1, l=0)` берёт `i` из строки `l` последнего диалога:
первая колонка без цветовых кодов; заголовок таблицы стиля 5 не учитывается.
`l` начинается с нуля, -1 означает отсутствие выбора.
Для ввода: `bot.SendDialogResponse(r=1, i="Текст")`.
`i=None` включает автозаполнение по `l`; явно переданный `i`, включая пустую строку, отправляется без замены. Параметр `text` сохранён как альтернативное имя для совместимости.
При отсутствии диалога или строки автоматический выбор вызывает `ValueError`.

## События

Первый аргумент каждого обработчика — `bot`. Ниже указаны остальные аргументы.

| Событие | Аргументы после api |
|---|---|
| `onNotification` | text, button, has_button |
| `onCallNotification` | header, text, button, notification_type |
| `onNpcDialog` | name, text, model, buttons |
| `onDialogNPC` | duration, text, origin |
| `onQuestTask` | text |
| `onRewardList` | rewards |
| `DonatMenuOpen` | showcase_id, donate_rubles, double_donate_value, sale_prizes, free_prize_seconds |
| `CaseMenuOpen` | cases |
| `CaseRewardOpen` | prize_ids |
| `onCinematic` | name |
| `onRegistrationState` | state |

`onReceiveJSON(bot, interface_id, data)` — входящий JSON.
`onSendJSON(bot, interface_id, data)` — передача JSON на отправку.
Оба поддерживают фильтр `key=interface_id`.

```python
from logic.events import emitter

@emitter.on("onNpcDialog")
def npc_dialog(bot, name, text, model, buttons):
    print(name, text, buttons)
```

## Настройки

```ini
[JSON]
console_output = true
auto_close_cinematic = true

[Registration]
enabled = true
auto_login = true
password = your_password
email =
referral =
gender = 0
skin = 78
step_delay = 0.5
ack_timeout = 15
```

- `console_output` — вывод интерфейсов с временем в консоль.
- `auto_close_cinematic` — автоматическое закрытие катсцен.
- `enabled` — включает автоматический модуль регистрации и входа. При `false` оба отключены.
- `auto_login` — разрешает вход в существующий аккаунт, когда `enabled=true`. При `false` остаётся только регистрация нового аккаунта.
- `password` — пароль аккаунта, обязателен при `enabled=true`.
- `email`, `referral`, `gender`, `skin` — данные регистрации; пол: 0 — мужской, 1 — женский.
- `step_delay` — пауза между шагами, `ack_timeout` — ожидание ответа, в секундах.

Ручная регистрация: `register_password`, `register_intermediate`, `register_referral`,
`register_gender`, `register_skin`, `finish_registration`. Ручной вход:
`send_auth_password(password)`. Для ручного управления установите `enabled=false`.
`registration_status()` возвращает состояние автоматического модуля.


## Инвентарь

Интерфейс 33. `bot.open_inventory()` отправляет `/inv`. Больше методов нет:
предметы получаются только из эвента.

Событие:

- `OnOpenInventory(bot, items, skin)` — сервер открыл именно свой инвентарь
  (`o=1` и `mutableTypeInterface`/`i==0`). Трейд/обмен (`i!=0`) эвент не вызывает.
  `items` — копия массива `it`, `skin` — `ps` (одетый скин, int).

```python
@emitter.on("OnOpenInventory")
def inventory_open(bot, items, skin):
    print(items, skin)
```

Вес/хunger/VIP/слоты (`w`, `mw`, `s`, `v`, `ai`, `sl`, `nm`, `m`) не хранятся:
хп/броня — через `getbothealth()/getbotarmour()` и `OnSetPlayerHealth/OnSetPlayerArmour`.

Действия с предметами: `bot.inventory_action(item_id, action, position=0, old_position=0)`
отправляет interface 33, поля подставляются сами. Возвращает `False` без коннекта
или при неизвестном `action`.

| action (`t`) | название | итоговый JSON |
|---|---|---|
| 19 | `use_item` — использовать/надеть | `{"t":19,"ga":id,"os":old_position,"s":position}` (пример: `{"ga":58,"os":0,"s":0,"t":19}`) |
| 18 | `delete_item` — выкинуть | `{"t":18,"ga":id,"s":position}` |
| 23 | `move_in_inventory` — переложить внутри инвентаря | `{"t":23,"ga":id,"os":old_position,"s":position}` |
| 4 | `slot_to_inventory` — слот → инвентарь | `{"t":4,"ga":id,"os":old_position,"s":position}` |
| 32 | `sim_slot_to_inventory` — симка из слота → инвентарь | `{"t":32,"ga":id,"s":position}` |

```python
bot.inventory_action(58, 19)  # использовать симку, как {"ga":58,"os":0,"s":0,"t":19}
```
