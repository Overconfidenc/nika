# -*- coding: utf-8 -*-
"""Ask Nika through sc-memory and print the reply text."""
import os
import sys
import time

from sc_client.client import (
    connect,
    generate_elements,
    get_link_content,
    resolve_keynodes,
    search_by_template,
)
from sc_client.constants import sc_type
from sc_client.models import ScConstruction, ScIdtfResolveParams, ScLinkContent, ScLinkContentType, ScTemplate


def resolve(name, node_type):
    addr = resolve_keynodes(ScIdtfResolveParams(idtf=name, type=node_type))[0]
    if not addr.is_valid():
        raise SystemExit("missing keynode " + name)
    return addr


def ensure_dialog():
    user_class = resolve("concept_user", sc_type.CONST_NODE_CLASS)
    dialog_class = resolve("concept_dialogue", sc_type.CONST_NODE_CLASS)
    participant = resolve("rrel_dialog_participant", sc_type.CONST_NODE_ROLE)
    found = ScTemplate()
    found.triple(user_class, sc_type.VAR_PERM_POS_ARC, (sc_type.VAR_NODE, "user"))
    users = search_by_template(found)
    if users:
        user = users[0].get("user")
    else:
        made = ScConstruction()
        made.generate_node(sc_type.CONST_NODE, "user")
        made.generate_connector(sc_type.CONST_PERM_POS_ARC, user_class, "user")
        user = generate_elements(made)[0]
    found_dialog = ScTemplate()
    found_dialog.triple(dialog_class, sc_type.VAR_PERM_POS_ARC, (sc_type.VAR_NODE, "dialog"))
    found_dialog.quintuple(
        "dialog",
        sc_type.VAR_PERM_POS_ARC,
        user,
        sc_type.VAR_PERM_POS_ARC,
        participant,
    )
    dialogs = search_by_template(found_dialog)
    if dialogs:
        return dialogs[0].get("dialog"), user
    made = ScConstruction()
    made.generate_node(sc_type.CONST_NODE, "dialog")
    made.generate_connector(sc_type.CONST_PERM_POS_ARC, dialog_class, "dialog")
    made.generate_connector(sc_type.CONST_PERM_POS_ARC, "dialog", user, "part")
    made.generate_connector(sc_type.CONST_PERM_POS_ARC, participant, "part")
    dialog = generate_elements(made)[0]
    return dialog, user


def ask(question, dialog, user, keys, timeout):
    constr = ScConstruction()
    constr.generate_node(sc_type.CONST_NODE, "action")
    constr.generate_link(
        sc_type.CONST_NODE_LINK,
        ScLinkContent(question, ScLinkContentType.STRING),
        "link",
    )
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, keys["action"], "action")
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, keys["reply"], "action")
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, "action", "link", "to_link")
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, keys["rrel_1"], "to_link")
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, "action", dialog, "to_dialog")
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, keys["rrel_2"], "to_dialog")
    constr.generate_connector(sc_type.CONST_COMMON_ARC, "action", user, "authors")
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, keys["authors"], "authors")
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, keys["text_file"], "link")
    constr.generate_connector(sc_type.CONST_PERM_POS_ARC, keys["lang_ru"], "link")
    addrs = generate_elements(constr)
    action = addrs[0]
    started = ScConstruction()
    started.generate_connector(sc_type.CONST_PERM_POS_ARC, keys["initiated"], action)
    generate_elements(started)

    deadline = time.time() + timeout
    finished = ScTemplate()
    finished.triple(keys["finished"], sc_type.VAR_PERM_POS_ARC, action)
    while time.time() < deadline:
        if search_by_template(finished):
            break
        time.sleep(0.4)
    else:
        return "TIMEOUT"

    last = ScTemplate()
    last.quintuple(
        dialog,
        sc_type.VAR_PERM_POS_ARC,
        (sc_type.VAR_NODE, "last"),
        sc_type.VAR_PERM_POS_ARC,
        keys["rrel_last"],
    )
    found = search_by_template(last)
    if not found:
        return "NO_LAST"
    text = ScTemplate()
    text.quintuple(
        (sc_type.VAR_NODE, "message"),
        sc_type.VAR_COMMON_ARC,
        found[0].get("last"),
        sc_type.VAR_PERM_POS_ARC,
        keys["translation"],
    )
    text.triple("message", sc_type.VAR_PERM_POS_ARC, (sc_type.VAR_NODE_LINK, "link"))
    messages = search_by_template(text)
    if not messages:
        return "NO_TEXT"
    parts = []
    for item in messages:
        content = get_link_content(item.get("link"))[0].data
        if content != question and content not in parts:
            parts.append(str(content))
    return " | ".join(parts) if parts else "EMPTY"


def main():
    questions = [line.strip() for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
    timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 25
    connect("ws://problem-solver:8090")
    keys = {
        "action": resolve("action", sc_type.CONST_NODE_CLASS),
        "reply": resolve("action_reply_to_message", sc_type.CONST_NODE_CLASS),
        "initiated": resolve("action_initiated", sc_type.CONST_NODE_CLASS),
        "finished": resolve("action_finished", sc_type.CONST_NODE_CLASS),
        "rrel_1": resolve("rrel_1", sc_type.CONST_NODE_ROLE),
        "rrel_2": resolve("rrel_2", sc_type.CONST_NODE_ROLE),
        "authors": resolve("nrel_authors", sc_type.CONST_NODE_NON_ROLE),
        "text_file": resolve("concept_text_file", sc_type.CONST_NODE_CLASS),
        "lang_ru": resolve("lang_ru", sc_type.CONST_NODE_CLASS),
        "rrel_last": resolve("rrel_last", sc_type.CONST_NODE_ROLE),
        "translation": resolve("nrel_sc_text_translation", sc_type.CONST_NODE_NON_ROLE),
    }
    dialog, user = ensure_dialog()
    for question in questions:
        started = time.time()
        answer = ask(question, dialog, user, keys, timeout).replace("\n", " ")
        print(f"{time.time() - started:.1f}\t{question}\t{answer}", flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
