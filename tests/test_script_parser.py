from __future__ import annotations

import pytest

from autovid.errors import AutoVidError
from autovid.script_spec import parse_script, section_spoken_text


def test_parser_extracts_sections_and_runtime_tags(tmp_path):
    script = tmp_path / "FINAL_SCRIPT.md"
    script.write_text(
        """# Title

[SYNC: -3.5]

# [HOOK]
## Beat One
> hello there
[SCREEN: dashboard | duration=1.5 | note=Show UI]

# [POINT 1]
## Beat Two
> explain the product
""",
        encoding="utf-8",
    )

    parsed = parse_script(script)

    assert parsed.sync_override_seconds == pytest.approx(-3.5)
    assert len(parsed.sections) == 2
    assert parsed.sections[0].screen_markers[0].hint == "dashboard"
    assert section_spoken_text(parsed.sections[1]) == "explain the product"


def test_parser_rejects_malformed_runtime_tags(tmp_path):
    script = tmp_path / "FINAL_SCRIPT.md"
    script.write_text(
        """# Title

# [HOOK]
[SCREEN invalid]
> hello there
""",
        encoding="utf-8",
    )

    with pytest.raises(AutoVidError):
        parse_script(script)


def test_parser_rejects_sections_without_narration(tmp_path):
    script = tmp_path / "FINAL_SCRIPT.md"
    script.write_text(
        """# Title

# [HOOK]
## Beat One
No spoken blockquote here.
""",
        encoding="utf-8",
    )

    with pytest.raises(AutoVidError):
        parse_script(script)
