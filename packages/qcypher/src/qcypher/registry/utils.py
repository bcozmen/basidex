def normalize_extensions(extensions):
    if isinstance(extensions, str):
        extensions = [extensions]
    return [ext.removeprefix(".") for ext in extensions]


def replace_identifiers(pattern, query, identifiers):
    def _replace_identifier(match):
        identifier = match.group(1)
        if identifier not in identifiers:
            raise ValueError(f"Identifier '{identifier}' not provided for query replacement.")
        return identifiers[identifier]

    return pattern.sub(_replace_identifier, query)
