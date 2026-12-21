"""Small, explicit checks for contradictions discovered in the workshop pilot."""

import re


def workshop_checks(course, source):
    issues = []
    if "message.tool_calls" not in source or "tools/call" not in source:
        return issues
    for i, lesson in enumerate(course["lessons"], 1):
        for j, block in enumerate(lesson["blocks"], 1):
            name = f"{lesson['code']} {i}.{j}"
            body = block["body"]
            # In this fixture A/B are labels, never means used as function arguments.
            if (
                "compare_groups" in source
                and "Lab | compare_groups" in source
                and re.search(
                    r"""(?:group_[ab]['"]?\s*[:=]\s*[-+]?\d|compare_groups\s*\(\s*[-+]?\d)""",
                    body,
                )
            ):
                issues.append(
                    name + " · Use group labels (A, B), not their numerical means."
                )
            if lesson["code"] == "W4" and re.search(
                r"журнал|лог[аи]|trace|log\b", body, re.I
            ):
                # A reference to the names of two log fields is not an actual trace.
                if not re.search(
                    r"(?:tools/(?:call|list)|message\.tool_calls)\s*(?:[=:→]|\s+\w+\s*\()|\n\s*\d+[.)]|\b(?:відсутн|немає|missing|absent)",
                    body,
                    re.I,
                ):
                    issues.append(
                        name
                        + " · Provide the actual log excerpt, including the missing record."
                    )
    return issues
