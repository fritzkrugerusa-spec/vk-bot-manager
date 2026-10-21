"""Moderator commands."""

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset(['snick', 'setnick', 'nick', 'addnick', 'ник', 'сетник', 'аддник', 'rnick', 'removenick', 'clearnick', 'cnick', 'рник', 'удалитьник', 'снятьник', 'getacc', 'acc', 'гетакк', 'аккаунт', 'account', 'getnick', 'gnick', 'гник', 'гетник', 'никлист', 'ники', 'всеники', 'nlist', 'nickslist', 'nicklist', 'nicks', 'nonick', 'nonicks', 'nonicklist', 'nolist', 'nnlist', 'безников', 'ноникс', 'kick', 'кик', 'исключить', 'warn', 'пред', 'варн', 'pred', 'предупреждение', 'unwarn', 'унварн', 'анварн', 'снятьпред', 'минуспред', 'getwarn', 'gwarn', 'getwarns', 'гетварн', 'гварн', 'warnhistory', 'historywarns', 'whistory', 'историяварнов', 'историяпредов', 'warnlist', 'warns', 'wlist', 'варны', 'варнлист', 'staff', 'стафф', 'reg', 'registration', 'regdate', 'рег', 'регистрация', 'датарегистрации', 'mute', 'мут', 'мьют', 'муте', 'addmute', 'unmute', 'снятьмут', 'анмут', 'анмьют', 'унмут', 'getmute', 'gmute', 'гмут', 'гетмут', 'чекмут', 'mutelist', 'mutes', 'муты', 'мутлист', 'clear', 'чистка', 'очистить', 'очистка', 'alt', 'альт', 'альтернативные', 'getban', 'чекбан', 'гетбан', 'checkban', 'delete', 'удалить'])


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    arguments_lower = context.arguments_lower
    user_id = context.user_id
    chat_id = context.chat_id
    peer_id = context.peer_id

    if command in ['snick', 'setnick', 'nick', 'addnick', 'ник', 'сетник', 'аддник']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!')
            return True
        user = int
        arg = 0
        if message.reply_message:
            user = message.reply_message.from_id
            arg = 1
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
            arg = 1
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
            arg = 2
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) == 0:
            await message.reply('Вы не можете установить ник данному пользователю!', disable_mentions=1)
            return True
        new_nick = await get_string(arguments, arg)
        if not new_nick:
            await message.reply('Укажите ник пользователя!', disable_mentions=1)
            return True
        else:
            await setnick(user, chat_id, new_nick)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) установил новое имя @id{user} (пользователю)!\nНовый ник: {new_nick}', disable_mentions=1)
    if command in ['rnick', 'removenick', 'clearnick', 'cnick', 'рник', 'удалитьник', 'снятьник']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) == 0:
            await message.reply('Вы не можете удалить ник данному пользователю!', disable_mentions=1)
            return True
        await rnick(user, chat_id)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) убрал(-а) ник у @id{user} (пользователя)!', disable_mentions=1)
    if command in ['getacc', 'acc', 'гетакк', 'аккаунт', 'account']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        nick = await get_string(arguments, 1)
        if not nick:
            await message.reply('Укажите ник!', disable_mentions=1)
            return True
        nick_result = await get_acc(chat_id, nick)
        if not nick_result:
            await message.reply(f'Ник {nick} никому не принадлежит!', disable_mentions=1)
        else:
            info = await bot.api.users.get(nick_result)
            await message.reply(f'Ник {nick} принадлежит @id{nick_result} ({info[0].first_name} {info[0].last_name})', disable_mentions=1)
    if command in ['getnick', 'gnick', 'гник', 'гетник']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = 0
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        nick = await get_nick(user, chat_id)
        if not nick:
            await message.reply(f'У данного @id{user} (пользователя) нет ника!', disable_mentions=1)
        else:
            await message.reply(f'Ник данного @id{user} (пользователя): {nick}', disable_mentions=1)
    if command in ['никлист', 'ники', 'всеники', 'nlist', 'nickslist', 'nicklist', 'nicks']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        nicks = await nlist(chat_id, 1)
        nick_list = '\n'.join(nicks)
        if nick_list == '':
            nick_list = 'Ники отсутствуют!'
        keyboard = Keyboard(inline=True).add(Callback('⏪', {'command': 'nicksMinus', 'page': 1, 'chatId': chat_id}), color=KeyboardButtonColor.NEGATIVE).add(Callback('Без ников', {'command': 'nonicks', 'chatId': chat_id}), color=KeyboardButtonColor.PRIMARY).add(Callback('⏩', {'command': 'nicksPlus', 'page': 1, 'chatId': chat_id}), color=KeyboardButtonColor.POSITIVE)
        await message.reply(f'Пользователи с ником [1 страница]:\n{nick_list}\n\nПользователи без ников: «/nonick»', disable_mentions=1, keyboard=keyboard)
    if command in ['nonick', 'nonicks', 'nonicklist', 'nolist', 'nnlist', 'безников', 'ноникс']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        nonicks = await nonick(chat_id, 1)
        nonick_list = '\n'.join(nonicks)
        if nonick_list == '':
            nonick_list = 'Пользователи без ников отсутствуют!'
        keyboard = Keyboard(inline=True).add(Callback('⏪', {'command': 'nonickMinus', 'page': 1, 'chatId': chat_id}), color=KeyboardButtonColor.NEGATIVE).add(Callback('С никами', {'command': 'nicks', 'chatId': chat_id}), color=KeyboardButtonColor.PRIMARY).add(Callback('⏩', {'command': 'nonickPlus', 'page': 1, 'chatId': chat_id}), color=KeyboardButtonColor.POSITIVE)
        await message.reply(f'Пользователи без ников [1]:\n{nonick_list}\n\nПользователи с никами: «/nlist»', disable_mentions=1, keyboard=keyboard)
    if command in ['kick', 'кик', 'исключить']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        arg = 0
        if message.reply_message:
            user = message.reply_message.from_id
            arg = 1
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
            arg = 1
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
            arg = 2
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете исключить данного пользователя!', disable_mentions=1)
            return True
        reason = await get_string(arguments, arg)
        try:
            await bot.api.messages.remove_chat_user(chat_id, user)
        except:
            await message.reply(f'Не удается исключить данного @id{user} (пользователя)! Необходимо забрать у него звезду.', disable_mentions=1)
            return True
        keyboard = Keyboard(inline=True).add(Callback('Очистить', {'command': 'clear', 'chatId': chat_id, 'user': user}), color=KeyboardButtonColor.NEGATIVE)
        if not reason:
            await message.reply(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) кикнул(-а) @id{user} ({await get_user_name(user, chat_id)})', disable_mentions=1, keyboard=keyboard)
        else:
            await message.reply(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) кикнул(-а) @id{user} ({await get_user_name(user, chat_id)})\nПричина: {reason}', disable_mentions=1, keyboard=keyboard)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав @id{user_id} (пользователя) был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['warn', 'пред', 'варн', 'pred', 'предупреждение']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        arg = 0
        if message.reply_message:
            user = message.reply_message.from_id
            arg = 1
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
            arg = 1
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
            arg = 2
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете выдать пред данному пользователю!', disable_mentions=1)
            return True
        reason = await get_string(arguments, arg)
        if not reason:
            await message.reply('Укажите причину предупреждения!')
            return True
        warns = await warn(chat_id, user, user_id, reason)
        if warns < 3:
            keyboard = Keyboard(inline=True).add(Callback('Снять варн', {'command': 'unwarn', 'user': user, 'chatId': chat_id}), color=KeyboardButtonColor.POSITIVE).add(Callback('Очистить', {'command': 'clear', 'chatId': chat_id, 'user': user}), color=KeyboardButtonColor.NEGATIVE)
            await message.reply(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выдал(-а) предупреждение @id{user} ({await get_user_name(user, chat_id)})\nПричина: {reason}\nКоличество предупреждений: {warns}', disable_mentions=1, keyboard=keyboard)
        else:
            keyboard = Keyboard(inline=True).add(Callback('Очистить', {'command': 'clear', 'chatId': chat_id, 'user': user}), color=KeyboardButtonColor.NEGATIVE)
            await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) выдал(-а) последнее предупреждение @id{user} ({await get_user_name(user, chat_id)}) (3/3)\nПричина: {reason}\n@id{user} (Пользователь) был исключен за большое количество предупреждений!', disable_mentions=1, keyboard=keyboard)
            try:
                await bot.api.messages.remove_chat_user(chat_id, user)
            except:
                pass
            await clear_warns(chat_id, user)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав @id{user_id} (пользователя) был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['unwarn', 'унварн', 'анварн', 'снятьпред', 'минуспред']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете снять пред данному пользователю!', disable_mentions=1)
            return True
        if await get_warns(user, chat_id) < 1:
            await message.reply('У пользователя нет предупреждений!')
            return True
        warns = await unwarn(chat_id, user)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) снял(-а) предупреждение @id{user} ({await get_user_name(user, chat_id)})\nКоличество предупреждений: {warns}', disable_mentions=1)
    if command in ['getwarn', 'gwarn', 'getwarns', 'гетварн', 'гварн']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Вы не указали @пользователя!', disable_mentions=1)
            return True
        warns = await gwarn(user, chat_id)
        string_info = str
        if not warns:
            string_info = 'Активных предупреждений нет!'
        else:
            string_info = f"@id{warns['moder']} (Модератор) | {warns['reason']} | {warns['count']}/3 | {warns['time']}"
        keyboard = Keyboard(inline=True).add(Callback('История предупреждений', {'command': 'warnhistory', 'user': user, 'chatId': chat_id}), color=KeyboardButtonColor.PRIMARY)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}), информация о активных предупреждениях @id{user} (пользователя):\n{string_info}', disable_mentions=1, keyboard=keyboard)
    if command in ['warnhistory', 'historywarns', 'whistory', 'историяварнов', 'историяпредов']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        warnhistory_mass = await warnhistory(user, chat_id)
        if not warnhistory_mass:
            wh_string = 'Предупреждений не было!'
        else:
            wh_string = '\n'.join(warnhistory_mass)
        keyboard = Keyboard(inline=True).add(Callback('Активные предупреждения', {'command': 'activeWarns', 'user': user, 'chatId': chat_id}), color=KeyboardButtonColor.PRIMARY).add(Callback('Вся информация', {'command': 'stats', 'user': user, 'chatId': chat_id}), color=KeyboardButtonColor.PRIMARY)
        await message.reply(f'Информация о всех предупреждениях @id{user} ({await get_user_name(user, chat_id)})\nКоличество предупреждений пользователя: {await get_warns(user, chat_id)}\n\nИнформация о последних 10 предупреждений пользователя:\n{wh_string}', disable_mentions=1, keyboard=keyboard)
    if command in ['warnlist', 'warns', 'wlist', 'варны', 'варнлист']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        warns = await warnlist(chat_id)
        if not warns:
            warns_string = 'Пользователей с предупреждениями нет!'
        else:
            warns_string = '\n'.join(warns)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}), список пользователей с варнами:\n{warns_string}', disable_mentions=1)
    if command in ['staff', 'стафф']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        staff_mass = await staff(chat_id)
        if staff_mass == None:
            staff_str = 'В данной беседе нет пользователей с ролями!'
        else:
            moders = '\n'.join(staff_mass['moders'])
            stmoders = '\n'.join(staff_mass['stmoders'])
            admins = '\n'.join(staff_mass['admins'])
            stadmins = '\n'.join(staff_mass['stadmins'])
            x = await bot.api.messages.get_conversations_by_id(peer_ids=peer_id, extended=1, fields='chat_settings', group_id=message.group_id)
            x = json.loads(x.json())
            for i in x['items']:
                owner = int(i['chat_settings']['owner_id'])
            if owner < 1:
                owner = f'[club{abs(owner)}|Сообщество]'
            else:
                owner = f'@id{owner} ({await get_user_name(owner, chat_id)})'
            await message.reply(f'Владелец беседы:\n{owner} - ⭐️\n\nСтаршие администраторы:\n{stadmins}\n\nАдмнистраторы:\n{admins}\n\nСтаршие модераторы:\n{stmoders}\n\nМодераторы:\n{moders}', disable_mentions=1)
    if command in ['reg', 'registration', 'regdate', 'рег', 'регистрация', 'датарегистрации']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            user = user_id
        keyboard = Keyboard(inline=True).add(Callback('Вся информация', {'command': 'stats', 'user': user, 'chatId': chat_id}), color=KeyboardButtonColor.PRIMARY)
        await message.reply(f'Дата регистрации @id{user} (пользователя): {await get_registration_date(user)}', disable_mentions=1, keyboard=keyboard)
    if command in ['mute', 'мут', 'мьют', 'муте', 'addmute']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        arg = 0
        if message.reply_message:
            user = message.reply_message.from_id
            arg = 2
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
            arg = 2
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
            arg = 3
        else:
            await message.reply('Укажите пользователя!')
            return True
        if len(arguments) < 4 and arg == 3:
            await message.reply('Укажите аргументы команды!')
            return True
        if len(arguments) < 3 and arg == 2:
            await message.reply('Укажите аргументы команды!')
            return True
        await checkMute(chat_id, user)
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете выдать мут данному пользователю!', disable_mentions=1)
            return True
        if await get_mute(user, chat_id):
            await message.reply('Пользователь уже замьючен!')
            return True
        reason = await get_string(arguments, arg)
        if not reason:
            await message.reply('Укажите причину предупреждения!')
            return True
        if arg == 3:
            mute_time = arguments[2]
        else:
            mute_time = arguments[1]
        try:
            mute_time = int(mute_time)
        except:
            await message.reply('Укажите время в минутах!')
            return True
        if mute_time < 1 or mute_time > 1000:
            await message.reply('Время не должно превышать 1000, и быть не менее 0!')
            return True
        await mute(user, chat_id, user_id, reason, mute_time)
        do_time = datetime.now() + timedelta(minutes=mute_time)
        mute_time = str(do_time).split('.')[0]
        keyboard = Keyboard(inline=True).add(Callback('Снять мут', {'command': 'unmute', 'user': user, 'chatId': chat_id}), color=KeyboardButtonColor.POSITIVE).add(Callback('Очистить', {'command': 'clear', 'chatId': chat_id, 'user': user}), color=KeyboardButtonColor.NEGATIVE)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) замутил(-а) @id{user} ({await get_user_name(user, chat_id)})\nПричина: {reason}\nМут выдан до: {mute_time}', disable_mentions=1, keyboard=keyboard)
        await add_punishment(chat_id, user_id)
        if await get_sliv(user_id, chat_id) and await get_role(user_id, chat_id) < 5:
            await roleG(user_id, chat_id, 0)
            await message.reply(f'❗️ Уровень прав @id{user_id} (пользователя) был снят из-за подозрений в сливе беседы\n\n{await staff_zov(chat_id)}')
    if command in ['unmute', 'снятьмут', 'анмут', 'анмьют', 'унмут']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        await checkMute(chat_id, user)
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете снять мут данному пользователю!', disable_mentions=1)
            return True
        if not await get_mute(user, chat_id):
            await message.reply(f'У @id{user} (пользователя) нет мута!', disable_mentions=1)
            return True
        await unmute(user, chat_id)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) размутил(-а) @id{user} ({await get_user_name(user, chat_id)})')
    if command in ['getmute', 'gmute', 'гмут', 'гетмут', 'чекмут']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        await checkMute(chat_id, user)
        mute_string = str
        gmute = await get_mute(user, chat_id)
        if not gmute:
            mute_string = 'У пользователя нет мута!'
        else:
            do_time = datetime.fromisoformat(gmute['date']) + timedelta(minutes=gmute['time'])
            mute_time = str(do_time).split('.')[0]
            try:
                int(gmute['moder'])
                mute_string = f"@id{gmute['moder']} (Модератор) | {gmute['reason']} | {gmute['date']} | До: {mute_time}"
            except:
                mute_string = f"Бот | {gmute['reason']} | {gmute['date']} | До: {mute_time}"
        await message.reply(f'Информация о муте @id{user} ({await get_user_name(user, chat_id)}):\n\n{mute_string}', disable_mentions=1)
    if command in ['mutelist', 'mutes', 'муты', 'мутлист']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        mutes = await mutelist(chat_id)
        if not mutes:
            mutes_str = ''
        else:
            mutes_str = '\n'.join(mutes)
        await message.answer(f'@id{user_id} ({await get_user_name(user_id, chat_id)}), список пользователей с мутами:\n{mutes_str}', disable_mentions=1)
    if command in ['clear', 'чистка', 'очистить', 'очистка']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете очистить сообщения данного пользователя!', disable_mentions=1)
            return True
        await clear(user, chat_id, message.group_id, message.peer_id)
        await message.reply(f'@id{user_id} ({await get_user_name(user_id, chat_id)}) очистил(-а) сообщение(-я)!')
    if command in ['alt', 'альт', 'альтернативные']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        commands_levels = {1: ['\nКоманды модераторов:', '/setnick — snick, nick, addnick, ник, сетник, аддник', '/removenick —  removenick, clearnick, cnick, рник, удалитьник, снятьник', '/getnick — gnick, гник, гетник', '/getacc — acc, гетакк, аккаунт, account', '/nlist — ники, всеники, nlist, nickslist, nicklist, nicks', '/nonick — nonicks, nonicklist, nolist, nnlist, безников, ноникс', '/kick — кик, исключить', '/warn — пред, варн, pred, предупреждение', '/unwarn — унварн, анварн, снятьпред, минуспред', '/getwarn — gwarn, getwarns, гетварн, гварн', '/warnhistory — historywarns, whistory, историяварнов, историяпредов', '/warnlist — warns, wlist, варны, варнлист', '/staff — стафф', '/reg — registration, regdate, рег, регистрация, датарегистрации', '/mute — мут, мьют, муте, addmute', '/unmute — снятьмут, анмут, унмут, снятьмут', '/alt — альт, альтернативные', '/getmute -- gmute, гмут, гетмут, чекмут', '/mutelist -- mutes, муты, мутлист', '/clear -- чистка, очистить, очистка', '/getban -- чекбан, гетбан, checkban', '/delete -- удалить'], 2: ['\nКоманды старших модераторов:', '/ban — бан, блокировка', '/unban -- унбан, снятьбан', '/addmoder -- moder', '/removerole -- rrole, снятьроль', '/zov - зов, вызов', '/online - ozov, озов', '/onlinelist - olist, олист', '/banlist - bans, банлист, баны', '/inactive - ilist, inactive', '/masskick - mkick'], 3: ['\nКоманды администраторов:', '/quiet -- silence, тишина', '/skick -- скик, снят', '/sban -- сбан', '/sunban — сунбан, санбан', '/addsenmoder — senmoder', '/rnickall -- allrnick, arnick, mrnick', '/sremovenick -- srnick', '/szov -- serverzov, сзов', '/srole -- prole, pullrole'], 4: ['\nКоманды старших администраторов:', '/addadmin -- admin', '/pullinfo -- pulli', '/banwords -- bws', '/filter -- none', '/sremoverole -- srrole'], 5: ['\nСписок команд владельца беседы', '/antiflood -- af', '/welcometext -- welcome, wtext', '/invite -- none', '/leave -- none', '/addsenadmin -- senadm, addsenadm, senadmin', '/setpull -- pull', '/editowner -- owner, setowner']}
        user_role = await get_role(user_id, chat_id)
        commands = []
        for i in commands_levels.keys():
            if i <= user_role:
                for b in commands_levels[i]:
                    commands.append(b)
        level_commands = '\n'.join(commands)
        await message.reply(f'Альтернативные команды\n\n{level_commands}', disable_mentions=1)
    if command in ['getban', 'чекбан', 'гетбан', 'checkban']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            await message.reply('Укажите пользователя!', disable_mentions=1)
            return True
        getban = await checkban(user, chat_id)
        if not getban:
            getban_str = 'Блокировок нет!'
        else:
            getban_str = f"@id{getban['moder']} (Модератор) | {getban['reason']} | {getban['date']}"
        await message.reply(f'Информация о блокировках @id{user} ({await get_user_name(user, chat_id)}):\n\n{getban_str}', disable_mentions=1)
    if command in ['delete', 'удалить']:
        if await get_role(user_id, chat_id) < 1:
            await message.reply('Недостаточно прав!', disable_mentions=1)
            return True
        if not message.reply_message:
            await message.reply('Чтобы удалить сообщение, нужно ответить на него!')
            return True
        cmid = message.reply_message.conversation_message_id
        user = message.reply_message.from_id
        if await equals_roles(user_id, user, chat_id) < 2:
            await message.reply('Вы не можете удалить сообщение данного пользователя!', disable_mentions=1)
            return True
        try:
            await bot.api.messages.delete(group_id=message.group_id, peer_id=peer_id, delete_for_all=True, cmids=cmid)
        except:
            pass
        try:
            await bot.api.messages.delete(group_id=message.group_id, peer_id=peer_id, delete_for_all=True, cmids=message.conversation_message_id)
        except:
            pass
