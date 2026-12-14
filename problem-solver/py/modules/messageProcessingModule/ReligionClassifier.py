"""Classify religion questions that the shared Wit.ai model does not extract.

The dialogue answers «Что такое …» from ``nrel_note`` and «Каким бывает …» from
``nrel_subdividing``, but only after the message is a member of the matching
message class and points at the entity with ``rrel_entity``. Wit.ai misses or
truncates many Russian identifiers of this subject domain, and the exact-text
inference rules do not match a live message. This step runs after that
classification and before the standard reply.
"""

import logging

from sc_client.constants import sc_type
from sc_client.models import ScAddr, ScTemplate
from sc_client.client import search_by_template

from sc_kpm import ScKeynodes
from sc_kpm.utils import (
    check_connector,
    erase_connectors,
    generate_connector,
    get_link_content_data,
)

logger = logging.getLogger(__name__)

_IDENTIFIERS = None

_QUESTION_FORMS = (
    ("На что декомпозируется ", "concept_message_about_subdividing"),
    ("На что разбивается ", "concept_message_about_subdividing"),
    ("Каким бывает ", "concept_message_about_subdividing"),
    ("Кто такая ", "concept_message_about_entity"),
    ("Кто такой ", "concept_message_about_entity"),
    ("Что такое ", "concept_message_about_entity"),
)

_CLASSES_TO_CLEAR = (
    "concept_not_classified_by_intent_message",
    "concept_not_classified_by_trait_message",
    "concept_message_about_entity",
    "concept_message_about_subdividing",
    "concept_misunderstanding_message",
)


def reset_identifier_cache():
    """Drop the in-process name index after the adaptation agent adds entities."""
    global _IDENTIFIERS
    _IDENTIFIERS = None


def classify_religion_question(message: ScAddr, log: logging.Logger = logger) -> bool:
    text = _message_text(message)
    if not text:
        return False
    kind, entity = _match(text)
    if entity is None:
        return False

    _clear_previous_classification(message)
    message_class = ScKeynodes.resolve(kind, sc_type.CONST_NODE_CLASS)
    rrel_entity = ScKeynodes.resolve("rrel_entity", sc_type.CONST_NODE_ROLE)
    if not message_class.is_valid() or not rrel_entity.is_valid():
        log.warning("Religion classifier: message class or rrel_entity is missing")
        return False

    generate_connector(sc_type.CONST_PERM_POS_ARC, message_class, message)
    entity_edge = generate_connector(sc_type.CONST_PERM_POS_ARC, message, entity)
    generate_connector(sc_type.CONST_PERM_POS_ARC, rrel_entity, entity_edge)
    log.info("Religion classifier: %s -> %s", text, kind)
    return True


def _match(text: str):
    normalized = " ".join(text.replace("\u00a0", " ").split())
    if normalized.endswith("?"):
        normalized = normalized[:-1].rstrip()
    folded = normalized.casefold()
    identifiers = _religion_identifiers()
    for prefix, kind in _QUESTION_FORMS:
        prefix_folded = prefix.casefold()
        if not folded.startswith(prefix_folded):
            continue
        name = folded[len(prefix_folded):].strip()
        entity = identifiers.get(name)
        if entity is not None:
            return kind, entity
    return None, None


def _religion_identifiers():
    global _IDENTIFIERS
    if _IDENTIFIERS is not None:
        return _IDENTIFIERS

    mapping = {}
    try:
        for node in _religion_nodes():
            for name in _russian_main_idtfs(node):
                mapping.setdefault(name.casefold(), node)
    except Exception:
        logger.exception("Religion classifier: identifier index was not built")
        mapping = {}
    _IDENTIFIERS = mapping
    logger.info("Religion classifier indexed %s identifiers", len(mapping))
    return mapping


def _religion_nodes():
    section = ScKeynodes.resolve("section_subject_domain_of_religion", sc_type.CONST_NODE)
    rrel_key = ScKeynodes.resolve("rrel_key_sc_element", sc_type.CONST_NODE_ROLE)
    if not section.is_valid() or not rrel_key.is_valid():
        return []

    key_template = ScTemplate()
    key_template.quintuple(
        section,
        sc_type.VAR_PERM_POS_ARC,
        (sc_type.VAR_NODE, "element"),
        sc_type.VAR_PERM_POS_ARC,
        rrel_key,
    )
    nodes = {}
    for result in search_by_template(key_template):
        element = result.get("element")
        nodes[element.value] = element

    members = {}
    for element in list(nodes.values()):
        member_template = ScTemplate()
        member_template.triple(
            element,
            sc_type.VAR_PERM_POS_ARC,
            (sc_type.VAR_NODE, "member"),
        )
        for result in search_by_template(member_template):
            member = result.get("member")
            members[member.value] = member
    nodes.update(members)
    return list(nodes.values())


def _russian_main_idtfs(node: ScAddr):
    nrel_main_idtf = ScKeynodes.resolve("nrel_main_idtf", sc_type.CONST_NODE_NON_ROLE)
    lang_ru = ScKeynodes.resolve("lang_ru", sc_type.CONST_NODE_CLASS)
    template = ScTemplate()
    template.quintuple(
        node,
        sc_type.VAR_COMMON_ARC,
        (sc_type.VAR_NODE_LINK, "link"),
        sc_type.VAR_PERM_POS_ARC,
        nrel_main_idtf,
    )
    template.triple(lang_ru, sc_type.VAR_PERM_POS_ARC, "link")
    names = []
    for result in search_by_template(template):
        names.append(str(get_link_content_data(result.get("link"))).strip())
    return [name for name in names if name]


def _message_text(message: ScAddr):
    nrel_translation = ScKeynodes.resolve("nrel_sc_text_translation", sc_type.CONST_NODE_NON_ROLE)
    lang_ru = ScKeynodes.resolve("lang_ru", sc_type.CONST_NODE_CLASS)
    template = ScTemplate()
    template.quintuple(
        (sc_type.VAR_NODE, "translation"),
        sc_type.VAR_COMMON_ARC,
        message,
        sc_type.VAR_PERM_POS_ARC,
        nrel_translation,
    )
    template.triple(
        "translation",
        sc_type.VAR_PERM_POS_ARC,
        (sc_type.VAR_NODE_LINK, "link"),
    )
    template.triple(lang_ru, sc_type.VAR_PERM_POS_ARC, "link")
    results = search_by_template(template)
    if not results:
        return ""
    return str(get_link_content_data(results[0].get("link"))).strip()


def _clear_previous_classification(message: ScAddr):
    for class_id in _CLASSES_TO_CLEAR:
        message_class = ScKeynodes.resolve(class_id, sc_type.CONST_NODE_CLASS)
        if message_class.is_valid() and check_connector(
            sc_type.VAR_PERM_POS_ARC, message_class, message
        ):
            erase_connectors(message_class, message, sc_type.VAR_PERM_POS_ARC)

    rrel_entity = ScKeynodes.resolve("rrel_entity", sc_type.CONST_NODE_ROLE)
    if not rrel_entity.is_valid():
        return
    template = ScTemplate()
    template.quintuple(
        message,
        (sc_type.VAR_PERM_POS_ARC, "edge"),
        (sc_type.VAR, "entity"),
        sc_type.VAR_PERM_POS_ARC,
        rrel_entity,
    )
    found = list(search_by_template(template))
    for result in found:
        erase_connectors(rrel_entity, result.get("edge"), sc_type.VAR_PERM_POS_ARC)
        erase_connectors(message, result.get("entity"), sc_type.VAR_PERM_POS_ARC)
