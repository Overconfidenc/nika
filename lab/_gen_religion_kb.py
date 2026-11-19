# -*- coding: utf-8 -*-
"""Generate the Religion subject-domain fragment for NIKA lab 1."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "knowledge-base" / "extra" / "section_subject_domain_of_religion"
CONCEPTS = ROOT / "concepts"
RELATIONS = ROOT / "relations"
INSTANCES = ROOT / "instances"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8", newline="\n")


def concept(sys_id, ru, en, note, definition, superclass=None, subclasses=None, subdividing=None):
    lines = [
        f"{sys_id}",
        "<- sc_node_class;",
        "<- class;",
        "<- concept_wit_entity;",
        "=> nrel_main_idtf:",
        f"\t[{ru}]",
        "\t(* <- lang_ru;; *);",
        "=> nrel_main_idtf:",
        f"\t[{en}]",
        "\t(* <- lang_en;; *);",
        "=> nrel_note:",
        f"\t[{note}]",
        "\t(* <- lang_ru;; *);",
    ]
    if superclass:
        lines += [
            "<= nrel_inclusion:",
            f"\t{superclass};",
        ]
    if subclasses:
        lines.append("=> nrel_inclusion:")
        lines.append("\t" + ";\n\t".join(subclasses) + ";")
    if subdividing:
        lines += [
            "<= nrel_subdividing:",
            "\t{",
            "\t\t" + ";\n\t\t".join(subdividing),
            "\t};",
        ]
    lines += [
        "<- rrel_key_sc_element:",
        "\t...",
        "\t(*",
        "\t=> nrel_main_idtf:",
        f"\t\t[Опр. ({ru})]",
        "\t\t(* <- lang_ru;; *);;",
        "\t<- definition;;",
        "\t<= nrel_sc_text_translation:",
        "\t\t...",
        "\t\t(*",
        "\t\t-> rrel_example:",
        f"\t\t\t[{definition}]",
        "\t\t\t(* <- lang_ru;; *);;",
        "\t\t*);;",
        "\t*);;",
    ]
    write(CONCEPTS / f"{sys_id}.scs", "\n".join(lines))


def relation(sys_id, ru, en, first, second, definition, transitive=False):
    props = [
        "<- sc_node_non_role_relation;",
        "<- relation;",
        "<- binary_relation;",
        "<- oriented_relation;",
        "<- antireflexive_relation;",
        "<- asymmetric_relation;",
        "<- transitive_relation;" if transitive else "<- antitransitive_relation;",
    ]
    text = f"""{sys_id}
{chr(10).join(props)}
=> nrel_main_idtf:
	[{ru}]
	(* <- lang_ru;; *);
=> nrel_main_idtf:
	[{en}]
	(* <- lang_en;; *);
=> nrel_note:
	[{definition.rstrip('.')}]
	(* <- lang_ru;; *);
=> nrel_first_domain: {first};
=> nrel_second_domain: {second};
=> nrel_definitional_domain:
	...
	(*
		<= nrel_combination:
		{{
			{first};
			{second}
		}};;
	*);
<- rrel_key_sc_element:
	...
	(*
		=> nrel_main_idtf:
			[Опр. ({ru})]
			(* <- lang_ru;; *);;
		<- definition;;
		<= nrel_sc_text_translation:
			...
			(*
				-> rrel_example:
					[{definition}]
					(* <- lang_ru;; *);;
			*);;
		<= nrel_using_constants:
		{{
			{first};
			{second}
		}};;
	*);;
