"""Русская локализация экономики WOC (версия 10): localisation/russian/woc_economy_l_russian.yml.

Не запускается сам: файл собирает tools/woc_economy_gui_gen.py (функция gen_yml_ru), передавая в build() свой модуль,
чтобы числа брались из тех же констант, что и в английском тексте. Ключи и переменные [?...] те же, что в
английском файле (это проверяет тест). Шрифт игры hoi_16mbs должен содержать кириллицу, не проверено в игре.
"""

from __future__ import annotations

RU_LAW = {
    "tax": "Подоходный налог", "corp": "Налог на прибыль", "vat": "Косвенные налоги",   # налоги на потребление; короче, чтобы влезло в колонку
    "social": "Социальные расходы", "health": "Здравоохранение", "edu": "Образование и наука",
    "police": "Силовые службы", "military": "Военные расходы", "invest": "Инвестиции",
}
RU_LAW_NOTE = {
    "tax": "Налог с заработков людей.", "corp": "Налог с прибыли предприятий.",
    "vat": "Налоги на товары и услуги, которые покупают люди.", "social": "Пенсии, пособия и помощь бедным.",
    "health": "Больницы, врачи и лекарства.", "edu": "Школы, университеты и наука.",
    "police": "Полиция, спецслужбы и пограничная охрана.", "military": "Содержание и обучение вооружённых сил.",
    "invest": "Дороги, энергосети и новые производства.",
}
RU_FX_NOTE = {
    "stab": "Насколько спокойно в стране.", "cg": "Доля промышленности, занятой гражданскими нуждами: чем меньше, тем больше остаётся армии.",
    "build": "Как быстро строятся фабрики и другие здания.", "out": "Сколько производят военные заводы.",
    "res": "Как быстро изучаются новые технологии.", "pp": "Как быстро копится политическая сила.",
    "ws": "Насколько народ поддерживает войну.", "morale": "Как долго войска держатся в бою.",
    "train": "Сколько длится подготовка дивизии: чем меньше, тем лучше.",
}
RU_PROG_NOTE = {"ind": "Новые станки и заводы.", "rsc": "Шахты, скважины и переработка.",
                "arm": "Готовит гражданские фабрики к военному производству.", "adm": "Реформа государственного аппарата."}
RU_MOD = {
    "stab": "Стабильность", "build": "Скорость строительства", "res": "Скорость исследований",
    "morale": "Мораль армии", "train": "Время обучения", "ws": "Поддержка войны",
    "cg": "Потребительские товары", "out": "Выпуск заводов", "pp": "Прирост политической силы",
    "eff": "Прирост эффективности заводов", "loc": "Местные ресурсы", "conv": "Стоимость конверсии в военные",
}
# пресеты: кнопка 90 px, поэтому названия короткие; пояснение в подсказке
RU_PRESET = {
    "bal": ("Баланс", "Все уровни 50%"),
    "aus": ("Экономия", "Сократить расходы, получить профицит"),
    "gro": ("Рост", "Инвестиции и образование, низкий налог на прибыль"),
    "wel": ("Соцзащита", "Социальная помощь за счёт налогов"),
    "war": ("Военный", "Мощная армия, высокие налоги"),
}
RU_PROG = {"ind": "Индустрия", "rsc": "Ресурсы", "arm": "Вооружение", "adm": "Реформа"}
RU_AUTO = {"tax": "Авто-налоги", "war": "Военный режим", "rate": "Авто-ставка", "apply": "Автоприменение"}
RU_LIGHT = {"bal": "Баланс", "grw": "ВВП", "infl": "Инфляция", "debt": "Долг"}       # подписи плиток


def pl(n, one, few, many):
    """Форма слова по числу: 1 пункт, 2 пункта, 5 пунктов; дробные числа берут форму родительного падежа единственного."""
    if abs(n - round(n)) > 1e-9:
        return few
    k = int(round(abs(n)))
    if k % 100 in (11, 12, 13, 14):
        return many
    if k % 10 == 1:
        return one
    if k % 10 in (2, 3, 4):
        return few
    return many


