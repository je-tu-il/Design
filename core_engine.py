# -*- coding: utf-8 -*-
"""Design System & Tokens Engine"""
def export_css_tokens(tokens_dict):
    css_lines = [":root {"]
    for category, values in tokens_dict.items():
        css_lines.append(f"  /* {category} */")
        for k, v in values.items():
            css_lines.append(f"  --{category}-{k}: {v};")
    css_lines.append("}")
    return "\n".join(css_lines)