"""
    write(RELATIONS / f"{sys_id}.scs", text)


CLASSES = [
    ("concept_religion", "религия", "religion",
     "В этой работе религия рассматривается как система верований, культовой практики и общины, а не как оценка истинности той или иной традиции.",
     "Религия — система представлений о священном, культовых действий и общинных установлений, с помощью которых люди осмысляют мир и организуют совместную жизнь.",
     None,
     ["concept_world_religion", "concept_ethnic_religion", "concept_monotheistic_religion", "concept_polytheistic_religion"],
     ["concept_world_religion", "concept_ethnic_religion"]),
    ("concept_world_religion", "мировая религия", "world religion",
     "К мировым здесь отнесены традиции, вышедшие за пределы одного народа и представленные во многих странах. Это учебное разбиение, оно не исчерпывает все исторические классификации.",
     "Мировая религия — религия, распространённая среди разных народов и не замкнутая на одной этнической общине.",
     "concept_religion",
     ["concept_abrahamic_religion", "concept_dharmic_religion"],
     ["concept_abrahamic_religion", "concept_dharmic_religion"]),
    ("concept_ethnic_religion", "этническая религия", "ethnic religion",
     "Этническая религия хранит культ и мифологию конкретного народа и обычно не ставит целью миссию среди всех народов.",
     "Этническая религия — религия, исторически связанная с одним народом и его территорией.",
     "concept_religion", None, None),
    ("concept_abrahamic_religion", "авраамическая религия", "Abrahamic religion",
     "Иудаизм, христианство и ислам связывают с традицией, восходящей к Аврааму, и с представлением о едином Боге.",
     "Авраамическая религия — мировая религия, входящая в традицию единобожия, которую возводят к Аврааму.",
     "concept_world_religion", None, None),
    ("concept_dharmic_religion", "дхармическая религия", "dharmic religion",
     "Дхармические традиции сложились в Южной Азии. В этой работе к ним отнесены индуизм и буддизм.",
     "Дхармическая религия — мировая религия индийского происхождения, в которой важное место занимают представления о дхарме, карме и перерождении.",
     "concept_world_religion", None, None),
    ("concept_monotheistic_religion", "монотеистическая религия", "monotheistic religion",
     "Монотеизм здесь означает почитание одного Бога. Буддизм в это множество не включён: в его классических школах нет культа единого Бога-творца.",
     "Монотеистическая религия — религия, в которой священным признаётся один Бог.",
     "concept_religion", None, None),
    ("concept_polytheistic_religion", "политеистическая религия", "polytheistic religion",
     "Политеизм в этом фрагменте означает культ многих божеств. Такое описание не отменяет того, что внутри традиции может выделяться верховное божество.",
     "Политеистическая религия — религия, в культе которой почитается множество божеств.",
     "concept_religion", None, None),
    ("concept_denomination", "конфессия", "denomination",
     "Конфессия здесь — исторически сложившееся направление внутри религии, со своей общиной, авторитетами и обрядом.",
     "Конфессия — направление внутри религии, отличающееся вероучением, организацией общины или обрядом.",
     None,
     ["concept_christian_denomination", "concept_islamic_denomination"],
     ["concept_christian_denomination", "concept_islamic_denomination"]),
    ("concept_christian_denomination", "христианская конфессия", "Christian denomination",
     "В учебном разбиении христианства выделены православие, католицизм и протестантизм. Внутри протестантизма есть много церквей, они в этот фрагмент не разворачиваются.",
     "Христианская конфессия — конфессия, принадлежащая христианству.",
     "concept_denomination", None,
     ["orthodoxy", "catholicism", "protestantism"]),
    ("concept_islamic_denomination", "исламская конфессия", "Islamic denomination",
     "Крупнейшие направления ислама в этом фрагменте — суннизм и шиизм.",
     "Исламская конфессия — конфессия, принадлежащая исламу.",
     "concept_denomination", None,
     ["sunni_islam", "shia_islam"]),
    ("concept_sacred_text", "священный текст", "sacred text",
     "Священным считается текст, который община признаёт источником вероучения, молитвы или права. Юридический статус изданий здесь не рассматривается.",
     "Священный текст — текст, который религиозная община признаёт авторитетным источником своего учения или культа.",
     None, None, None),
    ("concept_religious_building", "культовое сооружение", "religious building",
     "Культовое сооружение предназначено для молитвы, обряда или хранения святыни. Конкретный архитектурный тип задаётся подклассами.",
     "Культовое сооружение — здание или комплекс, в котором совершается религиозный культ.",
     None,
     ["concept_church", "concept_mosque", "concept_synagogue", "concept_temple"],
     ["concept_church", "concept_mosque", "concept_synagogue", "concept_temple"]),
    ("concept_church", "церковь", "church",
     "Словом «церковь» здесь названо христианское культовое здание, а не христианская община.",
     "Церковь — культовое сооружение христианской общины.",
     "concept_religious_building", None, None),
    ("concept_mosque", "мечеть", "mosque",
     "Мечеть служит местом совместной молитвы мусульман. Соборная мечеть дополнительно собирает общину на пятничную молитву.",
     "Мечеть — культовое сооружение ислама.",
     "concept_religious_building", None, None),
    ("concept_synagogue", "синагога", "synagogue",
     "Синагога — место чтения Торы и общинной молитвы в иудаизме. В отличие от Иерусалимского храма, жертвоприношения в ней не совершаются.",
     "Синагога — культовое сооружение иудейской общины.",
     "concept_religious_building", None, None),
    ("concept_temple", "храм", "temple",
     "В этом фрагменте храмом названо культовое сооружение индуизма, буддизма или синтоизма. Христианский храм отнесён к классу церквей.",
     "Храм — культовое сооружение, в котором почитают божество, будду, бодхисаттву или ками.",
     "concept_religious_building", None, None),
    ("concept_religious_holiday", "религиозный праздник", "religious holiday",
     "Праздник повторяет событие священной истории или годовой цикл общины. Дата часто зависит от лунного или церковного календаря.",
     "Религиозный праздник — установленный традицией день или период особого культа.",
     None, None, None),
    ("concept_religious_rite", "религиозный обряд", "religious rite",
     "Обряд — повторяемое культовое действие: молитва, инициация, пост, жертва, паломничество.",
     "Религиозный обряд — установленное традицией культовое действие.",
     None, ["concept_pilgrimage"], None),
    ("concept_pilgrimage", "паломничество", "pilgrimage",
     "Паломничество отличается от обычного посещения храма дальней дорогой к месту, которое традиция считает священным.",
     "Паломничество — религиозный обряд путешествия к священному месту.",
     "concept_religious_rite", None, None),
    ("concept_clergy", "духовенство", "clergy",
     "К духовенству отнесены люди, которых община уполномочила вести культ, учить или толковать священный текст. Названия должностей различаются по традициям.",
     "Духовенство — служители культа, признанные религиозной общиной.",
     None, None, None),
    ("concept_religious_figure", "религиозная фигура", "religious figure",
     "Религиозной фигурой здесь назван человек, с которым традиция связывает происхождение или передачу учения. Это историко-религиоведческое описание, а не богословское исповедание.",
     "Религиозная фигура — человек, которого традиция считает основателем, пророком или учителем религии.",
     None, None, None),
    ("concept_sacred_city", "священный город", "sacred city",
     "Священным город делает не административный статус, а святыни, события предания и паломничество.",
     "Священный город — город, который религиозная традиция выделяет как место особого культа или откровения.",
     None, None, None),
    ("concept_region", "регион происхождения", "region of origin",
     "Регион происхождения указывает историческую местность, с которой традиция связывает свои ранние общины, а не современную территорию всех последователей.",
     "Регион происхождения — историческая область, в которой сложилась религия.",
     None, None, None),
]


RELATION_SPECS = [
    ("nrel_has_sacred_text", "священный текст религии*", "sacred text of a religion*",
     "concept_religion", "concept_sacred_text",
     "Священный текст религии* — бинарное ориентированное отношение, которое связывает религию и текст, признаваемый её общиной авторитетным.",
     False),
    ("nrel_has_cult_building", "культовое сооружение религии*", "cult building of a religion*",
     "concept_religion", "concept_religious_building",
     "Культовое сооружение религии* — бинарное ориентированное отношение между религией и сооружением её культа.",
     False),
    ("nrel_holy_city", "священный город религии*", "holy city of a religion*",
     "concept_religion", "concept_sacred_city",
     "Священный город религии* — бинарное ориентированное отношение между религией и городом, который её традиция выделяет как святыню.",
     False),
    ("nrel_origin_region", "регион происхождения религии*", "region of origin of a religion*",
     "concept_religion", "concept_region",
     "Регион происхождения религии* — бинарное ориентированное отношение между религией и областью, в которой сложилась её ранняя традиция.",
     False),
    ("nrel_denomination_of", "конфессия религии*", "denomination of a religion*",
     "concept_denomination", "concept_religion",
     "Конфессия религии* — бинарное ориентированное отношение, которое связывает конфессию с религией, направлением которой она является.",
     False),
    ("nrel_celebrated_by", "праздник религии*", "holiday of a religion*",
     "concept_religious_holiday", "concept_religion",
     "Праздник религии* — бинарное ориентированное отношение между религиозным праздником и религией, в календаре которой он совершается.",
     False),
    ("nrel_rite_of", "обряд религии*", "rite of a religion*",
     "concept_religious_rite", "concept_religion",
     "Обряд религии* — бинарное ориентированное отношение между религиозным обрядом и религией, в которой он установлен.",
     False),
    ("nrel_serves_in", "служит в религии*", "serves in a religion*",
     "concept_clergy", "concept_religion",
     "Служит в религии* — бинарное ориентированное отношение между духовенством и религией, культ которой оно совершает.",
     False),
    ("nrel_traditional_founder", "традиционный основатель*", "traditional founder*",
     "concept_religion", "concept_religious_figure",
     "Традиционный основатель* — бинарное ориентированное отношение между религией и фигурой, с которой её предание связывает начало учения.",
     False),
    ("nrel_located_in", "находится в священном городе*", "located in a sacred city*",
     "concept_religious_building", "concept_sacred_city",
     "Находится в священном городе* — бинарное ориентированное отношение между культовым сооружением и священным городом, в котором оно расположено.",
     False),
    ("nrel_included_in_scripture", "входит в состав священного текста*", "included in a sacred text*",
     "concept_sacred_text", "concept_sacred_text",
     "Входит в состав священного текста* — бинарное ориентированное транзитивное отношение между священным текстом и более широким священным текстом, в канон которого он включён.",
     True),
]


def main():
    for item in CLASSES:
        concept(*item)
    for item in RELATION_SPECS:
        relation(*item)

    classes = [item[0] for item in CLASSES]
    relations = [item[0] for item in RELATION_SPECS]
    maximum = "concept_religion"
    not_maximum = [name for name in classes if name != maximum]

    section = f"""section_subject_domain_of_religion
