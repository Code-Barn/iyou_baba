"""
SVG Sanitizer for iyou_baba.
Safely parses SVG documents, strips executable tags (<script>, <foreignObject>, etc.),
purges event handlers, strips external URI beacons, clamps extreme dimensions,
and enforces a 512KB payload ceiling using ElementTree and defusedxml.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from defusedxml.ElementTree import fromstring as defused_fromstring
from django.core.exceptions import ValidationError

MAX_SVG_SIZE_BYTES = 512 * 1024  # 512 KB
MAX_SVG_DIMENSION = 4096

DANGEROUS_TAGS = {
    "script",
    "foreignobject",
    "iframe",
    "object",
    "embed",
    "link",
    "applet",
    "meta",
}

DANGEROUS_URI_PATTERNS = [
    re.compile(r"^\s*javascript:", re.IGNORECASE),
    re.compile(r"^\s*vbscript:", re.IGNORECASE),
    re.compile(r"^\s*data:(?!image\/)", re.IGNORECASE),
]

EXTERNAL_URI_PATTERN = re.compile(r"^\s*(https?:|ftp:|//)", re.IGNORECASE)

# Register common SVG namespaces to avoid ns0: prefixes during re-serialization
ET.register_namespace("", "http://www.w3.org/2000/svg")
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def _clamp_dimension_attr(val: str, max_val: int = MAX_SVG_DIMENSION) -> str:
    """Clamp extreme dimension attributes to prevent vector bomb DoS."""
    match = re.match(r"^([0-9]+(?:\.[0-9]+)?)(.*)$", str(val).strip())
    if match:
        num = float(match.group(1))
        unit = match.group(2)
        if num > max_val:
            return f"{max_val}{unit}"
    return str(val)


def sanitize_svg(raw_content: bytes | str) -> str:
    """
    Sanitize SVG markup by stripping dangerous tags, event handler attributes,
    and external URI scheme beacons. Clamps dimensions and enforces 512KB payload limit.
    Raises ValidationError on invalid XML or oversized payload.
    Returns cleaned serialized SVG UTF-8 string.
    """
    if isinstance(raw_content, str):
        content_bytes = raw_content.encode("utf-8")
    else:
        content_bytes = raw_content

    if not content_bytes or not content_bytes.strip():
        raise ValidationError("SVG content cannot be empty.")

    # 1. Payload size constraint (512KB limit)
    if len(content_bytes) > MAX_SVG_SIZE_BYTES:
        raise ValidationError(
            f"SVG payload exceeds maximum allowed size of 512KB ({len(content_bytes)} bytes)."
        )

    # 2. Secure XML parsing via defusedxml
    try:
        root = defused_fromstring(content_bytes)
    except Exception as exc:
        raise ValidationError(f"Invalid or malformed SVG XML: {exc}") from exc

    # Ensure root element is svg
    root_tag = root.tag.lower().split("}")[-1] if isinstance(root.tag, str) else ""
    if root_tag in DANGEROUS_TAGS:
        raise ValidationError("Root element cannot be an executable or dangerous tag.")
    if root_tag != "svg":
        raise ValidationError(f"Root element must be <svg>, got <{root_tag}>.")

    # 3. Strip dangerous elements recursively
    def strip_dangerous_children(parent: ET.Element) -> None:
        for child in list(parent):
            tag = child.tag.lower().split("}")[-1] if isinstance(child.tag, str) else ""
            if tag in DANGEROUS_TAGS or any(tag.endswith(t) for t in DANGEROUS_TAGS):
                parent.remove(child)
            else:
                strip_dangerous_children(child)

    strip_dangerous_children(root)

    # 4. Clean attributes on all remaining elements
    def clean_attributes(element: ET.Element) -> None:
        attrs_to_remove = []
        for attr, val in list(element.attrib.items()):
            attr_lower = attr.lower().split("}")[-1]
            val_str = str(val).strip()

            # Strip inline event handlers (onload, onclick, onerror, etc.)
            if attr_lower.startswith("on"):
                attrs_to_remove.append(attr)
                continue

            # Strip javascript:, vbscript:, non-image data URIs
            if any(pat.search(val_str) for pat in DANGEROUS_URI_PATTERNS):
                attrs_to_remove.append(attr)
                continue

            # Strip external href / xlink:href targets pointing outside SVG root
            if "href" in attr_lower and EXTERNAL_URI_PATTERN.search(val_str):
                attrs_to_remove.append(attr)
                continue

        for attr in attrs_to_remove:
            del element.attrib[attr]

        for child in element:
            clean_attributes(child)

    clean_attributes(root)

    # 5. Clamp extreme dimensions to prevent layout bombs
    if "width" in root.attrib:
        root.attrib["width"] = _clamp_dimension_attr(root.attrib["width"])
    if "height" in root.attrib:
        root.attrib["height"] = _clamp_dimension_attr(root.attrib["height"])

    # 6. Re-serialize cleaned XML to UTF-8 text
    cleaned_xml = ET.tostring(root, encoding="utf-8").decode("utf-8")
    return cleaned_xml
