from bookforge.codex_img import build_command, build_prompt
from bookforge.overflow import format_report, parse_overflows


def test_parse_overflows_extracts_pages():
    text = (
        '[123:456:INFO:CONSOLE(1)] "[bookforge] page 11 overflows by 277px"\n'
        "unrelated line\n"
        '[123:456:INFO:CONSOLE(1)] "[bookforge] page 13 overflows by 91px"\n'
    )
    assert parse_overflows(text) == [(11, 277), (13, 91)]


def test_parse_overflows_empty_when_clean():
    assert parse_overflows("all good, no warnings") == []


def test_format_report_ok_and_ng():
    assert "✅" in format_report([])
    ng = format_report([(3, 96)])
    assert "page 3" in ng and "+96px" in ng


def test_build_prompt_first_line_is_imagegen_trigger():
    p = build_prompt("和紙質感の表紙、文字なし", "/tmp/x/cover.png", "1536x1024")
    first = p.splitlines()[0]
    assert first.startswith("$imagegen ")
    assert "和紙質感" in first
    assert "/tmp/x/cover.png" in p
    assert "1536x1024" in p
    # モデル名を含めない(検証済みルール)
    assert "gpt-image" not in p


def test_build_command_uses_full_auto_stdin():
    cmd = build_command()
    assert cmd[:3] == ["codex", "exec", "--full-auto"]
    assert cmd[-1] == "-"