=> nrel_main_idtf:
	[Раздел. Предметная область религий]
	(* <- lang_ru;; *);
	[Section. Subject domain of religions]
	(* <- lang_en;; *);
<- atomic_section;;

/* Фрагмент подготовлен для лабораторной работы №1.
   Формулировки составлены по общеизвестным религиоведческим сведениям
   и не копируют текст учебника. Разбиения учебные и заведомо неполные. */

section_subject_domain_of_religion = [*
	subject_domain_of_religions
	<- sc_node_structure;
	<- subject_domain;
	=> nrel_main_idtf:
		[Предметная область религий]
		(* <- lang_ru;; *);
		[Subject domain of religions]
		(* <- lang_en;; *);
	-> rrel_maximum_studied_object_class:
		{maximum};
	-> rrel_not_maximum_studied_object_class:
		{';'.join(chr(10) + chr(9) + chr(9) + name for name in not_maximum)};
	-> rrel_explored_relation:
		{';'.join(chr(10) + chr(9) + chr(9) + name for name in relations)};;
*];;

section_subject_domain_of_religion
-> rrel_key_sc_element:
	subject_domain_of_religions;
	{';'.join(chr(10) + chr(9) + name for name in classes)};
	{';'.join(chr(10) + chr(9) + name for name in relations)};;
