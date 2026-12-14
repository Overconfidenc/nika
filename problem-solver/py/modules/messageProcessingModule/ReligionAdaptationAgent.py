"""Immerse a local JSON fragment and infer denomination facts already stored in the KB.

The message processing program initiates ``action_show_weather`` for a user message
before the standard reply. This procedure runs on that same step when the message
text is the adaptation command. It does not finish the action: the weather agent
still owns the action status, and the standard reply builds the visible phrase.
"""

import json
import logging
from pathlib import Path

import requests
from sc_client.constants import sc_type
from sc_client.models import ScAddr, ScLinkContentType, ScTemplate
from sc_client.client import search_by_template

from sc_kpm import ScKeynodes
from sc_kpm.utils import (
    check_connector,
    generate_connector,
    generate_link,
    get_element_system_identifier,
)

from .ReligionClassifier import (
    _clear_previous_classification,
    _message_text,
    _russian_main_idtfs,
    reset_identifier_cache,
)

logger = logging.getLogger(__name__)

_SOURCE = Path(__file__).resolve().parent / "data" / "religion_adaptations.json"
_COMMANDS = (
    "адаптируй знания о религиях",
    "адаптируй знания",
)
_RELIGIONS = {
    "islam",
    "christianity",
    "judaism",
    "buddhism",
    "hinduism",
    "shinto",
}
_CLASSES = {
    "concept_denomination",
    "concept_islamic_denomination",
    "concept_christian_denomination",
}
_MARKER = "concept_religion_knowledge_added_by_adaptation"


def adapt_religion_knowledge(message: ScAddr, log: logging.Logger = logger) -> bool:
    text = _normalize(_message_text(message))
    if text not in _COMMANDS:
        return False

    log.info("ReligionAdaptationAgent started")
    try:
        additions = _load_additions()
        immersed, already, inferred, already_inferred, notes = _apply(additions, log)
        report = _report(immersed, already, inferred, already_inferred, notes)
        _attach_report(message, report)
        _clear_previous_classification(message)
        _ensure_member("concept_message", message)
        _ensure_member("concept_message_about_religion_adaptation", message)
        reset_identifier_cache()
    except Exception:
        log.exception("ReligionAdaptationAgent failed")
        return False

    log.info("ReligionAdaptationAgent finished")
    return True


def _normalize(text: str) -> str:
    cleaned = " ".join(text.replace("ё", "е").split()).casefold()
    return cleaned.rstrip("?.!")


def _load_additions():
    raw = _SOURCE.read_bytes()
    encoding = requests.utils.guess_json_utf(raw) or "utf-8"
    data = json.loads(raw.decode(encoding))
    additions = data.get("additions")
    if not isinstance(additions, list) or not additions:
        raise ValueError("religion adaptation file has no additions")
    return additions


def _apply(additions, log: logging.Logger):
    immersed = []
    already = []
    inferred = []
    already_inferred = []
    notes = []
    for item in additions:
        try:
            outcome = _apply_one(item, log)
        except Exception:
            log.exception("ReligionAdaptationAgent skipped one addition")
            notes.append("один фрагмент JSON не погружен: " + str(item.get("system_id", "?")))
            continue
        if outcome is None:
            notes.append("пропущен " + str(item.get("system_id", "?")) + ": нет такой религии или класса в базе")
            continue
        name, is_new, inferred_now, inferred_before = outcome
        (immersed if is_new else already).append(name)
        if inferred_now:
            inferred.append(name + " — " + inferred_now)
        elif inferred_before:
            already_inferred.append(name + " — " + inferred_before)
    return immersed, already, inferred, already_inferred, notes


def _apply_one(item, log: logging.Logger):
    system_id = str(item.get("system_id", "")).strip()
    religion_id = str(item.get("religion_id", "")).strip()
    class_id = str(item.get("class_id", "")).strip()
    name_ru = str(item.get("name_ru", "")).strip()
    name_en = str(item.get("name_en", "")).strip()
    note = str(item.get("note", "")).strip().rstrip(".")
    subdividing_id = str(item.get("subdividing_class_id", "")).strip()
    if not system_id or not name_ru or not note:
        raise ValueError("addition is incomplete")
    if religion_id not in _RELIGIONS or class_id not in _CLASSES:
        return None
    if subdividing_id and subdividing_id not in _CLASSES:
        return None

    religion = _known(religion_id)
    klass = _known(class_id)
    if religion is None or klass is None:
        return None

    node = ScKeynodes.resolve(system_id, sc_type.CONST_NODE)
    is_new = not _russian_main_idtfs(node)
    if is_new:
        _set_link(node, "nrel_main_idtf", name_ru, "lang_ru")
        if name_en:
            _set_link(node, "nrel_main_idtf", name_en, "lang_en")
        log.info("ReligionAdaptationAgent immersed %s", system_id)
    _ensure_member(class_id, node)
    if class_id != "concept_denomination":
        _ensure_member("concept_denomination", node)
    _ensure_member(_MARKER, node)
    _ensure_relation(node, "nrel_denomination_of", religion)
    if subdividing_id:
        _add_to_subdividing(_known(subdividing_id), node)

    scripture = _relation_target(religion, "nrel_has_sacred_text")
    city = _relation_target(religion, "nrel_holy_city")
    new_parts = []
    old_parts = []
    if scripture is not None:
        _collect(
            node, "nrel_adapted_sacred_text", scripture,
            "священный текст " + _name(scripture), new_parts, old_parts,
        )
    if city is not None:
        _collect(
            node, "nrel_adapted_holy_city", city,
            "священный город " + _name(city), new_parts, old_parts,
        )
    if is_new:
        learned = new_parts or old_parts
        note_text = note
        if learned:
            note_text += ". По знаниям о традиции " + _name(religion) + " выведены " + ", ".join(learned)
        _set_link(node, "nrel_note", note_text, "lang_ru")
    return _name(node), is_new, ", ".join(new_parts), ", ".join(old_parts)