def build(gen) -> str:
    g = gen.g
    LAWS = gen.LAWS

    def pts(n):
        return f"{g(n)} {pl(n, 'пункт', 'пункта', 'пунктов')}"

    def stock(n):
        return f"{g(n)} {pl(n, 'очко', 'очка', 'очков')}"

    def months(n):
        return f"{g(n)} {pl(n, 'месяц', 'месяца', 'месяцев')}"

    def quarters(n):
        return f"{g(n)} {pl(n, 'квартал', 'квартала', 'кварталов')}"

    def mods_text(law):
        return ", ".join(f"{RU_MOD[k]} {c * 10:+g}%" for k, _, _ in gen.MODS for kk, c in law["mods"].items() if kk == k)

    def growth_text(law):
        gr = law["growth"]
        inst = gen.is_inst(law)
        unit = "пункт уровня эффектов выше 50" if inst else "1% уровня выше 50%"
        below = "каждый пункт ниже" if inst else "каждый 1% ниже"
        if not gr:
            return "Прямого влияния на рост ВВП нет."
        if gr > 0:
            return f"Каждый {unit} добавляет {pts(gr)} к годовому росту ВВП, {below} отнимает столько же."
        return f"Каждый {unit} отнимает {pts(-gr)} от годового роста ВВП, {below} добавляет столько же."

    def preset_tip(p):
        bal, growth, mods = gen.preset_stats(p["levels"])
        title, note = RU_PRESET[p["id"]]
        lines = [f"§Y{title}§!", note + ".", "",
                 ", ".join(f"{RU_LAW[law['id']]} {p['levels'][law['id']]}%" for law in LAWS) + ".", "",
                 f"В мирное время, до процентов по долгу: баланс §Y{bal:+.1f}%§! ВВП в год, рост ВВП §Y{growth:.1f}%§!."]
        if mods:
            lines.append("Эффекты уровней: " + ", ".join(f"{RU_MOD[k]} {v:+g}%" for k, v in mods.items()) + ".")
        if p["id"] == "war":
            wbal = gen.preset_stats(p["levels"], war=True)[0]
            lines.append(f"На войне военная строка стоит в {g(gen.WAR_COST)} раза дороже: баланс §Y{wbal:+.1f}%§!.")
        lines += ["", "Заполняет только черновик. Пока вы не нажмёте «Применить», ничего не меняется. Цифра роста верна, "
                      "когда институты догнали уровни (на это уходят годы)."]
        return "\\n".join(lines)

    def help_pages():
        cap, cap_res = int(gen.DEBT_CAP * 100), int(gen.DEBT_CAP_RESERVE * 100)
        years = gen.DEFAULT_QUARTERS // 4
        p1 = ("Страница 1/3  Идея",
              "Сверху пять плиток: ВВП, казна, долг, баланс и инфляция. Ниже §GДоходы§! (три налога) и §RРасходы§! (шесть видов, плюс "
              "администрация и проценты по долгу). У каждой полоски настоящие числа при вашем черновике: §Yдоля ВВП§! и §Yмиллиарды "
              "долларов в месяц§!. Полоска двигает долю между наименьшим и наибольшим значением (например, здравоохранение от 1% до 4% "
              "ВВП), середина это обычный уровень.\\n\\n"
              "Щёлкните в любую точку полоски, чтобы выставить §YЧЕРНОВИК§!. Пока вы не нажмёте §YПрименить§!, ничего не меняется. "
              f"После этого действующие уровни идут к вашим целям на {pts(gen.INERTIA)} в месяц, а следующий бюджет закрыт на {months(gen.LOCK_MONTHS)}. "
              f"Раз в {months(gen.BUDGET_MONTHS)} наступает §YДень бюджета§! и замок снимается.\\n\\n"
              "§YСоциальные расходы, здравоохранение, образование и силовые службы это институты§!. Их полоска задаёт, куда институт движется. "
              f"Сам институт (уровень от L0 до L5, запас от 0 до {gen.INST_MAX}) растёт медленно, не быстрее {stock(gen.INST_UP)} в месяц, "
              f"и ещё медленнее падает ({gen.INST_DOWN}), а выше административной ёмкости государства подняться не может. "
              "Эффекты идут от запаса, поэтому за месяц бюджетом государство всеобщего благосостояния не купить. "
              "Фокусы и решения добавляют запас напрямую.\\n\\n"
              "Наведите курсор на любое число, строку или кнопку: подсказка скажет, что это, что для этого нужно и что это даёт.")
        p2 = ("Страница 2/3  Деньги",
              "§YКазна§! это то, что можно потратить сейчас. Если в конце месяца она меньше нуля, нехватка становится долгом; свободные деньги "
              "сначала гасят долг. Долг стоит процентов, а большой долг замедляет рост и отнимает стабильность и скорость строительства. "
              f"Если на квартальной проверке долг выше потолка ({cap}% ВВП, {cap_res}% у эмитентов резервных валют), страна объявляет дефолт: "
              f"{int((1 - gen.DEFAULT_HAIRCUT) * 100)}% долга списывается, но рост, стабильность, строительство и политическая сила страдают {years} {pl(years, 'год', 'года', 'лет')}.\\n\\n"
              f"§YИнфляция§! это годовой рост цен. Дефицит и печать денег её поднимают. Когда она больше чем на {pts(gen.INFL_FREE)} выше "
              "обычной для вашей страны, она отнимает стабильность, скорость строительства и политическую силу.\\n\\n"
              "§YСтавка ЦБ§!: высокая ставка охлаждает инфляцию, но замедляет рост и удорожает долг; низкая действует наоборот.\\n\\n"
              f"§YПечать денег§! это крайняя мера: сразу добавляет {g(gen.PRINT_PCT_GDP)}% ВВП в казну и поднимает инфляцию на {pts(gen.PRINT_INFL)}. "
              f"Пользоваться можно раз в {months(gen.PRINT_LOCK)}.")
        p3 = ("Страница 3/3  Сигналы и помощники",
              "Индикаторы на плитках ВВП, долга, баланса и инфляции: §GЗелёный§! значит всё в порядке, §Yжёлтый§! предупреждение, "
              "§Rкрасный§! проблема. Точные границы в подсказках. Справа §YДействует сейчас§! показывает, что бюджет даёт стране: "
              "наведите на строку, чтобы увидеть, откуда это.\\n\\n"
              "§YБыстрый бюджет§!: пресет заполняет все девять черновиков одним щелчком (применить всё равно нужно вам). Программа это "
              f"необязательное вложение за счёт казны; она работает {months(gen.PROGRAM_MONTHS)}, потом отдыхает {months(gen.PROGRAM_COOLDOWN)}.\\n\\n"
              "§YАвтопилот§!, галочки, каждая срабатывает раз в квартал: «Авто-налоги» поднимают подоходный налог при дефиците или долге выше 60% ВВП "
              f"и снижают его при профиците. «Военный режим» поднимает военные расходы на войне (до {gen.AI_WAR_MILITARY_MAX}%) и возвращает их к {gen.AI_PEACE_MILITARY}% в мирное время. "
              "«Авто-ставка» двигает ставку ЦБ вслед за инфляцией. «Автоприменение» применяет ваш черновик в День бюджета.\\n\\n"
              "Хорошее начало: оставьте полоски на 50%, один раз нажмите «Применить» и следите за плитками. Меняйте по одной полоске.")
        return [p1, p2, p3]

    L = []
    a = L.append

    def key(k, text):
        a(f' {k}:0 "{text}"')

    def block(*lines):
        return "\\n".join(lines)

    a("l_russian:")
    dp = gen.DEFAULT_PENALTY
    # ---- заголовок окна и открывашка
    key("WOC_ECON_BAR_TEXT", "§YБюджет страны§!")
    key("WOC_ECON_BAR_TOOLTIP", block(
        "£woc_ico_budget §YБюджет страны§!",
        "Плитки сверху показывают главное; списки ниже, откуда деньги берутся и куда уходят.",
        "Задайте §Yчерновик§! на полосках и нажмите §YПрименить§!. Наведите курсор на что угодно, чтобы узнать, что это."))
    key("WOC_ECON_BAR_TOOLTIP_DELAYED", block(
        "Казна это то, что мы можем потратить. Если в конце месяца она отрицательна, нехватка становится долгом; положительная казна сначала гасит долг.",
        "", "ВВП это размер экономики: все доли считаются от него. Окно двигается за пустое место; кнопка ? открывает краткое руководство."))
    key("WOC_ECON_OPEN_TOOLTIP", block(
        "£woc_ico_budget §YБюджет§!",
        "ВВП §Y[?woc_econ_gdp|1]§! млрд, казна §Y[?woc_econ_treasury|1]§! млрд, долг §R[?woc_econ_debt|1]§! млрд, баланс [?woc_econ_balance|+2] млрд в месяц.",
        "Нажмите, чтобы открыть или закрыть окно бюджета."))
    key("WOC_ECON_CLOSE_TOOLTIP", "Закрыть окно бюджета.")
    key("WOC_ECON_STATUS_TEXT", "[GetWocEconLock]")
    key("WOC_ECON_STATUS_TOOLTIP", block(
        f"После применения бюджета следующий закрыт на {months(gen.LOCK_MONTHS)}. В День бюджета, раз в {months(gen.BUDGET_MONTHS)}, замок снимается сразу.",
        "", "День бюджета через §Y[?woc_econ_bd_left|0]§! мес."))
    key("WOC_ECON_HELP_TOOLTIP", "Краткое руководство по бюджету: что делают плитки, полоски и кнопки. Нажмите ещё раз, чтобы закрыть.")
    # ---- плитки
    key("WOC_ECON_TILE_GDP_VALUE", "§Y[?woc_econ_gdp|1]§! млрд")
    key("WOC_ECON_TILE_GDP_SUB", "рост [?woc_econ_growth_year|+=1]% в год")
    key("WOC_ECON_TREASURY_TEXT", "Казна")
    key("WOC_ECON_TREASURY_TOOLTIP", block(
        "£woc_ico_treasury §YКазна§!: [?woc_econ_treasury|1] млрд",
        "Деньги, которые можно потратить сейчас: из них оплачиваются программы.",
        "Если в конце месяца она меньше нуля, нехватка становится §Rдолгом§!; свободные деньги сначала гасят долг. Печать денег пополняет казну."))
    key("WOC_ECON_TILE_TREASURY_VALUE", "§Y[?woc_econ_treasury|1]§! млрд")
    key("WOC_ECON_TILE_TREASURY_SUB", "[GetWocEconTreasuryNote]")
    key("WOC_ECON_TILE_DEBT_VALUE", "§Y[?woc_econ_debt|1]§! млрд")
    key("WOC_ECON_TILE_DEBT_SUB", "[?woc_econ_debt_ratio|%0] ВВП")
    key("WOC_ECON_TILE_BALANCE_VALUE", "[?woc_econ_balance|+=2] млрд/мес")
    key("WOC_ECON_TILE_BALANCE_SUB", "с черновиком: [?woc_econ_pv_balance|+=2]")
    key("WOC_ECON_TILE_INFLATION_VALUE", "§Y[?woc_econ_infl|1]%§!")
    key("WOC_ECON_TILE_INFLATION_SUB", "обычная [?woc_econ_infl_base|1]%")
    key("WOC_ECON_LIGHT_GRW_TEXT", RU_LIGHT["grw"])
    key("WOC_ECON_LIGHT_GRW_TOOLTIP", block(
        "£woc_ico_gdp §YВВП§!: §Y[?woc_econ_gdp|1]§! млрд в год",
        "Размер вашей экономики (по паритету покупательной способности, на старте данные 1988 года). Все доли в списках считаются от него.",
        f"Фабрики в контролируемых регионах: [?woc_econ_fac|0], за прошлый месяц от них [?woc_econ_bld_gain|+=2] млрд (на 1% больше фабрик это около {g(gen.FAC_ELASTICITY)}% ВВП).",
        "",
        "§YРост§!: [?woc_econ_growth_year|+=1]% в год, с черновиком [?woc_econ_pv_growth|+=1]%",
        f"{g(gen.GROWTH_BASE)}% при всех полосках на 50; его меняют инвестиции и налоги, деловой цикл ([?woc_econ_cycle|+1]), инфляция, ставка ЦБ и долг выше {int(gen.DEBT_GROWTH_FROM * 100)}% ВВП.",
        f"£mil_factory Каждый пункт роста выше (ниже) {g(gen.GROWTH_BASE)}% даёт заводам на {g(gen.OUT_PER_GROWTH)}% больше (меньше) выпуска.",
        "",
        f"Индикатор: §Gзелёный§! от {g(gen.LIGHT_GROWTH_GREEN)}%, §Yжёлтый§! от {g(gen.LIGHT_GROWTH_RED)}%, §Rкрасный§! ниже."))
    key("WOC_ECON_LIGHT_DEBT_TEXT", RU_LIGHT["debt"])
    key("WOC_ECON_LIGHT_DEBT_TOOLTIP", block(
        "£woc_ico_debt §YДолг§!: §R[?woc_econ_debt|1]§! млрд, [?woc_econ_debt_ratio|%0] ВВП",
        f"Проценты: §Y[?woc_econ_interest_rate|1]%§! в год: 4% плюс 4 пункта на каждые 100% долга к ВВП, плюс {pts(gen.RATE_INTEREST)} за каждый пункт ставки ЦБ выше нейтральной ([?woc_econ_rate_n|1]%). Положительная казна гасит долг каждый месяц.",
        f"§RПотолок долга§!: [?woc_econ_debt_cap|%0] ВВП. Если в конце квартала долг выше, страна объявляет дефолт: долг сокращается на {int((1 - gen.DEFAULT_HAIRCUT) * 100)}%, но {quarters(gen.DEFAULT_QUARTERS)} проценты выше на {pts(gen.DEFAULT_INTEREST)}, стабильность {dp['stab']}%, скорость строительства {dp['build']}%, политическая сила {dp['pp']}%, годовой рост -{gen.DEFAULT_GROWTH} пункт. У эмитентов резервных валют потолок выше.",
        "Последствий дефолта осталось: §R[?woc_econ_default_q|0]§! кв.",
        "",
        f"Индикатор: §Gзелёный§! до {int(gen.DEBT_TIERS[0][0] * 100)}% ВВП, §Yжёлтый§! до {int(gen.DEBT_TIERS[1][0] * 100)}%, §Rкрасный§! выше."))
    key("WOC_ECON_LIGHT_BAL_TEXT", RU_LIGHT["bal"])
    month = ["£woc_ico_balance §YБаланс§!: [?woc_econ_balance|+=2] млрд в месяц, с черновиком [?woc_econ_pv_balance|+=2]", ""]
    month += [f"£woc_ico_{law['id']} {RU_LAW[law['id']]}: §G+[?{gen.money_var(law)}|2]§!" for law in LAWS if law["kind"] == "income"]
    month.append("£woc_ico_admin Администрация: §R-[?woc_econ_exp_admin|2]§!")
    month += [f"£woc_ico_{law['id']} {RU_LAW[law['id']]}: §R-[?{gen.money_var(law)}|2]§!" for law in LAWS if law["kind"] == "expense"]
    month += ["£woc_ico_interest Проценты по долгу: §R-[?woc_econ_interest|2]§!", "",
              "Индикатор: §Gзелёный§! при профиците, §Yжёлтый§! при дефиците, §Rкрасный§!, когда дефицит выше примерно 1% ВВП в год."]
    key("WOC_ECON_LIGHT_BAL_TOOLTIP", block(*month))
    key("WOC_ECON_LIGHT_INFL_TEXT", RU_LIGHT["infl"])
    key("WOC_ECON_LIGHT_INFL_TOOLTIP", block(
        "£woc_ico_inflation §YИнфляция§!: §Y[?woc_econ_infl|1]%§! в год, обычный уровень §Y[?woc_econ_infl_base|1]%§!",
        f"Рост цен (в плановой экономике: дефицит товаров и избыток денег), пересчитывается раз в {months(gen.QUARTER_MONTHS)}. Идёт к обычному уровню страны, плюс {pts(gen.DEFICIT_INFL)} за каждый пункт дефицита (процент ВВП), минус {pts(gen.RATE_INFL)} за каждый пункт ставки ЦБ выше нейтральной.",
        f"Более чем на {pts(gen.INFL_FREE)} выше обычного, за каждый пункт (до {gen.INFL_CAP}): рост -{g(gen.INFL_GROWTH_PENALTY)}, £stability_texticon стабильность -{g(gen.INFL_STAB_PENALTY)}%, £civ_factory строительство -{g(gen.INFL_BUILD_PENALTY)}%, £pol_power политическая сила -{g(gen.PP_INFL)}%, £consumer_goods_texticon потребительские товары +{g(gen.INFL_CG)}%.",
        "",
        f"Индикатор: §Gзелёный§! до {pts(gen.INFL_FREE)} выше обычного, §Yжёлтый§! до {gen.LIGHT_INFL_RED}, §Rкрасный§! выше."))
    # ---- разделы и столбцы
    key("WOC_ECON_INCOME_HEAD", "§GДоходы§!")
    key("WOC_ECON_SPEND_HEAD", "§RРасходы§!")
    key("WOC_ECON_COL_SHARE", "§H% ВВП§!")
    key("WOC_ECON_COL_SHARE_TOOLTIP", "Сколько ВВП приносит налог или стоит расход при вашем черновике.")
    key("WOC_ECON_COL_MONEY", "§Hмлрд/мес§!")
    key("WOC_ECON_COL_MONEY_TOOLTIP", "То же в миллиардах долларов в месяц при вашем черновике.")
    key("WOC_ECON_COL_INST", "§HУровень§!")
    key("WOC_ECON_COL_INST_TOOLTIP", "Соцрасходы, здравоохранение, образование и силовые службы это институты: уровень (L0..L5) и стрелка показывают, куда движется институт.")
    key("WOC_ECON_INC_TOTAL_TEXT", "§YВсего доходов§!")
    key("WOC_ECON_INC_TOTAL_SHARE", "§Y[?woc_econ_pv_inc_share|1]%§!")
    key("WOC_ECON_INC_TOTAL_MONEY", "§G[?woc_econ_pv_inc|1]§!")
    key("WOC_ECON_INC_TOTAL_TOOLTIP", block(
        "£woc_ico_income §YВсего доходов§! с черновиком",
        "§G+[?woc_econ_pv_inc|2]§! млрд в месяц, [?woc_econ_pv_inc_share|1]% ВВП.",
        "Сейчас в силе: §G+[?woc_econ_income|2]§!."))
    key("WOC_ECON_ADMIN_TEXT", "Администрация")
    key("WOC_ECON_ADMIN_NOTE", "§Hфиксировано§!")
    key("WOC_ECON_ADMIN_SHARE", f"{gen.ADMIN_PCT:.1f}%")
    key("WOC_ECON_ADMIN_MONEY", "§R[?woc_econ_exp_admin|2]§!")
    key("WOC_ECON_ADMIN_TOOLTIP", block(
        "£woc_ico_admin §YАдминистрация§!",
        "Зарплаты и содержание государственного аппарата.",
        f"Всегда {gen.ADMIN_PCT}% ВВП: §R-[?woc_econ_exp_admin|2]§! млрд в месяц. Изменить нельзя."))
    key("WOC_ECON_INTEREST_TEXT", "Проценты по долгу")
    key("WOC_ECON_INTEREST_NOTE", "§Hставка [?woc_econ_interest_rate|1]%§!")
    key("WOC_ECON_INTEREST_SHARE", "[?woc_econ_pv_int_share|1]%")
    key("WOC_ECON_INTEREST_MONEY", "§R[?woc_econ_interest|2]§!")
    key("WOC_ECON_INTEREST_TOOLTIP", block(
        "£woc_ico_interest §YПроценты по долгу§!: §R-[?woc_econ_interest|2]§! млрд в месяц",
        "[?woc_econ_interest_rate|1]% в год на долг [?woc_econ_debt|1] млрд. Как задаётся ставка, объясняет плитка «Долг»."))
    key("WOC_ECON_SPEND_TOTAL_TEXT", "§YВсего расходов§!")
    key("WOC_ECON_SPEND_TOTAL_SHARE", "§Y[?woc_econ_pv_exp_share|1]%§!")
    key("WOC_ECON_SPEND_TOTAL_MONEY", "§R[?woc_econ_pv_exp|1]§!")
    key("WOC_ECON_SPEND_TOTAL_TOOLTIP", block(
        "£woc_ico_spend §YВсего расходов§! с черновиком",
        "§R-[?woc_econ_pv_exp|2]§! млрд в месяц, [?woc_econ_pv_exp_share|1]% ВВП, вместе с администрацией и процентами.",
        "Сейчас в силе: §R-[?woc_econ_expense|2]§!."))
    key("WOC_ECON_TOTALS_TEXT", "§YВаш черновик§!: баланс [?woc_econ_pv_balance|+=2] млрд/мес, рост [?woc_econ_pv_growth|1]% [GetWocEconDraftState]")
    key("WOC_ECON_TOTALS_TOOLTIP", block(
        "§YВаш черновик§! по сравнению с тем, что в силе",
        "£woc_ico_balance Баланс (млрд в месяц): [?woc_econ_balance|+=2] » [?woc_econ_pv_balance|+=2]",
        "£woc_ico_income Доходы: [?woc_econ_income|2] » [?woc_econ_pv_inc|2]",
        "£woc_ico_spend Расходы: [?woc_econ_expense|2] » [?woc_econ_pv_exp|2]",
        "£woc_ico_gdp Рост в год: [?woc_econ_growth_year|1]% » [?woc_econ_pv_growth|1]%",
        "",
        f"Нажмите §YПрименить§!, и действующие уровни пойдут к черновику на {pts(gen.INERTIA)} в месяц."))
    key("WOC_ECON_ARROWS_TOOLTIP", "Щелчок: §Y1§!  Shift: §Y5§!  Ctrl: §Y10§! пунктов полоски")
    # ---- строки бюджета
    for law in LAWS:
        lid, up, c = law["id"], law["id"].upper(), law["code"]
        t = RU_LAW[lid]
        lo, hi = law["base"], law["base"] + law["span"]
        sign, col = ("+", "G") if law["kind"] == "income" else ("-", "R")
        money_pv = f"§{col}{sign}[?woc_econ_pv_money_{lid}|2]§!"
        money_now = f"§{col}{sign}[?{gen.money_var(law)}|2]§!"
        inst = gen.is_inst(law)
        effects_head = ("§YЭффекты§! (сейчас » когда институт догонит черновик):" if inst
                        else "§YЭффекты§! (сейчас » с черновиком):")
        key(f"WOC_ECON_{up}_TEXT", f"§{c}{t}§!")
        key(f"WOC_ECON_{up}_LEVEL_TEXT", f"§{c}[?woc_econ_pv_share_{lid}|1]%§!")
        key(f"WOC_ECON_{up}_MONEY_TEXT", f"§{c}[?woc_econ_pv_money_{lid}|2]§!")
        tip = [f"£woc_ico_{lid} §{c}{t}§!", RU_LAW_NOTE[lid], "",
               f"С черновиком: §Y[?woc_econ_pv_share_{lid}|1]%§! ВВП, {money_pv} млрд в месяц",
               f"В силе: §Y[?woc_econ_share_{lid}|1]%§!, {money_now} млрд в месяц",
               f"Полоска: черновик §Y[?woc_econ_tgt_{lid}|0]§!, цель §Y[?woc_econ_goal_{lid}|0]§!, в силе §Y[?woc_econ_pct_{lid}|0]§!"]
        if inst:
            tip.append(f"£woc_ico_{lid} Уровень института §YL[?woc_econ_il_{lid}|0]§!, [GetWocEconInst{lid.capitalize()}Trend]")
        tip += ["", effects_head] + gen.line_effects(law, RU_MOD, "Рост ВВП в год")
        tip += ["", "50 это обычный уровень: ни бонуса, ни штрафа. Щёлкните по полоске, чтобы задать черновик, затем «Применить»."]
        key(f"WOC_ECON_{up}_TOOLTIP", block(*tip))
        noun = "доход" if law["kind"] == "income" else "расход"
        extra_unit = "+10 уровня эффектов" if inst else "+10% уровня"
        extra = f" Каждые {extra_unit} дают: {mods_text(law)}." if law["mods"] else ""
        war = f" Пока страна воюет, расход умножается на x{g(law['war'])}." if law.get("war") else ""
        solo = " Эта строка есть только у игроков, у остальных стран она держится на 50%." if not law.get("core", True) else ""
        head = f"{t}: {noun} от {lo:g}% ВВП при 0% до {hi:g}% при 100%."
        if inst:
            inst_text = (f" Институт: уровень бюджета задаёт целевой запас ({stock(gen.INST_SLOPE)} запаса на каждый 1% отклонения от 50%, "
                         "от ожидаемого запаса страны, не выше административного потолка). Запас идёт к цели не быстрее "
                         f"{stock(gen.INST_UP)} в месяц вверх и {gen.INST_DOWN} вниз, поэтому это занимает годы. Эффекты зависят от запаса, а не от уровня бюджета.")
            key(f"WOC_ECON_{up}_TOOLTIP_DELAYED", f"{head}{inst_text} {growth_text(law)}{extra}{war}{solo}")
            key(f"WOC_ECON_{up}_INST_TEXT", f"§HL[?woc_econ_il_{lid}|0]§!")
            key(f"WOC_ECON_{up}_INST_TOOLTIP", block(
                f"£woc_ico_{lid} §{c}{t}§!: институт",
                f"Уровень §YL[?woc_econ_il_{lid}|0]§! из 5, [GetWocEconInst{lid.capitalize()}Trend] (запас §Y[?woc_econ_stk_{lid}|0]§! из {gen.INST_MAX}, уровень каждые {gen.INST_LEVEL}).",
                f"Ожидаемый для этой страны: [?woc_econ_e_{lid}|0]. Идёт к: §Y[?woc_econ_tstk_{lid}|0]§!. Административный потолок: [?woc_econ_cap|0].",
                "", effects_head, *gen.line_effects(law, RU_MOD, "Рост ВВП в год"), "",
                f"Запас растёт не быстрее {stock(gen.INST_UP)} в месяц и падает не быстрее {gen.INST_DOWN}; фокусы и решения добавляют его напрямую."))
        else:
            key(f"WOC_ECON_{up}_TOOLTIP_DELAYED", f"{head} {growth_text(law)}{extra}{war}{solo}")
    # ---- кнопки и ставка
    key("WOC_ECON_APPLY_TEXT", "Применить")
    key("WOC_ECON_APPLY_TOOLTIP", block(
        "£woc_ico_apply §YПрименить бюджет§!", "Черновик становится целью.", "",
        "§YУсловия§!:", "[GetWocEconReqLock]", "[GetWocEconReqDiff]", "",
        "§YПоследствия§!:",
        "£woc_ico_balance Баланс (млрд в месяц): [?woc_econ_balance|+=2] » [?woc_econ_pv_balance|+=2]",
        "£woc_ico_gdp Рост в год: [?woc_econ_growth_year|1]% » [?woc_econ_pv_growth|1]%",
        f"Уровни в силе идут к цели на {pts(gen.INERTIA)} в месяц; следующая смена закрыта на {months(gen.LOCK_MONTHS)}. День бюджета (через [?woc_econ_bd_left|0] мес) снимает замок."))
    key("WOC_ECON_RESET_TEXT", "Сброс")
    key("WOC_ECON_RESET_TOOLTIP", block("§YСбросить черновик§!", "Возвращает полоски к цели, применённой в последний раз.", "", "[GetWocEconReqDiff]"))
    key("WOC_ECON_PRINT_TEXT", "Печать")
    key("WOC_ECON_PRINT_TOOLTIP", block(
        "£woc_ico_print §YПечать денег§!", "Центробанк создаёт деньги для казны.", "",
        "§YУсловия§!:", "[GetWocEconReqPrint]", "",
        "§YПоследствия§!:",
        f"£woc_ico_treasury Казна: §G+[?woc_econ_print_amt|1]§! млрд ({g(gen.PRINT_PCT_GDP)}% ВВП)",
        f"£woc_ico_inflation Инфляция: §R+{g(gen.PRINT_INFL)}§! пункта сразу",
        f"Пока есть долг, деньги сначала гасят его. Раз в {months(gen.PRINT_LOCK)}."))
    key("WOC_ECON_RATE_LABEL", "§YСтавка ЦБ§!")
    key("WOC_ECON_RATE_VALUE", "§Y[?woc_econ_rate|1]%§!")
    key("WOC_ECON_RATE_ARROWS_TOOLTIP", block("§YСтавка ЦБ§!: шаг 1 пункт", "", "§YУсловия§!:", "[GetWocEconReqRate]"))
    key("WOC_ECON_RATE_TOOLTIP", block(
        "§YСтавка ЦБ§!: §Y[?woc_econ_rate|1]%§! (нейтральная [?woc_econ_rate_n|1]%)", "Ставка, под которую кредитует центробанк.", "",
        "§YУсловия§!:", "[GetWocEconReqRate]", "",
        "§YКаждый пункт выше нейтральной§!:",
        f"£woc_ico_inflation Цель по инфляции: §G-{g(gen.RATE_INFL)}§!",
        f"£woc_ico_interest Проценты по долгу: §R+{g(gen.RATE_INTEREST)}§!",
        f"£woc_ico_gdp Рост ВВП в год: §R-{g(gen.RATE_GROWTH)}§!",
        "Ниже нейтральной эффекты обратные."))
    # ---- «Действует сейчас»
    key("WOC_ECON_EFFECTS_TEXT", "§YДействует сейчас§!")
    inst_summary = [f"£woc_ico_{law['id']} {RU_LAW[law['id']]}: L[?woc_econ_il_{law['id']}|0] ([?woc_econ_stk_{law['id']}|0])" for law in gen.inst_laws()]
    key("WOC_ECON_EFFECTS_TOOLTIP", block(
        "§YДействует сейчас§!", "Что бюджет даёт стране сейчас (не черновик). Наведите на строку, чтобы увидеть, откуда это.", "",
        "§YИнституты§! (уровень, запас)", *inst_summary,
        f"Административная ёмкость [?woc_econ_cap|0] из {gen.INST_MAX}: выше неё ни один институт не вырастет."))
    tiers = "; ".join(f"долг выше {int(thr * 100)}% ВВП: " + ", ".join(
        f"{RU_MOD[k]} {v:+g}%" for k, n, _ in gen.MODS for kk, v in eff.items() if kk == k) for thr, eff in gen.DEBT_TIERS)
    key("WOC_ECON_EFFECTS_TOOLTIP_DELAYED", block(
        "§YКроме полосок§!",
        f"£woc_ico_debt {tiers}.",
        f"£woc_ico_debt Последствия дефолта: стабильность {dp['stab']:+g}%, скорость строительства {dp['build']:+g}%, политическая сила {dp['pp']:+g}%.",
        f"£woc_ico_inflation Инфляция более чем на {pts(gen.INFL_FREE)} выше обычной, за каждый пункт (до {gen.INFL_CAP}): стабильность -{g(gen.INFL_STAB_PENALTY)}%, скорость строительства -{g(gen.INFL_BUILD_PENALTY)}%, политическая сила -{g(gen.PP_INFL)}%, потребительские товары +{g(gen.INFL_CG)}%.",
        f"£mil_factory Выпуск заводов следует за ростом ВВП: {g(gen.OUT_PER_GROWTH)}% за каждый пункт годового роста выше (ниже) {g(gen.GROWTH_BASE)}%, не более {gen.OUT_CAP}% в обе стороны.",
        f"£woc_ico_ind Программы добавляют свои эффекты на {months(gen.PROGRAM_MONTHS)}.",
        "У стран, которые не игроки и не великие державы, есть только числовой бюджет."))
    for fx, icon in gen.FX_LINES:
        up = fx.upper()
        key(f"WOC_ECON_FX_{up}_TEXT", f"£{icon} {RU_MOD[fx]}")
        key(f"WOC_ECON_FX_{up}_VALUE", gen.fx_value(f"woc_econ_m_{fx}_pp", fx))
        tip = [f"£{icon} §Y{RU_MOD[fx]}§!: {gen.fx_value(f'woc_econ_m_{fx}_pp', fx)}", RU_FX_NOTE[fx]]
        sources = gen.fx_sources(fx, RU_LAW)
        if sources:
            tip += ["", "§YИз бюджета§! (сейчас » с черновиком):"] + sources
        if fx in gen.OTHER_KEYS:
            tip.append(f"£woc_ico_debt Долг, дефолт и инфляция: {gen.fx_value(f'woc_econ_fx_other_{fx}', fx)}")
        if fx == "out":
            tip += ["", f"£woc_ico_gdp Рост ВВП: {gen.fx_value('woc_econ_fx_growth_out', fx)}",
                    f"£woc_ico_ind Программы (предел {gen.OUT_CAP}% в обе стороны): {gen.fx_value('woc_econ_fx_other_out', fx)}"]
        if fx == "pp":
            tip += ["", "Меняется из-за высокой инфляции, дефолта и программы «Реформа»."]
        key(f"WOC_ECON_FX_{up}_TOOLTIP", block(*tip))
    # ---- тексты, зависящие от состояния (common/scripted_localisation)
    key("WOC_ECON_SL_LOCKED", "£trigger_no Бюджет закрыт: §Y[?woc_econ_apply_cd|0]§! мес")
    key("WOC_ECON_SL_UNLOCKED", "£trigger_yes Бюджет можно менять")
    key("WOC_ECON_SL_TREASURY_DEBT", "сначала гасится долг")
    key("WOC_ECON_SL_TREASURY_FREE", "свободные деньги")
    key("WOC_ECON_SL_DRAFT_NEW", "(§Yне применён§!)")
    key("WOC_ECON_SL_DRAFT_MOVING", "(применён, вступает)")
    key("WOC_ECON_SL_DRAFT_SAME", "(в силе)")
    key("WOC_ECON_SL_REQ_LOCK_NO", "£trigger_no Бюджет закрыт: осталось [?woc_econ_apply_cd|0] мес")
    key("WOC_ECON_SL_REQ_LOCK_YES", "£trigger_yes Бюджет не закрыт")
    key("WOC_ECON_SL_REQ_DIFF_YES", "£trigger_yes Черновик отличается от цели")
    key("WOC_ECON_SL_REQ_DIFF_NO", "£trigger_no Черновик совпадает с целью")
    key("WOC_ECON_SL_REQ_PRINT_NO", "£trigger_no Печатали недавно: осталось [?woc_econ_print_cd|0] мес")
    key("WOC_ECON_SL_REQ_PRINT_YES", "£trigger_yes Деньги можно печатать")
    key("WOC_ECON_SL_REQ_RATE_PLANNED", "£trigger_no Плановая экономика: ставки ЦБ нет")
    key("WOC_ECON_SL_REQ_RATE_NO", "£trigger_no Ставку меняли недавно: осталось [?woc_econ_rate_cd|0] мес")
    key("WOC_ECON_SL_REQ_RATE_YES", "£trigger_yes Ставку можно изменить")
    for pr in gen.PROGRAMS:
        pid, up = pr["id"], pr["id"].upper()
        cost, left, cd = f"[?woc_econ_prog_{pid}_cost|1]", f"[?woc_econ_prog_{pid}_left|0]", f"[?woc_econ_prog_{pid}_cd|0]"
        key(f"WOC_ECON_SL_{up}_WORKING", f"§Gактивна§!: {left} мес")
        key(f"WOC_ECON_SL_{up}_PAUSE", f"пауза: {cd} мес")
        key(f"WOC_ECON_SL_{up}_SHORT", f"§Yнужно§! {cost} млрд")
        key(f"WOC_ECON_SL_{up}_READY", f"§Gготово§!: {cost} млрд")
        key(f"WOC_ECON_SL_{up}_REQ_MONEY_NO", f"£trigger_no В казне нужно {cost} млрд (есть [?woc_econ_treasury|1])")
        key(f"WOC_ECON_SL_{up}_REQ_MONEY_YES", f"£trigger_yes Казна может оплатить {cost} млрд (есть [?woc_econ_treasury|1])")
        key(f"WOC_ECON_SL_{up}_REQ_FREE_WORKING", f"£trigger_no Уже идёт: осталось {left} мес")
        key(f"WOC_ECON_SL_{up}_REQ_FREE_PAUSE", f"£trigger_no Пауза: осталось {cd} мес")
        key(f"WOC_ECON_SL_{up}_REQ_FREE_YES", "£trigger_yes Не идёт и не на паузе")
    key("WOC_ECON_SL_TREND_DOWN", "§Rсокращается§!")
    key("WOC_ECON_SL_TREND_UP", "§Gрастёт§!")
    key("WOC_ECON_SL_TREND_FLAT", "не меняется")
    # ---- автопилот
    for aid, _ in gen.AUTOS:
        key(f"WOC_ECON_AUTO_{aid.upper()}_TEXT", RU_AUTO[aid])
    common = "\\n\\nЩелчок включает и выключает. Работает раз в квартал (%s); пока включено, ваши собственные правки этих строк перезаписываются." % months(gen.QUARTER_MONTHS)
    for aid, body in (
        ("tax", "Цель по подоходному налогу каждый квартал сдвигается на 5 пунктов: вверх при дефиците или долге выше 60% ВВП, назад к 50%, когда профицит достаточно велик. Полоска черновика следует за целью."),
        ("war", f"Пока страна воюет, цель по военным расходам каждый квартал растёт на 5 пунктов, до {gen.AI_WAR_MILITARY_MAX}%. В мирное время она каждый квартал падает на 5 пунктов, до {gen.AI_PEACE_MILITARY}%. Полоска черновика следует за целью."),
        ("rate", f"Ставка ЦБ каждый квартал сдвигается на один пункт к нейтральной ставке плюс 1.5 пункта за каждый пункт инфляции выше обычной (от 0 до {gen.RATE_MAX}%). У плановых экономик ставки ЦБ нет."),
        ("apply", f"В День бюджета (раз в {months(gen.BUDGET_MONTHS)}) черновик применяется сразу, так что нажимать «Применить» не нужно. Если черновик равен цели, ничего не происходит."),
    ):
        key(f"WOC_ECON_AUTO_{aid.upper()}_TOOLTIP", f"§Y{RU_AUTO[aid]}§!\\nСостояние: §Y[?woc_econ_auto_{aid}|0]§! (1 включено, 0 выключено).\\n{body}{common}")
    key("woc_econ.1.t", "Дефолт по государственному долгу")
    key("woc_econ.1.d", f"Долг вырос сильнее, чем готовы терпеть кредиторы. Правительство объявило, что не может выполнять обязательства.\\n\\nПоловина долга списана. Следующие {quarters(gen.DEFAULT_QUARTERS)} кредиторы берут на §R{pts(gen.DEFAULT_INTEREST)}§! больше, стабильность §R{dp['stab']}%§!, скорость строительства §R{dp['build']}%§!, политическая сила §R{dp['pp']}%§!, годовой рост §R-{gen.DEFAULT_GROWTH}§! пункт. Сколько это продлится, показывает плитка «Долг» в окне бюджета.")
    key("woc_econ.1.a", "Бухгалтерия чище, счёт придёт позже.")
    # ---- правый блок: пресеты и программы
    key("WOC_ECON_SIDE_TITLE", "§YБыстрый бюджет§!")
    key("WOC_ECON_SIDE_TOOLTIP", "Пресеты одним щелчком заполняют полоски черновика. Программы оплачиваются из казны и дают эффекты, которых полоски не дают.")
    key("WOC_ECON_PRESETS_HEAD", "§HПресеты§!")
    key("WOC_ECON_PRESETS_HEAD_TOOLTIP", "Пресет выставляет сразу все девять полосок черновика. Когда нажимать «Применить», решаете вы, и любую полоску можно поправить потом.")
    for pr_ in gen.PRESETS:
        up = pr_["id"].upper()
        key(f"WOC_ECON_PRESET_{up}_TEXT", RU_PRESET[pr_["id"]][0])
        key(f"WOC_ECON_PRESET_{up}_TOOLTIP", preset_tip(pr_))
    key("WOC_ECON_PROGS_HEAD", "§HПрограммы§!")
    key("WOC_ECON_PROGS_HEAD_TOOLTIP", block(
        f"Программа стоит долю годового ВВП, которая сразу списывается из казны, работает {months(gen.PROGRAM_MONTHS)}, а потом пауза {months(gen.PROGRAM_COOLDOWN)}.",
        "Индикатор: §Gзелёный§! можно купить, §Yжёлтый§! не хватает денег, синий работает, серый пауза.",
        "У страны с долгом казна пуста (долг гасится первым): сначала погасите долг. Печать денег тоже пополняет казну."))
    for pr in gen.PROGRAMS:
        pid, up = pr["id"], pr["id"].upper()
        name = pid.capitalize()
        key(f"WOC_ECON_PROG_{up}_TEXT", RU_PROG[pid])
        key(f"WOC_ECON_PROG_{up}_INFO", f"[GetWocEconProg{name}Status]")
        key(f"WOC_ECON_PROG_{up}_TOOLTIP", block(
            f"£woc_ico_{pid} Программа §Y{RU_PROG[pid]}§!", RU_PROG_NOTE[pid], "",
            "§YУсловия§!:", f"[GetWocEconProg{name}Money]", f"[GetWocEconProg{name}Free]", "",
            "§YПоследствия§!:",
            f"£woc_ico_treasury Казна: §R-[?woc_econ_prog_{pid}_cost|1]§! млрд ({g(pr['cost'])}% годового ВВП)",
            f"На {months(gen.PROGRAM_MONTHS)}:", *gen.prog_effects(pr, RU_MOD),
            f"Потом пауза {months(gen.PROGRAM_COOLDOWN)}."))
    # ---- гайд
    key("WOC_ECON_HELP_BACK", "Назад")
    key("WOC_ECON_HELP_NEXT", "Далее")
    key("WOC_ECON_HELP_CLOSE", "Закрыть")
    for n, (title, text) in enumerate(help_pages(), 1):
        key(f"WOC_ECON_HELP_{n}_TITLE", f"§Y{title}§!")
        key(f"WOC_ECON_HELP_{n}_TEXT", text)
    return "\n".join(L) + "\n"