"""
    write(ROOT / "section_subject_domain_of_religion.scs", section)

    write(INSTANCES / "religions.scs", """
christianity
<- concept_religion;
<- concept_world_religion;
<- concept_abrahamic_religion;
<- concept_monotheistic_religion;
<- concept_wit_entity;
=> nrel_main_idtf:
	[христианство]
	(* <- lang_ru;; *);
	[Christianity]
	(* <- lang_en;; *);
=> nrel_note:
	[Христианство сложилось в I веке в Иудее. Его общины исповедуют Иисуса Христа Сыном Божьим и признают Библию священным текстом.]
	(* <- lang_ru;; *);
=> nrel_has_sacred_text: bible;
=> nrel_has_cult_building: church_of_the_holy_sepulchre;
=> nrel_holy_city: jerusalem;
=> nrel_origin_region: judea;
=> nrel_traditional_founder: jesus_christ;;

islam
<- concept_religion;
<- concept_world_religion;
<- concept_abrahamic_religion;
<- concept_monotheistic_religion;
<- concept_wit_entity;
=> nrel_main_idtf:
	[ислам]
	(* <- lang_ru;; *);
	[Islam]
	(* <- lang_en;; *);
=> nrel_note:
	[Ислам возник в VII веке на Аравийском полуострове. Его исповедание выражено шахадой: нет божества, кроме Бога, и Мухаммад — посланник Бога.]
	(* <- lang_ru;; *);
=> nrel_has_sacred_text: quran;
=> nrel_has_cult_building: masjid_al_haram;
=> nrel_holy_city: mecca;
=> nrel_holy_city: jerusalem;
=> nrel_origin_region: arabian_peninsula;
=> nrel_traditional_founder: muhammad;;

judaism
<- concept_religion;
<- concept_world_religion;
<- concept_abrahamic_religion;
<- concept_monotheistic_religion;
<- concept_wit_entity;
=> nrel_main_idtf:
	[иудаизм]
	(* <- lang_ru;; *);
	[Judaism]
	(* <- lang_en;; *);
=> nrel_note:
	[Иудаизм — авраамическая религия еврейского народа. Её письменная основа — Танах, а культ общины после разрушения Храма сосредоточен в синагоге.]
	(* <- lang_ru;; *);
=> nrel_has_sacred_text: tanakh;
=> nrel_has_cult_building: hurva_synagogue;
=> nrel_holy_city: jerusalem;
=> nrel_origin_region: judea;;

buddhism
<- concept_religion;
<- concept_world_religion;
<- concept_dharmic_religion;
<- concept_wit_entity;
=> nrel_main_idtf:
	[буддизм]
	(* <- lang_ru;; *);
	[Buddhism]
	(* <- lang_en;; *);
=> nrel_note:
	[Буддизм возник в Северной Индии. Его учение связывают с пробуждением Сиддхартхи Гаутамы и с четырьмя благородными истинами. В этой работе буддизм не отнесён ни к монотеизму, ни к политеизму.]
	(* <- lang_ru;; *);
=> nrel_has_sacred_text: tripitaka;
=> nrel_has_cult_building: mahabodhi_temple;
=> nrel_holy_city: bodh_gaya;
=> nrel_origin_region: south_asia;
=> nrel_traditional_founder: siddhartha_gautama;;

hinduism
<- concept_religion;
<- concept_world_religion;
<- concept_dharmic_religion;
<- concept_polytheistic_religion;
<- concept_wit_entity;
=> nrel_main_idtf:
	[индуизм]
	(* <- lang_ru;; *);
	[Hinduism]
	(* <- lang_en;; *);
=> nrel_note:
	[Индуизм — семья традиций Южной Азии. У него нет одного основателя. Авторитетными текстами считаются Веды, а в культе почитаются многие божества.]
	(* <- lang_ru;; *);
=> nrel_has_sacred_text: vedas;
=> nrel_has_cult_building: kashi_vishwanath_temple;
=> nrel_holy_city: varanasi;
=> nrel_origin_region: south_asia;;

shinto
<- concept_religion;
<- concept_ethnic_religion;
<- concept_polytheistic_religion;
<- concept_wit_entity;
=> nrel_main_idtf:
	[синтоизм]
	(* <- lang_ru;; *);
	[Shinto]
	(* <- lang_en;; *);
=> nrel_note:
	[Синтоизм — этническая религия Японии, культ ками. У неё нет единого основателя. Одним из её древних письменных памятников является Кодзики.]
	(* <- lang_ru;; *);
