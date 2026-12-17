import re

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder, PromptTemplate

from ..base_backend import BaseBackend
from ...registry.utils import replace_identifiers


class LangChainBackend(BaseBackend):
    PATTERN = re.compile(
        r"(?m)^\\(?P<role>system|human|ai)\n"
        r"|^\\placeholder\{(?P<placeholder>[a-zA-Z_][a-zA-Z0-9_]*)\}\n"
    )

    def __init__(self, path):
        super().__init__(path + "/prompts", extensions=[".prompt", ".chat"])

    @property
    def _is_read_only(self):
        return True

    def execute(self, query_name, identifiers=None, **vars):
        query, extension = self.query_registry.load(query_name)

        if identifiers is not None:
            if extension == "chat":
                parts = re.split(
                    r"(\\placeholder\{[a-zA-Z_][a-zA-Z0-9_]*\})", query
                )
                query = "".join(
                    part
                    if part.startswith("\\placeholder{")
                    else replace_identifiers(
                        self.query_registry.IDENTIFIER_PATTERN, part, identifiers
                    )
                    for part in parts
                )
            else:
                query = replace_identifiers(
                    self.query_registry.IDENTIFIER_PATTERN, query, identifiers
                )
            return query

        if extension == "prompt":
            return PromptTemplate.from_template(query)

        return self._return_chat_prompt(query)

    def _return_chat_prompt(self, query):
        matches = list(self.PATTERN.finditer(query))

        if not matches:
            raise ValueError("No message markers found.")

        if query[: matches[0].start()].strip():
            raise ValueError("Text found outside a message.")

        messages = []

        for i, match in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(query)

            role = match.group("role")
            placeholder = match.group("placeholder")

            if placeholder:
                messages.append(MessagesPlaceholder(variable_name=placeholder))
            else:
                content = query[match.end() : end].strip()
                messages.append((role, content))

        return ChatPromptTemplate.from_messages(messages)
