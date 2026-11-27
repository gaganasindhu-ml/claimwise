from claimwise.ingest import clean_page

def test_clean_page_removed_header_lines():
    page = (
        "Extra Care Plus\n"
        "CIN: U66010PN2000PLC015329, UIN: BAJHLIP20147V021920\n"
        "7\n"
        "Bajaj Allianz General Insurance Company Limited\n"
        "26. ICU Charges\n"
        "ICU Charges means the amount charged."
    )
    
    result = clean_page(page)
    assert "CIN:" not in result
    assert "Extra Care Plus" not in result
    assert "26. ICU Charges" in result      

    
    
def test_clean_page_keeps_boby_that_meantions_insurer():
    page = "has applied to Bajaj Allianz General Insurance Company Limited (the Company) for insurance"
    result = clean_page(page)
    assert "Bajaj Allianz" in result