=> nrel_has_sacred_text: kojiki;
=> nrel_has_cult_building: ise_grand_shrine;
=> nrel_holy_city: ise;
=> nrel_origin_region: japanese_archipelago;;
""")

    write(INSTANCES / "denominations.scs", """
orthodoxy
<- concept_denomination;
<- concept_christian_denomination;
<- concept_wit_entity;
=> nrel_main_idtf:
	[православие]
	(* <- lang_ru;; *);
	[Eastern Orthodoxy]
	(* <- lang_en;; *);
=> nrel_note:
	[Православие — христианская конфессия церквей византийской традиции. Оно признаёт семь вселенских соборов и не подчиняется папе Римскому.]
	(* <- lang_ru;; *);
=> nrel_denomination_of: christianity;;

catholicism
<- concept_denomination;
<- concept_christian_denomination;
<- concept_wit_entity;
=> nrel_main_idtf:
	[католицизм]
	(* <- lang_ru;; *);
	[Catholicism]
	(* <- lang_en;; *);
=> nrel_note:
	[Католицизм — христианская конфессия, признающая первенство папы Римского. Её богослужебной и канонической традицией долгое время была латинская.]
	(* <- lang_ru;; *);
=> nrel_denomination_of: christianity;;

protestantism
<- concept_denomination;
<- concept_christian_denomination;
<- concept_wit_entity;
=> nrel_main_idtf:
	[протестантизм]
	(* <- lang_ru;; *);
	[Protestantism]
	(* <- lang_en;; *);
=> nrel_note:
	[Протестантизм — совокупность христианских конфессий, возникших в ходе Реформации XVI века. Общим для них является особый авторитет Писания и отказ от власти папы.]
	(* <- lang_ru;; *);
=> nrel_denomination_of: christianity;;

sunni_islam
<- concept_denomination;
<- concept_islamic_denomination;
<- concept_wit_entity;
=> nrel_main_idtf:
	[суннизм]
	(* <- lang_ru;; *);
	[Sunni Islam]
	(* <- lang_en;; *);
=> nrel_note:
	[Суннизм — крупнейшая конфессия ислама. Наряду с Кораном она опирается на сунну пророка Мухаммада.]
	(* <- lang_ru;; *);
=> nrel_denomination_of: islam;;

shia_islam
<- concept_denomination;
<- concept_islamic_denomination;
<- concept_wit_entity;
=> nrel_main_idtf:
	[шиизм]
	(* <- lang_ru;; *);
	[Shia Islam]
	(* <- lang_en;; *);
=> nrel_note:
	[Шиизм — конфессия ислама, которая связывает верное руководство общиной с родом Али ибн Абу Талиба и институтом имамата.]
	(* <- lang_ru;; *);
=> nrel_denomination_of: islam;;
""")

    write(INSTANCES / "texts.scs", """
bible
<- concept_sacred_text;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Библия]
	(* <- lang_ru;; *);
	[Bible]
	(* <- lang_en;; *);
=> nrel_note:
	[Библия — священный текст христианства. В неё входят книги Ветхого Завета и Нового Завета.]
	(* <- lang_ru;; *);;

quran
<- concept_sacred_text;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Коран]
	(* <- lang_ru;; *);
	[Quran]
	(* <- lang_en;; *);
=> nrel_note:
	[Коран — священный текст ислама. Мусульманская традиция считает его записью откровения, переданного Мухаммаду.]
	(* <- lang_ru;; *);;

tanakh
<- concept_sacred_text;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Танах]
	(* <- lang_ru;; *);
	[Tanakh]
	(* <- lang_en;; *);
=> nrel_note:
	[Танах — священный текст иудаизма. Он состоит из Торы, Пророков и Писаний. Христианские церкви включают эти книги в Ветхий Завет Библии.]
	(* <- lang_ru;; *);
=> nrel_included_in_scripture: bible;;

tripitaka
<- concept_sacred_text;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Трипитака]
	(* <- lang_ru;; *);
	[Tripitaka]
	(* <- lang_en;; *);
=> nrel_note:
	[Трипитака, или Палийский канон, — трёхчастное собрание священных текстов буддизма тхеравады: устав, сутты и учение абхидхаммы.]
	(* <- lang_ru;; *);;

vedas
<- concept_sacred_text;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Веды]
	(* <- lang_ru;; *);
	[Vedas]
	(* <- lang_en;; *);
=> nrel_note:
	[Веды — древнейший пласт священных текстов индуизма. Традиция выделяет Ригведу, Самаведу, Яджурведу и Атхарваведу.]
	(* <- lang_ru;; *);;

kojiki
<- concept_sacred_text;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Кодзики]
	(* <- lang_ru;; *);
	[Kojiki]
	(* <- lang_en;; *);
=> nrel_note:
	[Кодзики — письменный памятник начала VIII века, в котором записаны японские мифы и предания, важные для синтоизма.]
	(* <- lang_ru;; *);;
""")

    write(INSTANCES / "places_and_buildings.scs", """
jerusalem
<- concept_sacred_city;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Иерусалим]
	(* <- lang_ru;; *);
	[Jerusalem]
	(* <- lang_en;; *);
