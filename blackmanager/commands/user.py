"""User commands."""

from ..core import *  # noqa: F403
from .context import CommandContext


COMMANDS = frozenset(['stats', 'стата', 'статистика', 'stata', 'statistic', 'help', 'помощь', 'хелп', 'команды', 'commands'])


async def handle(context: CommandContext):
    message = context.message
    command = context.command
    arguments = context.arguments
    arguments_lower = context.arguments_lower
    user_id = context.user_id
    chat_id = context.chat_id
    peer_id = context.peer_id

    if command in ['stats', 'стата', 'статистика', 'stata', 'statistic']:
        user = int
        if message.reply_message:
            user = message.reply_message.from_id
        elif message.fwd_messages and message.fwd_messages[0].from_id > 0:
            user = message.fwd_messages[0].from_id
        elif len(arguments) >= 2 and await getID(arguments[1]):
            user = await getID(arguments[1])
        else:
            user = user_id
        if user < 0:
            await message.reply('Нельзя взаимодействовать с сообществом!')
            return True
        reg_data = await get_registration_date(user)
        info = await bot.api.users.get(user)
        role = await get_role(user, chat_id)
        warns = await get_warns(user, chat_id)
        if await is_nick(user, chat_id):
            nick = await get_user_name(user, chat_id)
        else:
            nick = 'Нет'
        messages = await message_stats(user, chat_id)
        roles = {0: 'Пользователь', 1: 'Модератор', 2: 'Старший Модератор', 3: 'Администратор', 4: 'Старший Администратор', 5: 'Владелец беседы', 6: 'Менеджер бота'}
        await message.reply(f"@id{user_id} ({await get_user_name(user_id, chat_id)}), статистика @id{user} (пользователя):\nИмя и фамилия: {info[0].first_name} {info[0].last_name}\nДата регистрации: {reg_data}\nНик: {nick}\nРоль: {roles.get(role)}\nВсего предупреждений: {warns}/3\nВсего сообщений: {messages['count']}\nПоследнее сообщение: {messages['last']}", disable_mentions=1)
    if command in ['help', 'помощь', 'хелп', 'команды', 'commands']:
        commands_levels = {0: ['Команды пользователей:', '/help — список доступных вам команд', '/stats — информация о пользователе', '/getid — узнать оригинальный ID пользователя в ВК'], 1: ['\nКоманды модераторов:', '/setnick — сменить ник у пользователя', '/removenick — очистить ник у пользователя', '/getnick — проверить ник пользователя', '/getacc — узнать пользователя по нику', '/nlist — просмотреть ники пользователей', '/nonick — пользователи без ников', '/kick — исключить пользователя из беседы', '/warn — выдать предупреждение пользователю', '/unwarn — снять предупреждение пользователю', '/getwarn — информация о активных предупреждениях пользователя', '/warnhistory — информация о всех предупреждениях пользователя', '/warnlist — список пользователей с варном', '/staff — пользователи с ролями', '/reg — узнать дату регистрации пользователя', '/mute — замутить пользователя', '/unmute — размутить пользователя', '/alt — узнать альтернативные команды', '/getmute -- информация о муте пользователя', '/mutelist -- список пользователей с мутом', '/clear -- очистить сообщения', '/getban -- информация о банах пользователя', '/delete -- удалить сообщение пользователя'], 2: ['\nКоманды старших модераторов:', '/ban — заблокировать пользователя в беседе', '/unban -- разблокировать пользователя в беседе', '/addmoder -- выдать пользователю модератора', '/removerole -- забрать роль у пользователя', '/zov -- упомянуть всех пользователей', '/online -- упомянуть пользователей онлайн', '/onlinelist — посмотреть пользователей в онлайн', '/banlist -- посмотреть заблокированных', '/inactivelist -- список неактивных пользователей', '/masskick -- исключить нескольких пользователей'], 3: ['\nСписок команд администраторов:', '/quiet -- Включить выключить режим тишины', '/skick -- исключить пользователя с бесед сетки', '/sban -- заблокировать пользователя в сетке бесед', '/sunban — разбанить пользователя в сетке бесед', '/addsenmoder — дать пользователю роль старшего модератора', '/rnickall -- очистить все ники в беседе', '/sremovenick -- очистить ник у пользователя в сетке бесед', '/szov -- вызов участников бесед сетки', '/srole -- выдать права в сетке бесед'], 4: ['\nСписок команд старших администраторов:', '/addadmin -- дать пользователю роль администратора', '/pullinfo -- информация о сетке бесед', '/banwords -- запрещенные в беседе слова', '/filter -- фильтр запрещенных слов', '/sremoverole -- забрать роль у пользователя в сетке бесед'], 5: ['\nСписок команд владельца беседы:', '/antiflood -- режим защиты от спама', '/welcometext -- текст приветствия', '/invite -- система добавления пользователей только модераторами', '/leave -- система исключения пользователей при выходе', '/addsenadmin -- дать пользователю роль старшего администратора', '/setpull -- изменить сетку бесед', '/editowner -- передать права владельца беседы', '/masskick all/все -- исключить участников без ролей'], 6: ['\nСписок команд менеджеров бота:', '/news -- сообщение во все беседы']}
        user_role = await get_role(user_id, chat_id)
        if user_role > 1:
            keyboard = Keyboard(inline=True).add(Callback('Альтернативные команды', {'command': 'alt', 'chatId': chat_id}), color=KeyboardButtonColor.PRIMARY)
        else:
            keyboard = None
        commands = []
        for i in commands_levels.keys():
            if i <= user_role:
                for b in commands_levels[i]:
                    commands.append(b)
        level_commands = '\n'.join(commands)
        await message.reply(f'{level_commands}', disable_mentions=1, keyboard=keyboard)
