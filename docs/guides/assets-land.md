# Графика наземной техники (перенос из TDF)

> Тип: инструкция · статус: активный · срез: — · ведёт: Claude · главный по теме: этот документ · проверено 1.01.2027: место и ссылки (факты не перепроверялись)

Источник: TDF, коммит `992b572`. Графика Millennium Dawn, лицензия CC BY-SA 4.0. Не проверено в игре.

## Охват
- Спрайты `MD4_infantry_2`, `MD4_motorized`, `MD4_mechanized`, `MD4_light_armor`, `MD4_medium_armor` для общих моделей и тегов TDF `USA`, `SOV`, `GER`, `ENG`, `FRA`, `POL`, `CZE`, `CHI`.
- Именные модели: Т-55А, Т-62, Т-72А, Т-64БВ, Т-80БВ, Т-80У, БМП-1/2/3, БТР-80, БТР-Д, M48A5, M60A1, M113A3, M2A2 Bradley, Leopard 2A4, AMX-10P, Ми-8, Ми-24, AH-64D, Puma. Отбор по годам сделан по памяти (**гипотеза**), исследование техники в `docs/archive/land-equipment-1988.md` имеет приоритет.
- Значки технологий и техники с годом до 1999 включительно и значки наземных юнитов TDF.

- Конструктор танков, БМП и БТР (01.01.2027): значки модулей и категорий (`interface/woc_armor_designer.gfx`, 59 новых `.dds` в `gfx/interface/technologies/modules/` и `gfx/interface/equipmentdesigner/afv/`), окна `interface/equipmentdesigner/tanks/woc_{mbt,ifv,mechanized}_equipment.gui` и названия модулей (`woc_armor_designer_l_english.yml`). Тот же источник и лицензия.
- 02.01.2027: чертежи и подсветки конструктора (14 `.dds` в `gfx/interface/equipmentdesigner/{tanks,afv}/generic/`; `woc_mbt_engine.dds` — это `generic_heavy_tank_engine.dds` из TDF под новым именем) и 3D-модели Leopard 1A5, Chieftain, Challenger, FV432, Warrior, AMX-30, Type 59I (`gfx/entities/woc_md_armor_models.asset` и `.gfx`, меши, текстуры и анимации в `gfx/models/units/`). Тот же источник и лицензия. Меш FV432 ссылается на `ENG__tank_normal_texture.dds`, которой нет и в TDF.

## Чего не хватает до работы в игре
- `motorized`, `mechanized`, `armored_infantry`, `medium_armor`, `light_armor` переведены на `MD4_*`; остальные юниты пока на ванильных спрайтах.
- Копии моделей для `WGR` (из `GER`) и `DDR` (из `SOV`): `gfx/entities/woc_zz_tag_clones.asset` (имя должно сортироваться после `woc_md_*`: копия читается только после оригинала).
- Звуки и эффекты выстрелов перенесены из TDF (`ae16654`): `sound/woc_md_sound.asset`, `sound/woc_md/`, `gfx/entities/woc_md_particles.gfx`, `gfx/particles/vehicles/woc_md_*.asset`. В TDF нет `mechanized_units_mg_fire_02.wav`: пулемёт `t72m4cz_machinegun_fire` пока звучит как автомат.
- Отдельных моделей артиллерии, РСЗО и ЗСУ в отобранных определениях нет.
- Значки технологий привязаны к ID техники и технологий TDF: в WOC нужны те же ID или переименование.
- Значки, чьи имена уже есть в `interface/` WOC, пропущены (остаются значки WOC).

## Как в TDF, без исправлений
- Нет определений анимаций `GER_infantry_*`, `GER_motorized_01_*`, `generic_motorized_01_*` (возможно, ванильные: **гипотеза**).
- Меши `CZE_medium_tank_02_T72M1.mesh` и `FRA_light_tank_AML_90.mesh` ссылаются на текстуры, которых нет в их папке. Файлы с теми же именами из других папок TDF перенесены, но найдёт ли их игра, не проверено.
- Модели `cigarette`, `lighter`, `motorized_frame` не переносились: в TDF их мешей нет.
- Эффекты выстрелов (`gfx/particles`) не переносились.