def _known(system_id: str):
    node = ScKeynodes.resolve(system_id, sc_type.CONST_NODE)
    if not node.is_valid() or not _russian_main_idtfs(node):
        return None
    return node


def _collect(src, relation_id, target, label, new_parts, old_parts):
    relation = ScKeynodes.resolve(relation_id, sc_type.CONST_NODE_NON_ROLE)
    if _has_relation(src, relation, target):
        old_parts.append(label)
        return
    _ensure_relation(src, relation_id, target)
    new_parts.append(label)


def _has_relation(src: ScAddr, relation: ScAddr, target: ScAddr) -> bool:
    template = ScTemplate()
    template.quintuple(
        src,
        sc_type.VAR_COMMON_ARC,
        target,
        sc_type.VAR_PERM_POS_ARC,
        relation,
    )
    return bool(search_by_template(template))


def _ensure_relation(src: ScAddr, relation_id: str, target: ScAddr) -> None:
    relation = ScKeynodes.resolve(relation_id, sc_type.CONST_NODE_NON_ROLE)
    if _has_relation(src, relation, target):
        return
    edge = generate_connector(sc_type.CONST_COMMON_ARC, src, target)
    generate_connector(sc_type.CONST_PERM_POS_ARC, relation, edge)


def _ensure_member(class_id: str, node: ScAddr) -> None:
    klass = ScKeynodes.resolve(class_id, sc_type.CONST_NODE_CLASS)
    if check_connector(sc_type.VAR_PERM_POS_ARC, klass, node):
        return
    generate_connector(sc_type.CONST_PERM_POS_ARC, klass, node)


def _set_link(node: ScAddr, relation_id: str, text: str, lang_id: str) -> None:
    relation = ScKeynodes.resolve(relation_id, sc_type.CONST_NODE_NON_ROLE)
    lang = ScKeynodes.resolve(lang_id, sc_type.CONST_NODE_CLASS)
    link = generate_link(text, ScLinkContentType.STRING, link_type=sc_type.CONST_NODE_LINK)
    edge = generate_connector(sc_type.CONST_COMMON_ARC, node, link)
    generate_connector(sc_type.CONST_PERM_POS_ARC, relation, edge)
    generate_connector(sc_type.CONST_PERM_POS_ARC, lang, link)


def _add_to_subdividing(class_node, member: ScAddr) -> None:
    if class_node is None:
        return
    relation = ScKeynodes.resolve("nrel_subdividing", sc_type.CONST_NODE_NON_ROLE)
    template = ScTemplate()
    template.quintuple(
        (sc_type.VAR_NODE, "parts"),
        sc_type.VAR_COMMON_ARC,
        class_node,
        sc_type.VAR_PERM_POS_ARC,
        relation,
    )
    found = search_by_template(template)
    if not found:
        return
    parts = found[0].get("parts")
    if check_connector(sc_type.VAR_PERM_POS_ARC, parts, member):
        return
    generate_connector(sc_type.CONST_PERM_POS_ARC, parts, member)


def _relation_target(src: ScAddr, relation_id: str):
    relation = ScKeynodes.resolve(relation_id, sc_type.CONST_NODE_NON_ROLE)
    template = ScTemplate()
    template.quintuple(
        src,
        sc_type.VAR_COMMON_ARC,
        (sc_type.VAR_NODE, "target"),
        sc_type.VAR_PERM_POS_ARC,
        relation,
    )
    found = search_by_template(template)
    if not found:
        return None
    return found[0].get("target")


def _name(node: ScAddr) -> str:
    names = _russian_main_idtfs(node)
    if names:
        return names[0]
    system_id = get_element_system_identifier(node)
    return system_id or "элемент"


def _report(immersed, already, inferred, already_inferred, notes) -> str:
    def join(items):
        return "; ".join(items) if items else "нет"

    sentences = [
        "Погружены новые знания: " + join(immersed) + ".",
        "Уже были в базе: " + join(already) + ".",
        "Выведены новые связи: " + join(inferred) + ".",
        "Связи уже были выведены ранее: " + join(already_inferred) + ".",
    ]
    if notes:
        sentences.append("Замечания: " + "; ".join(notes) + ".")
    return " ".join(sentences)


def _attach_report(message: ScAddr, report: str) -> None:
    relation = ScKeynodes.resolve("nrel_adaptation_report", sc_type.CONST_NODE_NON_ROLE)
    lang = ScKeynodes.resolve("lang_ru", sc_type.CONST_NODE_CLASS)
    link = generate_link(report, ScLinkContentType.STRING, link_type=sc_type.CONST_NODE_LINK)
    edge = generate_connector(sc_type.CONST_COMMON_ARC, message, link)
    generate_connector(sc_type.CONST_PERM_POS_ARC, relation, edge)
    generate_connector(sc_type.CONST_PERM_POS_ARC, lang, link)