=> nrel_note:
	[Иерусалим священен для иудаизма, христианства и ислама: с ним связаны Храм, евангельские события и мечеть Аль-Акса.]
	(* <- lang_ru;; *);;

mecca
<- concept_sacred_city;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Мекка]
	(* <- lang_ru;; *);
	[Mecca]
	(* <- lang_en;; *);
=> nrel_note:
	[Мекка — священный город ислама на Аравийском полуострове. В ней находится аль-Масджид аль-Харам, а направление на Мекку задаёт молитву.]
	(* <- lang_ru;; *);;

varanasi
<- concept_sacred_city;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Варанаси]
	(* <- lang_ru;; *);
	[Varanasi]
	(* <- lang_en;; *);
=> nrel_note:
	[Варанаси — священный город индуизма на Ганге. Паломники приходят к храмам Шивы и совершают омовение.]
	(* <- lang_ru;; *);;

bodh_gaya
<- concept_sacred_city;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Бодх-Гая]
	(* <- lang_ru;; *);
	[Bodh Gaya]
	(* <- lang_en;; *);
=> nrel_note:
	[Бодх-Гая — город в штате Бихар, где, по буддийскому преданию, Сиддхартха Гаутама достиг пробуждения.]
	(* <- lang_ru;; *);;

ise
<- concept_sacred_city;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Исе]
	(* <- lang_ru;; *);
	[Ise]
	(* <- lang_en;; *);
=> nrel_note:
	[Исе — город в Японии, где находится главное синтоистское святилище богини Аматэрасу.]
	(* <- lang_ru;; *);;

judea
<- concept_region;
=> nrel_main_idtf:
	[Иудея]
	(* <- lang_ru;; *);
	[Judea]
	(* <- lang_en;; *);
=> nrel_note:
	[Иудея — историческая область Восточного Средиземноморья, с которой предание связывает ранний иудаизм и возникновение христианства.]
	(* <- lang_ru;; *);;

arabian_peninsula
<- concept_region;
=> nrel_main_idtf:
	[Аравийский полуостров]
	(* <- lang_ru;; *);
	[Arabian Peninsula]
	(* <- lang_en;; *);
=> nrel_note:
	[Аравийский полуостров — регион, где в VII веке возник ислам и находятся Мекка и Медина.]
	(* <- lang_ru;; *);;

south_asia
<- concept_region;
=> nrel_main_idtf:
	[Южная Азия]
	(* <- lang_ru;; *);
	[South Asia]
	(* <- lang_en;; *);
=> nrel_note:
	[Южная Азия — регион происхождения индуизма и буддизма.]
	(* <- lang_ru;; *);;

japanese_archipelago
<- concept_region;
=> nrel_main_idtf:
	[Японский архипелаг]
	(* <- lang_ru;; *);
	[Japanese archipelago]
	(* <- lang_en;; *);
=> nrel_note:
	[Японский архипелаг — регион, с которым связан синтоизм как этническая религия японцев.]
	(* <- lang_ru;; *);;

church_of_the_holy_sepulchre
<- concept_religious_building;
<- concept_church;
=> nrel_main_idtf:
	[Храм Гроба Господня]
	(* <- lang_ru;; *);
	[Church of the Holy Sepulchre]
	(* <- lang_en;; *);
=> nrel_note:
	[Храм Гроба Господня в Иерусалиме — церковь на месте, которое христианское предание считает местом распятия и погребения Иисуса Христа.]
	(* <- lang_ru;; *);
=> nrel_located_in: jerusalem;;

masjid_al_haram
<- concept_religious_building;
<- concept_mosque;
=> nrel_main_idtf:
	[Заповедная мечеть]
	(* <- lang_ru;; *);
	[Masjid al-Haram]
	(* <- lang_en;; *);
=> nrel_note:
	[Аль-Масджид аль-Харам — мечеть в Мекке, окружающая Каабу. К ней совершается хадж.]
	(* <- lang_ru;; *);
=> nrel_located_in: mecca;;

hurva_synagogue
<- concept_religious_building;
<- concept_synagogue;
=> nrel_main_idtf:
	[синагога Хурва]
	(* <- lang_ru;; *);
	[Hurva Synagogue]
	(* <- lang_en;; *);
=> nrel_note:
	[Синагога Хурва — иудейское культовое сооружение в Еврейском квартале Старого города Иерусалима.]
	(* <- lang_ru;; *);
=> nrel_located_in: jerusalem;;

kashi_vishwanath_temple
<- concept_religious_building;
<- concept_temple;
=> nrel_main_idtf:
	[храм Каши Вишванатх]
	(* <- lang_ru;; *);
	[Kashi Vishwanath Temple]
	(* <- lang_en;; *);
=> nrel_note:
	[Храм Каши Вишванатх в Варанаси — один из наиболее почитаемых индуистских храмов Шивы.]
	(* <- lang_ru;; *);
=> nrel_located_in: varanasi;;

mahabodhi_temple
<- concept_religious_building;
<- concept_temple;
=> nrel_main_idtf:
	[храм Махабодхи]
	(* <- lang_ru;; *);
	[Mahabodhi Temple]
	(* <- lang_en;; *);
