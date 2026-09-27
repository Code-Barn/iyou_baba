"""
SVG Sanitizer for iyou_baba.
Safely parses SVG documents and strips executable scripts, event handlers,
and malicious hyperlinks using defusedxml.
"""

from __future__ import annotations

import re
from xml.dom import minidom

from defusedxml.minidom import parseString

DANGEROUS_TAGS = {
    "script",
    "iframe",
    "object",
    "embed",
    "applet",
    "foreignobject",
    "meta",
    "link",
}

DANGEROUS_URI_PATTERNS = [
    re.compile(r"^\s*javascript:", re.IGNORECASE),
    re.compile(r"^\s*vbscript:", re.IGNORECASE),
    re.compile(r"^\s*data:(?!image\/)", re.IGNORECASE),
]


def sanitize_svg(raw_content: bytes | str) -> str:
    """
    Sanitize SVG markup by stripping dangerous tags, event handler attributes,
    and malicious URI schemes. Returns clean serialized SVG string.
    """
    if isinstance(raw_content, str):
        content_bytes = raw_content.encode("utf-8")
    else:
        content_bytes = raw_content

    # Parse with defusedxml to prevent XML Entity Expansion / Billion Laughs attacks
    dom = parseString(content_bytes)

    # 1. Remove dangerous elements
    for tag_name in DANGEROUS_TAGS:
        elements = dom.getElementsByTagName(tag_name)
        # Iterate in reverse or copy list to safely remove
        for el in list(elements):
            if el.parentNode:
                el.parentNode.removeChild(el)

    # 2. Clean attributes across all remaining elements
    def clean_element(element):
        if element.nodeType == minidom.Node.ELEMENT_NODE:
            attrs_to_remove = []
            for attr_name, attr_value in list(element.attributes.items()):
                attr_name_lower = attr_name.lower()

                # Remove inline event handlers (e.g. onclick, onload, onerror)
                if attr_name_lower.startswith("on"):
                    attrs_to_remove.append(attr_name)
                    continue

                # Remove dangerous href / xlink:href targets
                if "href" in attr_name_lower:
                    for pattern in DANGEROUS_URI_PATTERNS:
                        if pattern.search(attr_value):
                            attrs_to_remove.append(attr_name)
                            break

            for attr in attrs_to_remove:
                element.removeAttribute(attr)

        for child in list(element.childNodes):
            if child.nodeType == minidom.Node.ELEMENT_NODE:
                clean_element(child)

    if dom.documentElement:
        clean_element(dom.documentElement)

    # Serialize sanitized document
    sanitized_xml = dom.toxml()
    # defusedxml parseString may insert <?xml version="1.0" ?> prefix, which is fine
    return sanitized_xml
