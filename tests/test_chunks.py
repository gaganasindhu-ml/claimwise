from claimwise.chunks import chunk_text, split_sections


def test_chunk_text_keeps_short_text_whole():
    text = "26. ICU Charges\nICU Charges means the amount charged."
    assert len(chunk_text(text, max_chars=1200)) == 1


def test_chunk_text_splits_long_text():
    text = "\n".join(f"Paragraph {i} " + "x" * 100 for i in range(20))
    result = chunk_text(text, max_chars=500)
    assert len(result) > 1
    assert all(len(c) <= 520 for c in result)


def test_split_sections_finds_numbered_headings():
    page = (
        "26. ICU Charges\nICU Charges means the amount charged.\n"
        "27. Limit of Indemnity\nLimit of Indemnity represents our maximum liability."
    )
    sections = split_sections(page)
    assert len(sections) == 2
    assert sections[0][0] == "26. ICU Charges"
    assert sections[1][0] == "27. Limit of Indemnity"


def test_split_sections_with_no_headings():
    sections = split_sections("Just some text\nwith no numbered headings.")
    assert len(sections) == 1
    assert sections[0][0] == ""