=> nrel_note:
	[Храм Махабодхи в Бодх-Гае построен у дерева Бодхи, под которым, по преданию, Гаутама достиг пробуждения.]
	(* <- lang_ru;; *);
=> nrel_located_in: bodh_gaya;;

ise_grand_shrine
<- concept_religious_building;
<- concept_temple;
=> nrel_main_idtf:
	[святилище Исэ]
	(* <- lang_ru;; *);
	[Ise Grand Shrine]
	(* <- lang_en;; *);
=> nrel_note:
	[Святилище Исэ — главное синтоистское культовое сооружение, посвящённое Аматэрасу.]
	(* <- lang_ru;; *);
=> nrel_located_in: ise;;
""")

    write(INSTANCES / "holidays_rites_people.scs", """
christmas
<- concept_religious_holiday;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Рождество]
	(* <- lang_ru;; *);
	[Christmas]
	(* <- lang_en;; *);
=> nrel_note:
	[Рождество — христианский праздник рождения Иисуса Христа.]
	(* <- lang_ru;; *);
=> nrel_celebrated_by: christianity;;

easter
<- concept_religious_holiday;
=> nrel_main_idtf:
	[Пасха]
	(* <- lang_ru;; *);
	[Easter]
	(* <- lang_en;; *);
=> nrel_note:
	[Пасха — христианский праздник воскресения Иисуса Христа и центральное событие церковного года.]
	(* <- lang_ru;; *);
=> nrel_celebrated_by: christianity;;

eid_al_fitr
<- concept_religious_holiday;
=> nrel_main_idtf:
	[Ураза-байрам]
	(* <- lang_ru;; *);
	[Eid al-Fitr]
	(* <- lang_en;; *);
=> nrel_note:
	[Ураза-байрам — исламский праздник разговения, завершающий месяц поста Рамадан.]
	(* <- lang_ru;; *);
=> nrel_celebrated_by: islam;;

hanukkah
<- concept_religious_holiday;
=> nrel_main_idtf:
	[Ханука]
	(* <- lang_ru;; *);
	[Hanukkah]
	(* <- lang_en;; *);
=> nrel_note:
	[Ханука — иудейский праздник в память об освящении Второго храма во II веке до нашей эры.]
	(* <- lang_ru;; *);
=> nrel_celebrated_by: judaism;;

vesak
<- concept_religious_holiday;
=> nrel_main_idtf:
	[Весак]
	(* <- lang_ru;; *);
	[Vesak]
	(* <- lang_en;; *);
=> nrel_note:
	[Весак — буддийский праздник, в который вспоминают рождение, пробуждение и уход Гаутамы Будды.]
	(* <- lang_ru;; *);
=> nrel_celebrated_by: buddhism;;

diwali
<- concept_religious_holiday;
=> nrel_main_idtf:
	[Дивали]
	(* <- lang_ru;; *);
	[Diwali]
	(* <- lang_en;; *);
=> nrel_note:
	[Дивали — индуистский праздник огней, связанный с победой света над тьмой.]
	(* <- lang_ru;; *);
=> nrel_celebrated_by: hinduism;;

hatsumode
<- concept_religious_holiday;
=> nrel_main_idtf:
	[хацумодэ]
	(* <- lang_ru;; *);
	[Hatsumode]
	(* <- lang_en;; *);
=> nrel_note:
	[Хацумодэ — первое в новом году посещение синтоистского святилища.]
	(* <- lang_ru;; *);
=> nrel_celebrated_by: shinto;;

baptism
<- concept_religious_rite;
=> nrel_main_idtf:
	[крещение]
	(* <- lang_ru;; *);
	[baptism]
	(* <- lang_en;; *);
=> nrel_note:
	[Крещение — христианский обряд вхождения в церковь, совершаемый водой во имя Отца, Сына и Святого Духа.]
	(* <- lang_ru;; *);
=> nrel_rite_of: christianity;;

salat
<- concept_religious_rite;
=> nrel_main_idtf:
	[намаз]
	(* <- lang_ru;; *);
	[salat]
	(* <- lang_en;; *);
=> nrel_note:
	[Намаз — обязательная пятикратная молитва в исламе, которую совершают лицом к Мекке.]
	(* <- lang_ru;; *);
=> nrel_rite_of: islam;;

puja
<- concept_religious_rite;
=> nrel_main_idtf:
	[пуджа]
	(* <- lang_ru;; *);
	[puja]
	(* <- lang_en;; *);
=> nrel_note:
	[Пуджа — индуистский обряд почитания божества с подношением света, воды, цветов и пищи.]
	(* <- lang_ru;; *);
=> nrel_rite_of: hinduism;;

hajj
<- concept_religious_rite;
<- concept_pilgrimage;
<- concept_wit_entity;
=> nrel_main_idtf:
	[хадж]
	(* <- lang_ru;; *);
	[Hajj]
	(* <- lang_en;; *);
=> nrel_note:
	[Хадж — обязательное для способного мусульманина паломничество к Заповедной мечети в Мекке.]
	(* <- lang_ru;; *);
=> nrel_rite_of: islam;;

jesus_christ
<- concept_religious_figure;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Иисус Христос]
	(* <- lang_ru;; *);
	[Jesus Christ]
	(* <- lang_en;; *);
=> nrel_note:
	[Иисус Христос — центральная фигура христианства. Евангелия описывают его проповедь в Галилее и Иудее, казнь и воскресение.]
	(* <- lang_ru;; *);;

muhammad
<- concept_religious_figure;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Мухаммад]
	(* <- lang_ru;; *);
	[Muhammad]
	(* <- lang_en;; *);
=> nrel_note:
	[Мухаммад — пророк ислама. Мусульманская традиция считает его получившим Коран и создавшим общину в Мекке и Медине.]
	(* <- lang_ru;; *);;

siddhartha_gautama
<- concept_religious_figure;
<- concept_wit_entity;
=> nrel_main_idtf:
	[Сиддхартха Гаутама]
	(* <- lang_ru;; *);
	[Siddhartha Gautama]
	(* <- lang_en;; *);
=> nrel_note:
	[Сиддхартха Гаутама, Будда Шакьямуни, — учитель, с пробуждением которого буддийская традиция связывает начало своей Дхармы.]
	(* <- lang_ru;; *);;

moses
<- concept_religious_figure;
=> nrel_main_idtf:
	[Моисей]
	(* <- lang_ru;; *);
	[Moses]
	(* <- lang_en;; *);
=> nrel_note:
	[Моисей — фигура иудейского предания, с которой связан Исход и дарование Торы. Отдельное отношение «основатель» для иудаизма в этом фрагменте не задано: традиция древнее одного лица.]
	(* <- lang_ru;; *);;

orthodox_priest
<- concept_clergy;
=> nrel_main_idtf:
	[православный священник]
	(* <- lang_ru;; *);
	[Orthodox priest]
	(* <- lang_en;; *);
=> nrel_note:
	[Православный священник — служитель православной церкви, совершающий литургию и таинства.]
	(* <- lang_ru;; *);
=> nrel_serves_in: christianity;;

imam
<- concept_clergy;
=> nrel_main_idtf:
	[имам]
	(* <- lang_ru;; *);
	[imam]
	(* <- lang_en;; *);
=> nrel_note:
	[Имам в повседневном суннитском словоупотреблении — человек, который возглавляет совместную молитву. В шиизме так называют и духовного руководителя общины.]
	(* <- lang_ru;; *);
=> nrel_serves_in: islam;;

rabbi
<- concept_clergy;
=> nrel_main_idtf:
	[раввин]
	(* <- lang_ru;; *);
	[rabbi]
	(* <- lang_en;; *);
=> nrel_note:
	[Раввин — учитель иудейской общины, получивший право толковать Закон. Он не является священником Храма.]
	(* <- lang_ru;; *);
=> nrel_serves_in: judaism;;

brahmin
<- concept_clergy;
=> nrel_main_idtf:
	[брахман]
	(* <- lang_ru;; *);
	[Brahmin]
	(* <- lang_en;; *);
=> nrel_note:
	[Брахман — член жреческого сословия индуизма, хранитель ведийского ритуала и знания.]
	(* <- lang_ru;; *);
=> nrel_serves_in: hinduism;;

bhikkhu
<- concept_clergy;
=> nrel_main_idtf:
	[бхиккху]
	(* <- lang_ru;; *);
	[bhikkhu]
	(* <- lang_en;; *);
=> nrel_note:
	[Бхиккху — полностью посвящённый буддийский монашествующий, живущий по уставу Винаи.]
	(* <- lang_ru;; *);
=> nrel_serves_in: buddhism;;

kannushi
<- concept_clergy;
=> nrel_main_idtf:
	[каннуси]
	(* <- lang_ru;; *);
	[kannushi]
	(* <- lang_en;; *);
=> nrel_note:
	[Каннуси — синтоистский священнослужитель, который проводит обряды в святилище.]
	(* <- lang_ru;; *);
=> nrel_serves_in: shinto;;
""")

    note_re = re.compile(r"(=> nrel_note:\n\t\[)(.*?)(\])", re.S)
    for path in ROOT.rglob("*.scs"):
        text = path.read_text(encoding="utf-8")
        cleaned = note_re.sub(lambda m: m.group(1) + m.group(2).rstrip(" .") + m.group(3), text)
        if cleaned != text:
            path.write_text(cleaned, encoding="utf-8", newline="\n")
    print(f"classes={len(CLASSES)} relations={len(RELATION_SPECS)} total={len(CLASSES)+len(RELATION_SPECS)}")
    removed = remove_question_rules()
    print(f"removed_question_rules={removed}")
    print(ROOT)


def remove_question_rules() -> bool:
    """Drop exact-text classification rules.

    Those rules do not match a live message and make every question wait on
    inference. The same questions are classified in the Python agent instead.
    """
    target = ROOT / "rules" / "classify_religion_questions.scs"
    if target.exists():
        target.unlink()
        return True
    return False


if __name__ == "__main__":
    main()
